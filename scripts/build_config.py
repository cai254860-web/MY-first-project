#!/usr/bin/env python3
"""Build a local Mihomo config from private subscriptions and safe templates."""

from __future__ import annotations

import argparse
import sys
import socket
import ssl
from urllib.error import HTTPError, URLError
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

import yaml

from subscription_parser import MAX_SUBSCRIPTION_BYTES, parse_subscription


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = ROOT / "config-template.yaml"
ROUTING_PATH = ROOT / "routing.yaml"
NAME_RE = __import__("re").compile(r"^[A-Za-z0-9_-]{1,40}$")
REQUIRED_GROUPS = {
    "PROXY", "手动选择", "AUTO", "FALLBACK", "AI", "Google", "YouTube",
    "Social", "Developer", "Streaming", "Microsoft", "Others",
}


def load_yaml(path: Path):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle)
    except OSError:
        raise ValueError(f"无法读取文件：{path}") from None
    except yaml.YAMLError:
        raise ValueError(f"YAML 格式错误：{path}") from None


def validate_url(url: object, allow_example: bool) -> str:
    if not isinstance(url, str):
        raise ValueError("每个订阅源都必须提供 HTTPS URL。")
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("订阅地址必须是有效 HTTPS URL，且不能包含 URL 用户名或密码。")
    if not allow_example and parsed.hostname.endswith(".invalid"):
        raise ValueError("检测到示例域名；真实构建请使用本地订阅文件。")
    return url


def read_sources(path: Path, allow_example: bool) -> tuple[list[dict], list[dict]]:
    data = load_yaml(path)
    if not isinstance(data, dict):
        raise ValueError("订阅文件顶层必须是 YAML 对象。")
    providers = data.get("providers", [])
    subscriptions = data.get("subscriptions", [])
    if not isinstance(providers, list) or not isinstance(subscriptions, list):
        raise ValueError("providers 和 subscriptions 必须是列表。")
    if len(providers) + len(subscriptions) > 20:
        raise ValueError("订阅源总数不能超过 20。")
    provider_result = []
    source_names = set()
    for item in providers:
        if not isinstance(item, dict):
            raise ValueError("每个 provider 必须是 YAML 对象。")
        name = item.get("name")
        if not isinstance(name, str) or not NAME_RE.fullmatch(name) or name in source_names:
            raise ValueError("订阅源 name 必须唯一，且只能包含字母、数字、下划线和连字符（最多 40 位）。")
        source_names.add(name)
        url = validate_url(item.get("url"), allow_example)
        interval = item.get("interval", 3600)
        if isinstance(interval, bool) or not isinstance(interval, int) or not 300 <= interval <= 86400:
            raise ValueError("interval 必须是 300 到 86400 之间的整数秒。")
        provider_result.append({"name": name, "url": url, "interval": interval})

    node_result = []
    for item in subscriptions:
        if not isinstance(item, dict):
            raise ValueError("每个 subscriptions 项必须是 YAML 对象。")
        name = item.get("name")
        if not isinstance(name, str) or not NAME_RE.fullmatch(name) or name in source_names:
            raise ValueError("订阅源 name 必须唯一，且只能包含字母、数字、下划线和连字符（最多 40 位）。")
        source_names.add(name)
        if item.get("format", "v2ray") != "v2ray":
            raise ValueError("当前 subscriptions 只支持 format: v2ray。")
        url = validate_url(item.get("url"), allow_example)
        try:
            request = Request(url, headers={"User-Agent": "Mihomo-Local-Config-Builder/1.0"})
            with urlopen(request, timeout=25) as response:
                final_url = urlparse(response.geturl())
                if final_url.scheme != "https":
                    raise ValueError("订阅重定向目标不是 HTTPS，已停止读取。")
                raw = response.read(MAX_SUBSCRIPTION_BYTES + 1)
            if len(raw) > MAX_SUBSCRIPTION_BYTES:
                raise ValueError("订阅内容超过 5 MiB 限制。")
            content_type = response.headers.get("Content-Type", "") if hasattr(response, "headers") else ""
            text = raw.decode("utf-8-sig")
            preview = text.lstrip()[:120].lower()
            if preview.startswith("<!doctype html") or preview.startswith("<html") or "text/html" in content_type.lower():
                raise ValueError("服务器返回的是网页 HTML，不是节点订阅。常见原因：订阅链接复制错误、面板登录页/验证页、Cloudflare 拦截或订阅服务异常。")
            if preview.startswith("{") or preview.startswith("["):
                raise ValueError("服务器返回的是 JSON 数据，不是当前版本支持的 VLESS URI 订阅；可能是面板错误提示或其他订阅格式。")
            node_result.extend(parse_subscription(text))
        except ValueError:
            raise
        except HTTPError as exc:
            raise ValueError(f"订阅服务器返回 HTTP {exc.code} {exc.reason}。请检查订阅是否过期、面板访问权限或服务器状态。订阅地址已隐藏。") from None
        except URLError as exc:
            reason = exc.reason
            if isinstance(reason, socket.timeout):
                detail = "连接超时"
            elif isinstance(reason, ssl.SSLError):
                detail = "TLS/证书握手失败"
            elif isinstance(reason, socket.gaierror):
                detail = "DNS 域名解析失败"
            else:
                detail = f"网络连接失败（{type(reason).__name__}）"
            raise ValueError(f"{detail}。请检查本机网络、DNS、代理设置和订阅服务器状态。订阅地址已隐藏。") from None
        except socket.timeout:
            raise ValueError("连接订阅服务器超时。请稍后重试，或检查网络和代理设置。订阅地址已隐藏。") from None
        except ssl.SSLError:
            raise ValueError("订阅服务器 TLS/证书握手失败。请检查系统时间、网络拦截和服务器证书。订阅地址已隐藏。") from None
        except UnicodeDecodeError:
            raise ValueError("服务器返回的内容不是有效 UTF-8 文本，可能返回了压缩内容或非文本页面。") from None
        except Exception as exc:
            raise ValueError(f"读取订阅时发生 {type(exc).__name__}。请查看运行日志；订阅地址已隐藏。") from None

    return provider_result, node_result


