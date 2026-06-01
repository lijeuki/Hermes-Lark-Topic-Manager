"""
Self-contained Feishu/Lark API client using the lark_oapi SDK.

Uses the same ``BaseRequest`` pattern as the built-in Feishu tools
(``tools/feishu_doc_tool.py``, ``tools/feishu_drive_tool.py``) but
creates its own authenticated client instead of relying on the
thread-local lark client injected by the comment handler.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazily imported SDK types — the _check function probes with find_spec
# to keep startup fast (lark_oapi itself takes ~5s to import eagerly).
# ---------------------------------------------------------------------------

_IMPORT_LOCK = False
_CLIENT: Any = None
_BaseRequest: Any = None
_AccessTokenType: Any = None
_HttpMethod: Any = None


def _import_sdk():
    """Import lark_oapi types lazily."""
    global _BaseRequest, _AccessTokenType, _HttpMethod, _IMPORT_LOCK
    if _IMPORT_LOCK:
        return
    _IMPORT_LOCK = True
    try:
        from lark_oapi.core.enum import HttpMethod
        from lark_oapi.core.model.base_request import BaseRequest
        from lark_oapi import AccessTokenType

        _BaseRequest = BaseRequest
        _AccessTokenType = AccessTokenType
        _HttpMethod = HttpMethod
    except ImportError:
        pass


def is_lark_available() -> bool:
    """Check if lark_oapi is installed (without doing the full import)."""
    import importlib.util

    try:
        return importlib.util.find_spec("lark_oapi") is not None
    except (ImportError, ValueError):
        return False


# ---------------------------------------------------------------------------
# Structured result helpers
# ---------------------------------------------------------------------------


def _parse_response(response: Any) -> Dict[str, Any]:
    """Extract data dict from a lark_oapi response."""
    code = getattr(response, "code", None)
    msg = getattr(response, "msg", "")

    # Check raw content first
    raw = getattr(response, "raw", None)
    if raw and hasattr(raw, "content"):
        try:
            body = json.loads(raw.content)
            data = body.get("data", {})
            api_code = body.get("code", code)
            api_msg = body.get("msg", msg)
            return {"code": api_code, "msg": api_msg, "data": data}
        except (json.JSONDecodeError, AttributeError):
            pass

    # Fallback: response.data
    resp_data = getattr(response, "data", None)
    if isinstance(resp_data, dict):
        return {"code": code, "msg": msg, "data": resp_data}
    elif resp_data and hasattr(resp_data, "__dict__"):
        return {"code": code, "msg": msg, "data": vars(resp_data)}

    return {"code": code, "msg": msg, "data": {}}


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------


class FeishuAPIClient:
    """Self-contained Feishu API client.

    Initializes its own lark_oapi ``Client`` using app credentials from
    env vars or Hermes config.  All API calls use the SDK's internal
    token management.
    """

    def __init__(
        self,
        app_id: Optional[str] = None,
        app_secret: Optional[str] = None,
        domain: Optional[str] = None,
    ):
        self._app_id: str = ""
        self._app_secret: str = ""
        self._domain: str = "feishu"
        self._client: Any = None
        self._ready: bool = False

        _import_sdk()
        self._configure(app_id, app_secret, domain)

    # -------------------------------------------------------------------
    # Configuration
    # -------------------------------------------------------------------

    def _configure(
        self,
        app_id: Optional[str] = None,
        app_secret: Optional[str] = None,
        domain: Optional[str] = None,
    ) -> None:
        """Load credentials and create the lark client."""
        self._app_id = (app_id or os.getenv("FEISHU_APP_ID", "")).strip()
        self._app_secret = (app_secret or os.getenv("FEISHU_APP_SECRET", "")).strip()
        raw_domain = (domain or os.getenv("FEISHU_DOMAIN", "feishu")).strip().lower()
        self._domain = "lark" if raw_domain in ("lark", "larksuite") else "feishu"

        if not self._app_id or not self._app_secret:
            self._ready = False
            return

        try:
            from lark_oapi.client import Client

            self._client = Client()
            config = self._make_config()
            self._client._config = config
            self._ready = True
        except Exception as exc:
            logger.warning("Failed to create Feishu client: %s", exc)
            self._ready = False

    def _make_config(self) -> Any:
        """Create and configure a lark_oapi Config object."""
        from lark_oapi.core.model.config import Config
        from lark_oapi import FEISHU_DOMAIN, LARK_DOMAIN

        config = Config()
        config.app_id = self._app_id
        config.app_secret = self._app_secret
        config.domain = FEISHU_DOMAIN if self._domain == "feishu" else LARK_DOMAIN
        return config

    @property
    def available(self) -> bool:
        return self._ready and self._client is not None

    def try_load_from_config(self) -> bool:
        """Try loading Feishu credentials from Hermes config.yaml."""
        if self.available:
            return True

        try:
            from hermes_cli.config import HermesConfig

            config = HermesConfig()
            feishu_cfg = config.get("platforms", {}).get("feishu", {})
            extra = feishu_cfg.get("extra", {})

            app_id = str(extra.get("app_id", "") or os.getenv("FEISHU_APP_ID", "")).strip()
            app_secret = str(
                extra.get("app_secret", "") or os.getenv("FEISHU_APP_SECRET", "")
            ).strip()
            raw_domain = str(
                extra.get("domain", "") or os.getenv("FEISHU_DOMAIN", "feishu")
            ).strip().lower()
            domain = "lark" if raw_domain in ("lark", "larksuite") else "feishu"

            if app_id and app_secret:
                self._app_id = app_id
                self._app_secret = app_secret
                self._domain = domain
                from lark_oapi.client import Client

                self._client = Client()
                self._client._config = self._make_config()
                self._ready = True
        except Exception as exc:
            logger.debug("Could not load Feishu config: %s", exc)

        return self.available

    # -------------------------------------------------------------------
    # Low-level request helper
    # -------------------------------------------------------------------

    def _request(
        self,
        method: str,
        uri: str,
        path_vars: Optional[Dict[str, str]] = None,
        query_params: Optional[Dict[str, List[str]]] = None,
        body: Optional[Dict[str, Any]] = None,
        token_types: Optional[set] = None,
    ) -> Dict[str, Any]:
        """Make an API request via the lark_oapi SDK client."""
        if not self.available:
            raise RuntimeError(
                "Feishu client not available. Set FEISHU_APP_ID and FEISHU_APP_SECRET."
            )

        http_method = _HttpMethod.GET if method == "GET" else _HttpMethod.POST
        if token_types is None:
            token_types = {_AccessTokenType.TENANT}

        builder = (
            _BaseRequest.builder()
            .http_method(http_method)
            .uri(uri)
            .token_types(token_types)
        )

        if path_vars:
            for key, val in path_vars.items():
                builder = builder.paths({key: val})
        if query_params:
            for key, values in query_params.items():
                for val in values:
                    builder = builder.queries([(key, val)])
        if body is not None:
            builder = builder.body(body)

        request = builder.build()
        response = self._client.request(request)

        parsed = _parse_response(response)
        if parsed["code"] != 0:
            from .errors import FeishuAPIError

            raise FeishuAPIError(parsed["code"], parsed["msg"], parsed["data"])

        return parsed["data"]

    # -------------------------------------------------------------------
    # API methods
    # -------------------------------------------------------------------

    def get_chat_info(self, chat_id: str) -> Dict[str, Any]:
        """Get information about a group chat."""
        if not chat_id:
            raise ValueError("chat_id is required")

        return self._request(
            "GET",
            "/open-apis/im/v1/chats/:chat_id",
            path_vars={"chat_id": chat_id},
            query_params={"user_id_type": ["open_id"]},
            token_types={_AccessTokenType.TENANT, _AccessTokenType.USER},
        )

    def send_message(
        self,
        chat_id: str,
        text: str,
        msg_type: str = "text",
    ) -> Dict[str, Any]:
        """Send a message to a group chat."""
        if not chat_id or not text:
            raise ValueError("chat_id and text are required")

        content = {"text": text} if msg_type == "text" else text
        return self._request(
            "POST",
            "/open-apis/im/v1/messages",
            query_params={"receive_id_type": ["chat_id"]},
            body={
                "receive_id": chat_id,
                "msg_type": msg_type,
                "content": json.dumps(content, ensure_ascii=False),
            },
            token_types={_AccessTokenType.TENANT, _AccessTokenType.USER},
        )

    def reply_to_message(
        self,
        message_id: str,
        text: str,
        msg_type: str = "text",
    ) -> Dict[str, Any]:
        """Reply to a message (creates a thread)."""
        if not message_id or not text:
            raise ValueError("message_id and text are required")

        content = {"text": text} if msg_type == "text" else text
        return self._request(
            "POST",
            "/open-apis/im/v1/messages/:message_id/reply",
            path_vars={"message_id": message_id},
            body={
                "content": json.dumps(content, ensure_ascii=False),
                "msg_type": msg_type,
            },
            token_types={_AccessTokenType.TENANT, _AccessTokenType.USER},
        )

    def create_thread_from_message(
        self,
        chat_id: str,
        header_text: str,
        reply_text: str,
    ) -> Dict[str, Any]:
        """Create a threaded discussion by sending a header message + reply.

        Strategy: send the 'header' message to the group, then reply to
        it — the reply naturally creates a thread in Feishu.
        Returns the thread data including the top message_id.
        """
        # Step 1: Send the header message
        header_result = self.send_message(chat_id, header_text)

        # Step 2: Reply to it to create the thread
        header_msg_id = header_result.get("message_id", "")
        if not header_msg_id:
            raise RuntimeError("No message_id in send_message response")

        reply_result = self.reply_to_message(header_msg_id, reply_text)

        return {
            "header_message_id": header_msg_id,
            "header_send_result": header_result,
            "reply_result": reply_result,
        }

    def list_messages(
        self,
        chat_id: str,
        page_size: int = 50,
        page_token: Optional[str] = None,
    ) -> Dict[str, Any]:
        """List messages in a group chat."""
        params: Dict[str, List[str]] = {
            "container_id_type": ["chat"],
            "container_id": [chat_id],
            "page_size": [str(min(max(page_size, 1), 50))],
            "sort_type": ["ByCreateTimeDesc"],
        }
        if page_token:
            params["page_token"] = [page_token]

        return self._request(
            "GET",
            "/open-apis/im/v1/messages",
            query_params=params,
            token_types={_AccessTokenType.TENANT, _AccessTokenType.USER},
        )
