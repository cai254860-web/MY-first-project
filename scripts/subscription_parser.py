#!/usr/bin/env python3
"""Parse VLESS URI subscriptions into Mihomo proxy definitions."""

from __future__ import annotations

import base64
import binascii
import re
import uuid as uuidlib
from urllib.parse import parse_qs, unquote, urlsplit


MAX_SUBSCRIPTION_BYTES = 5 * 1024 * 1024
SUPPORTED_NETWORKS = {"tcp", "xhttp"}


def decode_subscription(raw: str) -> str:
    text = raw.lstrip("\ufeff").strip()
    if not text:
        raise ValueError("订阅内容为空。")
    if re.search(r"(?m)^\s*vless://", text, re.IGNORECASE):
        return text
    compact = re.sub(r"\s+", "", text)
    try:
        padded = compact + "=" * (-len(compact) % 4)
        decoded = base64.urlsafe_b64decode(padded.encode("ascii"))
        result = decoded.decode("utf-8-sig").strip()
    except (UnicodeError, ValueError, binascii.Error):
        raise ValueError("订阅既不是明文 VLESS URI，也不是有效的 Base64 文本。") from None
    if not re.search(r"(?m)^\s*vless://", result, re.IGNORECASE):
        raise ValueError("Base64 解码后没有找到 VLESS 节点链接。")
    return result


def _first(params: dict[str, list[str]], *keys: str, default: str = "") -> str:
    for key in keys:
        values = params.get(key)
        if values:
            return values[0]
    return default


def parse_vless_uri(uri: str, used_names: set[str] | None = None) -> dict:
    used_names = used_names if used_names is not None else set()
    parsed = urlsplit(uri.strip())
    if parsed.scheme.lower() != "vless":
        raise ValueError("当前版本只支持 VLESS URI；订阅中存在其他协议。")
    try:
        user_id = unquote(parsed.username or "")
        host = parsed.hostname
        port = parsed.port
    except ValueError:
        raise ValueError("VLESS 节点地址或端口格式无效。") from None
    try:
        uuidlib.UUID(user_id)
    except (ValueError, AttributeError):
        raise ValueError("VLESS 节点 UUID 格式无效。") from None
    if not host or not port or not 1 <= port <= 65535:
        raise ValueError("VLESS 节点必须包含有效服务器地址和端口。")

    params = parse_qs(parsed.query, keep_blank_values=True)
    network = _first(params, "type", "network", default="tcp").lower()
    if network not in SUPPORTED_NETWORKS:
        raise ValueError(f"暂不支持 {network or '未知'} 传输方式；目前支持 TCP 和 XHTTP。")

    name = unquote(parsed.fragment).strip() or f"{host}-{port}"
    name = re.sub(r"[\x00-\x1f]", "", name)[:80] or f"{host}-{port}"
    base_name = name
    suffix = 2
    while name in used_names:
        name = f"{base_name}-{suffix}"
        suffix += 1
    used_names.add(name)

    security = _first(params, "security", default="none").lower()
    node = {
        "name": name,
        "type": "vless",
        "server": host,
        "port": port,
        "uuid": user_id,
        "udp": True,
        "encryption": "" if _first(params, "encryption", default="none").lower() == "none" else _first(params, "encryption"),
        "network": network,
    }
    flow = _first(params, "flow")
    if flow:
        node["flow"] = flow

    if security in {"reality", "tls"}:
        node["tls"] = True
        servername = _first(params, "sni", "servername")
        if servername:
            node["servername"] = servername
        fingerprint = _first(params, "fp", "fingerprint")
        if fingerprint:
            node["client-fingerprint"] = fingerprint
        alpn = _first(params, "alpn")
        if alpn:
            node["alpn"] = [item for item in alpn.split(",") if item]
        if security == "reality":
            public_key = _first(params, "pbk", "public-key")
            short_id = _first(params, "sid", "short-id")
            if not public_key:
                raise ValueError(f"节点“{name}”缺少 Reality 公钥参数 pbk。")
            node["reality-opts"] = {"public-key": public_key}
            if short_id:
                node["reality-opts"]["short-id"] = short_id
    elif security not in {"none", ""}:
        raise ValueError(f"节点“{name}”使用暂不支持的安全类型：{security}。")

    if network == "xhttp":
        path = _first(params, "path", default="/")
        xhttp = {"path": path}
        xhttp_host = _first(params, "host")
        mode = _first(params, "mode")
        if xhttp_host:
            xhttp["host"] = xhttp_host
        if mode and mode != "auto":
            if mode not in {"stream-one", "stream-up", "packet-up"}:
                raise ValueError(f"节点“{name}”的 XHTTP mode 无效。")
            xhttp["mode"] = mode
        node["xhttp-opts"] = xhttp

    return node


def parse_subscription(raw: str) -> list[dict]:
    text = decode_subscription(raw)
    nodes = []
    used_names: set[str] = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not line.lower().startswith("vless://"):
            raise ValueError("订阅中包含非 VLESS 内容；为避免漏掉节点，本次构建已停止。")
        nodes.append(parse_vless_uri(line, used_names))
    if not nodes:
        raise ValueError("订阅中没有可用的 VLESS 节点。")
    return nodes
