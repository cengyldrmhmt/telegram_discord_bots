"""Async Discord webhook helper utilities."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from typing import Any, Dict, TYPE_CHECKING

try:  # pragma: no cover - dependency availability guard
    import aiohttp  # type: ignore
except ModuleNotFoundError:  # pragma: no cover - dependency availability guard
    aiohttp = None  # type: ignore

if TYPE_CHECKING:  # pragma: no cover - typing helpers
    import aiohttp as aiohttp_type

    ClientSessionType = aiohttp_type.ClientSession
else:  # pragma: no cover - runtime helper alias
    ClientSessionType = Any


@dataclass(slots=True)
class DiscordConfig:
    """Configuration for posting media via a Discord webhook."""

    webhook_url: str
    username: str | None = None


class DiscordWebhookClient:
    """Minimal asynchronous client for sending captioned images to Discord."""

    def __init__(self, config: DiscordConfig, *, session: ClientSessionType | None = None) -> None:
        if aiohttp is None:  # pragma: no cover - dependency feedback
            raise ModuleNotFoundError(
                "The 'aiohttp' package is required for Discord posting. Install it with 'pip install aiohttp'."
            )
        self._config = config
        self._session: ClientSessionType | None = session
        self._owns_session = session is None

    async def __aenter__(self) -> "DiscordWebhookClient":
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
    async def send_image(
        self,
        *,
        caption: str,
        image_bytes: bytes,
        filename: str = "image.jpg",
    ) -> Dict[str, Any]:
        """Send a captioned image payload to Discord via webhook."""

        if self._session is None:  # pragma: no cover - defensive guard
            raise RuntimeError("Client session is not initialized. Use 'async with'.")
        assert aiohttp is not None  # nosec - dependency guaranteed

        form = aiohttp.FormData()
        payload: Dict[str, Any] = {"content": caption}
        if self._config.username:
            payload["username"] = self._config.username
        form.add_field("payload_json", json.dumps(payload))
        form.add_field("file", image_bytes, filename=filename, content_type="image/jpeg")

        async with self._session.post(self._config.webhook_url, data=form) as response:
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "")
            if "application/json" in content_type:
                return await response.json()
            text = await response.text()
            return {"status": "ok", "body": text}


async def dry_run_send_image(*, caption: str, filename: str) -> Dict[str, Any]:
    """Helper used when credentials are missing; simulates Discord posting."""

    await asyncio.sleep(0)
    return {"status": "skipped", "reason": "dry-run", "caption": caption, "filename": filename}


__all__ = ["DiscordWebhookClient", "DiscordConfig", "dry_run_send_image"]
