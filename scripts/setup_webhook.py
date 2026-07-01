#!/usr/bin/env python3
"""
Telegram Webhook Setup Script.

Run this AFTER deploying your bot to set the webhook URL.

Usage:
    python scripts/setup_webhook.py --url https://your-app.onrender.com/webhook

Or set the RENDER_APP_URL env var and run without args:
    export RENDER_APP_URL=https://your-app.onrender.com
    python scripts/setup_webhook.py

Optional secret token (recommended):
    python scripts/setup_webhook.py --url https://your-app.onrender.com/webhook --secret your-secret-token
"""

import argparse
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from libs.shared.config import get_settings


def main():
    parser = argparse.ArgumentParser(description="Set Telegram bot webhook")
    parser.add_argument(
        "--url",
        help="Full webhook URL (e.g. https://your-app.onrender.com/webhook)",
        default=os.getenv("RENDER_APP_URL", ""),
    )
    parser.add_argument(
        "--secret",
        help="Secret token to validate webhook requests (optional)",
        default="",
    )
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop (delete) the current webhook instead of setting it",
    )
    args = parser.parse_args()

    # Get settings (reads TELEGRAM_BOT_TOKEN from .env or environment)
    settings = get_settings()

    if not settings.TELEGRAM_BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not set!")
        print("   Set it in .env or as an environment variable.")
        sys.exit(1)

    if args.drop:
        webhook_url = ""
        action_text = "deleting"
    else:
        webhook_url = args.url or f"{args.url}/webhook"
        if not args.url and not os.getenv("RENDER_APP_URL"):
            parser.print_help()
            print("\n❌ Either --url or RENDER_APP_URL env var is required.")
            sys.exit(1)
        action_text = "setting"

    print(f"🔧 {action_text.title()} webhook...")

    # Use the Telegram client to set webhook
    import httpx

    api_url = f"{settings.TELEGRAM_API_BASE_URL}{settings.TELEGRAM_BOT_TOKEN}"

    if args.drop:
        payload = {}
    else:
        payload = {
            "url": webhook_url,
            "max_connections": 40,
            "allowed_updates": ["message", "callback_query"],
        }
        if args.secret:
            payload["secret_token"] = args.secret

    with httpx.Client(timeout=30) as client:
        if args.drop:
            response = client.post(f"{api_url}/deleteWebhook")
        else:
            response = client.post(f"{api_url}/setWebhook", json=payload)

        data = response.json()

        if data.get("ok"):
            if args.drop:
                print("✅ Webhook deleted successfully!")
            else:
                print(f"✅ Webhook set to: {webhook_url}")
                print(f"   Secret token: {'✅ Set' if args.secret else '⚠️ Not set (recommended for production)'}")

            # Show current webhook info
            print("\n📋 Current webhook status:")
            info = client.post(f"{api_url}/getWebhookInfo").json()
            if info.get("ok"):
                result = info["result"]
                print(f"   URL:            {result.get('url', 'N/A')}")
                print(f"   Pending updates: {result.get('pending_update_count', 0)}")
                print(f"   Max connections: {result.get('max_connections', 'N/A')}")
                print(f"   Last error:      {result.get('last_error_message', 'None')}")
        else:
            print(f"❌ Failed: {data.get('description', 'Unknown error')}")
            sys.exit(1)

    print("\n🎯 Bot is ready! Send a message to your bot on Telegram to test it.")


if __name__ == "__main__":
    main()
