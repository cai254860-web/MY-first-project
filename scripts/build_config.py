#!/usr/bin/env python3
"""Build a local Mihomo config from a safe template and private subscription URLs."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = ROOT / "config-template.yaml"
ROUTING_PATH = ROOT / "routing.yaml"
NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
REQUIRED_GROUPS = {
    "PROXY", "手动选择", "AUTO", "FALLBACK", "AI", "Google", "YouTube",
    "Social", "Developer", "Streaming", "Microsoft", "Others",
}


def load_yaml(path: Path):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle)
    except OSError as exc:
        raise ValueError(f"无法读取文件：{path}") from exc
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML 格式错误：{path}") from exc


def read_providers(path: Path, allow_example: bool) -> list[dict]:
    data = load_yaml(path)
    if not isinstance(data, dict) or not isinstance(data.get("providers"), list):
        raise ValueError("订阅文件必须包含 providers 列表。")
    items = data["providers"]
    if not 1 <= len(items) <= 20:
        raise ValueError("providers 数量必须在 1 到 20 之间。")

    result = []
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("每个 provider 必须是 YAML 对象。")
        name = item.get("name")
        url = item.get("url")
        interval = item.get("interval", 3600)
        if not isinstance(name, str) or not NAME_RE.fullmatch(name):
            raise ValueError("provider name 只能包含英文字母、数字、下划线和连字符（最多 40 位）。")
        if name in seen:
            raise ValueError("provider name 不能重复。")
        seen.add(name)
        if not isinstance(url, str):
            raise ValueError("每个 provider 都必须提供 HTTPS URL。")
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("订阅地址必须是有效 HTTPS URL，且不能包含 URL 用户名或密码。")
        if not allow_example and parsed.hostname.endswith(".invalid"):
            raise ValueError("检测到示例域名；真实构建请使用本地订阅文件，或仅在 CI 示例测试时使用 --allow-example。")
        if isinstance(interval, bool) or not isinstance(interval, int) or not 300 <= interval <= 86400:
            raise ValueError("interval 必须是 300 到 86400 之间的整数秒。")
        result.append({"name": name, "url": url, "interval": interval})
    return result


def validate_and_build(template: dict, routing: dict, providers: list[dict]) -> dict:
    if not isinstance(template, dict) or not isinstance(routing, dict):
        raise ValueError("模板和路由文件顶层必须是 YAML 对象。")
    groups = template.get("proxy-groups")
    if not isinstance(groups, list):
        raise ValueError("模板缺少 proxy-groups 列表。")
    group_map = {g.get("name"): g for g in groups if isinstance(g, dict)}
    missing = REQUIRED_GROUPS - set(group_map)
    if missing:
        raise ValueError("模板缺少策略组：" + ", ".join(sorted(missing)))

    provider_map = {}
    provider_names = [p["name"] for p in providers]
    for p in providers:
        provider_map[p["name"]] = {
            "type": "http",
            "url": p["url"],
            "path": f"./proxy_providers/{p['name']}.yaml",
            "interval": p["interval"],
            "health-check": {
                "enable": True,
                "url": "https://www.gstatic.com/generate_204",
                "interval": 300,
                "timeout": 5000,
                "lazy": True,
                "expected-status": 204,
            },
        }

    for group_name in ("手动选择", "AUTO", "FALLBACK"):
        group_map[group_name]["use"] = provider_names

    rules = routing.get("rules")
    if not isinstance(rules, list) or not rules:
        raise ValueError("routing.yaml 必须包含非空 rules 列表。")
    for rule in rules:
        if not isinstance(rule, str):
            raise ValueError("每条路由规则都必须是字符串。")
        parts = [part.strip() for part in rule.split(",")]
        if len(parts) < 3:
            raise ValueError(f"路由规则格式不正确：{rule}")
        target = parts[2]
        if target not in {"DIRECT", "REJECT", "REJECT-DROP", "PASS"} and target not in group_map:
            raise ValueError(f"路由规则引用了不存在的策略组：{target}")

    result = dict(template)
    result["proxy-providers"] = provider_map
    result["rules"] = rules
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="本地生成 Mihomo 配置；不会上传订阅信息。")
    parser.add_argument("--subscriptions", type=Path, default=ROOT / "subscriptions.local.yaml")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "config.yaml")
    parser.add_argument("--allow-example", action="store_true", help="允许使用 example.invalid，仅用于 CI 示例验证。")
    args = parser.parse_args()

    try:
        providers = read_providers(args.subscriptions, args.allow_example)
        template = load_yaml(TEMPLATE_PATH)
        routing = load_yaml(ROUTING_PATH)
        config = validate_and_build(template, routing, providers)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", encoding="utf-8", newline="\n") as handle:
            yaml.safe_dump(config, handle, allow_unicode=True, sort_keys=False, width=100)
    except (ValueError, yaml.YAMLError) as exc:
        print(f"构建失败：{exc}", file=sys.stderr)
        return 1
    except OSError:
        print("构建失败：无法创建或写入输出文件。", file=sys.stderr)
        return 1

    print(f"配置已在本地生成：{args.output}")
    print("订阅 URL 不会被打印或上传；请勿提交生成文件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
