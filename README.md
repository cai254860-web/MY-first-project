# MY-first-project — Mihomo 配置生成器与叮当鸡配置助手

本仓库提供 Mihomo 配置模板、分流规则、本地构建脚本，以及 Windows 图形界面程序“叮当鸡配置助手”。真实订阅地址、节点 URI、UUID、密码及 Reality 密钥只保存在自己的电脑上，绝不提交到 GitHub。

## 叮当鸡配置助手（Windows）

软件采用独立 EXE 形式，双击即可运行，不需要在使用者电脑上单独安装 Python。当前版本提供：

- 中文图形界面，手动保存订阅并点击“更新并生成配置”。
- 支持当前转换器支持的 VLESS TCP / XHTTP（明文或 Base64）订阅。
- 本地静态 YAML 检查、打开输出目录、恢复最近一次备份。
- 生成新配置前自动备份旧的生成文件，最多保留 7 份。
- 订阅信息保存在用户 LocalAppData 下的 DingDangJi 文件夹。
- 输出配置保存在 DingDangJi/dist/config.yaml。
- 不会自动修改 Clash Verge Rev 当前配置，也不会上传订阅、节点或生成配置。

### 下载 EXE

每次成功构建后，在 GitHub 仓库的 Actions → Build DingDangJi Windows EXE → 对应运行记录 → Artifacts 下载 DingDangJi-Windows-x64。解压后双击 DingDangJi.exe。

GitHub Actions 构建产物目前保留 14 天；重新构建后下载最新版本。

### 首次使用

1. 双击 DingDangJi.exe。
2. 输入订阅名称（例如 wenhong）和自己的 VLESS 订阅地址。
3. 点击“保存订阅”。
4. 点击“更新并生成配置”。
5. 成功后点击“检查已生成配置”，再通过“打开配置文件夹”找到 config.yaml。
6. 在 Clash Verge Rev 中先以独立测试配置方式验证；不要直接覆盖正在使用的配置。

订阅地址是敏感凭据。不要截图分享、发到聊天或提交到 GitHub。软件的静态 YAML 检查不等于 Mihomo 内核校验，也不代表节点已经连通。

## 原有命令行方式

仍可使用 Python 3.10+：

~~~powershell
python -m pip install -r requirements.txt
Copy-Item examples/subscriptions.example.yaml subscriptions.local.yaml
~~~

将本地 subscriptions.local.yaml 中的示例替换为自己的 VLESS 订阅，然后运行：

~~~powershell
python scripts/build_config.py --subscriptions subscriptions.local.yaml --output dist/config.yaml
~~~

## 功能与限制

- 按 AI、Google、YouTube、Social、Developer、Streaming、Microsoft、Others 分类分流。
- 支持本地读取 3x-ui / V2Ray 风格的 VLESS URI 订阅（明文多行或 Base64）。
- 支持 VLESS + TCP + Reality、VLESS + XHTTP + Reality。
- 支持已经是 Mihomo YAML 格式的远程 proxy-provider。
- 提供手动选择、AUTO 自动测速和 FALLBACK 故障切换策略组。
- TUN 默认关闭；DNS 使用 fake-ip。
- 当前转换器仅解析 VLESS URI；订阅里混有 VMess、Trojan、SS 等其他协议时会停止构建。
- 当前版本按订阅实际返回的节点生成，不会仅凭 3x-ui 入站标签猜测或筛选节点。
- Reality 需要 URI 中提供公钥参数（通常为 pbk）；私钥不应出现在客户端订阅中。
- XHTTP 的 path、host、mode 映射为 Mihomo 的 xhttp-opts；客户端必须使用支持 XHTTP 的 Mihomo 内核版本。
- 静态 YAML 检查不等于 Mihomo 内核校验；导入前仍需在客户端单独校验，连接测试也需另行完成。

## 隐私与 CI

- subscriptions.local.yaml、dist/、proxy_providers/、本地备份均不应提交 GitHub。
- GitHub Actions 只使用虚构示例运行离线测试和构建 EXE，不读取真实订阅、不上传生成配置。
- 构建 EXE 的 GitHub Actions artifact 默认保留 14 天。
