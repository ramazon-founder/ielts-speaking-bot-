"""Telegram Bot Interface — MVP.

Minimal working bot that receives messages and responds instantly.
No Redis, no database, no background workers required.

Features:
- IELTS question bank with Parts 1/2/3 and topic selection
- Onboarding flow for first-time users (target band, current level, goals)
- Daily practice streak tracking with motivational messages
- Part 1 → Part 3 follow-up flow
- Part 2 → Part 3 follow-up flow
- Timed practice mode
- Mock AI evaluation on voice messages

Run: python run.py
"""

from __future__ import annotations

import asyncio
import html
import logging
import random
from contextlib import asynccontextmanager
from datetime import UTC, date, datetime, timedelta
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from libs.shared.config import get_settings
from services.question_service.question_bank import get_question_bank

from apps.bot_service.transcription import (
    download_and_transcribe,
    format_transcript_message,
)

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── Mock AI Response ────────────────────────────────────────────────────────


def mock_ai_evaluation(transcript: str = "") -> dict[str, Any]:
    """Return a mock IELTS evaluation. Replace with real AI later."""
    band = round(random.uniform(5.0, 7.5), 1)  # noqa: S311
    cefr = "B2" if band >= 5.5 else "B1" if band >= 4.0 else "A2"
    return {
        "band_score": band,
        "cefr_level": cefr,
        "feedback": (
            f"📊 Your estimated band score: {band}/9.0 ({cefr})\n\n"
            "✅ Strengths:\n"
            "• Good vocabulary range\n"
            "• Generally clear communication\n\n"
            "📈 Areas to improve:\n"
            "• Work on complex sentence structures\n"
            "• Reduce filler words\n\n"
            "💡 Tip: Practice speaking for 2 minutes on one topic daily."
        ),
        "dimensions": {
            "pronunciation": round(random.uniform(5.0, 8.0), 1),  # noqa: S311
            "fluency": round(random.uniform(5.0, 8.0), 1),  # noqa: S311
            "grammar": round(random.uniform(5.0, 8.0), 1),  # noqa: S311
            "vocabulary": round(random.uniform(5.0, 8.0), 1),  # noqa: S311
            "coherence": round(random.uniform(5.0, 8.0), 1),  # noqa: S311
        },
    }


# ─── Timer Constants ────────────────────────────────────────────────────────

PREP_TIME_SECONDS = 60
PART2_RESPONSE_SECONDS = 120
PART3_RESPONSE_SECONDS = 45
TIMER_WARNING_SECONDS = 10


# ─── Onboarding Constants ───────────────────────────────────────────────────

BAND_OPTIONS = [
    ("5.0", "🟢 5.0 — Modest User"),
    ("5.5", "🟢 5.5 — Modest+ User"),
    ("6.0", "🟡 6.0 — Competent User"),
    ("6.5", "🟡 6.5 — Competent+ User"),
    ("7.0", "🟠 7.0 — Good User"),
    ("7.5", "🟠 7.5 — Good+ User"),
    ("8.0", "🔴 8.0 — Very Good User"),
    ("8.5", "🔴 8.5 — Very Good+ User"),
    ("9.0", "🏆 9.0 — Expert User"),
]

LEVEL_OPTIONS = [
    ("beginner", "🟢 Beginner (A2-B1)", "New to English or basic conversations"),
    ("intermediate", "🟡 Intermediate (B1-B2)", "Comfortable with everyday topics"),
    ("advanced", "🟠 Advanced (B2-C1)", "Good fluency, polishing for exam"),
    ("expert", "🔴 Expert (C1-C2)", "Near-native, aiming for top score"),
]

GOAL_OPTIONS = [
    ("pronunciation", "🗣 Pronunciation"),
    ("fluency", "🌊 Fluency"),
    ("grammar", "📝 Grammar"),
    ("vocabulary", "📚 Vocabulary"),
    ("coherence", "🧠 Coherence"),
    ("all", "🎯 All Dimensions"),
]

# ─── Streak Messages ───────────────────────────────────────────────────────

STREAK_MESSAGES = {
    1: "🔥 <b>Day 1 — Great start!</b>\n" "Every journey begins with a single step. You've taken yours!",
    2: "🔥 <b>2 days in a row!</b>\nYou're building momentum. Keep it going!",
    3: "🔥 <b>3-day streak!</b>\nThree days strong — you're forming a habit!",
    5: "🔥 <b>5-day streak!</b>\nFive days of consistent practice. You're on fire!",
    7: "🔥 <b>7-day streak!</b>\nA full week! That's dedication. Your speaking is improving!",
    10: "🔥 <b>10-day streak!</b>\nDouble digits! You're becoming unstoppable!",
    14: "🔥 <b>14-day streak!</b>\nTwo weeks straight! That's a serious commitment.",
    21: "🔥 <b>21-day streak!</b>\nThey say it takes 21 days to form a habit. You did it!",
    30: "🔥 <b>30-day streak!</b>\nA full month! You're a speaking machine!",
    50: "🔥 <b>50-day streak!</b>\nFifty days! You're in the top 1% of dedicated learners!",
    100: "🔥 <b>100-day streak!</b>\nONE HUNDRED DAYS! Legendary dedication! 🏆",
}


# ─── Application State ──────────────────────────────────────────────────────


