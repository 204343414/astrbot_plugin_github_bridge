# GitHub Bridge for AstrBot

管理员可查询公开仓库、对比同名插件的部分源码。未配置 MCP 时使用公开 GitHub REST API。插件后台支持创建加密的 Ed25519 密钥对；当前版本不支持推送、建仓或自动解锁。

将本仓库放入 AstrBot 的 `data/plugins/astrbot_plugin_github_bridge`，在 AstrBot 4.30.4 环境中加载。使用插件页面前请确保后台仅限可信管理员访问。

可选环境变量：
- `GITHUB_BRIDGE_NOTIFY_GROUP`：接收工具回合结束提示的群号；默认关闭。
- `GITHUB_BRIDGE_READ_TOKEN`：官方 GitHub MCP 只读授权；仅使用公开仓库只读权限。

不要提交令牌、密钥、口令、运行数据或日志。请在可信管理页面和加密连接中操作。
