# GitHub Bridge for AstrBot

[GitHub 仓库](https://github.com/204343414/astrbot_plugin_github_bridge) · [在 GitHub 查看 README](https://github.com/204343414/astrbot_plugin_github_bridge/blob/main/README.md) · [提交问题](https://github.com/204343414/astrbot_plugin_github_bridge/issues)

管理员可查询公开仓库、对比同名插件的部分源码。未配置 MCP 时使用公开 GitHub REST API。插件后台支持创建加密的 Ed25519 密钥对；聊天工具仅提供只读查询，发布可以在可信本机或 HTTPS 管理页面完成。

将本仓库放入 AstrBot 的 `data/plugins/astrbot_plugin_github_bridge`，在 AstrBot 4.30.4 环境中加载。使用插件页面前请确保后台仅限可信管理员访问。

可选环境变量：
- `GITHUB_BRIDGE_NOTIFY_GROUP`：接收工具回合结束提示的群号；默认关闭。
- `GITHUB_BRIDGE_READ_TOKEN`：官方 GitHub MCP 只读授权；仅使用公开仓库只读权限。

不要提交令牌、密钥、口令、运行数据或日志。请在可信管理页面和加密连接中操作。

## 0.7.4 使用说明

发布页自动选择已有的新密钥，显示仓库、main 和待发提交。口令框按公钥指纹区分密码管理器条目。请只选 SSH 密钥口令，浏览器不支持自动填充时可粘贴。点击「确认更新 main」才会提交，切换密钥会清空输入。

- 在插件页点击「依赖管理」查看环境。安装按钮会向 AstrBot 的 Python 环境安装依赖，并为支持的 Linux 架构下载校验过的 cloudflared。不会安装系统 OpenSSH。
- 管理员可查询公开仓库信息、分支、提交、PR 和 Issue，或对比同名插件的部分源码。预览不上传文件。
- `bridge_plugin_manage` 支持查询和单独重载 `github_bridge` 或 `yt_dlp`。加载新工具后才能调用；安装依赖时禁止重载。
- SSH 密钥加密保存在插件数据目录。页面不提供自动推送。切勿将口令、令牌、私钥或数据目录提交到仓库。

## 忘记 SSH 密钥口令

`SHA256:` 开头的指纹用于识别公钥，不能用来解锁。先查密码管理器。若没有保存口令，在可信管理页面点「重新换钥」，保存新口令并生成。原密钥不变。已有新密钥时，确认后将上一把加密归档到插件数据目录 key-archive，再替换新密钥。归档不会撤销 GitHub 授权。复制新公钥到目标仓库的 Settings → Deploy keys，发布需要允许写入。选择「新密钥」后用新口令发布。验证成功后再检查旧密钥是否仍用于其他仓库，按需撤销。不要把口令发到聊天。

## 后台维护

- GitHub 发布只使用部署端准备的 release.bundle 和 release.sha，核对提交后直接更新 main，不强推。口令只用于当次解锁。只在可信管理环境中操作。
- Cloudflare Access SSH 状态检查使用插件数据目录的 access-target.json、server_known_hosts、专用 server_identity 和部署环境的 Access 服务授权。请由部署管理员通过可信渠道提供，限制服务器账户权限。检查仅显示 uptime 和根分区容量，不提供通用终端。
- 两项独立授权。不在聊天中提供任何密钥或口令。

## 维护端发布

本实例已配置 OpenSSH 工具与 GitHub 主机公钥。维护者可以在容器内的可信交互终端、独立源码仓库中运行 `python3 -B publish.py --local-release`。检查目标、提交、文件和指纹，输入 `PUSH` 后在终端内解锁。脚本仅以快进方式更新 main，成功后显示 GitHub 提交地址。其他部署如未准备本机工具，请使用下方常规发布方式。

在可信维护机的独立源码仓库中使用已授权的 OpenSSH 客户端。运行 `python3 publish.py` 预览目标和提交，审核 `git diff origin/main HEAD`，再运行 `python3 publish.py --confirm 完整提交SHA`。仅向 204343414/astrbot_plugin_github_bridge 的 main 推送，推送后核对 SHA。不会自动解锁插件加密密钥。
