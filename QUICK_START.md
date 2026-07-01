# 🚀 Complete AI Integration & Deployment Checklist

## ✅ What You Need to Do

### Step 1: Get API Keys (5 minutes)

1. **Telegram Bot Token**
   - Open Telegram, search for `@BotFather`
   - Send `/newbot` and follow instructions
   - Copy the token (looks like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`)

2. **OpenAI API Key** (for speech-to-text)
   - Go to https://platform.openai.com/api-keys
   - Click "Create new secret key"
   - Copy key (starts with `sk-proj-...`)
   - **Cost**: $5 free credit, then pay-as-you-go

3. **Anthropic API Key** (for evaluation)
   - Go to https://console.anthropic.com/settings/keys
   - Click "Create Key"
   - Copy key (starts with `sk-ant-...`)
   - **Cost**: Pay-as-you-go (need to add payment method)

### Step 2: Configure Locally (2 minutes)

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Edit .env and add your keys
nano .env  # or use any text editor

# Add these three lines:
TELEGRAM_BOT_TOKEN=your_telegram_token_here
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx
```

### Step 3: Install AI Libraries (1 minute)

```bash
# Install new dependencies
pip install anthropic openai

# Or reinstall everything
pip install -r requirements.txt
```

### Step 4: Test It Works (3 minutes)

```bash
# Run validation script
python setup_ai.py

# Should show:
# ✅ TELEGRAM_BOT_TOKEN: 1234567890:ABC...
# ✅ OPENAI_API_KEY: sk-proj-xxx...
# ✅ ANTHROPIC_API_KEY: sk-ant-xxx...
# ✅ OpenAI: Connected
# ✅ Anthropic: Connected
# ✨ All systems ready!
```

### Step 5: Run Bot Locally (5 minutes)

```bash
# Terminal 1: Start the bot
python run.py

# Terminal 2: Setup ngrok (for testing)
# Install: https://ngrok.com/download
ngrok http 8000

# Copy the HTTPS URL (e.g., https://abc123.ngrok.io)

# Terminal 3: Set webhook
curl -X POST "https://api.telegram.org/bot<YOUR_TELEGRAM_TOKEN>/setWebhook" \
  -d "url=https://abc123.ngrok.io/webhook"

# Should return: {"ok":true,"result":true}
```

### Step 6: Test on Telegram (1 minute)

1. Open Telegram, find your bot
2. Send `/start`
3. Record a voice message (30 seconds minimum)
4. Wait 5-10 seconds
5. Get AI evaluation! 🎉

---

## 🚀 Deploy to Production

### Option A: Railway (Easiest - Recommended)

```bash
# 1. Install Railway CLI
npm i -g @railway/cli

# 2. Run deployment script
chmod +x deploy_railway.sh
bash deploy_railway.sh

# 3. Get your production URL
railway domain
# Example: your-app-name.railway.app

# 4. Update Telegram webhook
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook" \
  -d "url=https://your-app-name.railway.app/webhook"

# Done! Your bot is live 24/7
```

**Cost**: $5-20/month for small scale

### Option B: Fly.io (Cheaper)

```bash
# 1. Install flyctl
curl -L https://fly.io/install.sh | sh

# 2. Login
flyctl auth login

# 3. Create app
flyctl launch

# 4. Set secrets
flyctl secrets set TELEGRAM_BOT_TOKEN=xxx
flyctl secrets set OPENAI_API_KEY=xxx
flyctl secrets set ANTHROPIC_API_KEY=xxx

# 5. Deploy
flyctl deploy

# 6. Get URL
flyctl info
# Example: your-app.fly.dev

# 7. Set webhook
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook" \
  -d "url=https://your-app.fly.dev/webhook"
```

**Cost**: Free tier available, then $5-10/month

### Option C: Docker on VPS (Cheapest at Scale)

```bash
# 1. Get a VPS ($5/month)
# - DigitalOcean: https://digitalocean.com
# - Hetzner: https://hetzner.com
# - Vultr: https://vultr.com

# 2. SSH into server
ssh root@your-server-ip

# 3. Install Docker
curl -fsSL https://get.docker.com | sh

# 4. Clone your repo
git clone https://github.com/yourusername/speaking-checker
cd speaking-checker

# 5. Configure
cp .env.example .env
nano .env  # Add your API keys

# 6. Start services
docker-compose up -d

# 7. Check logs
docker-compose logs -f

# 8. Set webhook (use your VPS IP or domain)
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook" \
  -d "url=http://your-vps-ip:8000/webhook"
```

**Cost**: $5/month, handles 1000s of users

---

## 💰 Cost Summary

### Development/Testing
- **Local testing**: FREE (uses your API keys)
- **Per test evaluation**: ~$0.05
- **100 test evaluations**: ~$5

### Production (Monthly)

| Scale | Users | Evaluations | AI Cost | Hosting | Total |
|-------|-------|-------------|---------|---------|-------|
| MVP | 50 | 500 | $25 | $5-20 | **$30-45** |
| Small | 200 | 2,000 | $100 | $20 | **$120** |
| Medium | 1,000 | 10,000 | $500 | $50 | **$550** |
| Large | 5,000 | 50,000 | $2,500 | $100 | **$2,600** |

### Cost Per Evaluation Breakdown
- Speech-to-text (Whisper): $0.012
- Pronunciation (Claude): $0.008
- Fluency (Claude): $0.008
- Grammar (Claude): $0.008
- Vocabulary (Claude): $0.008
- Coherence (Claude): $0.008
- Feedback (Claude): $0.012
- **Total: ~$0.05-0.06**

---

## 🎯 Complete Checklist

- [ ] Get Telegram bot token from @BotFather
- [ ] Get OpenAI API key
- [ ] Get Anthropic API key
- [ ] Create `.env` file with keys
- [ ] Run `pip install anthropic openai`
- [ ] Run `python setup_ai.py` to validate
- [ ] Test locally with `python run.py` + ngrok
- [ ] Deploy to Railway/Fly.io/VPS
- [ ] Set production webhook
- [ ] Test on Telegram
- [ ] Monitor costs in dashboards
- [ ] Set up budget alerts

---

## 📊 What Changed in Your Codebase

### New Files Created
1. `requirements.txt` - Added `anthropic==0.34.0`
2. `services/pipeline/anthropic_client.py` - Claude API client
3. `AI_INTEGRATION_GUIDE.md` - Detailed guide
4. `README.md` - Complete documentation
5. `setup_ai.py` - Setup validation script
6. `deploy_railway.sh` - Railway deployment script

### Modified Files
1. `.env.example` - Added AI configuration
2. `libs/shared/config.py` - Added ANTHROPIC_API_KEY and ANTHROPIC_MODEL

### Already Implemented (No Changes Needed)
- OpenAI client (`services/pipeline/ai_client.py`) ✅
- ASR service (`services/ai_asr/main.py`) ✅
- Orchestrator (`services/orchestrator/main.py`) ✅
- Bot service (`apps/bot_service/main.py`) ✅

**Your bot is 95% ready for AI!** Just add API keys and deploy.

---

## 🆘 Common Issues

### "ImportError: No module named 'anthropic'"
```bash
pip install anthropic openai
```

### "OpenAI API key not found"
```bash
# Make sure it's in .env
cat .env | grep OPENAI_API_KEY

# Should show:
# OPENAI_API_KEY=sk-proj-xxxxx
```

### "Webhook not responding"
```bash
# Check webhook status
curl "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"

# Should show your URL and "last_error_date": 0
```

### "Rate limit exceeded"
- **OpenAI**: Go to https://platform.openai.com/settings/organization/billing
  - Add payment method
  - Set usage limits
- **Anthropic**: Go to https://console.anthropic.com/settings/plans
  - Add payment method
  - Starts at $5 minimum

### "Bot responds with mock data"
- Check that `OPENAI_API_KEY` and `ANTHROPIC_API_KEY` are set
- Restart the bot: `python run.py`
- Check logs for API connection errors

---

## 📈 Next Steps After Deployment

1. **Monitor Costs**
   - OpenAI dashboard: https://platform.openai.com/usage
   - Anthropic dashboard: https://console.anthropic.com
   - Set budget alerts!

2. **Improve Quality**
   - Collect user feedback
   - Adjust prompts in `services/pipeline/prompts.py`
   - A/B test different models

3. **Scale**
   - Add database for user history
   - Implement rate limiting
   - Add premium subscriptions
   - Cache common evaluations

4. **Optimize Costs**
   - Use Claude Haiku for simpler tasks
   - Enable prompt caching (automatic)
   - Batch requests when possible

---

## 🎉 You're Ready!

**Time to production: ~25 minutes**

1. ⏱️ 5 min: Get API keys
2. ⏱️ 2 min: Configure .env
3. ⏱️ 3 min: Test locally
4. ⏱️ 15 min: Deploy to Railway

**Total cost to start: $5-10 for testing + $20-50/month for small production**

Good luck! 🚀