def validate_and_build(template: dict, routing: dict, providers: list[dict], nodes: list[dict]) -> dict:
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

    node_names = [node["name"] for node in nodes]
    if len(node_names) != len(set(node_names)):
        raise ValueError("转换后的节点名称重复。")
    for group_name in ("手动选择", "AUTO", "FALLBACK"):
        group = group_map[group_name]
        group["use"] = provider_names
        if group_name == "手动选择":
            group["proxies"] = ["DIRECT"] + node_names
        else:
            group["proxies"] = node_names

    rules = routing.get("rules")
    if not isinstance(rules, list) or not rules:
        raise ValueError("routing.yaml 必须包含非空 rules 列表。")
    for rule in rules:
        if not isinstance(rule, str):
            raise ValueError("每条路由规则都必须是字符串。")
        parts = [part.strip() for part in rule.split(",")]
        # Mihomo MATCH is a two-field catch-all rule; other common rules
        # carry the policy group in the third field.
        if len(parts) < 2 or (parts[0].upper() != "MATCH" and len(parts) < 3):
            raise ValueError(f"路由规则格式不正确：{rule}")
        target = parts[-1] if parts[0].upper() == "MATCH" else parts[2]
        if target not in {"DIRECT", "REJECT", "REJECT-DROP", "PASS"} and target not in group_map:
            raise ValueError(f"路由规则引用了不存在的策略组：{target}")

    result = dict(template)
    result["proxies"] = nodes
    result["proxy-providers"] = provider_map
    result["rules"] = rules
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="本地生成 Mihomo 配置；不会上传订阅信息。")
    parser.add_argument("--subscriptions", type=Path, default=ROOT / "subscriptions.local.yaml")
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "config.yaml")
    parser.add_argument("--allow-example", action="store_true", help="允许 example.invalid，仅用于离线 CI 示例验证。")
    args = parser.parse_args()

    try:
        providers, nodes = read_sources(args.subscriptions, args.allow_example)
        if not providers and not nodes and not args.allow_example:
            raise ValueError("订阅文件至少需要一个 providers 或 subscriptions 项。")
        template = load_yaml(TEMPLATE_PATH)
        routing = load_yaml(ROUTING_PATH)
        config = validate_and_build(template, routing, providers, nodes)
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
    print(f"本次生成包含 {len(nodes)} 个 VLESS 节点和 {len(providers)} 个 Mihomo provider。")
    print("订阅 URL 和节点凭据不会被打印或上传；请勿提交生成文件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
