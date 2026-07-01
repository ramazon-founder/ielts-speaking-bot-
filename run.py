#!/usr/bin/env python3
"""IELTS Speaking Coach — MVP Entry Point.

Run with:
    python run.py

Requires only:
    TELEGRAM_BOT_TOKEN (set in .env or environment)

Optional:
    OPENAI_API_KEY (enables real AI responses)
    PORT (default: 8000)
"""

import uvicorn

from libs.shared.config import get_settings

settings = get_settings()

if __name__ == "__main__":
    if not settings.TELEGRAM_BOT_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN is required.")
        print("   Set it in .env or as an environment variable.")
        print("   Example: export TELEGRAM_BOT_TOKEN=123456:ABC-DEF...")
        exit(1)

    print(f"🚀 Starting IELTS Speaking Coach (port {settings.PORT})")
    print(f"   Telegram: {'✅ configured' if settings.TELEGRAM_BOT_TOKEN else '❌ missing'}")
    print(f"   OpenAI:   {'✅ configured' if settings.OPENAI_API_KEY else '⚠️  mock mode'}")
    print()

    uvicorn.run(
        "apps.bot_service.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.ENVIRONMENT.value == "development",
    )
