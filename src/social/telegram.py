"""Async Telegram Bot API helper utilities."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, Optional, TYPE_CHECKING

try:  # pragma: no cover - dependency availability guard
    import aiohttp  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - dependency availability guard
    aiohttp = None  # type: ignore

if TYPE_CHECKING:  # pragma: no cover - typing helpers
    import aiohttp as aiohttp_type

    ClientSessionType = aiohttp_type.ClientSession
else:  # pragma: no cover - runtime helper alias
    ClientSessionType = Any


TELEGRAM_API_BASE = "https://api.telegram.org"


@dataclass(slots=True)
class TelegramConfig:
    """Configuration needed to post a photo with a caption."""

    bot_token: str
    chat_id: str
    parse_mode: Optional[str] = None
    disable_notification: bool = False


class TelegramClient:
    """Minimal asynchronous client for sending photo posts to Telegram."""

    def __init__(self, config: TelegramConfig, *, session: ClientSessionType | None = None) -> None:
        if aiohttp is None:  # pragma: no cover - dependency feedback
            raise ModuleNotFoundError(
                "The 'aiohttp' package is required for Telegram posting. Install it with 'pip install aiohttp'."
            )
        self._config = config
        self._session: ClientSessionType | None = session
        self._owns_session = session is None

    async def __aenter__(self) -> "TelegramClient":
        assert aiohttp is not None  # nosec - guarded in __init__
        if self._session is None:
            timeout = aiohttp.ClientTimeout(total=60)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        if self._owns_session and self._session is not None:
            await self._session.close()
            self._session = None

    # ------------------------------------------------------------------
    async def send_photo(
        self,
        *,
        caption: str,
        image_bytes: bytes,
        filename: str = "image.jpg",
        extra_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Send a captioned image to the configured Telegram chat."""

        if self._session is None:  # pragma: no cover - defensive guard
            raise RuntimeError("Client session is not initialized. Use 'async with'.")
        assert aiohttp is not None  # nosec - dependency guaranteed

        api_url = f"{TELEGRAM_API_BASE}/bot{self._config.bot_token}/sendPhoto"
        form = aiohttp.FormData()
        form.add_field("chat_id", self._config.chat_id)
        form.add_field("caption", caption)
        if self._config.parse_mode:
            form.add_field("parse_mode", self._config.parse_mode)
        if self._config.disable_notification:
            form.add_field("disable_notification", str(self._config.disable_notification).lower())
        form.add_field("photo", image_bytes, filename=filename, content_type="image/jpeg")

        if extra_payload:
            for key, value in extra_payload.items():
                form.add_field(key, str(value))

        async with self._session.post(api_url, data=form) as response:
            response.raise_for_status()
            payload = await response.json(content_type=None)
            return payload


async def dry_run_send_photo(*, caption: str, filename: str) -> Dict[str, Any]:
    """Helper used when credentials are missing; simulates Telegram posting."""

    await asyncio.sleep(0)
    return {"status": "skipped", "reason": "dry-run", "caption": caption, "filename": filename}


__all__ = ["TelegramClient", "TelegramConfig", "dry_run_send_photo"]
