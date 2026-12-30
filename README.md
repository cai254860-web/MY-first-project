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
- 可在 Windows 本机安装每小时自动更新任务；失败时保留上一份配置并保存备份。

## 本地准备

需要 Windows PowerShell 5.1+、Python 3.10 或更新版本。

1. 安装依赖：

   ~~~powershell
   python -m pip install -r requirements.txt
   ~~~

2. 复制本地订阅示例：

   ~~~powershell
   Copy-Item examples/subscriptions.example.yaml subscriptions.local.yaml
   ~~~

3. 在本机编辑 subscriptions.local.yaml。对于 3x-ui 的 VLESS URI 订阅，使用以下结构（URL 仅为占位符）：

   ~~~yaml
   subscriptions:
     - name: wenhong
       format: v2ray
       url: "https://替换为你自己的订阅地址"
   ~~~

   请确认该订阅实际包含 wenhong（24970 / in-24970-tcp）对应的 VLESS 节点。订阅返回的其他节点也会一并生成；当前版本按订阅内容生成，不会仅凭 3x-ui 入站标签猜测或筛选节点。订阅 URL 只填写在本地文件，不要发到聊天或提交 GitHub。

## 手动生成

在项目根目录运行：

~~~powershell
python scripts/build_config.py --subscriptions subscriptions.local.yaml --output dist/config.yaml
~~~

## Windows 每小时自动更新

先完成上面的本地准备，再在项目根目录打开 PowerShell，执行：

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\install_scheduled_task.ps1
~~~

此任务每小时在本机重新读取订阅并生成 dist/config.yaml。成功时会先备份旧配置（最多保留 7 份）；订阅读取或构建失败时不会替换旧配置。日志位于 dist/auto-update.log。电脑关机时不会运行，开机后任务会在下一个计划时间执行。

如需删除任务，可在 PowerShell 执行：

~~~powershell
schtasks.exe /Delete /TN "Mihomo-Wenhong-AutoUpdate" /F
~~~

## 更新行为与安全

- 每次更新以订阅当前返回的节点列表为准；订阅不再返回的节点不会自动保留。
- 自动任务只在你的 Windows 电脑本地运行，不把订阅地址、UUID、节点凭据或生成配置上传到 GitHub。
- subscriptions.local.yaml、dist/ 和 proxy_providers/ 已加入 .gitignore。
- 自动任务只生成独立文件 dist/config.yaml，不会修改当前客户端正在使用的配置。
- 不要把生成文件直接覆盖到正在使用的配置。先在客户端使用配置检查功能验证，再决定是否切换。

## 支持范围与限制

- 当前转换器仅解析 VLESS URI；订阅里混有 VMess、Trojan、SS 等其他协议时会停止构建并提示，不会静默漏掉节点。
- Reality 需要 URI 中提供公钥参数（通常为 pbk）；私钥不应出现在客户端订阅中。
- XHTTP 的 path、host、mode 映射为 Mihomo 的 xhttp-opts；URI 中的 mode=auto 不直接写入 Mihomo，因为 Mihomo 使用 stream-one、stream-up 或 packet-up 等模式，auto 会留给内核默认值。客户端必须使用支持 XHTTP 的 Mihomo 内核版本。
- 不同 Xray/Mihomo 版本和服务端参数可能存在兼容差异；通过离线解析测试不代表真实节点已连通，导入后仍需在客户端进行配置校验和连接测试。
- GitHub Actions 只运行虚构示例的离线测试，不读取真实订阅、不上传生成配置或构建产物。
