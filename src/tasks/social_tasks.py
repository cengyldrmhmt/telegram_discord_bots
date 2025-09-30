"""Task definitions orchestrating Telegram and Discord media posts."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Mapping, MutableMapping, Optional

from ..orchestration.orchestrator import Orkestra, TaskContext
from ..social.discord import DiscordConfig, DiscordWebhookClient, dry_run_send_image
from ..social.telegram import TelegramClient, TelegramConfig, dry_run_send_photo


@dataclass(slots=True)
class CaptionContext:
    """Container for caption templating variables."""

    template: str
    variables: Mapping[str, str] = field(default_factory=dict)

    def render(self) -> str:
        return self.template.format_map(DefaultingMap(self.variables))


@dataclass(slots=True)
class SocialPostConfig:
    """Configuration shared across the social media workflow."""

    image_path: Path
    caption: CaptionContext
    telegram: Optional[TelegramConfig] = None
    discord: Optional[DiscordConfig] = None
    dry_run: bool = True


class DefaultingMap(dict):
    """Mapping wrapper returning the key name when missing."""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def register_social_workflow(
    orchestrator: Orkestra,
    *,
    config_key: str = "social_config",
    assets_key: str = "post_assets",
) -> None:
    """Register orchestration tasks for Telegram and Discord posting."""

    @orchestrator.task("load_assets", description="Read image bytes and render the caption")
    async def load_assets(context: TaskContext) -> Dict[str, object]:
        config = _get_config(context.shared, config_key)
        image_path = config.image_path

        image_bytes = await asyncio.to_thread(image_path.read_bytes)
        caption = config.caption.render()
        assets = {"image_bytes": image_bytes, "caption": caption, "filename": image_path.name}
        context.shared[assets_key] = assets
        return assets

    @orchestrator.task(
        "post_to_telegram",
        dependencies=("load_assets",),
        description="Share the campaign post on Telegram",
    )
    async def post_to_telegram(context: TaskContext) -> Dict[str, object]:
        config = _get_config(context.shared, config_key)
        assets = _get_assets(context.shared, assets_key)
        if config.telegram is None:
            return {"status": "skipped", "reason": "telegram configuration missing"}

        if config.dry_run:
            return await dry_run_send_photo(caption=assets["caption"], filename=assets["filename"])

        async with TelegramClient(config.telegram) as client:
            response = await client.send_photo(
                caption=assets["caption"],
                image_bytes=assets["image_bytes"],
                filename=assets["filename"],
            )
        return response

    @orchestrator.task(
        "post_to_discord",
        dependencies=("load_assets",),
        description="Share the campaign post on Discord",
    )
    async def post_to_discord(context: TaskContext) -> Dict[str, object]:
        config = _get_config(context.shared, config_key)
        assets = _get_assets(context.shared, assets_key)
        if config.discord is None:
            return {"status": "skipped", "reason": "discord configuration missing"}

        if config.dry_run:
            return await dry_run_send_image(caption=assets["caption"], filename=assets["filename"])

        async with DiscordWebhookClient(config.discord) as client:
            response = await client.send_image(
                caption=assets["caption"],
                image_bytes=assets["image_bytes"],
                filename=assets["filename"],
            )
        return response

    @orchestrator.task(
        "publish_campaign",
        dependencies=("post_to_telegram", "post_to_discord"),
        description="Aggregate the publication results",
    )
    async def publish_campaign(context: TaskContext) -> Dict[str, object]:
        telegram_result = context.dependencies.get("post_to_telegram", {})
        discord_result = context.dependencies.get("post_to_discord", {})
        return {"telegram": telegram_result, "discord": discord_result}


# ---------------------------------------------------------------------------
def _get_config(shared: MutableMapping[str, object], key: str) -> SocialPostConfig:
    try:
        config = shared[key]
    except KeyError as exc:  # pragma: no cover - guard clause
        raise KeyError("Social workflow configuration missing from shared context") from exc

    if not isinstance(config, SocialPostConfig):  # pragma: no cover - guard clause
        raise TypeError("Shared configuration must be a SocialPostConfig instance")
    return config


def _get_assets(shared: MutableMapping[str, object], key: str) -> Dict[str, object]:
    try:
        assets = shared[key]
    except KeyError as exc:  # pragma: no cover - guard clause
        raise KeyError("Post assets missing from shared context") from exc

    if not isinstance(assets, dict):  # pragma: no cover - guard clause
        raise TypeError("Assets payload must be a dictionary")
    return assets


__all__ = [
    "CaptionContext",
    "SocialPostConfig",
    "register_social_workflow",
]
