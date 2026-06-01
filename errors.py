"""Feishu API error types."""

from __future__ import annotations

from typing import Any, Optional


class FeishuAPIError(Exception):
    """Raised when the Feishu API returns a non-zero code."""

    def __init__(self, code: int, msg: str, data: Any = None):
        self.code = code
        self.msg = msg
        self.data = data
        super().__init__(f"[{code}] {msg}")


class FeishuAuthError(FeishuAPIError):
    """Raised for authentication/authorization failures."""
