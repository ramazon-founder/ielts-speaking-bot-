#!/bin/bash
# Quick deployment script for Railway.app
# Run: bash deploy_railway.sh

set -e

echo "🚂 Deploying to Railway"
echo ""

# Check if railway CLI is installed
if ! command -v railway &> /dev/null; then
    echo "❌ Railway CLI not found"
    echo ""
    echo "Install it first:"
    echo "  npm i -g @railway/cli"
    echo ""
    exit 1
fi

echo "✅ Railway CLI found"

# Login check
if ! railway whoami &> /dev/null; then
    echo "🔐 Please login to Railway..."
    railway login
fi

echo "✅ Logged in"

# Initialize project if needed
if [ ! -f "railway.json" ] && [ ! -f "railway.toml" ]; then
    echo "📦 Initializing Railway project..."
    railway init
fi

echo ""
echo "📝 Setting environment variables..."
echo ""

# Check .env file
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found"
    echo "   Please create .env with your API keys first"
    exit 1
fi

# Read from .env and set in Railway
source .env

if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "❌ TELEGRAM_BOT_TOKEN not set in .env"
    exit 1
fi

if [ -z "$OPENAI_API_KEY" ]; then
    echo "❌ OPENAI_API_KEY not set in .env"
    exit 1
fi

if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "❌ ANTHROPIC_API_KEY not set in .env"
    exit 1
fi

# Set variables in Railway
railway variables set TELEGRAM_BOT_TOKEN="$TELEGRAM_BOT_TOKEN"
railway variables set OPENAI_API_KEY="$OPENAI_API_KEY"
railway variables set ANTHROPIC_API_KEY="$ANTHROPIC_API_KEY"
railway variables set ENVIRONMENT=production
railway variables set PORT=8000

echo "✅ Environment variables set"
echo ""

# Add PostgreSQL
echo "🗄️  Adding PostgreSQL database..."
railway add --database postgresql

# Add Redis
echo "📦 Adding Redis..."
railway add --database redis

echo ""
echo "🚀 Deploying..."
railway up

echo ""
echo "✅ Deployment complete!"
echo ""
echo "Next steps:"
echo "  1. Get your app URL:  railway domain"
echo "  2. Set Telegram webhook:"
echo "     curl -X POST 'https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook' \\"
echo "          -d 'url=https://your-app.railway.app/webhook'"
echo ""
echo "💡 View logs:  railway logs"
echo "💡 Open dashboard:  railway open"
