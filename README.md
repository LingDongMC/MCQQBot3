# MCQQBot3

基于 [NoneBot2](https://nonebot.dev/) 与 [nonebot-plugin-mcqq](https://github.com/17TheWord/nonebot-plugin-mcqq) 的 Minecraft ↔ QQ 机器人桥接服务。

```mermaid
flowchart LR
  MC[Minecraft Paper / QueQiao] <-->|WebSocket| Bot[MCQQBot3<br/>NoneBot2 + mcqq]
  Bot <-->|OneBot V11 WebSocket| QQ[QQ 机器人 / 协议端]
```

## 目录结构

```text
.
├── plugins/
│   └── queqiao_achievement_compat/   # 鹊桥 0.6.x 成就翻译字段兼容插件
├── docker/
│   ├── _main.py                      # ASGI 入口（加载 nb generate 生成的 bot.py）
│   ├── gunicorn_conf.py              # Gunicorn 配置
│   └── start.sh                      # 容器启动脚本
├── .github/workflows/release.yml     # GitHub Release 自动构建推送 GHCR 镜像
├── .env.example                      # 环境变量模板
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

- `pyproject.toml` 已配置 `plugin_dirs = ["plugins"]`，`plugins/` 下的本地插件会自动加载。
- 运行依赖：`nonebot2[fastapi,websockets]>=2.4.4`、`nonebot-adapter-minecraft>=1.8.0`、`nonebot-adapter-onebot>=2.4.6`、`nonebot-plugin-mcqq>=2.9.0`（Python `>=3.10, <4.0`）。

## 环境变量配置

复制 `.env.example` 为本地运行环境文件（切勿将含真实 token/密码的 `.env.prod` 提交到仓库）：

| 变量 | 说明 |
|---|---|
| `DRIVER` | NoneBot2 驱动，默认为 `~fastapi+~websockets` |
| `ONEBOT_ACCESS_TOKEN` | OneBot V11 WebSocket 鉴权 Token |
| `ONEBOT_WS_URLS` | OneBot V11 WebSocket 地址数组，如 `["ws://onebot-api.example.com:3001"]` |
| `MINECRAFT_WS_URLS` | MC 服务端 WebSocket 映射，key 必须与鹊桥 `server_name` 一致，如 `{"ldmc": ["ws://host:8080"]}` |
| `MINECRAFT_ACCESS_TOKEN` | 鹊桥 WebSocket 鉴权 Token（与鹊桥 `config.yml` 中 `access_token` 一致） |
| `MC_QQ__SERVER_DICT` | `nonebot-plugin-mcqq` 服务器与群映射；注意 `group_id` 与 `bot_id` 需为字符串 |
| `minecraft_server_rcon` | 可选，RCON 连接配置（`enable_rcon`、`rcon_port`、`rcon_password`） |
| `MC_QQ__CMD_WHITELIST` | 允许通过 QQ 触发的 MC 命令白名单 |
| `MC_QQ__SAY_WAY` | 游戏内聊天转发分隔符，如 `": "` |

完整插件配置说明参见 [nonebot-plugin-mcqq 文档](https://github.com/17TheWord/nonebot-plugin-mcqq/wiki/2.-nonebot%E7%AB%AF%E9%85%8D%E7%BD%AE%E6%96%87%E4%BB%B6)。

## 鹊桥中文成就汇报兼容说明

### 为什么需要 `queqiao_achievement_compat`

- **QueQiao `0.6.1-beta.1`** 上报的 `PlayerAchievementEvent` 中，翻译字段名为 `achievement.translation`（`{key, args, text}`），且没有配置项可改名。
- **`nonebot-adapter-minecraft`** 模型定义的是 `achievement.translate`（`extra="ignore"`），解析时会直接丢弃 `translation` 字段，导致 `nonebot-plugin-mcqq` 读取不到中文文本，回退为 `"{nickname} 获得了成就({key})"`。

### 插件行为

`plugins/queqiao_achievement_compat/__init__.py` 以幂等方式包装 `nonebot.adapters.minecraft.Adapter.json_to_event`（覆盖正向与反向 WebSocket）：

1. 仅处理 `post_type == "notice"` 且 `event_name == "PlayerAchievementEvent"` 的事件，不原地修改原始 dict。
2. 当 `achievement.translate` 为空且存在 `achievement.translation` 时，将其复制到 `achievement.translate`（并将 `args` 中的非 dict 元素兜底转为 `{"text": str(item)}` 以满足 `Translate` 模型校验）。
3. 当 `achievement.translation` 缺失但存在 `achievement.display.title.text` 时，兜底生成 `"{nickname} 获得了成就[{title}]"`。
4. 旧版已携带 `achievement.translate` 的事件原样透传。

### MC 服务端（鹊桥）前置条件

1. 在鹊桥 `config.yml` 中开启翻译与成就事件订阅：
   ```yaml
   enable_translation: true
   subscribe_event:
     player_advancement: true
   ```
2. 将对应 Minecraft 版本的 `minecraft/lang/zh_cn.json`（或仅包含 `advancements.*` 与 `chat.type.advancement.*` 的子集）放到 `plugins/QueQiao/translate/zh_cn.json`。

## 本地运行与构建

### 本地运行

```bash
pip install -e .
nb run
```

> 使用 `nb` 脚手架时，`bot.py` 在 Docker 构建阶段由 `nb generate -f /tmp/bot.py` 自动生成，仓库内不保留手写 `bot.py`。

### Docker 构建

```bash
docker build -t mcqqbot3:local .
docker compose up -d
```

- `Dockerfile` 在复制代码后会执行 `RUN pip install --no-cache-dir -e .` 安装 `pyproject.toml` 中的完整依赖（`nb docker generate` 默认生成的 Dockerfile 可能漏装部分依赖，请保留该行）。
- 默认监听 `0.0.0.0:8080`（可通过 `HOST`、`PORT` 覆盖），时区为 `Asia/Shanghai`。

### 发布镜像

`.github/workflows/release.yml` 在 GitHub Release **发布（published）** 时自动构建 `linux/amd64` 镜像并推送至 GHCR：

- `ghcr.io/lingdongmc/mcqqbot3:<tag>`
- 非 prerelease 时同时更新 `ghcr.io/lingdongmc/mcqqbot3:latest`

## 常见排障

| 现象 | 排查方向 |
|---|---|
| 连接建立后立刻被鹊桥以 `1008 X-Self-name Header is wrong` 断开 | 确认 `MINECRAFT_WS_URLS` 的 JSON key 与鹊桥 `config.yml` 的 `server_name` 完全一致 |
| QQ 收到 `xxx 获得了成就(minecraft:...)` 而非中文 | 检查：① 启动日志是否加载 `queqiao_achievement_compat`；② 鹊桥是否开启 `enable_translation: true` 且日志显示 `成功载入 ... 条翻译条目`；③ `zh_cn.json` 版本与服务端一致 |
| 启动报 `MC_QQ__SERVER_DICT` 校验失败 | 确认 `group_id` 与 `bot_id` 均为字符串类型，且结构与 `nonebot-plugin-mcqq` 当前版本要求一致 |
| 镜像启动缺少依赖 | 确认 `Dockerfile` 中保留 `RUN pip install --no-cache-dir -e .` |
