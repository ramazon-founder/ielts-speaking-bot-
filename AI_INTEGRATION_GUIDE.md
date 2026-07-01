# AI Integration & Deployment Guide

## 🎯 Quick Start (5 minutes)

### 1. Get API Keys

**OpenAI (for Speech-to-Text)**
- Go to: https://platform.openai.com/api-keys
- Click "Create new secret key"
- Copy key (starts with `sk-proj-...`)

**Anthropic (for Language Evaluation)**
- Go to: https://console.anthropic.com/settings/keys
- Click "Create Key"
- Copy key (starts with `sk-ant-...`)

### 2. Add Keys to .env

```bash
# Core
TELEGRAM_BOT_TOKEN=your_bot_token_here

# AI Services (ADD THESE)
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxx
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx

# Optional: Choose AI model (defaults shown)
OPENAI_MODEL=gpt-4o-mini
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022
```

### 3. Install AI SDKs

```bash
pip install anthropic openai
```

### 4. Test It Works

```bash
python run.py
# Send a voice message to your bot
# It will now use REAL AI instead of mock responses
```

---

## 💰 Cost Breakdown

### Per Evaluation Cost

| Service | Provider | Task | Cost |
|---------|----------|------|------|
| Speech-to-Text | OpenAI Whisper | 2-min audio → text | $0.012 |
| Pronunciation | Claude Sonnet | Analyze phonetics | $0.008 |
| Fluency | Claude Sonnet | Rhythm & pace | $0.008 |
| Grammar | Claude Sonnet | Sentence structure | $0.008 |
| Vocabulary | Claude Sonnet | Lexical range | $0.008 |
| Coherence | Claude Sonnet | Logical flow | $0.008 |
| Feedback | Claude Sonnet | Generate report | $0.012 |
| **TOTAL** | | **Per evaluation** | **~$0.06** |

### Monthly Estimates

| Usage | Evaluations/month | AI Cost | Infrastructure | Total |
|-------|-------------------|---------|----------------|-------|
| **MVP/Testing** | 100 | $6 | $20 | **$26** |
| **Small Launch** | 1,000 | $60 | $50 | **$110** |
| **Growing** | 5,000 | $300 | $100 | **$400** |
| **Scale** | 20,000 | $1,200 | $200 | **$1,400** |

### Cost Optimization Tips

1. **Use Claude Haiku** for simple dimensions (50% cheaper)
   ```python
   ANTHROPIC_MODEL=claude-3-5-haiku-20241022
   ```

2. **Cache common prompts** (automatic with Anthropic)
   - 90% discount on repeated content
   - Reduces cost to ~$0.03/evaluation

3. **Use GPT-4o-mini** instead of Claude (cheaper but less accurate)
   ```python
   OPENAI_MODEL=gpt-4o-mini
   ```

---

## 🔧 Implementation Status

### ✅ Already Implemented

Your codebase already has:
- OpenAI client with retry logic (`services/pipeline/ai_client.py`)
- Whisper integration (`services/ai_asr/main.py`)
- Cost tracking & observability
- Circuit breakers for fault tolerance

### 🚧 Need to Add

**1. Anthropic Client** (missing)

Create `services/pipeline/anthropic_client.py`:

```python
import anthropic
from libs.shared.config import get_settings

settings = get_settings()

def get_anthropic_client():
    return anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
```

**2. Update AI Services** (currently have stubs)

Each service in `services/ai_*/main.py` needs real Claude calls.

**3. Connect Bot to Orchestrator**

Update `apps/bot_service/main.py` to call orchestrator instead of mock.

---

## 🚀 Deployment Options

### Option 1: Railway (Recommended for MVP)

**Why:** Free $5/month credit, zero config, auto-deploys from GitHub

**Cost:** $5-20/month for small scale

**Setup:**
```bash
# 1. Install Railway CLI
npm i -g @railway/cli

# 2. Login
railway login

# 3. Initialize
railway init

# 4. Add services
railway up

# 5. Set environment variables
railway variables set TELEGRAM_BOT_TOKEN=xxx
railway variables set OPENAI_API_KEY=xxx
railway variables set ANTHROPIC_API_KEY=xxx

# 6. Deploy
git push
```

**Pro:** Easiest, auto SSL, logs, metrics
**Con:** More expensive at scale

---

### Option 2: Fly.io

**Why:** Better pricing, global edge deployment, free PostgreSQL

**Cost:** $0-10/month (generous free tier)

