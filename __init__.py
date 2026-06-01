"""
Feishu Group Manager plugin — bundled, auto-loaded.

Registers Feishu group management tools (thread creation, messaging, chat
info) into the ``feishu_group`` toolset. Uses the lark_oapi SDK with its
own authenticated client (same pattern as built-in Feishu tools).

Why a plugin instead of ``tools/`` directory?

- ``tools/feishu_doc_tool.py`` and ``tools/feishu_drive_tool.py`` rely on a
  thread-local lark client injected by the Feishu comment event handler —
  they only work inside a Feishu gateway session. This plugin works anywhere
  (CLI, cron, gateway, even standalone) by managing its own client.
- Group management is a distinct responsibility from document operations.
- ``kind: backend`` makes it auto-load on startup — no user opt-in needed.
"""

from __future__ import annotations

from .tools import (
    FEISHU_CREATE_THREAD_SCHEMA,
    FEISHU_GET_CHAT_INFO_SCHEMA,
    FEISHU_SEND_GROUP_MESSAGE_SCHEMA,
    _handle_create_thread,
    _handle_get_chat_info,
    _handle_send_group_message,
    check_feishu_group_available,
)

_TOOLS = (
    ("feishu_get_chat_info", FEISHU_GET_CHAT_INFO_SCHEMA, _handle_get_chat_info, "ℹ️"),
    ("feishu_create_thread", FEISHU_CREATE_THREAD_SCHEMA, _handle_create_thread, "🧵"),
    ("feishu_send_group_message", FEISHU_SEND_GROUP_MESSAGE_SCHEMA, _handle_send_group_message, "📨"),
)


def register(ctx) -> None:
    """Register all Feishu group management tools."""
    for name, schema, handler, emoji in _TOOLS:
        ctx.register_tool(
            name=name,
            toolset="feishu_group",
            schema=schema,
            handler=handler,
            check_fn=check_feishu_group_available,
            emoji=emoji,
        )
