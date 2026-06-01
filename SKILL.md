---
name: feishu-group-manager
description: "Feishu/Lark group management for Hermes Agent — create threaded discussions, send messages, and get group info."
author: lijeuki
version: 1.0.0
tags: [feishu, lark, group, messaging, plugin]
source: https://github.com/lijeuki/Hermes-Lark-Topic-Manager
---

# Feishu Lark Topic Manager

A Hermes Agent plugin for managing Feishu/Lark group chats.

## Tools Provided

- **`feishu_get_chat_info`** — Get group chat metadata (name, members, settings)
- **`feishu_create_thread`** — Create a threaded discussion in a group
- **`feishu_send_group_message`** — Send a text message to a group

## Setup

1. Ensure your Feishu bot credentials are in `~/.hermes/.env`:
   ```
   FEISHU_APP_ID=cli_xxxxxxxxxxxxxxxx
   FEISHU_APP_SECRET=your_secret
   FEISHU_DOMAIN=feishu  # or "lark" for international
   ```

2. If you're using the Feishu Hermes gateway, you're already set — the plugin reads your existing credentials.

## Usage

```
feishu_get_chat_info(chat_id="oc_...")
feishu_create_thread(chat_id="oc_...", header="📰 Daily Digest", body="Today's news...")
feishu_send_group_message(chat_id="oc_...", text="Hello!")
```

Find your chat ID in gateway logs: `grep "chat_id" ~/.hermes/logs/gateway.log`
