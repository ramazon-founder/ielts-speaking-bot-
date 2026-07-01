# 🎙️ AI-Powered IELTS Speaking Telegram Bot

Real-time IELTS speaking evaluation using AI. Send a voice message, get instant feedback with band scores.

## ⚡ Quick Start (5 minutes)

### 1. Get API Keys

```bash
# Telegram Bot Token
# Talk to @BotFather on Telegram, create a bot, copy the token

# OpenAI API Key (for speech-to-text)
# Visit: https://platform.openai.com/api-keys

# Anthropic API Key (for evaluation)
# Visit: https://console.anthropic.com/settings/keys
```

### 2. Setup Environment

```bash
# Clone and install
git clone <your-repo>
cd speaking-checker
pip install -r requirements.txt

# Create .env file
cp .env.example .env
nano .env  # Add your API keys

# Required keys:
TELEGRAM_BOT_TOKEN=your_telegram_token
OPENAI_API_KEY=sk-proj-xxxxx
ANTHROPIC_API_KEY=sk-ant-xxxxx
```

### 3. Run Locally

```bash
# Test setup
python setup_ai.py

# Start bot
python run.py

# Set webhook (in another terminal, using ngrok)
ngrok http 8000
curl -X POST "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook" \
  -d "url=https://your-ngrok-url.ngrok.io/webhook"
```

### 4. Test

Send a voice message to your bot on Telegram!

---

## 💰 Costs

### Per Evaluation (~2 min audio)
- Speech-to-text (Whisper): **$0.012**
- AI evaluation (Claude): **$0.03-0.05**
- **Total: ~$0.05 per evaluation**

### Monthly Estimates
| Users | Evaluations | Cost |
|-------|-------------|------|
| Testing | 100 | **$5-10** |
| Small | 1,000 | **$50-80** |
| Medium | 5,000 | **$250-400** |
| Large | 20,000 | **$1,000-1,600** |

**Includes**: AI + hosting (Railway/Fly.io)

---

## 🚀 Deployment Options

### Option 1: Railway (Easiest)

**Best for**: MVP, quick testing, non-technical users  
**Cost**: $5-20/month for small scale

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login
railway login

# Deploy (sets up everything automatically)
bash deploy_railway.sh

# Get your URL
railway domain

# Set webhook
curl -X POST "https://api.telegram.org/bot<TOKEN>/setWebhook" \
  -d "url=https://your-app.railway.app/webhook"
```

✅ **Auto-configures**: Database, Redis, SSL, monitoring  
✅ **Easy scaling**: Click to scale up  
❌ **More expensive** at large scale

---

### Option 2: Fly.io (Cheaper)

**Best for**: Cost-conscious, need global edge deployment  
**Cost**: $0-10/month (generous free tier)

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login
flyctl auth login

# Launch
flyctl launch

# Set secrets
flyctl secrets set TELEGRAM_BOT_TOKEN=xxx
flyctl secrets set OPENAI_API_KEY=xxx
flyctl secrets set ANTHROPIC_API_KEY=xxx

# Deploy
flyctl deploy

# Get URL
flyctl info

# Set webhook
curl -X POST "https://api.telegram.org/bot<TOKEN>/setWebhook" \
  -d "url=https://your-app.fly.dev/webhook"
```

✅ **Free tier**: Good for testing  
✅ **Global edge**: Fast worldwide  
⚠️ **More config**: Need to set up postgres/redis separately

---

### Option 3: Docker + VPS (Cheapest at Scale)

**Best for**: High volume, full control  
**Cost**: $5/month (DigitalOcean, Hetzner, Vultr)

```bash
# 1. Get a VPS (DigitalOcean, Hetzner, etc.)

# 2. SSH in
ssh root@your-vps-ip

# 3. Install Docker
curl -fsSL https://get.docker.com | sh

# 4. Clone repo
git clone <your-repo>
cd speaking-checker

# 5. Configure
cp .env.example .env
nano .env  # Add API keys

# 6. Start
docker-compose up -d

# 7. Set webhook
curl -X POST "https://api.telegram.org/bot<TOKEN>/setWebhook" \
  -d "url=https://your-vps-ip:8000/webhook"
```

✅ **Cheapest**: $5/month handles 1000s of requests  
✅ **Full control**: No vendor lock-in  
❌ **More work**: SSL, monitoring, backups yourself

**For SSL**: Use Caddy or nginx + Let's Encrypt

---

## 📊 Architecture

```
User (Telegram)
    ↓
Bot Service (FastAPI)
    ↓
Orchestrator
    ↓
AI Services (parallel)
    ├─ ASR (Whisper) → Transcript
    ├─ Pronunciation (Claude)
    ├─ Fluency (Claude)
    ├─ Grammar (Claude)
    ├─ Vocabulary (Claude)
    └─ Coherence (Claude)
    ↓
Aggregator → Band Score + Feedback
    ↓
User (Telegram)
```

