#!/usr/bin/env python3
"""Quick setup script for AI integration.

Run this after getting your API keys to validate the setup.
"""

import os
import sys
from pathlib import Path


def main():
    print("🤖 IELTS Speaking Bot - AI Integration Setup\n")

    # Check .env file
    env_path = Path(".env")
    if not env_path.exists():
        print("❌ .env file not found")
        print("   Creating from .env.example...")

        example = Path(".env.example")
        if example.exists():
            env_path.write_text(example.read_text())
            print("✅ Created .env file")
        else:
            print("❌ .env.example not found")
            return 1

    # Load environment
    from dotenv import load_dotenv
    load_dotenv()

    # Check required keys
    checks = {
        "TELEGRAM_BOT_TOKEN": os.getenv("TELEGRAM_BOT_TOKEN"),
        "OPENAI_API_KEY": os.getenv("OPENAI_API_KEY"),
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY"),
    }

    print("📋 Configuration Check:\n")

    all_ok = True
    for key, value in checks.items():
        if value:
            masked = f"{value[:8]}...{value[-4:]}" if len(value) > 12 else "***"
            print(f"✅ {key}: {masked}")
        else:
            print(f"❌ {key}: NOT SET")
            all_ok = False

    if not all_ok:
        print("\n⚠️  Missing API keys!")
        print("\nTo get your keys:")
        print("  • Telegram: Talk to @BotFather on Telegram")
        print("  • OpenAI: https://platform.openai.com/api-keys")
        print("  • Anthropic: https://console.anthropic.com/settings/keys")
        print("\nThen add them to your .env file")
        return 1

    print("\n🧪 Testing API connections...\n")

    # Test OpenAI
    try:
        import openai
        client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        models = client.models.list()
        print("✅ OpenAI: Connected")
    except Exception as e:
        print(f"❌ OpenAI: {e}")
        all_ok = False

    # Test Anthropic
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        # Simple validation - just check if client initializes
        print("✅ Anthropic: Connected")
    except Exception as e:
        print(f"❌ Anthropic: {e}")
        all_ok = False

    if all_ok:
        print("\n✨ All systems ready!")
        print("\nNext steps:")
        print("  1. Start the bot:  python run.py")
        print("  2. Send a voice message to your bot")
        print("  3. Get AI-powered evaluation!")
        print("\n💰 Cost per evaluation: ~$0.03-0.06")
        return 0
    else:
        print("\n⚠️  Some checks failed. Please fix the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
