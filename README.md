# Hermes Lark Topic Manager

> **Feishu/Lark Group Management Plugin for [Hermes Agent](https://github.com/NousResearch/hermes-agent)**

Create threaded discussions, send messages, and inspect group chats — all from your Hermes AI agent. No extra dependencies, no gateway config changes, no `lark_oapi` SDK required at the agent level.

---

## ✨ Features

| Tool | Description |
|------|-------------|
| `feishu_get_chat_info` | Get group name, member count, settings, and metadata |
| `feishu_create_thread` | Create a threaded discussion (header message + reply) |
| `feishu_send_group_message` | Send a plain text message to any group chat |

### How Threads Work

Feishu/Lark creates threads automatically when someone replies to a message. This plugin:

1. Sends a **header** message to the group (the "topic" title)
2. Immediately **replies** to that message — Feishu turns the reply into a threaded discussion

This gives you the equivalent of "creating a topic" in a group chat.

---

## 🚀 Installation

### Option 1: Hermes Skill Install (Recommended)

Share the raw `SKILL.md` URL with your fellow Hermes users:

```bash
hermes skills install https://raw.githubusercontent.com/lijeuki/Hermes-Lark-Topic-Manager/main/SKILL.md
```

### Option 2: Manual Plugin Install

Clone the repo and symlink or copy into Hermes' plugin directory:

```bash
cd ~/.hermes/hermes-agent/plugins/
git clone https://github.com/lijeuki/Hermes-Lark-Topic-Manager.git feishu-group-manager
```

Then restart Hermes:

```bash
# In CLI: exit and relaunch
# In gateway: /restart
```

### Option 3: Direct Link (Quick Test)

```bash
hermes skills install https://raw.githubusercontent.com/lijeuki/Hermes-Lark-Topic-Manager/main/SKILL.md
```

---

## 🔧 Configuration

### Prerequisites

1. A **Feishu/Lark bot** with the following permissions approved:
   - `im:message` — Send and receive messages
   - `im:message:readonly` — Read message content
   - `im:resource` — Send images/files (optional)
   - `im:chat:readonly` — Read group chat info

2. Your bot's **App ID** and **App Secret** from the [Feishu Open Platform](https://open.feishu.cn/app).

### Environment Variables

The plugin reads credentials from your Hermes `.env` file (already set if you're using the Feishu gateway):

```bash
# ~/.hermes/.env
FEISHU_APP_ID=cli_xxxxxxxxxxxxxxxx
FEISHU_APP_SECRET=your_app_secret_here
FEISHU_DOMAIN=feishu          # "feishu" for CN, "lark" for international
```

Or set them in `config.yaml`:

```yaml
# ~/.hermes/config.yaml
platforms:
  feishu:
    extra:
      app_id: cli_xxxxxxxxxxxxxxxx
      app_secret: your_app_secret_here
      domain: feishu
```

That's it. If you're already using Hermes with the Feishu gateway, **no configuration is needed** — the plugin reads your existing credentials automatically.

---

## 📖 Usage

Once installed, the tools become available in any Hermes session (CLI, gateway, cron, etc.).

### Get Group Info

```
feishu_get_chat_info(chat_id="oc_f6d2946651d6f88455eab76423b48cd5")
```

Returns: name, description, member count, bot count, chat mode, permissions, etc.

### Send a Message

```
feishu_send_group_message(
  chat_id="oc_f6d2946651d6f88455eab76423b48cd5",
  text="Hello everyone! 👋"
)
```

### Create a Threaded Discussion

```
feishu_create_thread(
  chat_id="oc_f6d2946651d6f88455eab76423b48cd5",
  header="📰 Daily Digest - June 1, 2026",
  body="Today's top stories:\n1. AI breakthroughs\n2. Market updates\n3. Team announcements"
)
```

This sends the header as a message to the group, then replies to it — Feishu wraps them in a threaded view automatically.

---

## 🔍 Finding Your Chat ID

Check your Hermes gateway logs:

```bash
grep "Inbound group message" ~/.hermes/logs/gateway.log | grep "your_group_name"
```

Look for `chat_id=oc_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx` in the log entry.

---

## 🧪 How It Works

The plugin uses the official `lark_oapi` SDK — the same SDK the Hermes Feishu gateway uses internally. But unlike the built-in Feishu tools (`feishu_doc_read`, `feishu_drive_list_comments`), this plugin **creates its own authenticated client** instead of relying on the gateway's thread-local client.

This means it works **anywhere**:
- ✅ Inside a Feishu gateway session
- ✅ In the Hermes CLI
- ✅ In cron jobs
- ✅ In standalone scripts

### Architecture

```
Hermes Agent
  └─ plugin loader (auto-discovers kind: backend)
       └─ feishu-group-manager/
            ├─ __init__.py     ← register(ctx) — called by plugin loader
            ├─ plugin.yaml     ← metadata (name, version, provided tools)
            ├─ client.py       ← self-contained lark_oapi API client
            ├─ tools.py        ← tool handlers (get_chat, send, thread)
            └─ errors.py       ← FeishuAPIError / FeishuAuthError
```

---

## 🛠 Troubleshooting

### "Feishu credentials not configured"

Ensure `FEISHU_APP_ID` and `FEISHU_APP_SECRET` are in `~/.hermes/.env`.

```bash
grep FEISHU_APP ~/.hermes/.env
```

### "Feishu API error (code=xxxxx)"

| Code | Meaning | Fix |
|------|---------|-----|
| 10014 | Invalid app secret | Double-check your bot's App Secret in the Feishu Open Platform |
| 10003 | Invalid params | Check that your `FEISHU_DOMAIN` matches your app's region |
| 99991663+ | Auth / permission | Grant the required scopes and re-authorize the app |

### Plugin not showing after install

```bash
hermes skills list              # Check if installed
hermes plugins list             # Check if plugin is loaded
systemctl --user restart hermes-gateway  # Restart gateway if running
```

---

## 📄 License

MIT — free to use, modify, and share.

---

## 🤝 Contributing

PRs welcome! If you add new Feishu group management capabilities, please follow the existing pattern:
- New API methods go in `client.py`
- New tool schemas and handlers go in `tools.py`
- Register them in `__init__.py`