### Components
- **Bot Service** (port 8000): Telegram webhook handler
- **Orchestrator** (port 8010): Coordinates AI pipeline
- **AI Services**: Individual evaluation dimensions
- **PostgreSQL**: User data, evaluations, history
- **Redis**: Session cache, rate limiting

---

## 🧪 Testing

```bash
# Run all tests
make test

# Run specific tests
make test-unit
make test-integration

# Check code quality
make lint
make typecheck
```

---

## 🔧 Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `TELEGRAM_BOT_TOKEN` | ✅ | - | From @BotFather |
| `OPENAI_API_KEY` | ✅ | - | Speech-to-text |
| `ANTHROPIC_API_KEY` | ✅ | - | Language evaluation |
| `OPENAI_MODEL` | ❌ | `gpt-4o-mini` | OpenAI model |
| `ANTHROPIC_MODEL` | ❌ | `claude-3-5-sonnet-20241022` | Anthropic model |
| `DATABASE_URL` | ❌ | sqlite | PostgreSQL URL |
| `REDIS_URL` | ❌ | - | Redis URL |
| `ENVIRONMENT` | ❌ | `development` | Environment |
| `PORT` | ❌ | `8000` | Server port |

See `.env.example` for complete list.

---

## 📈 Monitoring

### Built-in Observability
- **Cost tracking**: Real-time AI cost monitoring
- **Latency metrics**: Track response times
- **Token usage**: Monitor API consumption
- **Health checks**: `/health` endpoint

### View Logs

```bash
# Railway
railway logs

# Fly.io
flyctl logs

# Docker
docker-compose logs -f bot-service
```

---

## 🎯 Cost Optimization Tips

### 1. Use Cheaper Models
```bash
# In .env, switch to Haiku (50% cheaper)
ANTHROPIC_MODEL=claude-3-5-haiku-20241022
```

### 2. Enable Prompt Caching (Automatic)
- Anthropic caches system prompts
- 90% discount on repeated content
- Built-in to the client

### 3. Implement Rate Limits
```python
# Already configured
RATE_LIMIT_FREE_EVALUATIONS_PER_DAY=5
```

### 4. Use Tiered Subscriptions
- Free: 5 evaluations/day
- Premium: Unlimited
- Charge users to cover costs

---

## 🛠️ Development

```bash
# Install dependencies
make install

# Setup database
make db-upgrade

# Run services
make dev-bot        # Bot only (port 8000)
make dev-orchestrator  # Orchestrator (port 8010)
make dev-all        # All services

# Code quality
make format         # Format code
make lint          # Check code
make typecheck     # Type checking

# Database
make db-migrate m="description"  # Create migration
make db-upgrade    # Apply migrations
make db-reset      # Reset database
```

---

## 📚 Documentation

- [AI Integration Guide](./AI_INTEGRATION_GUIDE.md) - Detailed AI setup
- [Architecture Design](./docs/superpowers/specs/2026-06-27-ai-ielts-speaking-telegram-bot-architecture-design.md)
- [API Spec](./docs/superpowers/specs/2026-06-27-production-api-design-spec.md)
- [Database Schema](./docs/superpowers/specs/2026-06-27-production-database-design-spec.md)

---

## 🔍 Troubleshooting

### "OpenAI API key not found"
```bash
# Check if key is set
echo $OPENAI_API_KEY

# Make sure it's in .env
cat .env | grep OPENAI_API_KEY
```

### "Webhook failed"
```bash
# Check webhook status
curl "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"

# Delete webhook
curl "https://api.telegram.org/bot<TOKEN>/deleteWebhook"

# Set webhook again
curl -X POST "https://api.telegram.org/bot<TOKEN>/setWebhook" \
  -d "url=https://your-url/webhook"
```

### "Rate limit exceeded"
- OpenAI: Add payment method at platform.openai.com
- Anthropic: Add payment method at console.anthropic.com
- Both offer free credits for new accounts

### "Module not found: anthropic"
```bash
pip install anthropic openai
# Or reinstall all dependencies
pip install -r requirements.txt
```

---

## 📞 Support

- **Issues**: Open a GitHub issue
- **Docs**: See `AI_INTEGRATION_GUIDE.md`
- **Costs**: Check OpenAI/Anthropic dashboards

---

## 📄 License

MIT License - see LICENSE file

---

## 🎉 Next Steps

1. ✅ **Get API keys** (5 minutes)
2. ✅ **Test locally** (5 minutes)
3. ✅ **Deploy to Railway** (15 minutes)
4. 🎯 **Add users and iterate!**

**Total time to production: ~25 minutes**
