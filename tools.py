"""
Feishu group management tools for Hermes.

Provides tools for managing Feishu/Lark group chats, creating threads,
sending announcements, and getting group info.

Uses the lark_oapi SDK (same as built-in Feishu tools) with its own
authenticated client — no dependency on the gateway's thread-local client.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Optional

from .client import FeishuAPIClient, is_lark_available
from .errors import FeishuAPIError
from tools.registry import tool_error, tool_result

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Client helpers
# ---------------------------------------------------------------------------

_client_instance: Optional[FeishuAPIClient] = None


def _get_client() -> Optional[FeishuAPIClient]:
    """Get or create the shared FeishuAPIClient."""
    global _client_instance
    if _client_instance is None:
        _client_instance = FeishuAPIClient()
        if not _client_instance.available:
            _client_instance.try_load_from_config()
    return _client_instance if _client_instance and _client_instance.available else None


def check_feishu_group_available() -> bool:
    """Check if Feishu credentials and SDK are available."""
    if not is_lark_available():
        return False
    client = _get_client()
    return client is not None


# ---------------------------------------------------------------------------
# Tool: feishu_get_chat_info
# ---------------------------------------------------------------------------

FEISHU_GET_CHAT_INFO_SCHEMA = {
    "name": "feishu_get_chat_info",
    "description": (
        "Get information about a Feishu/Lark group chat. "
        "Returns name, description, member count, and other metadata. "
        "Requires FEISHU_APP_ID and FEISHU_APP_SECRET in .env or config."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "chat_id": {
                "type": "string",
                "description": "The Feishu group chat ID (e.g., oc_f6d2946651d6f88455eab76423b48cd5).",
            },
        },
        "required": ["chat_id"],
    },
}


def _handle_get_chat_info(args: dict, **kwargs) -> str:
    chat_id = args.get("chat_id", "").strip()
    if not chat_id:
        return tool_error("chat_id is required")

    client = _get_client()
    if client is None:
        return tool_error(
            "Feishu credentials not configured. "
            "Set FEISHU_APP_ID and FEISHU_APP_SECRET in ~/.hermes/.env"
        )

    try:
        result = client.get_chat_info(chat_id=chat_id)
        return tool_result(success=True, data=result)
    except FeishuAPIError as exc:
        return tool_error(f"Feishu API error (code={exc.code}): {exc.msg}")
    except Exception as exc:
        logger.exception("Unexpected error getting chat info")
        return tool_error(f"Failed to get chat info: {type(exc).__name__}: {exc}")


# ---------------------------------------------------------------------------
# Tool: feishu_create_thread
# ---------------------------------------------------------------------------

FEISHU_CREATE_THREAD_SCHEMA = {
    "name": "feishu_create_thread",
    "description": (
        "Create a threaded discussion in a Feishu/Lark group chat. "
        "Sends a 'header' message to the group, then replies to it to "
        "create a reply thread. "
        "Useful for organizing topics like daily digests, announcements, etc. "
        "Requires FEISHU_APP_ID and FEISHU_APP_SECRET in .env or config."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "chat_id": {
                "type": "string",
                "description": "The Feishu group chat ID.",
            },
            "header": {
                "type": "string",
                "description": "The header/title message that starts the thread (e.g., '📰 Daily Digest - June 1').",
            },
            "body": {
                "type": "string",
                "description": "The first reply message in the thread (creates the threaded view).",
            },
        },
        "required": ["chat_id", "header", "body"],
    },
}


def _handle_create_thread(args: dict, **kwargs) -> str:
    chat_id = args.get("chat_id", "").strip()
    header = args.get("header", "").strip()
    body = args.get("body", "").strip()

    if not chat_id:
        return tool_error("chat_id is required")
    if not header:
        return tool_error("header is required")
    if not body:
        return tool_error("body is required")

    client = _get_client()
    if client is None:
        return tool_error(
            "Feishu credentials not configured. "
            "Set FEISHU_APP_ID and FEISHU_APP_SECRET in ~/.hermes/.env"
        )

    try:
        result = client.create_thread_from_message(
            chat_id=chat_id,
            header_text=header,
            reply_text=body,
        )
        return tool_result(
            success=True,
            data={
                "header_message_id": result["header_message_id"],
                "chat_id": chat_id,
            },
            message=f"Thread created! Header message ID: {result['header_message_id']}",
        )
    except FeishuAPIError as exc:
        return tool_error(f"Feishu API error (code={exc.code}): {exc.msg}")
    except Exception as exc:
        logger.exception("Unexpected error creating thread")
        return tool_error(f"Failed to create thread: {type(exc).__name__}: {exc}")


# ---------------------------------------------------------------------------
# Tool: feishu_send_group_message
# ---------------------------------------------------------------------------

FEISHU_SEND_GROUP_MESSAGE_SCHEMA = {
    "name": "feishu_send_group_message",
    "description": (
        "Send a text message to a Feishu/Lark group chat directly. "
        "Useful for announcements, notifications, or starting discussions. "
        "Requires FEISHU_APP_ID and FEISHU_APP_SECRET in .env or config."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "chat_id": {
                "type": "string",
                "description": "The Feishu group chat ID.",
            },
            "text": {
                "type": "string",
                "description": "The message text to send.",
            },
        },
        "required": ["chat_id", "text"],
    },
}


def _handle_send_group_message(args: dict, **kwargs) -> str:
    chat_id = args.get("chat_id", "").strip()
    text = args.get("text", "").strip()

    if not chat_id:
        return tool_error("chat_id is required")
    if not text:
        return tool_error("text is required")

    client = _get_client()
    if client is None:
        return tool_error("Feishu credentials not configured")

    try:
        result = client.send_message(chat_id=chat_id, text=text)
        return tool_result(
            success=True,
            data={
                "message_id": result.get("message_id", ""),
                "chat_id": chat_id,
            },
            message="Message sent successfully",
        )
    except FeishuAPIError as exc:
        return tool_error(f"Feishu API error (code={exc.code}): {exc.msg}")
    except Exception as exc:
        logger.exception("Unexpected error sending message")
        return tool_error(f"Failed to send message: {type(exc).__name__}: {exc}")
