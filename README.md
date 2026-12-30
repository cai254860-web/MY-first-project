# MY-first-project — Mihomo 配置生成器

本仓库提供一套**不包含个人节点凭据**的 Mihomo 配置模板、分流规则和本地构建脚本，适用于支持 Mihomo 内核的客户端（例如 Clash Verge Rev、Clash Meta 系客户端）。

> 安全原则：公开仓库只保存模板和规则。真实订阅地址、节点信息、UUID、密码及 Reality 密钥只保存在自己的电脑上，绝不提交到 GitHub。

## 功能

- 按 AI、Google、YouTube、Social、Developer、Streaming、Microsoft、Others 分类分流。
- 保留国内及局域网直连、广告域名拦截和最终代理兜底规则。
- 每个业务组可独立选择代理策略；Microsoft 组默认优先 DIRECT。
- 提供手动选择、自动测速（AUTO）和故障切换（FALLBACK）策略组。
- TUN 默认关闭；DNS 使用 fake-ip。
- 节点订阅由 Mihomo 的 proxy-provider 定期更新（默认间隔 3600 秒）。

## 文件结构

```text
.
├── config-template.yaml
├── routing.yaml
├── requirements.txt
├── subscriptions.local.yaml       # 仅在本地创建，不提交
├── examples/
│   └── subscriptions.example.yaml
├── scripts/
│   └── build_config.py
└── .github/
    └── workflows/
        └── validate.yml
```

## 本地构建

需要 Python 3.10 或更新版本。

1. 克隆仓库并进入目录：

   ```bash
   git clone https://github.com/cai254860-web/MY-first-project.git
   cd MY-first-project
   ```

2. 安装依赖：

   ```bash
   python -m pip install -r requirements.txt
   ```

3. 复制示例订阅文件：

   ```bash
   cp examples/subscriptions.example.yaml subscriptions.local.yaml
   ```

   Windows PowerShell 可使用：

   ```powershell
   Copy-Item examples/subscriptions.example.yaml subscriptions.local.yaml
   ```

4. 使用文本编辑器打开本地的 `subscriptions.local.yaml`，将示例 URL 替换为你自己的 HTTPS 订阅地址。不要把真实订阅地址粘贴到公开 issue、聊天记录或 Git 提交中。

   文件格式示例：

   ```yaml
   providers:
     - name: primary
       url: https://你的订阅服务提供的真实地址
       interval: 3600
   ```

5. 生成配置：

   ```bash
   python scripts/build_config.py --subscriptions subscriptions.local.yaml --output dist/config.yaml
   ```

   如果使用示例文件做本地测试，可执行：

   ```bash
   python scripts/build_config.py --subscriptions examples/subscriptions.example.yaml --output dist/config.yaml --allow-example
   ```

6. 将本地生成的 `dist/config.yaml` 导入 Mihomo 客户端。首次导入前，请先确认客户端版本支持模板中使用的 Mihomo 字段。

## 订阅更新与 GitHub 更新的区别

- **节点更新**：配置中的 proxy-provider 由 Mihomo 客户端按 `interval` 定期拉取订阅内容，默认每 3600 秒检查一次。
- **模板更新**：本仓库的规则、模板或构建脚本更新后，需要你重新拉取仓库并在本地重新生成配置。

这两件事相互独立。GitHub Actions 只做不含真实凭据的示例构建验证，不会读取你的本地订阅文件，也不会发布包含节点信息的配置产物。

## 安全说明

- `subscriptions.local.yaml`、`dist/` 和 `proxy_providers/` 已加入 `.gitignore`。
- 提交前请检查 `git status`，确认没有真实订阅文件或生成配置。
- 不要将订阅 URL、节点 URI、UUID、密码、Reality 私钥等信息提交到公开仓库。
- 如果曾经误提交凭据，应立即在对应服务端撤销/轮换，再清理 Git 历史；仅删除当前文件不足以使旧提交中的凭据失效。

## 免责声明

此项目是配置模板和本地构建辅助工具。不同 Mihomo 内核版本、客户端打包版本及 geodata 数据集可能存在差异。导入前请备份当前配置，并先使用客户端的配置检查功能验证生成文件。