**Setup:**
```bash
# 1. Install flyctl
curl -L https://fly.io/install.sh | sh

# 2. Login
flyctl auth login

# 3. Launch app
flyctl launch

# 4. Set secrets
flyctl secrets set TELEGRAM_BOT_TOKEN=xxx
flyctl secrets set OPENAI_API_KEY=xxx
flyctl secrets set ANTHROPIC_API_KEY=xxx

# 5. Deploy
flyctl deploy
```

**Pro:** Cheaper, better performance
**Con:** Slightly more config needed

---

### Option 3: Docker on VPS (Cheapest)

**Why:** Full control, lowest cost at scale

**Cost:** $5-10/month (DigitalOcean, Hetzner, etc.)

**Setup:**
```bash
# 1. Get a VPS (DigitalOcean, Hetzner, etc.)
# 2. SSH into server
ssh root@your-server-ip

# 3. Install Docker
curl -fsSL https://get.docker.com | sh

# 4. Clone repo
git clone https://github.com/yourusername/speaking-checker
cd speaking-checker

# 5. Create .env file
nano .env
# (paste your API keys)

# 6. Start services
docker-compose up -d

# 7. Set webhook
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" \
  -d "url=https://your-server-ip:8000/webhook"
```

**Pro:** Cheapest at scale, full control
**Con:** More DevOps work, need to manage SSL

---

### Option 4: AWS ECS Fargate (Production)

**Why:** Auto-scaling, managed, enterprise-ready

**Cost:** ~$50-200/month depending on traffic

**Setup:** Complex, use Terraform/CDK

**Pro:** Production-grade, scales automatically
**Con:** Expensive, complex setup

---

## 📊 Recommended Path

### Phase 1: MVP (Week 1)
- **Deploy:** Railway (easiest)
- **AI:** Claude Haiku (cheapest)
- **Cost:** ~$25/month
- **Goal:** Validate concept with real users

### Phase 2: Launch (Month 1-3)
- **Deploy:** Fly.io (better pricing)
- **AI:** Claude Sonnet (better quality)
- **Cost:** ~$100-400/month
- **Goal:** Grow to 1K-5K evaluations/month

### Phase 3: Scale (Month 4+)
- **Deploy:** VPS or AWS
- **AI:** Mix of Claude Sonnet + Haiku
- **Cost:** $400-1,500/month
- **Goal:** 10K+ evaluations/month

---

## 🎯 Next Steps

1. **Get API keys** (5 minutes)
2. **Add to .env** (1 minute)
3. **Install SDKs** (1 minute)
   ```bash
   pip install anthropic openai
   ```
4. **Test locally** (5 minutes)
   ```bash
   python run.py
   ```
5. **Deploy to Railway** (15 minutes)
   ```bash
   railway init
   railway up
   ```

---

## 🆘 Troubleshooting

### "OpenAI API key not found"
```bash
echo $OPENAI_API_KEY  # Should show your key
# If empty, add to .env and restart
```

### "Rate limit exceeded"
- OpenAI: $5 free credit for new accounts, then $10/month minimum
- Anthropic: Need to add payment method first

### "Webhook failed"
- Make sure your server has public IP/domain
- Use ngrok for local testing: `ngrok http 8000`
- Set webhook: `https://your-ngrok-url.ngrok.io/webhook`

### "Import error: anthropic"
```bash
pip install anthropic openai
# Or: pip install -r requirements.txt
```

---

## 📝 Environment Variables Reference

```bash
# Required
TELEGRAM_BOT_TOKEN=          # From @BotFather
OPENAI_API_KEY=              # From platform.openai.com
ANTHROPIC_API_KEY=           # From console.anthropic.com

# Optional - AI Models
OPENAI_MODEL=gpt-4o-mini     # or gpt-4o
ANTHROPIC_MODEL=claude-3-5-sonnet-20241022  # or claude-3-5-haiku-20241022

# Optional - Infrastructure
DATABASE_URL=                # Auto-set by Railway/Fly
REDIS_URL=                   # Auto-set by Railway/Fly
PORT=8000                    # Default
ENVIRONMENT=production       # or development
```

---

## 💡 Pro Tips

1. **Start with Haiku** - Test with cheap model first
2. **Use prompt caching** - Anthropic caches automatically (90% cheaper)
3. **Monitor costs** - Check OpenAI/Anthropic dashboards daily
4. **Set budget alerts** - Both platforms support usage alerts
5. **Test with ngrok** - Before deploying, test locally with ngrok

---

## 📚 Useful Links

- OpenAI Dashboard: https://platform.openai.com/usage
- Anthropic Console: https://console.anthropic.com
- Railway Dashboard: https://railway.app
- Fly.io Dashboard: https://fly.io/dashboard
- Telegram Bot API: https://core.telegram.org/bots/api
