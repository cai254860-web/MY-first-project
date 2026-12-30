# MY-first-project — Mihomo 配置生成器

本仓库提供 Mihomo 配置模板、分流规则和本地构建脚本。真实订阅地址、节点 URI、UUID、密码及 Reality 密钥只保存在自己的电脑上，绝不提交到 GitHub。

## 功能

- 按 AI、Google、YouTube、Social、Developer、Streaming、Microsoft、Others 分类分流。
- 支持本地读取 3x-ui / V2Ray 风格的 VLESS URI 订阅（明文多行或 Base64）。
- 支持 VLESS + TCP + Reality、VLESS + XHTTP + Reality；转换结果直接写入本地 Mihomo 配置。
- 仍支持已经是 Mihomo YAML 格式的远程 proxy-provider。
- 新增、删除节点以订阅当前返回的节点列表为准；刷新并重新生成后同步。
- 提供手动选择、AUTO 自动测速和 FALLBACK 故障切换策略组。
- TUN 默认关闭；DNS 使用 fake-ip。

## 本地构建

需要 Python 3.10 或更新版本。

1. 克隆仓库并安装依赖：

   ~~~powershell
   git clone https://github.com/cai254860-web/MY-first-project.git
   cd MY-first-project
   python -m pip install -r requirements.txt
   ~~~

2. 复制示例文件：

   ~~~powershell
   Copy-Item examples/subscriptions.example.yaml subscriptions.local.yaml
   ~~~

3. 在本地编辑 `subscriptions.local.yaml`。对于 3x-ui 的 VLESS URI 订阅，使用以下结构（URL 仅为占位符）：

   ~~~yaml
   subscriptions:
     - name: my-vless
       format: v2ray
       url: "https://替换为你自己的订阅地址"
   ~~~

   如果你还有已经是 Mihomo YAML 格式的订阅，也可以保留 `providers` 项。两种来源可以同时配置。

4. 生成配置：

   ~~~powershell
   python scripts/build_config.py --subscriptions subscriptions.local.yaml --output dist/config.yaml
   ~~~

5. 在客户端导入本地生成的 `dist/config.yaml`。先备份现有配置，并用客户端的配置检查功能验证；不要直接覆盖仍在使用的配置。

## 更新节点

当 3x-ui 订阅中的节点有新增或变更时，在本地重新运行构建命令。程序会重新获取订阅并生成当前节点集合。订阅不再返回的节点不会自动保留；如果要保留已从订阅移除的节点，需要另行维护本地静态节点文件（当前版本不自动缓存失效节点）。

## 支持范围与限制

- 当前转换器仅解析 VLESS URI；订阅里混有 VMess、Trojan、SS 等其他协议时会停止构建并提示，不会静默漏掉节点。
- Reality 需要 URI 中提供公钥参数（通常为 `pbk`）；私钥不应出现在客户端订阅中。
- XHTTP 的 path、host、mode 映射为 Mihomo 的 `xhttp-opts`；URI 中的 `mode=auto` 不直接写入 Mihomo，因为 Mihomo 使用 `stream-one`、`stream-up` 或 `packet-up` 等模式，`auto` 会留给内核默认值。客户端必须使用支持 XHTTP 的 Mihomo 内核版本。
- 不同 Xray/Mihomo 版本和服务端参数可能存在兼容差异；通过离线解析测试不代表真实节点已连通，导入后仍需在客户端进行配置校验和连接测试。
- 订阅抓取仅在本地运行。GitHub Actions 不读取真实订阅、不上传生成配置或构建产物。

## 安全说明

- `subscriptions.local.yaml`、`dist/` 和 `proxy_providers/` 已加入 `.gitignore`。
- 不要把订阅 URL、节点 URI、UUID、密码或 Reality 密钥提交到公开仓库、issue 或聊天记录。
- 订阅地址可能包含访问令牌，应按密码保护。
