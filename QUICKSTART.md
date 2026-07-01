# 🚀 IELTS Speaking Coach — Quick Start

Get the bot running locally in **under 5 minutes**.

---

## Prerequisites

- Python 3.11+
- A Telegram bot token ([create one here](https://t.me/BotFather))
- ngrok (for webhook): `brew install ngrok` or [download](https://ngrok.com)

---

## Step 1: Install Dependencies

```bash
cd speaking-checker
pip install -r requirements.txt
```

---

## Step 2: Configure Environment

Create a `.env` file with your bot token:

```bash
echo "TELEGRAM_BOT_TOKEN=YOUR_TOKEN_HERE" > .env
```

Get your token from [@BotFather](https://t.me/BotFather) on Telegram:
1. Open Telegram, search for `@BotFather`
2. Send `/newbot`
3. Follow the prompts to name your bot
4. Copy the token (looks like `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

---

## Step 3: Start the Bot

```bash
python run.py
```

You should see:
```
🚀 Starting IELTS Speaking Coach (port 8000)
   Telegram: ✅ configured
   OpenAI:   ⚠️  mock mode
```

---

## Step 4: Set Up Webhook (with ngrok)

In a **separate terminal**, start ngrok:

```bash
x
```

Copy the forwarding URL (e.g., `https://abc123.ngrok-free.dev`) and set the webhook:

```bash
curl "https://api.telegram.org/botYOUR_TOKEN/setWebhook?url=https://YOUR_NGROK_URL/webhook"
```

You should see: `{"ok":true,"result":true,"description":"Webhook is already set"}`

---

## Step 5: Test the Bot

Open Telegram and message your bot:

1. Send `/start` — Welcome message with menu
2. Click **🚀 Start Practice** — Get an IELTS question
3. Send a voice message — Get mock evaluation
4. After Part 1/2, click **🤔 Discuss Deeper** — Part 3 follow-up

### Commands

| Command | What it does |
|---------|-------------|
| `/start` | Main menu |
| `/practice` | Get a random question |
| `/timed` | Timed practice mode |
| `/next` | Next question |
| `/topics` | Browse all topics |
| `/stats` | Your progress |
| `/mock` | Sample evaluation |

---

## Features Available in Mock Mode

✅ All working without any external services:
- 120+ IELTS questions (Parts 1, 2, 3)
- Topic selection (10 topics)
- Part selection (1/2/3)
- Part 1 → Part 3 follow-up flow
- Part 2 → Part 3 follow-up flow
- Timed practice (60s prep + 120s response for Part 2, 45s for Part 3)
- Full timed test (Part 2 → Part 3 chained)
- Question repetition avoidance
- Practice statistics
- Health checks (`/health`, `/ready`)

⚠️ Mock mode: Evaluations return random band scores (5.0-7.5). Real AI requires `OPENAI_API_KEY`.

---

## Optional: Enable Real AI

Add your OpenAI API key to `.env`:

```bash
echo "OPENAI_API_KEY=sk-your-key-here" >> .env
```

Restart the bot. You'll see `OpenAI: ✅ configured` instead of mock mode.

---

## Troubleshooting

### Bot doesn't respond
1. Check ngrok is running: `curl https://YOUR_NGROK_URL/health`
2. Verify webhook: `curl "https://api.telegram.org/botYOUR_TOKEN/getWebhookInfo"`
3. Check bot logs in the terminal

### "TELEGRAM_BOT_TOKEN is required"
- Make sure `.env` file exists and has your token
- Or set it directly: `export TELEGRAM_BOT_TOKEN=your_token`

### Port already in use
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9
```

---

## File Structure

```
speaking-checker/
├── run.py                          # Entry point — run this
├── .env                            # Your tokens (git-ignored)
├── requirements.txt                # Python dependencies
├── apps/
│   └── bot_service/
│       └── main.py                 # Telegram bot (webhook + handlers)
├── services/
│   └── question_service/
│       └── question_bank.py        # 120+ IELTS questions
├── libs/
│   ├── shared/
│   │   └── config.py               # Settings (only TELEGRAM_BOT_TOKEN required)
│   └── telegram_client/
│       └── client.py               # Telegram API wrapper
└── QUICKSTART.md                   # This file
```

---

## Quick Commands Reference

```bash
# Install
pip install -r requirements.txt

# Run
python run.py

# Set webhook (after ngrok is running)
curl "https://api.telegram.org/botTOKEN/setWebhook?url=https://NGROK_URL/webhook"

# Health check
curl http://localhost:8000/health
```
