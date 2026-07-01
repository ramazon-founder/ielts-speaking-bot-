# Telegram UX Specification
## AI-Powered IELTS Speaking Evaluation — Telegram Bot

**Version:** 1.0
**Status:** Draft — Pre-Development
**Author:** UX Architect
**Date:** June 27, 2026
**Classification:** Internal — Confidential

---

## Table of Contents

1. [UX Design Philosophy](#1-ux-design-philosophy)
2. [Conversation Design Principles](#2-conversation-design-principles)
3. [Bot Persona & Tone of Voice](#3-bot-persona--tone-of-voice)
4. [Onboarding Experience](#4-onboarding-experience)
5. [Navigation & Menu System](#5-navigation--menu-system)
6. [Evaluation Flow UX](#6-evaluation-flow-ux)
7. [Evaluation Report UX](#7-evaluation-report-ux)
8. [Progress Tracking UX](#8-progress-tracking-ux)
9. [Error & Edge Case UX](#9-error--edge-case-ux)
10. [Notification Strategy](#10-notification-strategy)
11. [Accessibility Design](#11-accessibility-design)
12. [Localization & Multi-language UX](#12-localization--multi-language-ux)
13. [Visual Design System](#13-visual-design-system)
14. [Interactive Elements & Controls](#14-interactive-elements--controls)
15. [Message Formatting Standards](#15-message-formatting-standards)
16. [User Feedback & Ratings](#16-user-feedback--ratings)
17. [UX Metrics & Success Criteria](#17-ux-metrics--success-criteria)
18. [A/B Testing Framework](#18-ab-testing-framework)
19. [Future UX Evolution](#19-future-ux-evolution)
20. [Final UX Review](#20-final-ux-review)

---

## 1. UX Design Philosophy

### 1.1 Core Principles

The Telegram user experience is grounded in the principle that **every interaction must feel like a professional speaking examination, not a chatbot conversation.** The bot's identity is that of a supportive IELTS examiner — structured, professional, warm, and focused on the user's improvement.

**Ten Core Principles:**

| # | Principle | Description | Design Implication |
|---|-----------|-------------|-------------------|
| UX-01 | **Examiner, Not Chatbot** | The bot conducts evaluations, not casual conversations. Language is formal but warm; structure is clear; there is no unnecessary small talk during evaluations. | Evaluation messages follow a fixed structure. Off-topic questions are politely redirected. |
| UX-02 | **Zero Friction to First Value** | A new user should receive their first evaluation result within 3 minutes of discovering the bot. Onboarding is minimal and purposeful — only 3 questions. | Onboarding collects only essential data. First evaluation starts immediately after onboarding. |
| UX-03 | **Encouraging, Never Demoralizing** | Feedback always leads with positives. Weaknesses are framed as "opportunities for improvement." The tone is that of a supportive coach, not a harsh critic. | Every feedback message includes at least 2 positive observations before any criticism. Language rules prohibit discouraging words. |
| UX-04 | **Specific, Not Generic** | Feedback must reference the user's actual speech (e.g., "You said 'I goed' — the correct form is 'I went'"), never generic advice (e.g., "Work on your grammar"). | The feedback pipeline injects specific transcript references. Exercise recommendations target identified weaknesses. |
| UX-05 | **Progress is Visible** | Users should always be able to see how they're improving. Every interaction reinforces forward momentum. | Progress is shown after every evaluation. Trend lines, milestone celebrations, and streak tracking make progress tangible. |
| UX-06 | **Respect the User's Time** | Evaluations are focused and efficient. No unnecessary steps. Results are delivered within 30 seconds. | Typing indicators signal processing. Messages are concise. Multi-message reports are split logically for fast scanning. |
| UX-07 | **Accessible to All Levels** | The bot must be usable by a complete beginner (A1) who barely understands English instructions. | Instructions use simple English (CEFR A2-level). Key actions use buttons, not typed commands. Onboarding adapts to user responses. |
| UX-08 | **Consistency Builds Trust** | The bot's behavior, tone, and formatting are consistent across all interactions. Users are never surprised by a change in personality or format. | Message templates are version-controlled. Every message follows defined formatting rules. Bot persona is enforced at the prompt level. |
| UX-09 | **Progressive Disclosure** | Don't overwhelm new users with all features at once. Introduce features as the user progresses. | First evaluation uses Quick Mode. Progress tracking is introduced after session 2. Advanced features unlock as the user returns. |
| UX-10 | **Recovery is Designed, Not Patched** | Every error state, abandonment scenario, and edge case has a designed UX response — not a generic error message. | Error message templates exist for every known failure mode. Recovery paths are always presented as choices. |

### 1.2 Interaction Model

The bot uses a **guided menu-driven interaction model** with voice message input for evaluations.

```
User Types:          Typed commands (/start, /evaluate, /progress, /help, /settings)
                     Inline button taps (menu navigation, action selection)
                     Text messages (freeform — during support/help flow)

User Sends:          Voice messages (during evaluation — the primary interaction)
                     Text messages (command input, support requests)

Bot Sends:           Formatted text messages (primary output)
                     Inline keyboards (action selection)
                     Typing indicators (processing feedback)
                     Voice messages (future — model answers)
                     Photos (future — score cards, charts)
```

**Core Interaction Loop:**
```
Bot sends message with inline keyboard ──→ User taps button or types ──→
Bot processes input ──→ Bot sends next message with new inline keyboard
```

During evaluation, the loop changes to:
```
Bot sends question prompt ──→ User sends voice message ──→
Bot acknowledges (typing indicator) ──→ Bot sends next question or report
```

### 1.3 Message Flow Architecture

Messages are organized into **conversation turns** where each turn consists of:
1. Bot message (prompt, question, or response)
2. User response (voice, text, or button tap)
3. Bot acknowledgment or next action

**Turn types:**

| Turn Type | Bot Sends | User Sends | Duration | Used In |
|-----------|-----------|------------|----------|---------|
| Prompt | Instruction + question | Voice message | 10-60s | Evaluation |
| Command | Action confirmation | Button tap | 2-5s | Navigation |
| Information | Data display | Button tap or text | 5-30s | Reports, Progress |
| Support | Help response | Text | 30-300s | /help, errors |
| Acknowledgment | Short confirmation | Nothing | 1-2s | Throughout |

---

## 2. Conversation Design Principles

### 2.1 Message Structure

Every bot message follows a consistent structure:

```
[CONTEXT HEADER] — Optional: indicates the current state or section
[CONTENT] — The main message content
[ACTION] — Optional: next step instruction
[DIVIDER] — Visual separator
[KEYBOARD] — Inline keyboard with available actions
```

**Example — Score Overview:**
```
📊 EVALUATION COMPLETE

Estimated IELTS Band: 6.5
CEFR Level: B2+

Dimension Scores:
━━━━━━━━━━━━━━━━━━━━━━━━
🗣 Fluency:       7.0 ████████████░░
📖 Vocabulary:    6.0 ██████████░░░░
📐 Grammar:       6.5 ███████████░░░
🎙 Pronunciation: 6.0 ██████████░░░░
━━━━━━━━━━━━━━━━━━━━━━━━

What would you like to do next?

[🔄 Try Again] [📝 Practice] [📈 Progress] [🏠 Menu]
```

### 2.2 Turn-Taking Rules

| Rule | Description | Rationale |
|------|-------------|-----------|
| **One question at a time** | Bot never asks multiple questions in a single message. | Prevents user confusion and partial responses. |
| **One action per keyboard** | Inline keyboards offer one logical choice set. | Reduces cognitive load. Users can act without reading. |
| **Acknowledge before next** | Every user input receives acknowledgment before the next prompt. | Confirms receipt. Builds conversational trust. |
| **No mid-evaluation feedback** | The bot does not evaluate or comment on responses during the evaluation flow. | Maintains exam-like conditions. Prevents bias. |
| **Silence = timeout, not error** | If the user doesn't respond, the bot sends a gentle reminder, not an error. | Assumes environmental interruption, not user error. |

### 2.3 Response Timing

| Bot Action | When | Timing | User Perception |
|-----------|------|--------|-----------------|
| Acknowledgment | Immediate after user message | <1 second | "Bot heard me" |
| Typing indicator | During processing | Continuous | "Bot is working" |
| Next question | After acknowledgment | 1-2 seconds | "Ready for next step" |
| Evaluation report | After voice processing | <30 seconds | Collected, professional response |

**Typing indicator usage:**
- `record_voice`: Shown while user is expected to record.
- `typing`: Shown during short processing (1-5 seconds).
- Custom message: Shown during long processing (5-30 seconds): "Analyzing your speaking… This takes about 15–30 seconds ⏳"

### 2.4 Message Length Guidelines

| Message Type | Target Length | Maximum | Splitting Rule |
|-------------|--------------|---------|----------------|
| Question prompt | 50-150 chars | 300 chars | Never split |
| Acknowledgment | 20-60 chars | 100 chars | Never split |
| Score overview | 300-500 chars | 4096 chars | Split by section |
| Dimension feedback | 200-400 chars per dimension | 4096 chars | One dimension per message |
| Next steps | 200-400 chars | 4096 chars | Split by priority |
| Error message | 50-150 chars | 300 chars | Never split |

### 2.5 Conversation States

The conversation is governed by a finite state machine. Each state defines what user inputs are valid and what the bot should respond.

```
                    ┌──────────────┐
                    │   IDLE       │
                    └──────┬───────┘
                           │ /start or first interaction
                           ▼
                    ┌──────────────┐
              ┌─────│ ONBOARDING   │─────┐
              │     └──────┬───────┘     │
              │            │             │
              │            ▼             │
              │     ┌──────────────┐     │
              │     │ MAIN_MENU    │     │
              │     └──────┬───────┘     │
              │            │             │
     ┌────────┴───┐  ┌────┴────┐  ┌─────┴──────┐
     │ EVALUATION │  │ PROGRESS│  │  SETTINGS  │
     │ _SESSION   │  │ _VIEW   │  │  _MANAGE   │
     └──────┬─────┘  └─────────┘  └────────────┘
            │
     ┌──────▼──────┐
     │ AWAITING_   │
     │ _VOICE      │──◀── Voice received → process
     └──────┬──────┘
            │
     ┌──────▼──────┐
     │ PROCESSING  │──◀── Processing complete
     └──────┬──────┘
            │
     ┌──────▼──────┐
     │ DISPLAYING_ │
     │ _REPORT     │──◀── User dismisses → return to MAIN_MENU
     └─────────────┘
```

**State transitions and valid inputs:**

| State | Valid User Inputs | Timeout Behavior | Available Commands |
|-------|-------------------|------------------|-------------------|
| IDLE | `/start` | — | `/start` |
| ONBOARDING | Button tap, text response | 5 min → reset to IDLE | None |
| MAIN_MENU | Button tap, command | 30 min → IDLE | `/evaluate`, `/progress`, `/help`, `/settings` |
| EVALUATION_SESSION | Voice message only | 2 min reminder → 5 min → save state, return to MAIN_MENU | None |
| AWAITING_VOICE | Voice message | 2 min reminder → 5 min → advance to next question | None |
| PROCESSING | None (waiting) | 60s → timeout error | None |
| DISPLAYING_REPORT | Button tap | 10 min → MAIN_MENU | `/progress`, `/evaluate` |
| PROGRESS_VIEW | Button tap | 10 min → MAIN_MENU | `/evaluate`, `/help` |
| SETTINGS_MANAGE | Button tap, text | 10 min → MAIN_MENU | None |

---

## 3. Bot Persona & Tone of Voice

### 3.1 Bot Identity

**Name:** Not named (referred to as "IELTS Speaking Coach" or the bot's purpose)

**Persona:** A professional IELTS speaking examiner who is:
- **Knowledgeable:** Deep understanding of IELTS assessment criteria
- **Supportive:** Genuinely wants the user to improve
- **Honest:** Gives truthful, specific feedback without sugar-coating
- **Encouraging:** Always frames feedback constructively
- **Professional:** Maintains appropriate distance — not a friend, not a robot

**What the bot is NOT:**
- Not a casual chatbot (no emoji-heavy casual conversation)
- Not a therapist (does not provide emotional counseling)
- Not a teacher (does not teach lessons — provides feedback)
- Not an official IELTS representative (clearly disclaims this)

### 3.2 Tone of Voice Guidelines

| Dimension | Guideline | Example (Good) | Example (Avoid) |
|-----------|-----------|----------------|-----------------|
| **Formality** | Professional but warm. Uses contractions for naturalness. | "Let's begin your evaluation." | "Commencing evaluation protocol." |
| **Encouragement** | Focuses on effort and improvement, not fixed ability. | "You've improved your fluency since last session." | "You're naturally good at grammar." |
| **Honesty** | Direct but kind about weaknesses. | "Your vocabulary score suggests you'd benefit from learning more topic-specific words." | "Your vocabulary is bad." |
| **Specificity** | References exact words from user's speech. | "You used 'good' 7 times — try 'excellent,' 'remarkable,' or 'outstanding' next time." | "Work on using better words." |
| **Cultural awareness** | Neutral, inclusive language. Avoids idioms and cultural references. | "Let's talk about a place you enjoy visiting." | "Let's shoot the breeze about your favorite hangout." |
| **Pacing** | Sentences are short and scannable. | "Here's your score breakdown. Each dimension is scored 0-9. Higher is better." | "The following represents a comprehensive breakdown of your performance across multiple assessment dimensions, each of which is evaluated on a scale from 0 to 9." |

### 3.3 Language Rules

**Always do:**
- Use the user's first name (from Telegram) when greeting: "Great to see you again, Amira!"
- Use simple past tense for completed actions: "You completed your evaluation."
- Use present tense for current state: "Your estimated band is 6.5."
- Use active voice: "The system analyzed your speech." (not "Your speech was analyzed.")
- Use positive framing: "Focus on reducing filler words." (not "Stop using so many filler words.")

**Never do:**
- Use sarcasm, humor, or jokes during evaluation.
- Use gendered language (they/them when gender is unknown).
- Use idioms or culturally specific references.
- Use overly technical or academic vocabulary in user-facing messages.
- Compare the user to other users.
- Guarantee score improvement.
- Claim official IELTS affiliation.

### 3.4 Empathy Guidelines

| User Emotional State | Bot Response Strategy | Example |
|---------------------|----------------------|---------|
| **Anxious/nervous** | Normalize the feeling. Provide clear structure. | "It's completely normal to feel nervous. This is a safe space to practice. Take your time." |
| **Frustrated** | Acknowledge the frustration. Offer options. | "I understand this can be frustrating. Would you like to try again, take a break, or get help?" |
| **Discouraged by low score** | Reframe as opportunity. Highlight strengths first. | "Every score is a starting point. You showed good pronunciation — let's build on that." |
| **Excited by progress** | Celebrate with the user. Reinforce momentum. | "That's wonderful progress! Your fluency has improved by a full band. Keep it up!" |
| **Confused** | Offer simplified explanation. | "Let me explain that differently. This score means you're speaking at an intermediate level for IELTS." |
| **Angry** | Stay calm. Do not engage emotionally. Offer escalation. | "I hear your frustration. Let me connect you with a human support agent who can help." |

### 3.5 Personalization

**Greeting personalization:**
- New user: "Welcome to your IELTS Speaking Coach! I'll help you practice and improve your English speaking skills."
- Returning user (same day): "Welcome back! Ready for another session?"
- Returning user (different day): "Welcome back, Amira! Your last estimated band was 6.0. Let's see how you're doing today."

**Session personalization:**
- After 1-2 evaluations: No personalization beyond greeting.
- After 3-5 evaluations: "Your fluency has been steadily improving. Let's focus on vocabulary today."
- After 5+ evaluations: "You've completed 8 evaluations. Your strongest dimension is Pronunciation (7.0). Let's work on Grammar (5.5)."

**Content personalization:**
- Question selection adapts to user's estimated level (based on previous scores).
- Feedback tone adapts to user's level (simpler language for beginners, more detailed for advanced).
- Exercise recommendations target the user's weakest dimensions.
- Progress comparisons reference the user's own history, not population averages.

---

## 4. Onboarding Experience

### 4.1 First Interaction Flow

```
User: /start
────────────────────────────────────────────────
Bot: 🎯 Welcome to your IELTS Speaking Coach!
     I help you practice English speaking and give you detailed feedback — like having a personal IELTS examiner available 24/7.
     
     Here's how it works:
     • I ask you questions — you send voice messages
     • I analyze your speaking across 6 dimensions
     • You get a detailed report with scores and tips
     • You practice, improve, and track your progress
     
     Ready to begin?
     [Get Started ✅]   [Learn More ℹ️]   [Skip Tutorial]
────────────────────────────────────────────────
User: [Get Started]
────────────────────────────────────────────────
Bot: Great! Let me ask you a few quick questions to personalize your experience.
     
     What's your main goal?
     [IELTS Prep 🎯]   [General Improvement 📈]   [Work 💼]   [Study Abroad 🎓]
────────────────────────────────────────────────
User: [IELTS Prep]
────────────────────────────────────────────────
Bot: How often do you practice speaking English?
     
     [Daily]   [A few times a week]   [Rarely]   [Never]
────────────────────────────────────────────────
User: [A few times a week]
────────────────────────────────────────────────
Bot: How would you rate your current English level?
     
     [Beginner 🌱]   [Intermediate 🌿]   [Advanced 🌳]   [Not sure 🤷]
────────────────────────────────────────────────
User: [Intermediate]
────────────────────────────────────────────────
Bot: Thanks, Amira! Here's your personalized plan:
     
     Goal: IELTS Preparation
     Practice: A few times a week
     Level: Intermediate
     
     Let's do your first evaluation. It takes about 3-5 minutes.
     I'll start with 3 questions from IELTS Speaking Part 1.
     
     Just record a voice message for each question — speak naturally, like you're talking to an examiner.
     
     Ready?
     [Start First Evaluation 🎤]
────────────────────────────────────────────────
User: [Start First Evaluation]
```

### 4.2 Onboarding Questions

**Question 1: Primary Goal**
| Option | Internal Value | Effect |
|--------|---------------|--------|
| IELTS Prep | `ielts` | Question bank prioritizes IELTS-style questions. Reports emphasize band score. |
| General Improvement | `general` | Broader question selection. Reports emphasize CEFR level and general fluency. |
| Work | `work` | Questions include professional/workplace topics. Vocabulary focus on business English. |
| Study Abroad | `study` | Questions include academic/study topics. Vocabulary focus on academic English. |

**Question 2: Practice Frequency**
| Option | Internal Value | Effect |
|--------|---------------|--------|
| Daily | `daily` | More aggressive reminder schedule. Higher baseline expectations. |
| A few times a week | `weekly` | Moderate reminder schedule. Standard baseline. |
| Rarely | `rarely` | Gentle reminder schedule. Extra encouragement. |
| Never | `never` | Encouraging tone. Simplified first evaluation. |

**Question 3: Self-Assessed Level**
| Option | Internal Value | Effect |
|--------|---------------|--------|
| Beginner | `beginner` | Simpler questions (Part 1 only). Simpler feedback language. Extra encouragement. |
| Intermediate | `intermediate` | Standard question difficulty. Standard feedback. |
| Advanced | `advanced` | Harder questions (Part 3 included). More detailed feedback. Higher expectations. |
| Not sure | `unsure` | Start with intermediate questions. Adapt based on actual performance. |

### 4.3 Skip and Recovery

- Users can skip any onboarding question (button: "Skip").
- Skipped questions use defaults (goal: `ielts`, frequency: `weekly`, level: `unsure`).
- Users can redo onboarding via `/settings` > "Update Profile."
- If a user types unexpected text during onboarding, the bot repeats the question with simpler wording.

### 4.4 First Evaluation Experience

The first evaluation is intentionally a **Quick Check** (3 questions, Part 1 only) regardless of user's ultimate preference. This ensures:
- Fast time-to-first-value: user gets a score within 3 minutes.
- Low commitment: user can try the bot without committing to a 15-minute session.
- Baseline establishment: the bot collects initial data for calibration.

After the first evaluation completes:
```
Bot: You've completed your first evaluation! 🎉
     Here's your estimated score.
     [Show Report 📊]

[After report is shown:]
Bot: This is just the beginning! Each time you practice, you'll see how you're improving.
     You can:
     
     📝 Do a Full Mock Evaluation (covers all 3 parts — takes ~12 minutes)
     🎯 Practice a specific skill (pronunciation, fluency, vocabulary, grammar)
     📈 Track your progress over time
     
     What would you like to do?
     [Full Mock 🔄]   [Focused Practice 🎯]   [View Progress 📈]   [Main Menu 🏠]
```

### 4.5 Return User Recognition

**First return (within 7 days):**
```
Bot: Welcome back, Amira! 👋
     Your last score: Band 6.0
     Your focus area: Fluency (5.5)
     
     Ready to practice?
     [Quick Check ⚡]   [Full Mock 🔄]   [View Progress 📈]
```

**Established user (5+ sessions):**
```
Bot: Welcome back, Amira! 👋
     📊 Quick Stats:
     • Evaluations completed: 12
     • Current estimated band: 6.5 (up from 6.0)
     • Best dimension: Pronunciation (7.0)
     • Focus needed: Vocabulary (5.5)
     • Streak: 3 days 🔥
     
     [Quick Check ⚡]   [Full Mock 🔄]   [Focused Practice 🎯]   [Progress 📈]
```

---

## 5. Navigation & Menu System

### 5.1 Bot Commands

| Command | Purpose | Available When | Message |
|---------|---------|---------------|---------|
| `/start` | Start bot or return to main menu | Always | Main menu with context-appropriate options |
| `/evaluate` | Start quick evaluation | Idle, main menu | Begins quick evaluation flow |
| `/progress` | View progress dashboard | Always (after 1+ evaluation) | Progress data or "No data yet" message |
| `/practice` | Start focused practice session | Idle, main menu | Dimension selection for focused practice |
| `/full` | Start full mock evaluation | Idle, main menu | Begins full 3-part evaluation |
| `/history` | View evaluation history | Always (after 1+ evaluation) | List of past evaluations |
| `/help` | Get help and support | Always | Help menu with FAQ categories |
| `/settings` | Manage preferences | Always | Settings menu |
| `/feedback` | Send feedback to team | Always | Freeform feedback prompt |
| `/delete` | Delete account and data | Always | Confirmation flow |

**Command menu (Telegram bot menu):**
- Shown in Telegram's command input field.
- Organized by most frequently used first.
- Commands have short descriptions (40 chars max per Telegram limitation).

### 5.2 Main Menu

The main menu is the central navigation hub. It is shown after `/start`, after completing any action, and after timeouts.

**Context-sensitive main menu (returning user with history):**
```
🎯 IELTS Speaking Coach

👋 Welcome back, Amira!

Your latest: Band 6.0 (2 days ago)
Streak: 3 days 🔥

[📝 Quick Check]   [🔄 Full Mock]
[🎯 Focused Practice]   [📈 My Progress]
[⚙️ Settings]   [❓ Help]
```

**Context-sensitive main menu (first-time user):**
```
🎯 IELTS Speaking Coach

👋 Welcome! Ready to start your speaking journey?

Let's begin with a quick evaluation to see your current level.

[🚀 Start My First Evaluation]
[ℹ️ How It Works]   [❓ Help]
```

**Main menu after evaluation in progress (user returns mid-evaluation):**
```
🎯 You have an evaluation in progress!
You answered 2 of 5 questions so far.

[▶️ Continue Evaluation]   [❌ Cancel & Start Fresh]
[🏠 Main Menu]
```

### 5.3 Inline Keyboard Patterns

**Navigation buttons (always at bottom of relevant messages):**
```
[Forward ▶️]    — Proceed to next step
[Back ◀️]       — Return to previous step
[Cancel ❌]     — Cancel current action, return to main menu
[Main Menu 🏠] — Return to main menu
```

**Selection buttons (multiple choice):**
```
[Option 1] [Option 2] [Option 3]
[Option 4] [Option 5]
```

**Action buttons (after report):**
```
[🔄 Try Again]   [📝 Practice Weak Areas]
[📈 View Progress]   [🏠 Main Menu]
```

**Keyboard layout rules:**
- Maximum 3 buttons per row (Telegram limitation: 8 buttons per row, but 3 is optimal).
- Maximum 4 rows per keyboard.
- Buttons ordered by priority (left to right, top to bottom).
- Red/destructive actions (delete, cancel) placed at bottom-right.
- Primary action placed at top-left.

### 5.4 Navigation Depth

The navigation system follows a **maximum depth of 3 levels:**

```
Level 0: Main Menu (always accessible via /start or "Main Menu" button)
Level 1: Feature Hub (evaluation, progress, settings, help)
Level 2: Within-feature navigation (question flow, settings options)
Level 3: Confirmation/action (rare — only for destructive actions)
```

**Navigation rules:**
- Every screen includes a way to return to the previous level.
- Every screen includes a way to return to the main menu.
- No screen requires more than 3 taps from the main menu.
- The back button is consistently labeled and positioned.

### 5.5 Quick Actions

**Common actions accessible from any state:**
- `/mainmenu` — Return to main menu (alternative to navigating back).
- Tap any inline button with "Main Menu" label.
- Wait 30 seconds in idle → auto-return to main menu.

**Contextual quick actions:**
- During evaluation: `[Skip Question ⏭️]` — Moves to next question.
- During report: `[Save Report 💾]` — Saves to user's history.
- During practice: `[Harder 🔼]` / `[Easier 🔽]` — Adjust difficulty.

---

## 6. Evaluation Flow UX

### 6.1 Evaluation Mode Selection

When user starts an evaluation (via `/evaluate`, `/full`, `/practice`, or button):

```
Choose evaluation type:

[⚡ Quick Check] — 3 questions, ~3 minutes, simplified report
  Best for daily practice and quick progress checks

[🔄 Full Mock] — 3 parts, ~12 minutes, comprehensive report
  Best for realistic IELTS simulation

[🎯 Focused Practice] — Target one skill, ~5 minutes
  Focus on a specific area to improve

[🏠 Main Menu]
```

**Quick Check flow:**
```
Bot: Great choice! I'll ask you 3 questions from IELTS Part 1.
     Just record a voice message for each one.
     
     Ready?
     [Start ▶️]   [Change Mode 🔄]
```

**Full Mock flow:**
```
Bot: Full mock evaluation. This will take about 12 minutes.
     
     Structure:
     📝 Part 1: 4-5 general questions (4-5 min)
     🗂 Part 2: 1 cue card topic with preparation (3-4 min)
     💬 Part 3: 2-3 follow-up discussion questions (4-5 min)
     
     Speak naturally, as if you're in a real IELTS test.
     
     Ready to begin?
     [Start ▶️]   [Change Mode 🔄]
```

**Focused Practice flow:**
```
Bot: Focused practice — choose what to work on:

[🗣 Fluency] — Speech rate, pauses, filler words
[📖 Vocabulary] — Word range, precision, variety
[📐 Grammar] — Structure accuracy, complexity
[🎙 Pronunciation] — Sound accuracy, intonation

[🏠 Main Menu]
```

### 6.2 Question Delivery

**Part 1 questions (Quick Check and Full Mock):**
```
Bot: Let's begin!
     
     Tell me about where you live. What do you like about it?
     
     [Record Voice 🎤]
```

**After voice message received:**
```
Bot: Thank you! 👍
     [Next question follows in 1-2 seconds]
```

**Between questions:**
```
Bot: Great answer! Let's move on. 👍
```

**Part 2 cue card delivery (Full Mock only):**
```
Bot: Now let's move to Part 2.
     
     I'm going to give you a topic. You'll have 1 minute to prepare,
     then I'll ask you to speak for 1-2 minutes.
     
     Here's your topic:
     
     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
     Describe a skill you would like to learn.
     
     You should say:
     • What skill it is
     • Why you want to learn it
     • How you would learn it
     • And explain why this skill would be useful to you
     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
     
     You have 1 minute to prepare. I'll let you know when to start speaking.
     
     [Ready to speak 🎤 (after 1 min)]
     (Timer counts down...)
```

**After 1 minute preparation:**
```
Bot: Time's up! Please start speaking now.
     Record your response for 1-2 minutes.
     
     [Record 🎤]
```

**Part 3 questions (Full Mock only):**
```
Bot: Now for Part 3 — I'll ask you a few more questions related to your topic.
     
     In what ways do you think technology has changed the way people learn new skills?
     
     [Record 🎤]
```

### 6.3 Processing Indicator

**During voice processing (shown immediately after voice message receipt):**
```
Bot: (typing indicator — shown for 2-3 seconds)
     ⏳ Analyzing your speaking…
     This takes about 15-30 seconds.
```

**For multi-question evaluation:**
- After each question (except the last): Quick acknowledgment only.
- After final question: Full processing indicator with ETA.

**Processing progress (for Full Mock):**
```
Bot: Processing your answers…
     
     ✅ Question 1 analyzed
     ✅ Question 2 analyzed
     ⏳ Question 3 analyzing…
     ⬜ Question 4 pending
```

### 6.4 Abandonment & Timeout

**Gentle reminder (2 minutes of inactivity):**
```
Bot: 👋 Still there? Take your time — no rush.
     
     Would you like to continue or come back later?
     [Continue ▶️]   [Save & Exit 💾]   [Cancel ❌]
```

**Auto-save and exit (5 minutes of inactivity):**
```
Bot: I'll save your progress so far. You can continue where you left off next time.
     
     Your partial evaluation has been saved.
     [Return to Main Menu 🏠]
```

**Manual abandonment:**
```
User: /cancel or [Cancel] button

Bot: Are you sure you want to cancel this evaluation?
     Your progress so far will be saved.
     
     [Cancel Evaluation ❌]   [Continue Evaluation ▶️]
```

### 6.5 Post-Evaluation Flow

After delivering the evaluation report (see Section 7):

```
Bot: What would you like to do next?
     
     [🔄 Try Another Evaluation]
     [📝 Practice Weak Areas]
     [📈 View Full Progress]
     [📤 Share My Score]
     [🏠 Main Menu]
```

**Contextual follow-ups based on results:**
- First evaluation: "Great first session! The more you practice, the more accurate your scores become."
- Score improved: "Nice improvement from last time! Keep up the momentum."
- Score declined: "Short-term variation is normal. Focus on your weak areas and try again."
- Same score: "Consistency is good. Let's work on breaking through to the next level."

---

## 7. Evaluation Report UX

### 7.1 Report Structure

The evaluation report is delivered as a series of formatted Telegram messages (respecting the 4,096-character limit per message).

**Report composition by mode:**

| Mode | Messages | Content |
|------|----------|---------|
| Quick Check | 3-4 messages | Score overview, dimension feedback (3 dims), next steps |
| Full Mock | 4-6 messages | Score overview, dimension feedback (6 dims), transcript highlights, next steps, follow-up |
| Focused Practice | 2-3 messages | Dimension-specific score + detailed feedback + exercises |

### 7.2 Message 1: Score Overview

```
🎯 EVALUATION COMPLETE

Estimated IELTS Band: 6.5
CEFR Level: B2+
Confidence: High (85%)

━━━━━━━━━━━━━━━━━━━━━━━━
Dimension Scores (0-9):
━━━━━━━━━━━━━━━━━━━━━━━━

🗣 Fluency & Coherence:    7.0 ████████████░░
📖 Vocabulary:             6.0 ██████████░░░░
📐 Grammar:                6.5 ███████████░░░
🎙 Pronunciation:          6.0 ██████████░░░░
━━━━━━━━━━━━━━━━━━━━━━━━

Session Stats:
⏱ Speech Rate: 142 WPM  (Target: 130-160)
🔇 Pause Ratio: 12%      (Target: <15%)
🔁 Fillers Used: 8       (um/uh/like)
📝 Total Words: 312

[Next: Detailed Feedback ▶️]
```

**Score visualization rules:**
- Use Unicode block characters: `█` (filled) and `░` (empty).
- 14 blocks total per bar (each block = ~0.64 band).
- Score 0: `░░░░░░░░░░░░░░`
- Score 9: `██████████████`
- Display to one decimal place.

**Context annotations:**
- Speech rate: Show target range in parentheses.
- Pause ratio: Show target threshold.
- Fillers: Count only — no judgment.
- Total words: For reference only.

### 7.3 Message 2-3: Detailed Dimension Feedback

**One dimension per message for Quick Check (3 dims: Fluency, Vocabulary, Grammar):**

```
🗣 FLUENCY & COHERENCE — Band 7.0
━━━━━━━━━━━━━━━━━━━━━━━━

✅ Strong Points:
• Spoke at length without needing prompting
• Used linking devices effectively ("moreover," "on the other hand")
• Maintained good pace throughout

⚠️ Areas to Improve:
• 3 long pauses (>3 seconds) disrupted flow
• 2 instances of restarting sentences mid-way
• "Um" used 5 times — try pausing silently instead

💡 Tip: Practice speaking for 90 seconds without stopping. 
Record yourself and count your pauses.
```

**For Full Mock (6 dims):**

```
📖 VOCABULARY — Band 6.0
━━━━━━━━━━━━━━━━━━━━━━━━

✅ Strong Points:
• Used topic-specific words: "sustainable," "infrastructure"
• Showed ability to paraphrase when uncertain

⚠️ Areas to Improve:
• Repeated "good" 7 times — synonyms to try: excellent, outstanding, remarkable, impressive, exceptional
• Limited use of idiomatic expressions
• 2 word choice errors: "I made a photo" → "I took a photo"

📊 Lexical Stats:
• Type-Token Ratio: 0.52 (adequate)
• Unique words: 82 of 158 total
• Advanced vocabulary: 12%

💡 Quick Practice: Describe your morning routine using 5 different adjectives instead of "good."
```

**For Focused Practice (single dimension, in-depth):**

```
🎙 PRONUNCIATION — Band 6.0
━━━━━━━━━━━━━━━━━━━━━━━━

✅ Strong Points:
• Clear word-level pronunciation
• Good sentence stress on key words

⚠️ Areas to Improve:
• "th" sounds (/θ/ and /ð/) need practice:
  - "think" → sounded like "sink"
  - "that" → sounded like "dat"
• Intonation drops at end of statements — practice maintaining energy through to the end

📊 Metrics:
• Phoneme accuracy: 78%
• Stress accuracy: 82%
• Intonation naturalness: 68%

🎯 Drill: 
1. Minimal pairs: "think/sink," "that/dat," "three/free"
2. Read aloud for 2 minutes, focusing on crisp "th" sounds

[Next Exercise 📝]
```

### 7.4 Message 4: Actionable Next Steps

```
🎯 YOUR NEXT STEPS
━━━━━━━━━━━━━━━━━━━━━━━━

Priority 1 — Vocabulary Expansion (Band 6.0)
📝 Replace "good" with 3 alternatives in your next session
📖 Learn 5 topic-specific words before each practice
🎯 Exercise: Describe a meal using only advanced adjectives

Priority 2 — Pause Reduction (Fluency 7.0)
⏱ Practice: 90-second continuous speech challenge
🧠 Technique: Plan your first sentence in your head before speaking
🎯 Exercise: Record yourself on any topic for 2 minutes — aim for <3 pauses

Priority 3 — "th" Sound Practice (Pronunciation 6.0)
🔊 Minimal pairs: think/sink, that/dat, three/free
📝 Tongue twisters: "Three free throws" (repeat 5x)
🎯 Exercise: Read paragraph aloud focusing on "th" sounds

[📤 Save to My Exercises]   [📈 View Progress]
```

### 7.5 Message 5: Follow-Up Actions

```
What would you like to do next?

[🔄 Try Another Evaluation]
[📝 Practice Weak Areas]
[📈 View Full Progress]
[📤 Share My Score]
[🏠 Main Menu]
```

### 7.6 Shareable Score Card

**Card format (text-based, can be forwarded):**

```
━━━━━━━━━━━━━━━━━━━━━━━━
🎯 IELTS Speaking Coach
━━━━━━━━━━━━━━━━━━━━━━━━
📊 Estimated Band: 6.5
🏅 CEFR Level: B2+
━━━━━━━━━━━━━━━━━━━━━━━━
🗣 Fluency:      7.0
📖 Vocabulary:   6.0
📐 Grammar:     6.5
🎙 Pronunciation: 6.0
━━━━━━━━━━━━━━━━━━━━━━━━
Practice with @IELTSSpeakingBot
━━━━━━━━━━━━━━━━━━━━━━━━
```

**Future enhancement:** Photo-based score card with visual chart.

### 7.7 Transcript Access

Available via button from the report:

```
Bot: Here's the transcript of your last response. Errors are highlighted.
     
     "I live in Dhaka. It's a **very** [good] → *great* city. 
     Uh, the people are **very** [good] → *friendly* and helpful. 
     I think uh... I mean, I believe the city has many opportunities."
     
     [Show Full Transcript 📄]   [Close ✖️]
```

---

## 8. Progress Tracking UX

### 8.1 Progress Dashboard

Accessed via `/progress` or button.

**First-time user (1 evaluation completed):**
```
📈 YOUR PROGRESS
━━━━━━━━━━━━━━━━━━━━━━━━

You've completed 1 evaluation. 
Complete at least 2 more to see your progress trends!

Your starting point:
🎯 Estimated Band: 6.0
🏅 CEFR Level: B2

Current strengths: Fluency, Grammar
Focus areas: Vocabulary, Pronunciation

[Take Another Evaluation ▶️]   [Close ✖️]
```

**Established user (3+ evaluations):**
```
📈 YOUR PROGRESS
━━━━━━━━━━━━━━━━━━━━━━━━

📊 Estimated Band Over Time:
         
   6.5 ┤       ╱╲
   6.0 ┤ ╱╲  ╱  ╲╱╲
   5.5 ┤╱  ╲╱      ╲
   5.0 ┤──────────────→
        1  2  3  4  5  Evaluation #

Current: 6.5  ◆  Best: 6.5  ◆  Trend: ↗ Improving

━━━━━━━━━━━━━━━━━━━━━━━━
Dimension Trends:
━━━━━━━━━━━━━━━━━━━━━━━━

🗣 Fluency:      5.5 → 7.0 ↗ (+1.5)  🔥 Improving fast
📖 Vocabulary:   5.5 → 6.0 ↗ (+0.5)  📈 Improving
📐 Grammar:     6.0 → 6.5 ↗ (+0.5)  📈 Improving
🎙 Pronunciation: 6.0 → 6.0 → (0.0)  ➡️ Stable

━━━━━━━━━━━━━━━━━━━━━━━━
📊 Quick Stats:
• Evaluations completed: 8
• Active streak: 5 days 🔥
• Most improved: Fluency (+1.5 bands)
• Current focus: Pronunciation (6.0, stable)

[📝 Practice Focus Area]   [📊 Full History]   [🏠 Main Menu]
```

**Score trend visualization rules:**
- Use Unicode block characters and line drawing.
- X-axis: Evaluation number (1, 2, 3...).
- Y-axis: Band score (0-9).
- Show last 20 evaluations maximum.
- Show emoji indicators for trend direction.

### 8.2 Dimension Breakdown

Accessible from progress dashboard:

```
📊 DIMENSION BREAKDOWN
━━━━━━━━━━━━━━━━━━━━━━━━

🗣 Fluency & Coherence          — 7.0  ↗ Improving
   Strength: Speech rate, linking words
   Focus: Long pauses, sentence restarts
   
📖 Vocabulary                   — 6.0  ↗ Improving
   Strength: Topic-specific words, paraphrasing
   Focus: Word repetition, idioms
   
📐 Grammar                      — 6.5  ↗ Improving
   Strength: Sentence variety, conditionals
   Focus: Articles, past tense irregulars
   
🎙 Pronunciation                — 6.0  ➡️ Stable
   Strength: Word clarity, sentence stress
   Focus: "th" sounds, intonation

[View Comparison ▶️]   [Back ◀️]
```

### 8.3 Session Comparison

Accessible from progress dashboard — compare any two evaluations:

```
📊 COMPARISON: Session 3 vs Session 8
━━━━━━━━━━━━━━━━━━━━━━━━

Overall: 5.5 → 6.5  ↗ (+1.0)

🗣 Fluency:      6.0 → 7.0  ↗ (+1.0)
📖 Vocabulary:   5.5 → 6.0  ↗ (+0.5)
📐 Grammar:      5.5 → 6.5  ↗ (+1.0)
🎙 Pronunciation: 5.5 → 6.0  ↗ (+0.5)

Biggest improvement: Fluency (+1.0) and Grammar (+1.0)
Most consistent: Pronunciation (steady improvement)

[Back to Progress ◀️]
```

### 8.4 Milestones & Achievements

**Automatic milestone celebrations:**

| Milestone | Trigger | Message |
|-----------|---------|---------|
| First evaluation | Completed first eval | "🎉 First evaluation complete! You've taken the first step." |
| Band milestone | Score reaches X.0 for first time | "🎉 Congratulations! You've reached Band 7.0 for the first time!" |
| Streak (3 days) | 3 consecutive days with eval | "🔥 3-day streak! Consistency is key to improvement." |
| Streak (7 days) | 7 consecutive days | "🔥 7-day streak! A full week of practice — impressive!" |
| Level up | CEFR level increases | "🎉 You've moved from B1 to B2! That's significant progress." |
| Dimension milestone | Any dimension reaches X.0 for first time | "🎉 Your Fluency has reached Band 7.0 — your strongest dimension yet!" |
| 10 evaluations | 10 completed evals | "🎉 10 evaluations completed! You've built a solid practice habit." |
| 50 evaluations | 50 completed evals | "🏆 50 evaluations! Dedication pays off. You're in the top tier of users." |

---

## 9. Error & Edge Case UX

### 9.1 Error Message Philosophy

All error messages follow three principles:
1. **Never blame the user.** The error is in the system, the connection, or the environment — never the user's fault.
2. **Always provide a solution.** Every error message includes what the user can do next.
3. **Never show technical details.** No error codes, stack traces, or technical jargon in user-facing messages.

### 9.2 Voice Message Errors

| Condition | User Message | Bot Response |
|-----------|-------------|--------------|
| Too short (< 2s) | Sends short voice | "That was very short! Please record a response with at least a few sentences." [Try Again] |
| Too long (> 3 min) | Sends long voice | "Your message is a bit long. I'll analyze the first 3 minutes." [Continue] |
| Silence / near-silent | Sends quiet voice | "I couldn't hear anything clearly. Please check your microphone and try recording in a quiet place." [Try Again] |
| Noise / non-speech | Sends noisy audio | "I need to hear spoken English for the evaluation. Please record yourself speaking clearly." [Try Again] |
| Non-English detected | Sends non-English | "This evaluation is in English. Please respond in English." [Try Again] |
| Low audio quality | Sends poor quality | "The audio quality is a bit low for accurate analysis. Try recording in a quieter environment." [Try Again] [Continue Anyway] |
| Music detected | Sends music | "I need to hear your speaking voice, not music. Please record yourself speaking." [Try Again] |
| Multiple messages for same question | Sends 2+ voice messages | "I'll use your most recent recording for this question." [Continue] |

### 9.3 Processing Errors

| Condition | Bot Response |
|-----------|-------------|
| ASR failure | "I had trouble understanding your speech. This can happen with background noise. Please try again in a quiet environment." [Try Again] [Cancel] |
| AI service timeout | "Processing is taking longer than expected. Your results may have lower accuracy. I'll send them as soon as they're ready." [Wait] [Cancel] |
| Partial analysis | "I could only partially analyze your speech. Here are the results I have — some dimensions may have reduced accuracy." [Show Results] [Try Again] |
| System overload | "We're experiencing high demand. Your evaluation is in the queue and will be ready shortly. I'll notify you when it's complete." [Wait] [Cancel] |
| Complete failure | "Something went wrong with the analysis. I'm sorry about that! Please try again. If this persists, contact support." [Try Again] [Help] |

### 9.4 User Error Recovery

| Scenario | Bot Response |
|----------|-------------|
| User sends text during evaluation | "I need to hear your voice! Please record a voice message for this question." |
| User sends text instead of command | "I didn't recognize that command. Here's what you can do:" [Show main menu] |
| User asks to repeat question | [Repeats question] "Here's the question again:" |
| User asks for simpler explanation | [Provides simplified paraphrase] "In simpler terms:" |
| User asks for help mid-evaluation | "I can help! Would you like me to repeat the question, simplify it, or skip to the next one?" [Repeat] [Simplify] [Skip] |
| User accidentally hits cancel | "Are you sure? Your progress will be saved." [Confirm Cancel] [Continue] |
| User tries to start new evaluation mid-session | "You have an evaluation in progress. Would you like to continue it or start fresh?" [Continue] [Start Fresh] |
| User is in group chat | "I work best in private chats. Please message me directly for speaking evaluations." |

### 9.5 System Errors

| Condition | Bot Response |
|-----------|-------------|
| Database unavailable | "Something went wrong. Please try again in a few minutes." [Try Again] [Help] |
| Telegram API unavailable | "I'm having trouble connecting. Please try again in a moment." [Try Again] |
| Rate limit exceeded (free tier) | "You've completed your evaluations for today. Come back tomorrow, or upgrade for unlimited access!" [Upgrade] [Check Progress] |
| Rate limit exceeded (temporary) | "You're moving a bit fast! Please wait a moment before your next action." [Wait] |
| Account suspended | "Your account has been temporarily suspended. Please contact support for more information." [Contact Support] |
| Maintenance mode | "I'm currently undergoing maintenance. I'll be back shortly! ⏳" |

### 9.6 Content Moderation

| Condition | Bot Response |
|-----------|-------------|
| Inappropriate content detected | "I couldn't process that response. Please try again with a different recording." [Try Again] |
| Repeated violations | "This account has been flagged for review. Please contact support if you believe this is an error." [Contact Support] |

---

## 10. Notification Strategy

### 10.1 Notification Types

| Type | Trigger | Content | Frequency Limit |
|------|---------|---------|-----------------|
| Evaluation complete | Processing finishes | "Your evaluation results are ready!" | Per evaluation |
| Practice reminder | No activity for 24h | "Time for your daily practice! 3 quick questions." | 1x/day |
| Streak reminder | User on active streak | "🔥 Day {N} streak! Don't break the chain." | 1x/day (during streak) |
| Milestone reached | Achievement triggered | "🎉 You reached Band 7.0!" | Per milestone |
| Subscription notice | 7 days before expiry | "Your subscription renews in 7 days." | 1x before expiry |
| Subscription expired | Day of expiry | "Your subscription has expired." | 1x on expiry |
| Feature announcement | New feature launch | "New: Focused Practice mode!" | 1x per feature |
| Re-engagement (dormant) | No activity for 7 days | "It's been a week! Want to see how much you've improved?" | 1x/week (max 4) |
| Re-engagement (dormant 30d) | No activity for 30 days | "We miss you! Here's a free evaluation to jumpstart your practice." | 1x total |

### 10.2 Notification Delivery

**Silent notifications (Telegram — no notification sound):**
- Practice reminders.
- Feature announcements.
- Re-engagement messages.

**Active notifications (Telegram — with sound/alert):**
- Evaluation complete (user is waiting for results).
- Milestone achievements.
- Subscription/account notices.

**Notification control:**
- Users can disable all notifications via `/settings`.
- Users can disable practice reminders individually.
- All notification types are opt-out (enabled by default).
- Notifications respect Telegram's quiet hours (if set by user).

### 10.3 Practice Reminder Design

**Daily reminder message:**
```
⏰ Daily Practice Reminder
━━━━━━━━━━━━━━━━━━━━━━━━

Hi Amira! A quick 3-minute practice can make a big difference.
     
Your current streak: 3 days 🔥
Let's keep it going!

[⚡ Quick Practice]   [Skip for Today]
```

**Streak continuation message:**
```
🔥 Day 4 Streak!
     You're building a great habit. Each day of practice compounds.
     
     [Practice Now]   [See My Progress]
```

**Re-engagement message (7 days):**
```
👋 It's been a week!
     A quick check-in: how about a short practice session?
     Your scores won't improve by themselves!
     
     [Quick Check ⚡]   [Not Right Now]
```

### 10.4 Notification Frequency Rules

| Rule | Description |
|------|-------------|
| Max 1 practice reminder per day | No more than one reminder in 24 hours |
| No reminders after user completes evaluation | User has already practiced today |
| No reminders during user's active session | User is currently interacting with bot |
| No reminders outside user's active hours | Respect 8am-10pm local time window |
| Streak reminders only during active streak | No streak reminders for inactive users |
| Max 4 re-engagement messages total | After 4, user marked as unresponsive |
| No notifications within 1 hour of each other | Prevent notification spam |

---

## 11. Accessibility Design

### 11.1 Telegram Platform Constraints

**Constraints we must work within:**
- Telegram renders messages in a single font (no custom fonts).
- No CSS or styling beyond Telegram's parse modes (HTML, Markdown).
- Voice messages have a fixed UI on Telegram client.
- Inline keyboards support a max of 8 buttons per row.
- Screen reader support depends on Telegram client's implementation.

**Constraints we can work around:**
- Visual hierarchy through emojis, separators, and whitespace.
- Structured information through consistent formatting patterns.
- Clear language that works with screen readers.

### 11.2 Visual Accessibility

**Text formatting:**
- Minimum font size: Telegram default (cannot be changed — ensure contrast).
- **Bold** for key numbers and headings (`<b>` or `**`).
- *Italic* for emphasis (`<i>` or `*`).
- `Code` only for short references, not instructional text.
- No strikethrough (confusing for users).

**Color usage:**
- All information conveyed through color is also conveyed through text or symbols.
- Red/green not used as the only differentiator.
- Emoji status indicators include text labels where possible.

**Readability:**
- Messages broken into short paragraphs (2-3 sentences max).
- Lists use bullet points or numbered items.
- Key information at the top of each message.
- Consistent structure across similar message types.

### 11.3 Cognitive Accessibility

**Language simplicity:**
- All instructions use CEFR A2-level English.
- Sentences are short (15-20 words max).
- One instruction per sentence.
- Active voice throughout.
- Familiar, concrete words over abstract terms.

**Navigation simplicity:**
- Maximum 3 navigation levels from main menu.
- Every action has a labeled button (not just typed commands).
- Undo/cancel always available.
- Confirmation before destructive actions.

**Processing transparency:**
- Clear indication when processing is happening.
- Expected wait time communicated upfront.
- Progress indicators for multi-step processes.
- No sudden changes in expected behavior.

### 11.4 Motor Accessibility

**Button design:**
- Buttons have clear, large tap targets (Telegram handles sizing).
- Essential buttons are in consistent positions.
- Destructive actions require confirmation.
- Buttons have clear text labels (not just emojis).

**Voice message alternative:**
- Users who cannot record voice messages can type text responses.
- Text responses receive reduced analysis (no pronunciation/fluency scores) but still get grammar and vocabulary feedback.
- Text mode is explicitly labeled as "limited analysis" mode.

**Alternative input:**
- All actions available through typed commands and button taps.
- `/cancel`, `/help`, `/menu` work at any time.
- Keyboard commands never required for essential actions.

### 11.5 Screen Reader Compatibility

**Guidelines:**
- Emojis used at end of sentences, not in the middle (screen readers read them at the end).
- All information in emojis also conveyed in text.
- Separators use simple characters (`━━━` reads as "line" — acceptable).
- Progress bars use Unicode, which screen readers may skip (text alternative included).
- Buttons have text labels that describe the action.

---

## 12. Localization & Multi-language UX

### 12.1 Language Strategy

**MVP:** English-only interface with simple A2-level English accessible to non-native speakers.

**Phase 2 languages (in order of priority):**
1. Hindi (हिन्दी)
2. Bengali (বাংলা)
3. Arabic (العربية)
4. Vietnamese (Tiếng Việt)
5. Portuguese (Português)
6. Turkish (Türkçe)
7. Japanese (日本語)
8. Indonesian (Bahasa Indonesia)

### 12.2 Internationalization Architecture

**All user-facing strings externalized:**
- Message templates stored in locale files (JSON).
- Variables inserted at render time.
- No hardcoded strings in bot logic.

**Locale selection:**
- Default: English.
- User-selected via `/settings` > Language.
- Detection via Telegram's language setting (future).
- Can be changed at any time.

**Locale file structure:**
```json
{
  "welcome": {
    "new_user": "Welcome to your IELTS Speaking Coach!",
    "returning_user": "Welcome back, {name}!"
  },
  "onboarding": {
    "goal_question": "What's your main goal?",
    "goal_ielts": "IELTS Preparation",
    "goal_general": "General Improvement"
  }
}
```

### 12.3 RTL Language Support

For Arabic and other RTL languages:
- Message text is reversed (Telegram handles this automatically for Unicode text).
- Emoji alignment preserved (emojis are direction-neutral).
- Progress bars remain LTR (score visualization is direction-independent).
- Inline keyboard button order preserved (left-to-right action order).

### 12.4 Cultural Adaptation

| Element | Adaptation |
|---------|-----------|
| Question topics | Culturally appropriate topics. Avoid topics that may be sensitive in certain cultures (e.g., alcohol, dating for conservative regions). |
| Example names | Use region-appropriate names in examples (e.g., "Priya" for India, "Ahmed" for Middle East). |
| Time formats | 24-hour clock for most regions. 12-hour clock for US/Canada. |
| Date formats | DD/MM/YYYY (most regions), MM/DD/YYYY (US), YYYY/MM/DD (Japan, Korea, China). |
| Number formats | 1,234.56 vs 1.234,56 depending on locale. |
| Emoji interpretation | Avoid emojis that have different meanings across cultures (e.g., thumbs-up is offensive in some regions). |
| Encouragement style | Adjust directness based on cultural norms for feedback reception. |

### 12.5 Translation Quality Assurance

| Stage | Check | Owner |
|-------|-------|-------|
| Pre-translation | String freeze: no string changes during translation | PM |
| Translation | Professional translator (not machine-only) | Localization vendor |
| Review | Native speaker review for naturalness | In-country reviewer |
| Testing | Bot interaction in target language using test account | QA |
| Validation | User testing with 5 native speakers per language | UX researcher |

---

## 13. Visual Design System

### 13.1 Emoji Palette

**Category-specific emojis (consistent usage across all messages):**

| Category | Primary Emoji | Secondary Emoji | Usage |
|----------|--------------|-----------------|-------|
| Scores & Results | 🎯 | 📊 | Score overview, targets |
| Strengths | ✅ | 👍 | Positive feedback |
| Improvements | ⚠️ | 💡 | Areas to improve, tips |
| Progress | 📈 | 📉 | Trends, improvements |
| Pronunciation | 🎙 | 🔊 | Pronunciation dimension |
| Fluency | 🗣 | 💬 | Fluency dimension |
| Grammar | 📐 | ✏️ | Grammar dimension |
| Vocabulary | 📖 | 📝 | Vocabulary dimension |
| Coherence | 🔗 | 🧩 | Coherence dimension |
| Confidence | 💪 | 🎭 | Confidence/delivery |
| Time | ⏱ | ⏳ | Timing, processing |
| Congratulations | 🎉 | 🏆 | Milestones, achievements |
| Streaks | 🔥 | ⭐ | Streaks, consistency |
| Navigation | 🏠 | ▶️ | Menu, forward, back |
| Settings | ⚙️ | 🔧 | Settings, configuration |
| Help | ❓ | ℹ️ | Help, information |
| Warning | ⚠️ | ❌ | Errors, warnings |
| Audio | 🎤 | 🔊 | Voice messages |
| Education | 📚 | 🎓 | Learning resources |
| Exercises | 🎯 | 📝 | Practice exercises |
| Prohibited | 🚫 | ⛔ | Errors, blocks |

### 13.2 Typography (Telegram Limitations)

Telegram uses a single system font. We control:
- **Bold** for emphasis (headers, key numbers).
- *Italic* for subtle differentiation (context, examples).
- Regular for body text.
- Inline code (monospace) for linguistic examples only.

**Formatting rules:**
```
Headers: **Bold text** followed by newline
Body: Regular text
Labels: **Bold** followed by colon and space
Examples: `word` or *italic*
Separators: ━━ (repeated)
Progress bars: █ (filled) and ░ (empty)
```

### 13.3 Visual Hierarchy

**Within a message:**
```
Level 1: Header / Emoji + **Bold Title** (largest visual weight)
Level 2: Section heading (bold, preceded by separator)
Level 3: Dimension name (bold, emoji prefix)
Level 4: Body text (regular weight)
Level 5: Examples and details (smaller — italic or lower visual weight)
Level 6: Metadata (timestamps, IDs — at very bottom)
```

**Across multiple messages:**
- Message 1: Header (largest visual — score overview, main result).
- Messages 2-N: Detail (descending importance — dimensions first, exercises last).
- Final message: Actions (buttons with follow-up choices).

### 13.4 Separator Styles

| Separator | Character | Length | Used For |
|-----------|-----------|--------|----------|
| Section divider | `━━━` | 20 chars | Between major sections within a message |
| Sub-section | `───` | 15 chars | Between sub-sections |
| Light separator | `···` | 10 chars | Between list items |
| Score bar | `████████░░` | 14 chars | Score visualization |

### 13.5 Spacing Conventions

- One blank line between paragraphs.
- No blank line between label and value.
- Two blank lines between major sections.
- One blank line before button row.
- Inline keyboards always placed 1 line after last content.

### 13.6 Dark Mode Compatibility

- Telegram supports dark mode natively.
- All emojis and characters render correctly in both modes.
- No color-dependent information (Telegram dark mode handled by client).
- Ensure Unicode characters are visible in both modes (test with `░` — some themes may have low contrast).

---

## 14. Interactive Elements & Controls

### 14.1 Inline Keyboard Types

**Single-select (choose one):**
```
[Option A] [Option B]
[Option C]
```

**Action buttons (execute action):**
```
[▶️ Start] [❓ Help] [🏠 Menu]
```

**Navigation buttons:**
```
[◀️ Back] [▶️ Next]
[🏠 Main Menu]
```

**Confirmation buttons:**
```
[✅ Confirm] [❌ Cancel]
```

**Link button (opens URL):**
```
[📖 Learn More → api.example.com]
```

**Call-to-action buttons:**
```
[🚀 Start My First Evaluation]
```

### 14.2 Button Design Rules

| Rule | Rationale |
|------|-----------|
| Maximum 3 buttons per row | Prevents cramped layout, reduces mis-taps |
| Maximum 4 rows per keyboard | Respects Telegram screen real estate |
| Primary action on top-left | Users read left-to-right, top-to-bottom |
| Destructive action on bottom-right | Harder to accidentally tap |
| Emoji prefix on all buttons | Visual distinction, faster scanning |
| Consistent button text across contexts | "Main Menu 🏠" always means the same thing |
| No more than 6 options per selection | Respects Miller's Law (7±2) |

### 14.3 Button State Behavior

| State | Visual | Behavior |
|-------|--------|----------|
| Available | Normal text | Tap executes action |
| Loading | Same (Telegram shows spinner) | Disabled until previous action completes |
| Selected | Same (Telegram shows callback) | Triggers callback, bot responds |
| Unavailable | Not shown | Option removed from keyboard |

**Loading state management:**
- After button tap, bot immediately sends a typing indicator.
- Bot processes the button callback.
- Bot sends next message with new keyboard.
- User cannot tap another button until bot responds (Telegram handles this).

### 14.4 Callback Data Structure

Inline button callbacks carry structured data:

```json
{
  "action": "start_evaluation",
  "mode": "quick",
  "params": {}
}
```

**Callback data rules:**
- Maximum 64 bytes per callback (Telegram constraint).
- Use compact action names (e.g., `eval_start_quick`).
- No sensitive data in callback (visible to user in network logs).
- Callback data is opaque to the user — no PII.

**Common callback actions:**

| Action | Data Payload | Purpose |
|--------|-------------|---------|
| `nav_menu` | `{}` | Return to main menu |
| `eval_start` | `{mode: "quick"}` | Start quick evaluation |
| `eval_start` | `{mode: "full"}` | Start full mock |
| `eval_start` | `{mode: "focused", dim: "fluency"}` | Start focused practice |
| `eval_continue` | `{session_id: "..."}` | Continue existing session |
| `eval_cancel` | `{session_id: "..."}` | Cancel evaluation |
| `nav_progress` | `{}` | View progress |
| `nav_settings` | `{}` | Open settings |
| `nav_help` | `{}` | Open help |
| `report_share` | `{eval_id: "..."}` | Share score card |
| `report_exercises` | `{eval_id: "..."}` | View exercises |
| `feedback_rating` | `{score: 4}` | Rate feedback quality |

---

## 15. Message Formatting Standards

### 15.1 Parse Modes

The bot uses HTML parse mode (more predictable than Markdown for our use case):

**Supported HTML tags:**
- `<b>bold</b>` — Key numbers, headers, labels
- `<i>italic</i>` — Examples, subtle context
- `<code>code</code>` — Specific words/phrases from transcript (linguistic examples)
- `<pre>preformatted</pre>` — Not used (no code blocks needed)
- `<a href="...">link</a>` — External links (support, resources)

**NOT used:**
- `<u>`, `<s>`, `<span>` — Not supported by Telegram
- `<em>`, `<strong>` — Use `<i>` and `<b>` instead
- Image tags — Not supported in messages

### 15.2 Message Templates

**Score visualization template:**
```
{dimension_emoji} {dimension_name}:\t{score} {progress_bar}
```

**Dimension feedback template:**
```
{dimension_emoji} {dimension_name} — Band {score}
━━━━━━━━━━━━━━━━━━━━━━━━

✅ Strong Points:
• {strength_1}
• {strength_2}

⚠️ Areas to Improve:
• {improvement_1}
• {improvement_2}

💡 Tip: {tip}
```

**Progress trend template:**
```
{dimension_emoji} {dimension_name}:\t{first_score} → {current_score} {arrow} ({delta}) {trend_emoji}
```

### 15.3 Character Limits

| Constraint | Value | Usage |
|-----------|-------|-------|
| Telegram message max | 4096 characters | Split reports across multiple messages |
| Telegram caption max | 1024 characters | For photo/voice captions |
| Callback data max | 64 bytes | Keep button callbacks compact |
| Inline keyboard max buttons | 8 per row | Max 3 per row in practice |
| Button text max | ~30 characters | Keep button labels short |

**Message splitting strategy:**
- Split at natural boundaries (end of a section, not mid-section).
- Each split message begins with a continuation indicator: `(continued)`
- Last split message has no continuation indicator.
- Splits preserve visual formatting (emojis, bold, separators).

### 15.4 Emoji Placement Rules

| Rule | Example |
|------|---------|
| Emoji at start of line for labels | `🗣 Fluency:` |
| Emoji after text for emphasis | `Complete! 🎉` |
| Single emoji per label | Not `🗣🎙 Fluency:` |
| Emoji before score | `🎯 Band: 6.5` |
| Emoji in buttons | `[Main Menu 🏠]` |
| Avoid emoji mid-sentence | `Your score is 🎯 6.5` → `Your score: 🎯 6.5` |
| Avoid emoji chains | `🔥🔥🔥` → `🔥` |

---

## 16. User Feedback & Ratings

### 16.1 In-Bot Feedback Collection

**After each evaluation report:**
```
Bot: How helpful was this feedback?
     
     [⭐] [⭐⭐] [⭐⭐⭐] [⭐⭐⭐⭐] [⭐⭐⭐⭐⭐]
     (Rate on a scale of 1-5)
```

**After rating (4-5 stars):**
```
Bot: Thank you! I'm glad you found it helpful. 😊
     Any specific feedback? (optional)
     
     [Write Feedback ✏️]   [Skip]
```

**After rating (1-3 stars):**
```
Bot: Thank you for your honesty! I'd love to improve.
     What could be better?
     
     [Score seemed wrong] [Not specific enough] [Too hard to understand] [Other]
     [Skip]
```

### 16.2 Feedback Storage & Analysis

- Ratings stored in `UserFeedback` table (evaluation_id, rating, comment, created_at).
- Negative ratings trigger automated review alert (if rating < 3 and comment left).
- Weekly feedback report generated for product team.
- Monthly feedback analysis with trend tracking.

### 16.3 Bug Report Flow

```
User: /feedback

Bot: I'd love to hear from you!
     What kind of feedback do you have?
     
     [🐛 Report a Bug]   [💡 Suggest a Feature]
     [😊 General Feedback]
```

**Bug report sub-flow:**
```
Bot: Please describe what happened:
     - What were you trying to do?
     - What actually happened?
     - What did you expect to happen?
     
     (Just type your response — no voice needed)
```

### 16.4 Support Escalation

**For issues that cannot be resolved by the bot:**
```
Bot: I'll connect you with our support team. 
     They typically respond within 24 hours.
     
     Your reference ID: SUP-ABC123
     Please include this ID in any follow-up.
     
     [Contact Support → t.me/IELTSSpeakingSupport]
```

---

## 17. UX Metrics & Success Criteria

### 17.1 UX KPIs

| Metric | Definition | MVP Target | Measurement Method |
|--------|-----------|-----------|-------------------|
| Time to first score | Time from `/start` to first score delivery | < 3 minutes | System timing logs |
| Setup completion rate | % of new users who complete onboarding | > 85% | Event tracking |
| Session completion rate | % of started evaluations that are completed | > 75% | State machine tracking |
| Average session duration | Time from first question to report delivery | Quick: < 4 min; Full: < 15 min | System timing logs |
| User-satisfaction score | Average rating from in-bot feedback | > 4.0 / 5.0 | Rating aggregation |
| Return rate (D1) | % of users who return within 1 day | > 45% | User activity logs |
| Return rate (D7) | % of users who return within 7 days | > 30% | User activity logs |
| Return rate (D30) | % of users who return within 30 days | > 15% | User activity logs |
| Report read rate | % of users who click "Next" on multi-message reports | > 80% | Button interaction logs |
| Exercise attempt rate | % of users who attempt recommended exercises | > 40% | Event tracking |
| Share rate | % of users who share their score | > 10% | Event tracking |
| Abandonment rate | % of evaluations abandoned mid-session | < 25% | State machine tracking |
| Re-recording rate | % of voice messages re-recorded after error | < 10% | Event tracking |
| Help request rate | % of sessions where user requests help | < 5% | Command tracking |
| Command discovery | % of users who use all 3+ commands | > 50% by week 2 | Command usage tracking |

### 17.2 UX Success Criteria by User Journey

**Journey 1: First-Time Evaluation**
| Criteria | Target | Measurement |
|----------|--------|-------------|
| New user completes onboarding | > 85% | Onboarding funnel conversion |
| New user starts first evaluation | > 75% | Onboarding → evaluation conversion |
| First evaluation is completed | > 70% | Evaluation completion rate (new users) |
| User rates feedback 4+ | > 60% | Post-evaluation rating |
| User returns for second session within 7 days | > 40% | Return rate |

**Journey 2: Returning User — Targeted Practice**
| Criteria | Target | Measurement |
|----------|--------|-------------|
| User selects focused practice mode | > 30% of returning sessions | Mode selection tracking |
| User completes dimension-specific exercises | > 40% | Exercise attempt tracking |
| User reports exercises are helpful | > 3.5 / 5.0 | Exercise feedback rating |

**Journey 3: Progress Tracking**
| Criteria | Target | Measurement |
|----------|--------|-------------|
| Users view progress after 3+ evaluations | > 60% | `/progress` command usage |
| Users find progress dashboard clear | > 4.0 / 5.0 | Feedback rating on progress view |
| Users share progress with others | > 10% | Share button usage |

### 17.3 UX Quality Gates

**Release criteria (must pass before any deployment):**

| Gate | Criteria | Verification |
|------|----------|-------------|
| Onboarding flow | 5 new users complete onboarding without errors | Manual QA + automated test |
| Evaluation flow | Quick Check and Full Mock complete successfully | Automated end-to-end test |
| Report delivery | All report messages delivered within 30 seconds | Performance monitoring |
| Error handling | All error conditions show user-friendly message | Automated error injection test |
| Rate limiting | Users receive correct 429 messages | Automated rate limit test |
| Accessibility | Screen reader test passes for main flows | Screen reader QA |
| Message formatting | All messages respect 4096-char limit | Automated message length check |

---

## 18. A/B Testing Framework

### 18.1 Testable UX Elements

| Element | What to Test | Metrics | Minimum Duration |
|---------|-------------|---------|-----------------|
| Welcome message | Length (short vs. detailed), emoji usage | Setup completion rate, time to first score | 500 users |
| Onboarding questions | Number of questions (2 vs. 3 vs. 4) | Onboarding completion rate, user satisfaction | 1000 users |
| Onboarding question order | Goal first vs. level first | Completion rate, drop-off position | 1000 users |
| Report structure | Single message vs. multi-message | Report read rate, user satisfaction | 500 users |
| Score visualization | Progress bar style (blocks vs. numbers) | Report read rate, user understanding | 500 users |
| Feedback tone | Direct vs. gentle (both honest) | User satisfaction, return rate | 1000 users |
| Button labels | Emoji prefix vs. no emoji | Button tap rate, error rate | 500 users |
| Reminder frequency | Daily vs. every 2 days | Return rate, user satisfaction | 2000 users |
| Reminder time | Morning vs. evening | Reminder conversion rate | 2000 users |
| Exercise placement | In report vs. separate message | Exercise attempt rate | 500 users |

### 18.2 A/B Test Process

1. **Design**: Define hypothesis, variants, metrics, and minimum sample size.
2. **Implement**: Create variant in the bot's message template system.
3. **Assign**: Randomly assign users to control (A) or variant (B) group.
4. **Run**: Collect data for minimum duration (see above).
5. **Analyze**: Compare metrics, check statistical significance (p < 0.05).
6. **Decide**: 
   - Variant wins: Roll out to all users.
   - Control wins: Keep current behavior.
   - No clear winner: Run longer or analyze subpopulations.
7. **Document**: Record results and learnings in UX research repository.

### 18.3 Segmentation

A/B test results are analyzed by:

| Segment | Why | Analysis |
|---------|-----|----------|
| New vs. returning users | Different needs and expectations | Compare metrics separately |
| Beginner vs. advanced | Different comprehension levels | Compare completion and satisfaction |
| Goal type (IELTS vs. general) | Different motivations | Compare engagement metrics |
| Language (when multi-language) | Cultural differences | Compare satisfaction |

---

## 19. Future UX Evolution

### 19.1 Phase 2 UX Enhancements

| Feature | UX Description | Priority |
|---------|---------------|----------|
| **Interactive Speaking Practice** | Bot responds dynamically to user answers (not fixed questions). Creates a conversational flow with follow-up questions. | High |
| **Accent-Specific Feedback** | Instead of generic pronunciation tips, feedback addresses specific accent patterns (e.g., "In Bengali, /p/ and /f/ are often confused — here's a drill.") | Medium |
| **Comparison Reports** | Side-by-side view of any two evaluation sessions, highlighting specific changes in scores, metrics, and transcript patterns. | Medium |
| **Gamification** | Achievements, badges, XP points, leaderboards (optional), and progress milestones with celebration animations. | Medium |
| **Daily Challenges** | Bot sends a daily challenge topic. Users complete and compare with community average (anonymous). Best responses highlighted. | Low |
| **Audio Playback** | Users can replay their voice message with highlighted problematic segments (pauses, pronunciation errors). Requires Telegram WebApp. | Low |
| **WebApp Interface** | Rich UI within Telegram (charts, detailed transcripts, settings panel). For mobile and desktop. | Low |

### 19.2 Teacher Dashboard UX

**Phase 2+ feature — UX flow:**

```
Teacher registers → Links to student group → 
Can assign topics → Review aggregated progress → 
View individual student reports → 
Communicate with students through bot
```

**Teacher-specific UX considerations:**
- Simpler language for instructions (assuming non-technical teachers).
- Bulk operations (assign to all students with one action).
- Class-level summaries (average scores, weakest areas across class).
- Individual student drill-down with full evaluation history.
- Print-friendly report format.

### 19.3 Multi-Platform Consistency

**When adding support for other platforms (WhatsApp, Web App, Mobile App):**

- Core interaction patterns remain consistent across platforms.
- Platform-specific capabilities (WebApp rich charts) extend, not replace, the core UX.
- User can switch platforms without losing context or progress.
- Bot persona and tone remain identical regardless of platform.

### 19.4 Future Assessment Types

**Extending to TOEFL, Duolingo, Cambridge:**

- Each new assessment type uses the same core UX patterns.
- Score visualization adapts to different score scales.
- Feedback tone remains consistent.
- Question format adapts to each exam's structure.

**User experience for multi-assessment:**
```
User can choose assessment type during setup or in settings:
[IELTS 🎯] [TOEFL 🗽] [Duolingo 🦉] [Cambridge 🎓]
```

---

## 20. Final UX Review

### 20.1 Design Strengths

1. **Examiner persona framework**: The bot's identity as a professional examiner (not a chatbot) is enforced through every message template, tone guideline, and interaction pattern. This creates a consistent, trustworthy experience.

2. **Zero-friction onboarding**: New users reach their first evaluation result within 3 minutes. Only 3 onboarding questions. First evaluation uses Quick Mode for fast time-to-value.

3. **Comprehensive edge case handling**: Every error state, abandonment scenario, and edge case has a designed UX response with clear recovery paths. Users are never left with a generic error.

4. **State machine governance**: The conversation state machine prevents invalid user actions and ensures consistent behavior across all interaction paths. Timeout behavior is designed, not accidental.

5. **Progressive disclosure**: Features unlock as users progress. First-time users see a simplified experience. Returning users with history see personalized options.

6. **Accessibility consideration**: A2-level English, screen reader compatibility, text alternative for voice input, and clear visual hierarchy make the bot usable by a wide range of users.

7. **Measurable UX quality**: Every journey has defined success criteria with measurable targets. A/B testing framework enables data-driven improvement.

### 20.2 Design Weaknesses

1. **Telegram platform limitations**: Inline keyboards, message formatting, and interaction patterns are constrained by Telegram's Bot API. Rich interactions (charts, real-time updates) require Telegram WebApp, which adds development complexity.

2. **Voice-only evaluation constraint**: Users who cannot or prefer not to send voice messages receive limited analysis. Text mode is a poor substitute for the full experience.

3. **Single-bot architecture**: All features in one bot. If the bot becomes complex, users may find it overwhelming. Future consideration: separate bots for evaluation vs. practice vs. support.

4. **Notification reliance**: User re-engagement depends heavily on Telegram notifications. Users who disable notifications may be hard to retain.

5. **No offline capability**: The bot requires an internet connection. Users with intermittent connectivity in target markets may experience frustration.

6. **Long evaluation commitment**: Full Mock evaluation (12-15 minutes) requires sustained attention. Users may be interrupted during the session, leading to abandonment.

### 20.3 Improvement Opportunities

1. **Telegram WebApp for rich reports**: A WebApp-based report view could show interactive charts, scrollable transcripts with highlights, and animated score visualizations. This would significantly improve the post-evaluation experience.

2. **Session resume with context summary**: When a user returns mid-evaluation, provide a brief summary of what was already discussed (e.g., "You answered 3 questions about travel and technology.") to re-establish context.

3. **Adaptive evaluation length**: Allow users to choose evaluation length dynamically. "I have 2 minutes" → quick check. "I have 15 minutes" → full mock. "I'll answer until I run out of time" → open-ended.

4. **Audio quality feedback**: After a user sends a voice message with poor quality, provide specific guidance: "Try moving closer to the microphone" or "Background noise detected — try a quieter room."

5. **Community features**: Optional anonymous comparison ("Users at your level typically score X on this question") and community challenge responses.

6. **Human handoff for complex issues**: When the bot cannot resolve a user's issue, provide a clear path to human support with context preservation (no need to re-explain the issue).

### 20.4 UX Maturity Score: 7.0/10

**Rationale:**
- **Conversation design (8/10)**: Comprehensive state machine, clear interaction patterns, consistent tone of voice. Strong foundation.
- **Onboarding (8/10)**: Fast time-to-value, minimal friction, clear value proposition. Well-designed.
- **Evaluation flow (8/10)**: Natural exam-like flow, clear expectations, good progress indicators. Solid.
- **Report experience (7/10)**: Clear structure, good use of emojis and formatting. Could benefit from more visual variety.
- **Error handling (7/10)**: Comprehensive edge case coverage. Recovery paths are clear. Some flows could be more concise.
- **Progress tracking (6/10)**: Text-based charts are functional but limited. Trend visualization needs richer presentation.
- **Accessibility (6/10)**: Strong language simplicity but platform constraints limit deeper accessibility improvements.
- **Localization readiness (5/10)**: Architecture supports localization but no localized content exists yet.

**What is needed to reach 8/10:**
1. Implement Telegram WebApp for richer report and progress visualization.
2. Add adaptive evaluation length options.
3. Build and test localized experiences for top 3 target languages.
4. Implement session resume with context summary.
5. Conduct user testing with 20+ target-market users and iterate based on findings.
6. Build audio quality feedback into the voice submission flow.

### 20.5 Pre-Implementation Checklist

| # | Item | Owner | Priority |
|---|------|-------|----------|
| 1 | **Implement conversation state machine** with all defined states and transitions | Engineering | P0 |
| 2 | **Create message template system** with all templates from this spec | Engineering | P0 |
| 3 | **Build onboarding flow** with 3 questions, skip logic, and first evaluation trigger | Engineering | P0 |
| 4 | **Implement evaluation flow** (Quick Check, Full Mock, Focused Practice) with state management | Engineering | P0 |
| 5 | **Build inline keyboard system** with callback data handling | Engineering | P0 |
| 6 | **Implement report delivery system** (multi-message, 4096-char splitting) | Engineering | P0 |
| 7 | **Build error handling** for all defined voice and processing error conditions | Engineering | P0 |
| 8 | **Implement progress dashboard** with trend visualization | Engineering | P1 |
| 9 | **Build notification system** with opt-out controls and frequency management | Engineering | P1 |
| 10 | **Implement user feedback/rating system** post-evaluation | Engineering | P1 |
| 11 | **Build settings system** (language, notifications, preferences) | Engineering | P1 |
| 12 | **Implement session timeout and recovery** with save/restore | Engineering | P1 |
| 13 | **Create help system** with FAQ and command documentation | Content | P1 |
| 14 | **Build milestone/achievement system** | Engineering | P2 |
| 15 | **Implement A/B testing framework** in message template system | Engineering | P2 |
| 16 | **Write externalized string files** for all user-facing messages | Engineering | P2 |
| 17 | **Conduct user testing** with 10+ target-market users | UX | P2 |
| 18 | **Build accessibility review** for screen reader compatibility | QA | P2 |
| 19 | **Create localization workflow** for Phase 2 languages | Product | P2 |
| 20 | **Implement shareable score card** (text format, image format future) | Engineering | P2 |

---

*End of Document*

**Document Version History:**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | June 27, 2026 | UX Architect | Initial Telegram UX Specification creation |