class StreakData:
    """Tracks daily practice streak for a user."""

    def __init__(self) -> None:
        self.practice_dates: set[str] = set()  # set of "YYYY-MM-DD" strings
        self.current_streak: int = 0
        self.longest_streak: int = 0
        self.last_practice_date: str | None = None

    def record_practice(self, today: date | None = None) -> int:
        """Record a practice session. Returns the current streak."""
        today = today or date.today()

        # First, check if streak is still active (fixes stale current_streak issue)
        self.get_streak(today)

        today_str = today.isoformat()

        if today_str in self.practice_dates:
            # Already practiced today — streak unchanged
            return self.current_streak

        self.practice_dates.add(today_str)

        # Cap memory: keep only last 365 days
        if len(self.practice_dates) > 365:
            self.practice_dates = set(sorted(self.practice_dates)[-365:])

        # Check if yesterday was practiced (continues streak)
        yesterday = (today - timedelta(days=1)).isoformat()
        if self.last_practice_date == yesterday:
            self.current_streak += 1
        else:
            # Streak broken or first day
            self.current_streak = 1

        self.last_practice_date = today_str
        self.longest_streak = max(self.longest_streak, self.current_streak)
        return self.current_streak

    def get_streak(self, today: date | None = None) -> int:
        """Get current streak, checking if it's still active."""
        today = today or date.today()
        if self.last_practice_date is None:
            return 0

        last = date.fromisoformat(self.last_practice_date)
        days_since = (today - last).days

        # Streak broken if more than 1 day since last practice
        if days_since > 1:
            self.current_streak = 0
            return 0
        return self.current_streak

    def to_dict(self) -> dict[str, Any]:
        return {
            "practice_dates": sorted(self.practice_dates),
            "current_streak": self.current_streak,
            "longest_streak": self.longest_streak,
            "last_practice_date": self.last_practice_date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StreakData:
        s = cls()
        s.practice_dates = set(data.get("practice_dates", []))
        s.current_streak = data.get("current_streak", 0)
        s.longest_streak = data.get("longest_streak", 0)
        s.last_practice_date = data.get("last_practice_date")
        return s


class AppState:
    def __init__(self) -> None:
        self.telegram_client: Any = None
        self.startup_time: str | None = None
        self.active_sessions: dict[int, dict[str, Any]] = {}
        self.timer_tasks: dict[int, list[asyncio.Task[None]]] = {}
        self.onboarding: dict[int, dict[str, Any]] = {}
        self.streaks: dict[int, StreakData] = {}  # chat_id -> streak data


state = AppState()


# ─── Streak Helpers ────────────────────────────────────────────────────────


def _get_streak(chat_id: int) -> StreakData:
    if chat_id not in state.streaks:
        state.streaks[chat_id] = StreakData()
    return state.streaks[chat_id]


def _record_practice(chat_id: int) -> int:
    """Record practice and return current streak."""
    streak = _get_streak(chat_id)
    return streak.record_practice()


def _get_streak_message(streak: int) -> str:
    """Get motivational message for a streak count."""
    if streak == 0:
        return ""
    # Find the closest milestone message
    msg = STREAK_MESSAGES.get(streak, "")
    if not msg:
        # Find the most recent milestone
        for milestone in sorted(STREAK_MESSAGES.keys(), reverse=True):
            if streak >= milestone:
                msg = STREAK_MESSAGES[milestone]
                break
    return msg or f"🔥 <b>{streak}-day streak!</b>\nKeep up the amazing work!"


# ─── Lifecycle ──────────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    state.startup_time = datetime.now(UTC).isoformat()

    try:
        from libs.telegram_client import TelegramClient
        state.telegram_client = TelegramClient()
        logger.info("Telegram client initialized")
    except Exception as e:
        logger.error("Failed to initialize Telegram client: %s", e)
        state.telegram_client = None

    try:
        from libs.shared.redis import get_redis
        await get_redis()
        logger.info("Redis connected (caching enabled)")
    except Exception:
        logger.info("Redis not available — running without cache")

    logger.info("Bot service started (MVP mode)")
    yield
    for tasks in state.timer_tasks.values():
        for task in tasks:
            task.cancel()
    logger.info("Bot service shutting down")


# ─── FastAPI App ────────────────────────────────────────────────────────────

app = FastAPI(
    title="IELTS Speaking Coach — MVP",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Webhook Endpoint ───────────────────────────────────────────────────────


@app.post("/webhook")
async def webhook_handler(request: Request) -> dict[str, Any]:
    try:
        webhook_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if settings.TELEGRAM_WEBHOOK_SECRET and webhook_secret != settings.TELEGRAM_WEBHOOK_SECRET:
            return {"ok": False}

        update: dict[str, Any] = await request.json()

        if "message" in update:
            await handle_message(update["message"])
        elif "callback_query" in update:
            await handle_callback_query(update["callback_query"])
    except Exception as e:
        logger.error("Error processing update: %s", e)

    return {"ok": True}


# ─── Timer Helpers ──────────────────────────────────────────────────────────


def _cancel_timers(chat_id: int) -> None:
    tasks = state.timer_tasks.get(chat_id, [])
    for task in tasks:
        if not task.done():
            task.cancel()
    state.timer_tasks[chat_id] = []


def _track_timer(chat_id: int, task: asyncio.Task[None]) -> None:
    if chat_id not in state.timer_tasks:
        state.timer_tasks[chat_id] = []
    state.timer_tasks[chat_id] = [t for t in state.timer_tasks[chat_id] if not t.done()]
    state.timer_tasks[chat_id].append(task)


async def _timer_countdown(
    chat_id: int, client: Any, seconds: int, tick_message: str,
    final_message: str, question_text: str,
) -> None:
    try:
        remaining = seconds
        while remaining > 0:
            await asyncio.sleep(1)
            remaining -= 1
            if remaining == TIMER_WARNING_SECONDS:
                await client.send_message(
                    chat_id,
                    f"⏳ <b>10 seconds remaining!</b>\n⏱ {remaining}s left — wrap up your answer.",
                )
            elif remaining > 0 and remaining % 30 == 0:
                await client.send_message(chat_id, f"⏱ {remaining} seconds remaining...")
        await client.send_message(chat_id, f"⏰ <b>Time's up!</b>\n\n{final_message}")
    except asyncio.CancelledError:
        logger.debug("Timer cancelled for chat %d", chat_id)


async def _run_part2_timed(chat_id: int, client: Any, question: Any) -> None:
    try:
        await client.send_message(
            chat_id,
            "📋 <b>Part 2 — Long Turn (Timed)</b>\n\n"
            f"💬 <b>{_escape(question.text)}</b>\n{'━' * 30}\n\n"
            f"📌 <b>You should mention:</b>\n"
            + "\n".join(f"  • {_escape(p)}" for p in (question.cue_card_points or []))
            + f"\n\n⏱ <b>Preparation time: {PREP_TIME_SECONDS} seconds</b>\n"
            "📝 Make notes, plan your answer, think about structure.\n\n"
            "🎤 <i>I'll tell you when prep time is over!</i>",
        )
        await asyncio.sleep(PREP_TIME_SECONDS)
        await client.send_message(
            chat_id,
            "🔔 <b>Prep time is over!</b>\n\n"
            "🎤 <b>Now record your answer!</b>\n"
            f"⏱ You have {PART2_RESPONSE_SECONDS // 60} minutes to speak.\n\n"
            "<i>Send your voice message now.</i>",
        )
        task = asyncio.create_task(
            _timer_countdown(chat_id, client, PART2_RESPONSE_SECONDS, "Part 2",
                             "Your 2-minute speaking time is over! 💡 Compare your timed answer with a relaxed one!",
                             question.text)
        )
        _track_timer(chat_id, task)
    except asyncio.CancelledError:
        logger.debug("Part 2 timer cancelled for chat %d", chat_id)


async def _run_part3_timed(chat_id: int, client: Any, question: Any) -> None:
    try:
        await client.send_message(
            chat_id,
            "🤔 <b>Part 3 — Discussion (Timed)</b>\n\n"
            f"💬 <b>{_escape(question.text)}</b>\n{'━' * 30}\n\n"
            f"⏱ <b>Response time: {PART3_RESPONSE_SECONDS} seconds</b>\n"
            "🧠 Give a detailed, opinion-based response with examples.\n\n"
            "🎤 <i>Send your voice message now!</i>",
        )
        task = asyncio.create_task(
            _timer_countdown(chat_id, client, PART3_RESPONSE_SECONDS, "Part 3",
                             "Your 45-second response time is over! 💡 Try to be concise and structured.",
                             question.text)
        )
        _track_timer(chat_id, task)
    except asyncio.CancelledError:
        logger.debug("Part 3 timer cancelled for chat %d", chat_id)


async def _run_full_timed_test(chat_id: int, client: Any, question: Any) -> None:
    try:
        await client.send_message(
            chat_id,
            "🎯 <b>Full IELTS Timed Test</b>\n\n"
            "📋 <b>Starting Part 2 — Long Turn</b>\n"
            "You'll get the cue card, then prep time, then speaking time.\n"
            "After Part 2, you'll get a Part 3 follow-up.\n\n"
            "⏱ <b>Starting in 3 seconds...</b>",
        )
        await asyncio.sleep(3)
        await _run_part2_timed(chat_id, client, question)
        await asyncio.sleep(PART2_RESPONSE_SECONDS + 5)
        bank = get_question_bank()
        follow_up = bank.get_follow_up(chat_id, question.question_id)
        if follow_up:
            state.active_sessions[chat_id] = {
                "question": follow_up, "part": 3, "topic": follow_up.topic,
                "last_answered_id": None, "timed_mode": True,
            }
            await _run_part3_timed(chat_id, client, follow_up)
    except asyncio.CancelledError:
        logger.debug("Full timed test cancelled for chat %d", chat_id)


# ─── Onboarding Flow ────────────────────────────────────────────────────────


def _get_onboarding(chat_id: int) -> dict[str, Any] | None:
    return state.onboarding.get(chat_id)


def _set_onboarding(chat_id: int, data: dict[str, Any]) -> None:
    state.onboarding[chat_id] = data


def _complete_onboarding(chat_id: int) -> dict[str, Any]:
    data = state.onboarding.pop(chat_id, {})
    session = state.active_sessions.get(chat_id, {})
    session["onboarding"] = data
    state.active_sessions[chat_id] = session
    return data


async def _start_onboarding(client: Any, chat_id: int, first_name: str) -> None:
    _set_onboarding(chat_id, {"step": "welcome", "data": {}, "first_name": first_name})
    await client.send_message(
        chat_id,
        f"👋 <b>Welcome to IELTS Speaking Coach, {html.escape(first_name)}!</b>\n\n"
        "I'll help you prepare for the IELTS Speaking test with personalized practice.\n\n"
        "Let's set up your profile in 3 quick steps:\n\n"
        "🎯 What's your target band score?\n"
        "📊 What's your current English level?\n"
        "🎯 What do you want to focus on?\n\n"
        "This takes about 10 seconds. Let's go! 🚀",
        reply_markup={"inline_keyboard": [[{"text": "🚀 Let's Go!", "callback_data": "onboard:target"}]]},
    )


async def _onboard_target(chat_id: int, client: Any) -> None:
    _set_onboarding(chat_id, {"step": "target", "data": {}, "first_name": _get_onboarding(chat_id).get("first_name", "there")})
    keyboard = [[{"text": label, "callback_data": f"onboard:set_target:{value}"}] for value, label in BAND_OPTIONS]
    keyboard.append([{"text": "🤷 Not sure yet", "callback_data": "onboard:set_target:6.5"}])
    await client.send_message(
        chat_id,
        "🎯 <b>Step 1: Target Band Score</b>\n\n"
        "What score are you aiming for on IELTS Speaking?\n\n"
        "The IELTS band scale goes from 0 to 9:",
        reply_markup={"inline_keyboard": keyboard},
    )


async def _onboard_level(chat_id: int, client: Any) -> None:
    onboard = _get_onboarding(chat_id)
    _set_onboarding(chat_id, {"step": "level", "data": onboard["data"], "first_name": onboard.get("first_name", "there")})
    keyboard = [[{"text": f"{label}\n    {desc}", "callback_data": f"onboard:set_level:{value}"}] for value, label, desc in LEVEL_OPTIONS]
    await client.send_message(
        chat_id,
        "📊 <b>Step 2: Current Level</b>\n\n"
        "How would you describe your current English speaking ability?",
        reply_markup={"inline_keyboard": keyboard},
    )


async def _onboard_goals(chat_id: int, client: Any) -> None:
    onboard = _get_onboarding(chat_id)
    _set_onboarding(chat_id, {"step": "goals", "data": onboard["data"], "first_name": onboard.get("first_name", "there")})
    keyboard = [[{"text": label, "callback_data": f"onboard:set_goal:{value}"}] for value, label in GOAL_OPTIONS]
    await client.send_message(
        chat_id,
        "🎯 <b>Step 3: Focus Area</b>\n\n"
        "What do you want to improve most?\n\n"
        "💡 <i>You can always change this later with /profile</i>",
        reply_markup={"inline_keyboard": keyboard},
    )


async def _finish_onboarding(chat_id: int, client: Any) -> None:
    onboard = _get_onboarding(chat_id)
    first_name = onboard.get("first_name", "there") if onboard else "there"
    data = _complete_onboarding(chat_id)
    target = data.get("target", "6.5")
    level = data.get("level", "intermediate")
    goal = data.get("goal", "all")

    level_labels = {v: l.split(" — ")[0] for v, l, _ in LEVEL_OPTIONS}
    goal_labels = {v: l for v, l in GOAL_OPTIONS}

    if level == "beginner":
        tip = "💡 <b>Tip:</b> Start with Part 1 questions — they're short and personal. Build confidence before moving to Part 2."
    elif level == "intermediate":
        tip = "💡 <b>Tip:</b> Focus on using linking words (however, moreover, in addition) to boost your coherence score."
    elif level == "advanced":
        tip = "💡 <b>Tip:</b> Practice Part 3 to push beyond 7.0 — examiners look for abstract thinking and nuanced opinions."
    else:
        tip = "💡 <b>Tip:</b> At your level, focus on naturalness and idiomatic expressions. Avoid over-rehearsed answers."

    # Show streak info for new user
    streak = _get_streak(chat_id)
    streak_text = ""
    if streak.current_streak > 0:
        streak_text = f"\n🔥 Streak: {streak.current_streak} days"

    await client.send_message(
        chat_id,
        f"🎉 <b>Profile Complete!</b>\n\n"
        f"📊 <b>Your Profile:</b>\n"
        f"  🎯 Target: Band {target}\n"
        f"  📊 Level: {level_labels.get(level, level)}\n"
        f"  🎯 Focus: {goal_labels.get(goal, goal)}\n"
        f"{streak_text}\n\n"
        f"{tip}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"You're ready to start! Choose an option below:",
        reply_markup={
            "inline_keyboard": [
                [{"text": "🚀 Start Practice", "callback_data": "practice:start"}],
                [{"text": "⏱ Timed Practice", "callback_data": "practice:timed_menu"}],
                [{"text": "📋 Choose Topic", "callback_data": "practice:topic_menu"}],
                [{"text": "👤 View Profile", "callback_data": "profile:view"}],
            ]
        },
    )


# ─── Message Handlers ───────────────────────────────────────────────────────


async def handle_message(message: dict[str, Any]) -> None:
    chat_id = message["chat"]["id"]
    text = message.get("text", "")
    client = state.telegram_client

    if not client:
        logger.error("Telegram client not initialized")
        return

    if text.startswith("/"):
        await handle_command(text, chat_id, client, message)
    elif "voice" in message:
        await handle_voice(message, chat_id, client)
    elif text.strip():
        await handle_text(text, chat_id, client)
    else:
        await client.send_message(chat_id, "👋 Send a voice message or type /start to begin!")


async def handle_command(
    text: str, chat_id: int, client: Any, message: dict[str, Any]
) -> None:
    command = text.split()[0].lower()
    user = message.get("from", {})
    first_name = user.get("first_name", "there")

    if command == "/start":
        onboard = _get_onboarding(chat_id)
        session = state.active_sessions.get(chat_id, {})
        has_profile = "onboarding" in session
        if onboard or not has_profile:
            await _start_onboarding(client, chat_id, first_name)
        else:
            await send_main_menu(client, chat_id, first_name)
    elif command == "/help":
        await client.send_message(
            chat_id,
            "❓ <b>Help</b>\n\n"
            "🎙 <b>Send a voice message</b> — I'll evaluate your speaking\n\n"
            "🎯 <b>IELTS Flow:</b>\n"
            "After Part 1 or Part 2 answers, I'll suggest a deeper Part 3 discussion "
            "question on the same topic — just like the real exam!\n\n"
            "⏱ <b>Timed Mode:</b>\n"
            "Part 2: 60s prep + 2min speaking\n"
            "Part 3: 45s speaking\n\n"
            "Commands:\n"
            "/start — Main menu\n"
            "/help — This message\n"
            "/practice — Choose a topic & get a question\n"
            "/timed — Start timed practice (Part 2 or 3)\n"
            "/next — Get a new question\n"
            "/topics — Browse all topics\n"
            "/stats — Your practice stats\n"
            "/streak — Your practice streak\n"
            "/profile — View your profile\n"
            "/mock — Get a mock evaluation",
        )
    elif command == "/practice":
        await send_practice_menu(client, chat_id)
    elif command == "/timed":
        await send_timed_menu(client, chat_id)
    elif command == "/next":
        await send_next_question(client, chat_id)
    elif command == "/topics":
        await send_topics_list(client, chat_id)
    elif command == "/stats":
        await send_stats(client, chat_id)
    elif command == "/streak":
        await send_streak(client, chat_id)
    elif command == "/profile":
        await send_profile(client, chat_id)
    elif command == "/mock":
        result = mock_ai_evaluation()
        await client.send_message(chat_id, result["feedback"])
    else:
        await client.send_message(chat_id, f"Unknown command: {command}\nTry /help")


# ─── Main Menu & Practice Flow ──────────────────────────────────────────────


async def send_main_menu(client: Any, chat_id: int, first_name: str) -> None:
    session = state.active_sessions.get(chat_id, {})
    profile = session.get("onboarding", {})
    target = profile.get("target", "")
    level = profile.get("level", "")

    greeting = f"🎯 <b>Welcome back, {html.escape(first_name)}!</b>"
    if target:
        greeting += f"\n\n📊 Target: Band {target} • Level: {level.title()}"

    # Show streak in main menu
    streak = _get_streak(chat_id)
    streak_count = streak.get_streak()
    if streak_count > 0:
        greeting += f"\n🔥 Streak: {streak_count} day{'s' if streak_count != 1 else ''}"

    await client.send_message(
        chat_id,
        f"{greeting}\n\n"
        "I'm your IELTS Speaking Coach. Here's how it works:\n\n"
        "1️⃣ I ask you a question\n"
        "2️⃣ You reply with a voice message\n"
        "3️⃣ I give you instant feedback & band score\n\n"
        "Choose an option below to get started! 🎙",
        reply_markup={
            "inline_keyboard": [
                [{"text": "🚀 Start Practice", "callback_data": "practice:start"}],
                [{"text": "⏱ Timed Practice", "callback_data": "practice:timed_menu"}],
                [{"text": "📋 Choose Topic", "callback_data": "practice:topic_menu"}],
                [{"text": "🎯 Pick Part (1/2/3)", "callback_data": "practice:part_menu"}],
                [{"text": "👤 Profile", "callback_data": "profile:view"}],
                [{"text": "ℹ️ Help", "callback_data": "open_help"}],
            ]
        },
    )


async def send_practice_menu(client: Any, chat_id: int) -> None:
    _cancel_timers(chat_id)
    bank = get_question_bank()
    question = bank.get_random_question(chat_id)
    if question is None:
        await client.send_message(chat_id, "No questions available. Try again later.")
        return
    state.active_sessions[chat_id] = {
        "question": question, "part": None, "topic": None,
        "last_answered_id": None, "timed_mode": False,
    }
    await send_question_card(client, chat_id, question)


async def send_next_question(client: Any, chat_id: int) -> None:
    _cancel_timers(chat_id)
    bank = get_question_bank()
    session = state.active_sessions.get(chat_id, {})
    part = session.get("part")
    topic = session.get("topic")
    question = bank.get_random_question(chat_id, part=part, topic=topic)
    if question is None:
        await client.send_message(chat_id, "No more questions available for this filter. Try a different topic or part!")
        return
    state.active_sessions[chat_id] = {
        "question": question, "part": part, "topic": topic,
        "last_answered_id": None, "timed_mode": False,
    }
    await send_question_card(client, chat_id, question)


def _escape(text: str) -> str:
    return html.escape(text)


async def send_question_card(client: Any, chat_id: int, question: Any) -> None:
    _cancel_timers(chat_id)
    part_emoji = {1: "🗣", 2: "📋", 3: "🤔"}
    part_name = {1: "Part 1 — Interview", 2: "Part 2 — Long Turn", 3: "Part 3 — Discussion"}
    diff_badge = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}

    header = (
        f"{part_emoji.get(question.part, '🎤')} <b>{part_name.get(question.part, 'Speaking')}</b>\n"
        f"Topic: {_escape(question.topic.title())}  •  "
        f"Difficulty: {diff_badge.get(question.difficulty, '')} {_escape(question.difficulty.title())}\n"
        f"{'━' * 30}"
    )
    body = f"\n💬 <b>{_escape(question.text)}</b>"
    if question.cue_card_points:
        points = "\n".join(f"  • {_escape(p)}" for p in question.cue_card_points)
        body += f"\n\n📌 <b>You should mention:</b>\n{points}"
    if question.part == 1:
        body += "\n\n⏱ Aim for 30-60 seconds."
    elif question.part == 2:
        body += "\n\n⏱ You have 1 minute to prepare, then speak for 1-2 minutes."
    else:
        body += "\n\n⏱ Give a detailed answer with examples, 45-90 seconds."
    footer = "\n\n🎤 <i>Record your answer as a voice message!</i>"

    await client.send_message(
        chat_id,
        f"{header}\n{body}{footer}",
        reply_markup={
            "inline_keyboard": [
                [{"text": "⏭ Next Question", "callback_data": "practice:next"},
                 {"text": "🔄 New Topic", "callback_data": "practice:topic_menu"}],
                [{"text": "🎯 Change Part", "callback_data": "practice:part_menu"},
                 {"text": "📊 My Stats", "callback_data": "practice:stats"}],
            ]
        },
    )


async def send_topics_list(client: Any, chat_id: int) -> None:
    bank = get_question_bank()
    topics = bank.get_topics()
    if not topics:
        await client.send_message(chat_id, "No topics available.")
        return
    keyboard = [[{"text": f"📚 {topic.title()}", "callback_data": f"practice:topic:{topic}"}] for topic in topics]
    await client.send_message(
        chat_id, "📚 <b>Available Topics</b>\n\nSelect a topic to practice:",
        reply_markup={"inline_keyboard": keyboard},
    )


async def send_part_menu(client: Any, chat_id: int) -> None:
    bank = get_question_bank()
    stats = bank.get_stats(chat_id)
    await client.send_message(
        chat_id, "🎯 <b>IELTS Speaking Parts</b>\n\nChoose which part to practice:",
        reply_markup={
            "inline_keyboard": [
                [{"text": f"🗣 Part 1 — Interview ({stats['by_part'][1]} questions)", "callback_data": "practice:part:1"}],
                [{"text": f"📋 Part 2 — Long Turn ({stats['by_part'][2]} questions)", "callback_data": "practice:part:2"}],
                [{"text": f"🤔 Part 3 — Discussion ({stats['by_part'][3]} questions)", "callback_data": "practice:part:3"}],
                [{"text": "🎯 All Parts", "callback_data": "practice:part:all"}],
            ]
        },
    )


async def send_stats(client: Any, chat_id: int) -> None:
    bank = get_question_bank()
    stats = bank.get_stats(chat_id)
    streak = _get_streak(chat_id)
    streak_count = streak.get_streak()

    streak_text = f"\n🔥 Current streak: {streak_count} day{'s' if streak_count != 1 else ''}" if streak_count > 0 else ""
    longest_text = f"\n🏆 Longest streak: {streak.longest_streak} days" if streak.longest_streak > 0 else ""

    await client.send_message(
        chat_id,
        f"📊 <b>Your Practice Stats</b>\n\n"
        f"Total questions in bank: {stats['total_questions']}\n"
        f"  Part 1: {stats['by_part'][1]}\n"
        f"  Part 2: {stats['by_part'][2]}\n"
        f"  Part 3: {stats['by_part'][3]}\n\n"
        f"Questions you've seen: {stats['used_by_user']}\n"
        f"Remaining new questions: {stats['remaining']}"
        f"{streak_text}{longest_text}",
    )


# ─── Streak Command ────────────────────────────────────────────────────────


async def send_streak(client: Any, chat_id: int) -> None:
    streak = _get_streak(chat_id)
    streak_count = streak.get_streak()

    if streak_count == 0:
        await client.send_message(
            chat_id,
            "🔥 <b>Practice Streak</b>\n\n"
            "No active streak yet.\n\n"
            "💡 <b>How it works:</b>\n"
            "Practice every day to build your streak!\n"
            "Send a voice message to answer a question and your streak starts.\n\n"
            "🎯 <b>Goal:</b> Practice for 7 days in a row!\n\n"
            "Send a voice message now to start your streak! 🚀",
        )
        return

    streak_msg = _get_streak_message(streak_count)
    days_until_milestone = 0
    for milestone in sorted(STREAK_MESSAGES.keys()):
        if milestone > streak_count:
            days_until_milestone = milestone - streak_count
            break

    milestone_text = ""
    if days_until_milestone > 0 and days_until_milestone <= 10:
        milestone_text = f"\n\n🎯 <b>{days_until_milestone} more day{'s' if days_until_milestone != 1 else ''}</b> to reach the next milestone!"

    total_days = len(streak.practice_dates)

    await client.send_message(
        chat_id,
        f"🔥 <b>Practice Streak</b>\n\n"
        f"{streak_msg}\n\n"
        f"📊 <b>Stats:</b>\n"
        f"  🔥 Current: {streak_count} day{'s' if streak_count != 1 else ''}\n"
        f"  🏆 Longest: {streak.longest_streak} days\n"
        f"  📅 Total days practiced: {total_days}"
        f"{milestone_text}\n\n"
        f"💡 <b>Keep practicing daily to maintain your streak!</b>",
    )


# ─── Profile ────────────────────────────────────────────────────────────────


async def send_profile(client: Any, chat_id: int) -> None:
    session = state.active_sessions.get(chat_id, {})
    profile = session.get("onboarding", {})
    streak = _get_streak(chat_id)
    streak_count = streak.get_streak()

    if not profile:
        await client.send_message(
            chat_id,
            "👤 <b>Your Profile</b>\n\n"
            "No profile set up yet!\n"
            "Type /start to set up your profile.",
        )
        return

    target = profile.get("target", "Not set")
    level = profile.get("level", "Not set").title()
    goal = profile.get("goal", "all").title()

    streak_text = f"\n🔥 Streak: {streak_count} day{'s' if streak_count != 1 else ''}" if streak_count > 0 else ""

    await client.send_message(
        chat_id,
        f"👤 <b>Your Profile</b>\n\n"
        f"🎯 Target Band: {target}\n"
        f"📊 Current Level: {level}\n"
        f"🎯 Focus Area: {goal}"
        f"{streak_text}\n\n"
        "💡 <i>To update, type /start to redo onboarding.</i>",
        reply_markup={
            "inline_keyboard": [
                [{"text": "✏️ Update Profile", "callback_data": "onboard:restart"}],
                [{"text": "🚀 Start Practice", "callback_data": "practice:start"}],
            ]
        },
    )


# ─── Timed Practice Mode ───────────────────────────────────────────────────


async def send_timed_menu(client: Any, chat_id: int) -> None:
    _cancel_timers(chat_id)
    await client.send_message(
        chat_id,
        "⏱ <b>Timed Practice Mode</b>\n\n"
        "Practice under real exam conditions:\n\n"
        "📋 <b>Part 2 — Long Turn</b>\n"
        f"• {PREP_TIME_SECONDS}s preparation time\n"
        f"• {PART2_RESPONSE_SECONDS // 60} minutes speaking time\n\n"
        "🤔 <b>Part 3 — Discussion</b>\n"
        f"• {PART3_RESPONSE_SECONDS}s response time\n"
        "• Detailed opinion-based answers\n\n"
        "⏱ <b>Timer starts immediately!</b>\n"
        "Send voice messages during the speaking phase.",
        reply_markup={
            "inline_keyboard": [
                [{"text": "📋 Part 2 — Timed (2min)", "callback_data": "timed:part2"}],
                [{"text": "🤔 Part 3 — Timed (45s)", "callback_data": "timed:part3"}],
                [{"text": "🎯 Both Parts (Full Test)", "callback_data": "timed:full"}],
                [{"text": "← Back to Menu", "callback_data": "timed:back"}],
            ]
        },
    )


async def start_timed_practice(
    client: Any, chat_id: int, part: int, topic: str | None = None
) -> None:
    _cancel_timers(chat_id)
    bank = get_question_bank()
    question = bank.get_random_question(chat_id, part=part, topic=topic)
    if question is None:
        await client.send_message(chat_id, "No questions available for this part.")
        return
    state.active_sessions[chat_id] = {
        "question": question, "part": part, "topic": question.topic,
        "last_answered_id": None, "timed_mode": True,
    }
    if part == 2:
        task = asyncio.create_task(_run_part2_timed(chat_id, client, question))
        _track_timer(chat_id, task)
    elif part == 3:
        task = asyncio.create_task(_run_part3_timed(chat_id, client, question))
        _track_timer(chat_id, task)
    elif part == 0:
        task = asyncio.create_task(_run_full_timed_test(chat_id, client, question))
        _track_timer(chat_id, task)


# ─── Voice & Text Handlers ──────────────────────────────────────────────────


async def handle_voice(
    message: dict[str, Any], chat_id: int, client: Any
) -> None:
    voice = message.get("voice", {})
    duration = voice.get("duration", 0)
    file_id = voice.get("file_id", "")

    await client.send_typing(chat_id)
    _cancel_timers(chat_id)

    if duration < 2:
        await client.send_message(chat_id, "⚠️ That was too short! Please record at least 3-4 sentences.")
        return

    # Record practice for streak tracking
    streak_count = _record_practice(chat_id)

    # ── Step 1: Transcribe voice message (best-effort) ─────────────────
    # Transcription is additive — if it fails, we log and skip the transcript
    # but ALWAYS proceed to evaluation. The core functionality is the band score.
    transcript: str | None = None
    if file_id:
        transcript = await download_and_transcribe(
            chat_id=chat_id,
            file_id=file_id,
            telegram_client=client,
        )
        if transcript is not None:
            await client.send_message(chat_id, "⏳ Transcribing your answer...")
            await client.send_message(chat_id, format_transcript_message(transcript))
        else:
            logger.info("Transcription skipped or failed for chat %d — proceeding to evaluation", chat_id)
    else:
        logger.warning("No file_id in voice message for chat %d — skipping transcription", chat_id)

    # ── Step 2: Run evaluation (mock for MVP) ───────────────────────────
    session = state.active_sessions.get(chat_id)
    question = session.get("question") if session else None

    if question:
        await client.send_message(
            chat_id,
            f"✅ Got your answer to:\n💬 <i>\"{_escape(question.text)}\"</i>\n\n🔄 Analyzing your response...",
        )
    else:
        await client.send_message(chat_id, "🔄 Analyzing your response...")

    result = mock_ai_evaluation()
    response = result["feedback"]
    if question:
        response += f"\n\n{'━' * 30}\n📝 You answered: Part {question.part} — {_escape(question.topic.title())}"

    # Add streak message if applicable
    streak_msg = _get_streak_message(streak_count)
    if streak_msg:
        response += f"\n\n{streak_msg}"

    follow_up_keyboard = None
    if question and question.part in (1, 2):
        bank = get_question_bank()
        if bank.has_follow_ups(question.question_id):
            response += (
                f"\n\n🤔 <b>Ready to go deeper?</b>\n"
                f"Now let's discuss broader ideas about {_escape(question.topic.title())}."
            )
            follow_up_keyboard = {
                "inline_keyboard": [
                    [{"text": "🤔 Discuss Deeper (Part 3)", "callback_data": f"practice:follow_up:{question.question_id}"}],
                    [{"text": "⏭ Next Question", "callback_data": "practice:next"}],
                ]
            }
        else:
            response += "\n\n💡 Try /next for another question!"
    else:
        response += "\n\n💡 Try /next for another question!"

    if session:
        session["last_answered_id"] = question.question_id if question else None

    if follow_up_keyboard:
        await client.send_message(chat_id, response, reply_markup=follow_up_keyboard)
    else:
        await client.send_message(chat_id, response)


async def handle_text(text: str, chat_id: int, client: Any) -> None:
    await client.send_message(
        chat_id,
        "🎤 I need to hear your voice!\n\n"
        "Please record a voice message for me to evaluate your speaking.\n\n"
        "Or type /practice to get a question first!",
    )


# ─── Callback Query Handler ─────────────────────────────────────────────────


async def handle_callback_query(callback_query: dict[str, Any]) -> None:
    query_id = callback_query["id"]
    chat_id = callback_query["message"]["chat"]["id"]
    data = callback_query.get("data", "")
    client = state.telegram_client

    if not client:
        return

    await client.answer_callback_query(query_id)

    # ── Onboarding callbacks ────────────────────────────────────────────
    if data == "onboard:target":
        await _onboard_target(chat_id, client)
    elif data.startswith("onboard:set_target:"):
        target = data.split(":", 2)[2]
        onboard = _get_onboarding(chat_id)
        if onboard:
            onboard["data"]["target"] = target
        await _onboard_level(chat_id, client)
    elif data.startswith("onboard:set_level:"):
        level = data.split(":", 2)[2]
        onboard = _get_onboarding(chat_id)
        if onboard:
            onboard["data"]["level"] = level
        await _onboard_goals(chat_id, client)
    elif data.startswith("onboard:set_goal:"):
        goal = data.split(":", 2)[2]
        onboard = _get_onboarding(chat_id)
        if onboard:
            onboard["data"]["goal"] = goal
        await _finish_onboarding(chat_id, client)
    elif data == "onboard:restart":
        first_name = "there"
        session = state.active_sessions.get(chat_id, {})
        profile = session.get("onboarding", {})
        if profile:
            first_name = profile.get("first_name", "there")
        await _start_onboarding(client, chat_id, first_name)

    # ── Profile callbacks ───────────────────────────────────────────────
    elif data == "profile:view":
        await send_profile(client, chat_id)

    # ── Help ────────────────────────────────────────────────────────────
    elif data == "open_help":
        await client.send_message(
            chat_id,
            "ℹ️ <b>How to use this bot:</b>\n\n"
            "1. Choose a topic or let me pick one\n"
            "2. I'll give you an IELTS question\n"
            "3. Record your answer as a voice message\n"
            "4. Get instant feedback!\n\n"
            "🎯 <b>IELTS Flow:</b>\n"
            "After a Part 1 or Part 2 answer, I'll suggest a deeper "
            "Part 3 discussion question on the same topic.\n\n"
            "⏱ <b>Timed Mode:</b>\n"
            "Practice under real exam conditions.\n\n"
            "🔥 <b>Streaks:</b>\n"
            "Practice daily to build your streak!\n\n"
            "Commands:\n"
            "/practice — Get a random question\n"
            "/timed — Timed practice\n"
            "/next — Next question\n"
            "/topics — Browse topics\n"
            "/streak — Your practice streak\n"
            "/profile — View your profile\n"
            "/stats — Your progress",
        )

    # ── Practice callbacks ──────────────────────────────────────────────
    elif data == "practice:start":
        await send_practice_menu(client, chat_id)
    elif data == "practice:next":
        await send_next_question(client, chat_id)
    elif data == "practice:topic_menu":
        await send_topics_list(client, chat_id)
    elif data == "practice:part_menu":
        await send_part_menu(client, chat_id)
    elif data == "practice:stats":
        await send_stats(client, chat_id)
    elif data == "practice:timed_menu":
        await send_timed_menu(client, chat_id)

    # ── Timed callbacks ─────────────────────────────────────────────────
    elif data == "timed:part2":
        await start_timed_practice(client, chat_id, part=2)
    elif data == "timed:part3":
        await start_timed_practice(client, chat_id, part=3)
    elif data == "timed:full":
        await start_timed_practice(client, chat_id, part=0)
    elif data == "timed:back":
        await send_main_menu(client, chat_id, "there")

    # ── Follow-up callbacks ─────────────────────────────────────────────
    elif data.startswith("practice:follow_up:"):
        from_question_id = data.split(":", 2)[2]
        bank = get_question_bank()
        follow_up = bank.get_follow_up(chat_id, from_question_id)
        if follow_up is None:
            await client.send_message(chat_id, "No more discussion questions for this topic. Try a new topic!")
            return
        state.active_sessions[chat_id] = {
            "question": follow_up, "part": 3, "topic": follow_up.topic,
            "last_answered_id": None, "timed_mode": False,
        }
        await send_follow_up_card(client, chat_id, follow_up)

    elif data.startswith("practice:topic:"):
        topic = data.split(":", 2)[2]
        bank = get_question_bank()
        question = bank.get_random_question(chat_id, topic=topic)
        if question is None:
            await client.send_message(chat_id, f"No questions found for topic: {topic}")
            return
        state.active_sessions[chat_id] = {
            "question": question, "part": None, "topic": topic,
            "last_answered_id": None, "timed_mode": False,
        }
        await send_question_card(client, chat_id, question)

    elif data.startswith("practice:part:"):
        part_str = data.split(":", 2)[2]
        if part_str == "all":
            part = None
        else:
            part = int(part_str)
        bank = get_question_bank()
        session = state.active_sessions.get(chat_id, {})
        topic = session.get("topic")
        question = bank.get_random_question(chat_id, part=part, topic=topic)
        if question is None:
            await client.send_message(chat_id, "No questions found for this part.")
            return
        state.active_sessions[chat_id] = {
            "question": question, "part": part, "topic": topic,
            "last_answered_id": None, "timed_mode": False,
        }
        await send_question_card(client, chat_id, question)

    else:
        await client.send_message(chat_id, "Option selected!")


async def send_follow_up_card(client: Any, chat_id: int, question: Any) -> None:
    diff_badge = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}
    header = (
        f"🤔 <b>Part 3 — Discussion</b>\n"
        f"Topic: {_escape(question.topic.title())}  •  "
        f"Difficulty: {diff_badge.get(question.difficulty, '')} {_escape(question.difficulty.title())}\n"
        f"{'━' * 30}"
    )
    body = (
        f"\n💬 <b>{_escape(question.text)}</b>"
        f"\n\n🧠 <i>This follows up on your earlier answer. Give a detailed, "
        f"opinion-based response with examples.</i>"
        f"\n\n⏱ Give a detailed answer with examples, 45-90 seconds."
    )
    footer = "\n\n🎤 <i>Record your answer as a voice message!</i>"
    await client.send_message(
        chat_id, f"{header}\n{body}{footer}",
        reply_markup={
            "inline_keyboard": [
                [{"text": "⏭ Next Discussion", "callback_data": "practice:next"},
                 {"text": "🔄 New Topic", "callback_data": "practice:topic_menu"}],
                [{"text": "🎯 Change Part", "callback_data": "practice:part_menu"},
                 {"text": "📊 My Stats", "callback_data": "practice:stats"}],
            ]
        },
    )


# ─── Health Check ───────────────────────────────────────────────────────────


@app.get("/health")
async def health_check() -> dict[str, Any]:
    return {
        "status": "healthy",
        "service": "ielts-speaking-coach-mvp",
        "version": settings.APP_VERSION,
        "startup_time": state.startup_time,
    }


@app.get("/ready")
async def readiness_check() -> dict[str, Any]:
    if not state.telegram_client:
        return {"status": "not_ready", "issues": ["Telegram client not initialized"]}
    return {"status": "ready", "service": "ielts-speaking-coach-mvp"}
