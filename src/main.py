"""Example entry-point showcasing asynchronous social posting orchestration."""
from __future__ import annotations

import asyncio
import base64
import os
from pathlib import Path

from .orchestration.orchestrator import Orkestra
from .social.discord import DiscordConfig
from .social.telegram import TelegramConfig
from .tasks.social_tasks import CaptionContext, SocialPostConfig, register_social_workflow


PLACEHOLDER_IMAGE = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y1GzX0AAAAASUVORK5CYII="


async def build_demo_workflow() -> None:
    """Create a demo workflow that publishes a captioned image."""

    orchestrator = Orkestra()
    register_social_workflow(orchestrator)

    asset_path = Path("assets/demo.png")
    asset_path.parent.mkdir(parents=True, exist_ok=True)

    if not asset_path.exists():
        asset_path.write_bytes(base64.b64decode(PLACEHOLDER_IMAGE))

    caption = CaptionContext(
        template=(
            "🚀 *{campaign_name}* yayında!\n"
            "• Platform: Telegram & Discord\n"
            "• İçerik: {content_summary}\n"
            "• Yayın Tarihi: {publish_date}"
        ),
        variables={
            "campaign_name": "Async Tanıtım",
            "content_summary": "Yeni ürün lansmanı ve topluluk etkinlikleri",
            "publish_date": "2024-01-01",
        },
    )

    telegram_token = os.getenv("TELEGRAM_BOT_TOKEN")
    telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID")
    telegram_config = None
    if telegram_token and telegram_chat_id:
        telegram_config = TelegramConfig(bot_token=telegram_token, chat_id=telegram_chat_id, parse_mode="Markdown")

    discord_webhook = os.getenv("DISCORD_WEBHOOK_URL")
    discord_config = None
    if discord_webhook:
        discord_config = DiscordConfig(webhook_url=discord_webhook, username="Async Bot")

    config = SocialPostConfig(
        image_path=asset_path,
        caption=caption,
        telegram=telegram_config,
        discord=discord_config,
        dry_run=not (telegram_config and discord_config),
    )

    shared_context = {"social_config": config}
    results = await orchestrator.run(targets=("publish_campaign",), context=shared_context)

    summary = results.get("publish_campaign", {})
    print("Gönderi sonuçları:")
    for platform, result in summary.items():
        print(f"- {platform}: {result}")


if __name__ == "__main__":
    try:
        asyncio.run(build_demo_workflow())
    except ModuleNotFoundError as exc:  # pragma: no cover - dependency feedback
        raise SystemExit(str(exc))
