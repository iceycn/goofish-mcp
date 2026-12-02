# Goofish MCP

Goofish MCP 是一个基于 [Model Context Protocol](https://modelcontextprotocol.io/) 的 stdio 服务器，通过 Node 桥调用 [`goofish-client`](https://www.npmjs.com/package/goofish-client)，在 Cursor 等客户端里使用闲鱼搜索、订单、收藏与 IM 等已公开接口能力。

**免责声明：** 本项目为社区维护的非官方包装，与闲鱼/淘宝无关联。请遵守闲鱼用户协议与相关法律法规，合理使用接口；不得用于绕过风控、验证码或平台安全机制。出现验证码或风控页时，应在浏览器中自行完成验证，本工具不会代为绕过。

<!-- mcp-name: io.github.iceycn/goofish-mcp -->

MCP Registry 名称：`io.github.iceycn/goofish-mcp`。

## 环境要求

- Python **3.10** 或更高版本
- Node.js **18** 或更高版本（供 `bridge/` 内桥接进程使用）
- 首次登录需要**可见** Chromium 浏览器（Playwright）

## 安装

### PyPI

```bash
pip install goofish-mcp
playwright install chromium
```

发行包名：`goofish-mcp`（与 `pyproject.toml` 一致）。

### 从源码

```bash
git clone https://github.com/iceycn/goofish-mcp.git
cd goofish-mcp
pip install -e .
cd bridge && npm install
playwright install chromium
```

## 在 Cursor 中配置

在 Cursor MCP 设置中加入 stdio 服务器（命令需在 `PATH` 中可用）：

```json
{
  "mcpServers": {
    "goofish": {
      "command": "goofish-mcp"
    }
  }
}
```

## MCP 工具

| 工具 | 说明 |
| --- | --- |
| `auth_status` | 查询是否已登录及会话文件路径，不返回 Cookie |
| `auth_login_browser` | 打开可见浏览器，扫码或输入账号密码登录（`timeout_sec` 默认 180） |
| `auth_import_cookie` | 导入已有 Cookie 到本机会话，成功时不回显 Cookie |
| `auth_logout` | 删除本机会话文件，退出登录 |
| `search_items` | 关键词搜索商品，支持分页、排序、价格/地区/快捷筛选等，需已登录 |
| `get_item_detail` | 按 `item_id` 获取商品详情，需已登录 |
| `get_home_feed` | 首页推荐流，需已登录 |
| `get_user_nav` | 当前用户导航信息，需已登录 |
| `get_user_head` | 用户头部资料（默认为自己），需已登录 |
| `query_user` | 按 `session_id` 查询用户信息，需已登录 |
| `list_favorites` | 收藏列表（`kind`: `all` / `reduce` / `valid` / `invalid`），需已登录 |
| `list_bought_orders` | 买到的订单（`status` 筛选），需已登录 |
| `im_list_conversations` | IM 会话列表，需已登录 |
| `im_create_item_conversation` | 围绕商品创建 IM 会话，需已登录 |
| `im_send_text` | 发送 IM 文本消息，需已登录 |
| `im_listen` | 在指定秒数内监听 IM 消息并返回列表，需已登录 |

未登录时调用业务工具会返回 `AUTH_REQUIRED`，请先完成下方登录步骤。

## 登录

1. 调用 **`auth_login_browser`**：将弹出 Chromium 窗口，打开闲鱼登录页，请扫码或在页面内输入账号密码（密码不会作为工具参数传入或保存）。
2. 登录成功后 Cookie 仅写入本机会话文件；也可在已 Trust 的环境中调用 **`auth_import_cookie`** 传入完整 Cookie 字符串（工具结果不会回显 Cookie）。
3. 可用 **`auth_status`** 确认 `logged_in`；**`auth_logout`** 可清除会话。

若出现验证码或风控挑战，浏览器会保持打开，工具可能返回 `AUTH_CHALLENGE`，请在同一窗口内人工完成验证后重试。

## 会话与隐私

- 会话文件路径：
  - Windows：`%USERPROFILE%\.goofish-mcp\session.json`
  - macOS / Linux：`~/.goofish-mcp/session.json`
- 文件仅保存 `cookie` 字段；Unix 上权限为 `0600`。
- 工具返回值、日志与异常中**不会**包含 Cookie、token 或密码。

## 许可证

本项目采用 [GNU General Public License v3.0](LICENSE)，与所调用的 `goofish-client`（GPL-3.0）一致。