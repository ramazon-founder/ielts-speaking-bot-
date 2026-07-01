# Product Requirements Document

## AI-Powered IELTS Speaking Evaluation — Telegram Bot

**Version:** 1.0  
**Status:** Draft — Pre-Development  
**Author:** Product Team  
**Date:** June 27, 2026  
**Classification:** Internal — Confidential

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Business Goals](#2-business-goals)
3. [Target Audience](#3-target-audience)
4. [User Personas](#4-user-personas)
5. [User Journeys](#5-user-journeys)
6. [Complete Speaking Evaluation Workflow](#6-complete-speaking-evaluation-workflow)
7. [MVP Feature List](#7-mvp-feature-list)
8. [Advanced Features (Post-MVP)](#8-advanced-features-post-mvp)
9. [Functional Requirements](#9-functional-requirements)
10. [Non-Functional Requirements](#10-non-functional-requirements)
11. [AI Requirements](#11-ai-requirements)
12. [Security Requirements](#12-security-requirements)
13. [Scalability Requirements](#13-scalability-requirements)
14. [Administrator Requirements](#14-administrator-requirements)
15. [Analytics Requirements](#15-analytics-requirements)
16. [Edge Cases](#16-edge-cases)
17. [Assumptions](#17-assumptions)
18. [Risks](#18-risks)
19. [Success Metrics](#19-success-metrics)
20. [User Experience Principles](#20-user-experience-principles)
21. [MVP Scope Summary](#21-mvp-scope-summary)
22. [Out-of-Scope Features](#22-out-of-scope-features)
23. [Open Questions](#23-open-questions)
24. [Recommendations Before Development Starts](#24-recommendations-before-development-starts)

---

## 1. Executive Summary

We are building an AI-powered Telegram bot that evaluates English speaking ability and provides professional-grade feedback modeled on the IELTS Speaking assessment framework. The product simulates a real IELTS speaking examiner — not a chatbot — conducting a structured evaluation across pronunciation, fluency, grammar, vocabulary, coherence, and confidence.

The system analyzes voice messages through multiple AI subsystems (speech-to-text, pronunciation assessment, NLP, prosody analysis) to produce detailed feedback including an estimated IELTS Speaking Band score (0–9), CEFR level, dimension-by-dimension breakdowns, actionable improvement suggestions, and personalized practice exercises.

**Value Proposition:**  
For the ~3.5 million people who take IELTS annually, and the tens of millions preparing for English proficiency exams globally, this bot provides instant, affordable, repeatable speaking practice with examiner-quality feedback — available 24/7 on the platform they already use.

**Strategic Objective:**  
Launch a production-ready MVP that can serve thousands of concurrent users, establish product-market fit in the IELTS preparation space, and lay the foundation for a broader AI-powered language assessment platform.

---

## 2. Business Goals

| # | Goal | Description |
|---|------|-------------|
| BG-1 | **Market Entry** | Launch an AI speaking assessment tool on Telegram, a platform with 950M+ monthly active users, with minimal friction (no app install required). |
| BG-2 | **User Acquisition** | Achieve 10,000 registered users within 3 months of launch. |
| BG-3 | **Engagement** | Achieve a 40% Week-1 retention rate (users return for a second session within 7 days). |
| BG-4 | **Monetization Foundation** | Establish a free tier that drives adoption and a premium tier that demonstrates willingness to pay. |
| BG-5 | **Data Moat** | Collect anonymized speaking data (with consent) to continuously improve assessment accuracy. |
| BG-6 | **Brand Authority** | Position the product as the most trusted AI speaking assessment tool on Telegram. |

---

## 3. Target Audience

### Primary

| Segment | Description | Size Estimate |
|---------|-------------|---------------|
| **IELTS Test Takers** | Individuals preparing for IELTS Academic or General Training Speaking模块, aged 18–35, in non-native English countries. | ~3.5M annual test takers × 2–3x practicing = ~7–10M |
| **English Learners (CEFR B1–C1)** | Intermediate to advanced learners seeking structured speaking practice with measurable feedback. | ~500M globally |

### Secondary

| Segment | Description |
|---------|-------------|
| **English Teachers & Tutors** | Professionals who want to assign speaking practice and review student progress. |
| **Immigration Applicants** | People needing English proficiency proof for visa applications (Canada, UK, Australia). |
| **Corporate English Trainers** | L&D teams training non-native English-speaking employees. |

### Geographic Focus (MVP)

- **Tier 1:** India, Bangladesh, Pakistan, Nepal (highest IELTS volume, Telegram adoption strong)
- **Tier 2:** Indonesia, Vietnam, Brazil, Turkey, Iran (large English learner populations, strong Telegram usage)
- **Tier 3:** China, Japan, Korea (significant but require localization considerations)

---

## 4. User Personas

### Persona 1: Amira — The Ambitious IELTS Candidate

| Attribute | Detail |
|-----------|--------|
| **Age** | 24 |
| **Location** | Dhaka, Bangladesh |
| **Occupation** | Junior Software Developer |
| **Goal** | Score Band 7.0+ in IELTS Speaking for Canadian PR application |
| **Current Behavior** | Practices with YouTube videos, occasionally speaks English with friends, uses free apps for grammar but finds no good speaking practice tool |
| **Pain Points** | No one to practice with regularly; doesn't know her current level; can't identify specific weaknesses; professional coaching is expensive ($30–80/session) |
| **Tech Comfort** | High — uses Telegram daily, comfortable with bots and voice messages |
| **Willingness to Pay** | $5–15/month for a tool that provides real, measurable improvement |
| **Success Criteria** | Clear breakdown of her band score by criterion, specific exercises targeting her weakest areas, visible improvement over weeks |

### Persona 2: Ricardo — The Methodical Self-Studier

| Attribute | Detail |
|-----------|--------|
| **Age** | 31 |
| **Location** | São Paulo, Brazil |
| **Occupation** | Marketing Manager |
| **Goal** | Improve general English fluency for international conferences; considering IELTS as a benchmark |
| **Current Behavior** | Uses Duolingo daily, watches English podcasts, but rarely practices speaking |
| **Pain Points** | Knows grammar and vocabulary from passive learning but freezes when speaking; doesn't know how he sounds to others |
| **Tech Comfort** | High — power Telegram user |
| **Willingness to Pay** | $10–20/month if it demonstrably improves his confidence |
| **Success Criteria** | Fluency metrics over time, pronunciation improvement tracking, confidence-building exercises |

### Persona 3: Fatima — The IELTS Teacher

| Attribute | Detail |
|-----------|--------|
| **Age** | 38 |
| **Location** | Tehran, Iran |
| **Occupation** | English Language Teacher at a language institute |
| **Goal** | Supplement in-class speaking practice with homework tools; track student progress |
| **Current Behavior** | Uses WhatsApp groups for homework, manually assesses speaking recordings |
| **Pain Points** | Can't give individual speaking feedback to 25+ students; no scalable way to assign and track speaking practice |
| **Tech Comfort** | Moderate — uses Telegram for personal communication |
| **Willingness to Pay** | $15–30/month for a teacher dashboard with student tracking |
| **Success Criteria** | Ability to assign topics, review student session summaries, compare student performance |

### Persona 4: Yuki — The Anxious Beginner

| Attribute | Detail |
|-----------|--------|
| **Age** | 19 |
| **Location** | Osaka, Japan |
| **Occupation** | University Student |
| **Goal** | Build basic English speaking confidence before studying abroad |
| **Current Behavior** | Knows English from school but terrified of speaking; practices reading and writing only |
| **Pain Points** | Extreme anxiety about speaking; needs a judgment-free environment; current AI chatbots feel robotic |
| **Tech Comfort** | High — Telegram is her primary messaging app |
| **Willingness to Pay** | Free tier user initially, may convert if the experience is encouraging |
| **Success Criteria** | Friendly, non-intimidating interactions; small wins that build confidence; clear path from A2 to B1 |

---

## 5. User Journeys

### Journey 1: First-Time Evaluation (New User)

```
1. User discovers the bot (via Telegram search, shared link, QR code, or referral)
2. User starts the bot (/start)
3. Bot sends a welcome message explaining what it does, how it works, and what to expect
4. Bot presents language selection for interface (if supported) or begins in English
5. Bot asks 3–4 onboarding questions:
   - "What is your primary goal?" (IELTS prep / General improvement / Work / Study abroad)
   - "How often do you practice speaking English?" (Daily / A few times a week / Rarely / Never)
   - "How would you rate your English level?" (Beginner / Intermediate / Advanced / Not sure)
6. Bot explains the evaluation format:
   - "I'll conduct a short speaking evaluation similar to IELTS Part 1."
   - "I'll ask you a few questions. Just record a voice message for each one."
   - "The whole thing takes about 3–5 minutes."
7. Bot sends the first question: "Let's begin! Tell me about where you live and what you like about it."
8. User records and sends a voice message
9. Bot acknowledges: "Great, thank you! [thumbs up emoji]"
10. Bot sends the second question: "Do you enjoy cooking? Why or why not?"
11. User records and sends a voice message
12. Bot sends the third question: "What do you usually do on weekends?"
13. User records and sends a voice message
14. Bot sends a "processing" indicator: "Analyzing your speaking… This takes about 15–30 seconds ⏳"
15. Bot delivers the comprehensive evaluation report (see Section 6 for full content)
16. Bot offers follow-up actions:
    - "Would you like to: [Try a Part 2 long turn] [Practice weak areas] [See your progress] [Share results]"
17. User selects an option and continues or exits
```

### Journey 2: Returning User — Targeted Practice

```
1. User opens the bot (/start or existing chat)
2. Bot recognizes returning user and greets them by name
3. Bot shows a quick summary: "Last time, your estimated band was 6.0. Your weakest area was Fluency."
4. Bot offers options:
    - "What would you like to practice today?"
    - [Full mock evaluation] [Fluency practice] [Pronunciation drill] [Vocabulary building] [Random topic]
5. User selects "Fluency practice"
6. Bot provides a Part 2 cue card: "Describe a place you visited recently. You have 1 minute to prepare. I'll time you. When ready, send a voice message of at least 1 minute."
7. User prepares (optionally sends notes for feedback), then records response
8. Bot analyzes and provides targeted fluency feedback:
    - Speech rate (words per minute)
    - Pause count and duration
    - Filler word usage
    - Comparison to previous session
9. Bot offers a follow-up exercise: "Try again with a 90-second minimum. Focus on reducing 'uh' and 'um'."
10. User retries, sees improvement metrics
```

### Journey 3: Returning User — Progress Tracking

```
1. User taps /progress or selects from menu
2. Bot displays a progress dashboard:
    - "📊 Your Progress Over 2 Weeks"
    - Chart showing estimated band scores over time
    - Dimension-by-dimension trend (Fluency ↑, Grammar →, Pronunciation ↑, Vocabulary ↓)
    - "Your estimated band has improved from 5.5 to 6.0 in 14 days"
3. Bot highlights: "Your biggest improvement: Pronunciation (+0.5). Your next focus area: Vocabulary range."
4. Bot suggests: "Here are 3 personalized exercises based on your history."
5. User selects an exercise and begins practice
```

### Journey 4: Teacher Assigning Practice to Students

```
1. Teacher opens the bot, identifies as a teacher during onboarding
2. Teacher accesses /teacher dashboard
3. Teacher creates a student group or shares a unique link for students to join
4. Teacher assigns a topic: "IELTS Part 2 — Describe a skill you'd like to learn"
5. Students receive the assignment in the bot
6. Students complete the speaking task and receive individual feedback
7. Teacher views aggregated results: class average, distribution, individual summaries
8. Teacher identifies students who need additional support
```

---

## 6. Complete Speaking Evaluation Workflow

### 6.1 Session Initiation

| Step | System Action | User Action | Timing |
|------|--------------|-------------|--------|
| 1 | Receive `/start` or conversation trigger | Taps start or sends message | T+0s |
| 2 | Identify user (new vs. returning) | — | T+0–1s |
| 3 | For new users: show onboarding flow | Complete onboarding | T+1–60s |
| 4 | For returning users: show greeting + last session summary | — | T+1–2s |
| 5 | Select evaluation mode | User selects or is auto-directed | T+2–10s |

### 6.2 Evaluation Modes (MVP)

**Mode A: Quick Check (3–4 minutes)**  
- 3 Part 1–style questions  
- Suitable for quick daily practice  
- Produces a simplified report  

**Mode B: Full Mock Evaluation (11–14 minutes)**  
- Mirrors real IELTS Speaking test structure:  
  - **Part 1** (4–5 min): 4–5 general questions  
  - **Part 2** (3–4 min): 1 cue card topic with preparation time and 1–2 minute response  
  - **Part 3** (4–5 min): 2–3 follow-up discussion questions  
- Produces a comprehensive IELTS-style report  

**Mode C: Focused Practice (variable)**  
- Targets a specific dimension (pronunciation, fluency, vocabulary)  
- 3–5 targeted prompts  
- Produces a dimension-specific report with drills  

### 6.3 Question Delivery System

| Component | Description |
|-----------|-------------|
| **Question Bank** | 500+ questions organized by IELTS Part, topic category, and difficulty level (A1–C2). Questions must feel natural and exam-realistic. |
| **Topic Categories** | Home & Living, Education, Work, Travel, Technology, Environment, Health, Culture, Entertainment, Food, Relationships, Future Plans, Abstract/Opinion |
| **Difficulty Calibration** | Part 1 questions target A2–B2; Part 2 cue cards target B1–C1; Part 3 questions target B2–C2. Adaptive selection based on user's estimated level. |
| **Question Selection Logic** | Avoid repetition of recently used topics. Rotate categories. Adapt complexity based on user's performance in earlier parts of the same session. |
| **Cue Card Format** | "Describe [topic]. You should say: [point 1], [point 2], [point 3], and explain [extension]." Standard IELTS Part 2 format. |
| **Preparation Timer** | For Part 2, allow 1 minute of preparation time with a visible countdown, then prompt the user to begin speaking. |

### 6.4 Voice Message Processing Pipeline

| Step | Action | Description |
|------|--------|-------------|
| 1 | **Receive Voice Message** | Bot receives voice message via Telegram API (OGG/Opus format). |
| 2 | **Download & Validate** | Download the audio file. Validate: is it speech? Is it English? Is it long enough? Is audio quality sufficient? |
| 3 | **Transcription (ASR)** | Run speech-to-text to produce a word-level transcript with timestamps and confidence scores. |
| 4 | **Pronunciation Assessment** | Phoneme-level analysis comparing against native speaker models. Score: accuracy, fluency, prosody, completeness. |
| 5 | **Fluency Analysis** | Calculate: speech rate (WPM), pause count/duration, filler word count, hesitation patterns, false starts, self-corrections. |
| 6 | **Grammar Analysis** | NLP-based assessment of grammatical range and accuracy. Identify: tense errors, subject-verb agreement, article usage, sentence structure variety. |
| 7 | **Vocabulary Analysis** | Measure: lexical diversity (type-token ratio), topic-appropriate vocabulary, paraphrasing ability, advanced word usage, repetition. |
| 8 | **Coherence Analysis** | Assess: logical flow, use of linking devices, topic development, relevance to the question, organizational structure. |
| 9 | **Confidence & Delivery Analysis** | Measure: vocal energy, pitch variation, speaking pace consistency, assertive vs. uncertain language patterns. |
| 10 | **Composite Scoring** | Weight and combine all dimension scores into an estimated IELTS band score (0–9 with 0.5 increments) and CEFR level. |
| 11 | **Feedback Generation** | Generate structured feedback combining quantitative scores with qualitative, actionable advice. |
| 12 | **Deliver Report** | Format and send the evaluation report to the user via Telegram message. |

### 6.5 Evaluation Report Structure

The report is delivered as a series of formatted Telegram messages (respecting the 4,096-character limit per message):

**Message 1: Score Overview**

```
🎯 EVALUATION COMPLETE

📊 Estimated IELTS Band: 6.5
🏷 CEFR Level: B2+

Dimension Scores:
━━━━━━━━━━━━━━━━━━━━━━━━
🗣 Fluency & Coherence:    7.0 ████████████░░
📖 Vocabulary:             6.0 ██████████░░░░
📐 Grammar:                6.5 ███████████░░░
🎙 Pronunciation:          6.0 ██████████░░░░
━━━━━━━━━━━━━━━━━━━━━━━━

⏱ Speech Rate: 142 WPM
🔇 Pause Ratio: 12%
🔁 Fillers Used: 8
```

**Message 2: Detailed Dimension Feedback**

```
💡 DETAILED FEEDBACK

🗣 Fluency & Coherence (Band 7.0)
✅ Strong: Spoke at length without excessive prompting
✅ Strong: Used linking devices effectively ("moreover," "on the other hand")
⚠️ Improve: Three pauses exceeding 3 seconds disrupted flow
⚠️ Improve: Two instances of restarting sentences

📖 Vocabulary (Band 6.0)
✅ Strong: Used topic-specific words ("sustainable," "infrastructure")
✅ Strong: Paraphrased when uncertain ("the thing you use for... a smartphone")
⚠️ Improve: Repeated "good" 7 times — try synonyms (excellent, outstanding, remarkable)
⚠️ Improve: Limited idiomatic expressions

📐 Grammar (Band 6.5)
✅ Strong: Mixed simple and complex sentences
✅ Strong: Correct use of conditional structures
⚠️ Improve: Inconsistent article usage ("I went to shop" → "I went to the shop")
⚠️ Improve: Past tense irregular verbs ("I goed" → "I went")

🎙 Pronunciation (Band 6.0)
✅ Strong: Clear word-level pronunciation
✅ Strong: Appropriate sentence stress on key words
⚠️ Improve: Intonation drops at the end of statements — keep energy consistent
⚠️ Improve: Difficulty with "th" sounds (→ try: "think," "that" practice)
```

**Message 3: Actionable Next Steps**

```
🎯 YOUR NEXT STEPS

Priority 1 — Vocabulary Expansion
• Practice: Replace "good" with 3 alternatives in your next session
• Exercise: Describe your morning using 5 advanced adjectives
• Resource: [Link to vocabulary builder]

Priority 2 — Pause Reduction  
• Practice: Record yourself for 2 minutes on any topic. Aim for < 3 pauses.
• Technique: Plan your answer in your head for 3 seconds before speaking
• Exercise: 60-second continuous speech challenge

Priority 3 — Article Usage
• Practice: Re-read your transcript and identify every missing/wrong article
• Rule to remember: "the" for specific, "a/an" for first mentions
• Exercise: Describe your home, focusing on correct articles
```

**Message 4: Follow-Up Actions**

```
What would you like to do next?

[🔄 Try Another Evaluation]
[📝 Practice Weak Areas]  
[📈 View Full Progress]
[📤 Share My Score]
[🏠 Main Menu]
```

### 6.6 Post-Evaluation Actions

| Action | Description |
|--------|-------------|
| **Save Results** | Store the complete evaluation (transcript, scores, analysis) in the user's history. |
| **Update Progress** | Update the user's historical score trend and dimension trends. |
| **Generate Exercises** | Create 2–3 personalized practice exercises based on the user's weakest dimensions. |
| **Trigger Follow-Up** | If this is the user's first evaluation, send a "come back tomorrow" reminder (opt-in). |
| **Share Results** | Allow the user to share a summary card (image) of their scores on Telegram or other platforms. |
| **Referral Prompt** | After a positive session, gently prompt: "Know someone preparing for IELTS? Share this bot!" |

---

## 7. MVP Feature List

### Core Features

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F01 | **Bot Start & Onboarding** | P0 | `/start` command, welcome message, 3-question onboarding to understand user goals and level. |
| F02 | **Voice Message Reception** | P0 | Receive, download, and process Telegram voice messages. |
| F03 | **Quick Evaluation Mode** | P0 | 3-question evaluation (Part 1 style) producing a band estimate and feedback. |
| F04 | **Full Mock Evaluation Mode** | P0 | Complete 3-part IELTS-style evaluation (11–14 min) with comprehensive report. |
| F05 | **Speech-to-Text Transcription** | P0 | Accurate transcription of user voice messages with timestamps. |
| F06 | **Pronunciation Assessment** | P0 | Phoneme-level pronunciation scoring against native speaker models. |
| F07 | **Fluency Analysis** | P0 | Measurement of speech rate, pauses, fillers, hesitation patterns. |
| F08 | **Grammar Assessment** | P0 | NLP-based grammatical range and accuracy evaluation. |
| F09 | **Vocabulary Assessment** | P0 | Lexical diversity, range, and appropriateness scoring. |
| F10 | **Coherence Assessment** | P0 | Evaluation of logical flow, relevance, and organization. |
| F11 | **Composite Band Scoring** | P0 | Weighted combination of all dimensions into an IELTS band estimate (0–9, 0.5 increments). |
| F12 | **CEFR Level Mapping** | P0 | Map estimated band to CEFR level (A1–C2). |
| F13 | **Detailed Feedback Report** | P0 | Multi-message structured report with scores, strengths, weaknesses, and actionable advice. |
| F14 | **Question Bank** | P0 | 500+ IELTS-realistic questions organized by Part, topic, and difficulty. |
| F15 | **User Profile & History** | P0 | Store user data, session history, and score progression. |
| F16 | **Progress Tracking** | P0 | Visual representation of score trends over time with dimension breakdowns. |
| F17 | **Confidence/Delivery Scoring** | P0 | Analysis of vocal energy, pitch variation, and assertiveness. |
| F18 | **Language Detection** | P0 | Verify the spoken language is English before processing. |
| F19 | **Bot Menu Commands** | P0 | Standard Telegram bot menu: /start, /evaluate, /progress, /help, /settings. |
| F20 | **Session Feedback Loop** | P0 | Personalized exercises generated based on evaluation results. |

### Essential Supporting Features

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F21 | **Audio Quality Check** | P0 | Detect and handle poor audio quality (too quiet, too noisy, too short, too long). |
| F22 | **Rate Limiting (User)** | P0 | Limit evaluations per user per time period (free tier). |
| F23 | **Error Handling & Recovery** | P0 | Graceful handling of processing failures with user-friendly error messages. |
| F24 | **User Settings** | P1 | Allow users to configure preferences (notification timing, difficulty level, focus areas). |
| F25 | **Cue Card Timer (Part 2)** | P0 | 1-minute preparation timer with countdown for Part 2 topics. |
| F26 | **Anti-Cheating Measures** | P1 | Detect if user is reading a script vs. speaking naturally. |
| F27 | **Evaluation Cancellation** | P1 | Allow user to cancel a session mid-evaluation without penalty. |
| F28 | **Typing Alternative (Partial)** | P2 | Allow text input for users who cannot send voice messages (reduced assessment scope). |

---

## 8. Advanced Features (Post-MVP)

### Phase 2 Features

| ID | Feature | Description |
|----|---------|-------------|
| AF01 | **Interactive Speaking Practice** | AI conducts a live conversational practice (not just Q&A) with follow-up questions based on responses. |
| AF02 | **Accent Analysis** | Identify the user's accent and provide accent-specific tips for clarity improvement. |
| AF03 | **Comparison Reports** | Compare two sessions side-by-side to visualize specific improvements. |
| AF04 | **Leaderboards & Gamification** | Weekly/monthly leaderboards, achievement badges, streaks, and XP points. |
| AF05 | **Teacher Dashboard** | Multi-student management, assignment creation, progress monitoring, and bulk reporting. |
| AF06 | **Custom Evaluation Topics** | Users or teachers can input custom topics/questions for evaluation. |
| AF07 | **Speaking Partner Matching** | Match two users for a practice conversation, each receiving individual feedback. |
| AF08 | **IELTS Writing Extension** | Expand to IELTS Writing Task 1 & Task 2 evaluation. |
| AF09 | **IELTS Listening Extension** | Listening comprehension exercises and scoring. |
| AF10 | **IELTS Reading Extension** | Reading comprehension evaluation. |
| AF11 | **Subscription & Payments** | Premium tier with unlimited evaluations, advanced analytics, and priority processing. |
| AF12 | **Multi-Language UI** | Interface localization for Hindi, Bengali, Arabic, Vietnamese, Portuguese, Turkish, Japanese. |
| AF13 | **Audio Playback of Evaluation** | Replay the user's voice message with highlighted problematic segments. |
| AF14 | **Daily Speaking Challenges** | Push notification with a daily topic; community voting on best responses. |
| AF15 | **Certification Reports** | Generate downloadable PDF certificates of estimated proficiency. |
| AF16 | **Integration with LMS** | Export progress data to Moodle, Canvas, or other Learning Management Systems. |
| AF17 | **Web App Interface** | Telegram Web App for richer UI (charts, settings, detailed transcripts). |
| AF18 | **Custom Practice Plans** | AI-generated multi-day study plans based on initial assessment and goals. |
| AF19 | **Voice Cloning for Model Answers** | Generate audio of how a model answer would sound for comparison. |
| AF20 | **Real-time Pronunciation Coach** | Live feedback during speech (requires Telegram Web App or streaming). |

---

## 9. Functional Requirements

### 9.1 User Management

| ID | Requirement |
|----|-------------|
| FR-UM-01 | The system shall automatically create a user profile upon first interaction via `/start`. |
| FR-UM-02 | The system shall store user Telegram ID, username (if available), first name, language preference, onboarding answers, and account creation timestamp. |
| FR-UM-03 | The system shall recognize returning users and display a personalized greeting with their name. |
| FR-UM-04 | The system shall allow users to reset their profile and progress via `/reset`. |
| FR-UM-05 | The system shall support user data export upon request (GDPR compliance). |
| FR-UM-06 | The system shall allow users to delete their account and all associated data via `/delete`. |

### 9.2 Voice Processing

| ID | Requirement |
|----|-------------|
| FR-VP-01 | The system shall accept Telegram voice messages (OGG/Opus format). |
| FR-VP-02 | The system shall reject voice messages shorter than 2 seconds with a friendly prompt to record again. |
| FR-VP-03 | The system shall reject voice messages longer than 3 minutes for Quick Mode and 5 minutes per individual response for Full Mode. |
| FR-VP-04 | The system shall validate that the audio contains speech (not silence, music, or non-speech audio). |
| FR-VP-05 | The system shall detect the language of the speech and process only if English is detected. |
| FR-VP-06 | The system shall assess audio quality (signal-to-noise ratio) and prompt the user to re-record if quality is insufficient. |
| FR-VP-07 | The system shall provide a processing indicator (typing action or "analyzing" message) while processing audio. |
| FR-VP-08 | The system shall process a single voice message and return results within 30 seconds under normal load. |

### 9.3 Evaluation Engine

| ID | Requirement |
|----|-------------|
| FR-EV-01 | The system shall support three evaluation modes: Quick Check, Full Mock, and Focused Practice. |
| FR-EV-02 | The system shall select questions from the question bank based on mode, topic rotation, and user level. |
| FR-EV-03 | The system shall not repeat the same question within a 7-day window for the same user. |
| FR-EV-04 | For Part 2, the system shall provide a 1-minute preparation timer and prompt the user to begin speaking. |
| FR-EV-05 | The system shall accept and evaluate the Part 2 response (1–2 minutes of continuous speech). |
| FR-EV-06 | For Part 3, the system shall select 2–3 abstract/discussion questions thematically linked to the Part 2 topic. |
| FR-EV-07 | The system shall produce dimension scores (0–9 in 0.5 increments) for Fluency, Vocabulary, Grammar, and Pronunciation. |
| FR-EV-08 | The system shall calculate a composite band score as the average of the four dimension scores, rounded to the nearest 0.5. |
| FR-EV-09 | The system shall map the band score to a CEFR level using established equivalencies. |
| FR-EV-10 | The system shall provide at least 3 specific, actionable improvement suggestions per evaluation. |
| FR-EV-11 | The system shall generate 2–3 personalized practice exercises per evaluation targeting the user's weakest dimensions. |
| FR-EV-12 | The system shall detect and report filler words, self-corrections, false starts, and long pauses in the transcript. |

### 9.4 Reporting

| ID | Requirement |
|----|-------------|
| FR-RP-01 | The evaluation report shall be delivered within 30 seconds of receiving the final voice message. |
| FR-RP-02 | Reports shall respect Telegram's 4,096-character message limit by splitting across multiple messages. |
| FR-RP-03 | Each report shall include: band score, CEFR level, four dimension scores, transcript, strengths, weaknesses, and next steps. |
| FR-RP-04 | Reports shall use visual formatting (emojis, progress bars, line separators) for readability. |
| FR-RP-05 | The system shall provide a shareable summary card (text or image) of the evaluation result. |

### 9.5 Progress Tracking

| ID | Requirement |
|----|-------------|
| FR-PT-01 | The system shall store all evaluation results with timestamps. |
| FR-PT-02 | The system shall display a progress summary showing band score trend over time. |
| FR-PT-03 | The system shall show dimension-specific trends (fluency, grammar, vocabulary, pronunciation). |
| FR-PT-04 | The system shall highlight improvements and areas of decline between sessions. |
| FR-PT-05 | The system shall provide a `/progress` command to access the progress dashboard at any time. |

---

## 10. Non-Functional Requirements

### 10.1 Performance

| ID | Requirement |
|----|-------------|
| NFR-PF-01 | Voice message processing shall complete within 30 seconds for 95% of requests under normal load. |
| NFR-PF-02 | The system shall support at least 1,000 concurrent evaluation sessions. |
| NFR-PF-03 | Response latency for non-audio interactions (commands, menus) shall be under 2 seconds. |
| NFR-PF-04 | The system shall gracefully degrade performance under extreme load (queue requests rather than fail). |

### 10.2 Availability

| ID | Requirement |
|----|-------------|
| NFR-AV-01 | The system shall maintain 99.5% uptime (excluding scheduled maintenance). |
| NFR-AV-02 | Scheduled maintenance windows shall occur during lowest-usage hours (announced 48 hours in advance). |
| NFR-AV-03 | The system shall implement health checks and automatic recovery for critical services. |

### 10.3 Reliability

| ID | Requirement |
|----|-------------|
| NFR-RL-01 | No evaluation data shall be lost once a voice message is received. |
| NFR-RL-02 | Failed evaluations shall be automatically retried up to 2 times before notifying the user. |
| NFR-RL-03 | The system shall maintain data durability of 99.999% for user profiles and evaluation results. |

### 10.4 Usability

| ID | Requirement |
|----|-------------|
| NFR-US-01 | The bot shall be usable without any tutorial after the onboarding flow. |
| NFR-US-02 | All user-facing messages shall use clear, simple English (CEFR A2 level for instructions). |
| NFR-US-03 | The bot shall provide inline help (`/help`) explaining all available commands at any time. |
| NFR-US-04 | Error messages shall be actionable and empathetic, never technical. |

### 10.5 Compliance

| ID | Requirement |
|----|-------------|
| NFR-CM-01 | The system shall comply with GDPR for users in the European Union. |
| NFR-CM-02 | The system shall comply with Telegram's Bot API Terms of Service. |
| NFR-CM-03 | Voice data processing shall comply with applicable data protection regulations in target markets. |

---

## 11. AI Requirements

### 11.1 Speech-to-Text (ASR)

| ID | Requirement |
|----|-------------|
| AI-ASR-01 | The ASR system shall achieve ≥90% word accuracy for native and near-native speakers, and ≥80% for intermediate non-native speakers. |
| AI-ASR-02 | The ASR system shall provide word-level timestamps for alignment with audio. |
| AI-ASR-03 | The ASR system shall provide per-word confidence scores. |
| AI-ASR-04 | The ASR system shall handle diverse accents common in IELTS test-taker populations (South Asian, East Asian, Southeast Asian, Middle Eastern, Latin American, African). |
| AI-ASR-05 | The ASR system shall detect and correctly transcribe filler words (um, uh, like, you know, etc.). |

### 11.2 Pronunciation Assessment

| ID | Requirement |
|----|-------------|
| AI-PR-01 | The system shall score pronunciation at the phoneme level, identifying specific sounds that deviate from native norms. |
| AI-PR-02 | The system shall assess: phoneme accuracy, word stress, sentence stress, intonation patterns, and rhythm. |
| AI-PR-03 | The system shall provide phoneme-level visual feedback (highlighting correct/incorrect sounds). |
| AI-PR-04 | The system shall handle accented English and distinguish between acceptable accent variation and intelligibility-impairing pronunciation. |

### 11.3 Fluency Analysis

| ID | Requirement |
|----|-------------|
| AI-FL-01 | The system shall calculate: speech rate (words per minute), articulation rate (syllables per second of speech time). |
| AI-FL-02 | The system shall detect and classify pauses: silent pauses, filled pauses, unfilled mid-sentence pauses. |
| AI-FL-03 | The system shall detect filler words and count frequency. |
| AI-FL-04 | The system shall detect self-corrections and false starts. |
| AI-FL-05 | The system shall calculate a pause-to-speech ratio. |

### 11.4 Grammar & Vocabulary NLP

| ID | Requirement |
|----|-------------|
| AI-NLP-01 | The system shall identify grammatical errors by category (tense, agreement, articles, prepositions, word order, etc.). |
| AI-NLP-02 | The system shall assess grammatical range (proportion of simple vs. complex sentence structures). |
| AI-NLP-03 | The system shall calculate lexical diversity metrics (type-token ratio, hapax legomena ratio). |
| AI-NLP-04 | The system shall identify vocabulary strengths (topic-appropriate terms, paraphrasing) and weaknesses (repetition, overly simple word choice). |
| AI-NLP-05 | The system shall detect and evaluate use of collocations and idiomatic expressions. |

### 11.5 Coherence Analysis

| ID | Requirement |
|----|-------------|
| AI-CO-01 | The system shall evaluate logical flow and organization of ideas within a response. |
| AI-CO-02 | The system shall detect and evaluate use of cohesive devices (linking words, connectors, reference words). |
| AI-CO-03 | The system shall assess relevance of the response to the question asked. |
| AI-CO-04 | The system shall evaluate development and elaboration of ideas (adequate vs. underdeveloped). |

### 11.6 Scoring Model

| ID | Requirement |
|----|-------------|
| AI-SC-01 | The scoring model shall produce band scores consistent with IELTS examiner standards (validated against human examiner benchmarks). |
| AI-SC-02 | The scoring model shall use the four IELTS criteria with equal weighting by default. |
| AI-SC-03 | The system shall provide confidence intervals for band estimates (e.g., "Estimated 6.5, likely range 6.0–7.0"). |
| AI-SC-04 | The system shall be regularly calibrated against human examiner scores to maintain accuracy. |
| AI-SC-05 | The scoring model shall be transparent in its methodology (explainable scoring). |

### 11.7 Feedback Generation

| ID | Requirement |
|----|-------------|
| AI-FB-01 | Feedback shall be generated using a combination of template-based and LLM-generated content. |
| AI-FB-02 | Feedback shall be specific (reference exact words/phrases from the user's speech). |
| AI-FB-03 | Feedback shall be constructive and encouraging, never discouraging. |
| AI-FB-04 | Feedback shall include at least 2 positive observations and 2 areas for improvement per evaluation. |
| AI-FB-05 | Feedback shall include actionable next steps, not just observations. |

---

## 12. Security Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| SEC-01 | All data in transit shall be encrypted using TLS 1.2+. | P0 |
| SEC-02 | All data at rest shall be encrypted using AES-256 or equivalent. | P0 |
| SEC-03 | Voice recordings shall be stored for no longer than 90 days unless the user opts in to longer retention. | P0 |
| SEC-04 | Users shall be able to delete all their data (including voice recordings) at any time. | P0 |
| SEC-05 | API keys and credentials shall be stored in a secure secrets manager, never in code. | P0 |
| SEC-06 | The system shall implement rate limiting to prevent abuse (max 20 evaluations/day for free users). | P0 |
| SEC-07 | The system shall log all administrative actions for audit purposes. | P1 |
| SEC-08 | The system shall implement bot token rotation procedures. | P1 |
| SEC-09 | The system shall not store or process voice messages from users who have not consented to data processing. | P0 |
| SEC-10 | The system shall implement input sanitization to prevent injection attacks via user messages. | P0 |
| SEC-11 | The system shall implement DDoS protection and traffic filtering. | P1 |
| SEC-12 | The system shall undergo a security audit before launch. | P0 |

---

## 13. Scalability Requirements

| ID | Requirement |
|----|-------------|
| SC-01 | The architecture shall support horizontal scaling to handle 10,000+ concurrent evaluation sessions within 6 months of launch. |
| SC-02 | The system shall auto-scale based on demand (queue depth, CPU utilization, API call volume). |
| SC-03 | The question bank shall be served from a cached layer to avoid database bottlenecks. |
| SC-04 | Voice message processing shall be decoupled from the bot webhook handler via a message queue. |
| SC-05 | The system shall support multiple bot instances behind a load balancer for the webhook endpoint. |
| SC-06 | Database architecture shall support partitioning by user or time for query performance at scale. |
| SC-07 | The system shall implement CDN caching for any static assets (shared images, etc.). |
| SC-08 | The system shall be designed to support geographic distribution of processing nodes for latency reduction. |

---

## 14. Administrator Requirements

### 14.1 Admin Dashboard

| ID | Requirement |
|----|-------------|
| ADM-01 | The system shall provide a web-based admin dashboard (accessible via authenticated URL). |
| ADM-02 | The dashboard shall display real-time metrics: active users, evaluations in progress, queue depth, error rates. |
| ADM-03 | The dashboard shall display user growth metrics (daily/weekly/monthly active users, new registrations, retention). |
| ADM-04 | The dashboard shall provide user lookup by Telegram ID, username, or name. |
| ADM-05 | The dashboard shall allow admins to view individual user profiles, session history, and evaluation details. |

### 14.2 Content Management

| ID | Requirement |
|----|-------------|
| ADM-06 | The system shall allow admins to add, edit, and remove questions from the question bank. |
| ADM-07 | The system shall support bulk import/export of questions via CSV/JSON. |
| ADM-08 | The system shall allow admins to categorize and tag questions by topic, difficulty, and IELTS Part. |

### 14.3 System Management

| ID | Requirement |
|----|-------------|
| ADM-09 | The system shall allow admins to configure rate limits per tier (free/premium). |
| ADM-10 | The system shall allow admins to send broadcast messages to all users or user segments. |
| ADM-11 | The system shall provide a feature flag system for gradual rollout of new features. |
| ADM-12 | The system shall provide centralized logging and error tracking accessible from the dashboard. |
| ADM-13 | The system shall allow admins to trigger manual re-evaluation of specific sessions for quality auditing. |

### 14.4 Quality Assurance

| ID | Requirement |
|----|-------------|
| ADM-14 | The system shall maintain a gold-standard evaluation set (human-scored samples) for ongoing accuracy measurement. |
| ADM-15 | The dashboard shall display AI vs. human examiner score correlation metrics. |
| ADM-16 | The system shall allow admins to flag and review evaluations with anomalous scores. |

---

## 15. Analytics Requirements

### 15.1 Product Analytics

| ID | Metric | Description |
|----|--------|-------------|
| AN-01 | **Daily Active Users (DAU)** | Unique users who complete at least one interaction per day. |
| AN-02 | **Monthly Active Users (MAU)** | Unique users who complete at least one interaction per month. |
| AN-03 | **Session Completion Rate** | % of started evaluations that are completed (user sends voice message for all questions). |
| AN-04 | **Average Session Duration** | Mean time from first question to final report delivery. |
| AN-05 | **Retention Rate (D1, D7, D30)** | % of users returning after 1, 7, and 30 days. |
| AN-06 | **Evaluation Frequency** | Average number of evaluations per user per week. |
| AN-07 | **Mode Distribution** | % of sessions using Quick vs. Full vs. Focused mode. |
| AN-08 | **Feature Adoption** | Usage rates of secondary features (progress tracking, sharing, exercises). |

### 15.2 AI Quality Analytics

| ID | Metric | Description |
|----|--------|-------------|
| AN-09 | **Processing Success Rate** | % of voice messages successfully processed without error. |
| AN-10 | **Average Processing Time** | Mean time from voice message receipt to report delivery. |
| AN-11 | **ASR Confidence Score** | Average transcription confidence across all evaluations. |
| AN-12 | **Language Detection Accuracy** | % of correctly identified English vs. non-English audio. |
| AN-13 | **Score Distribution** | Distribution of band scores across all users (should approximate normal distribution centered around 5.5–6.0). |

### 15.3 User Behavior Analytics

| ID | Metric | Description |
|----|--------|-------------|
| AN-14 | **Drop-off Points** | Where in the evaluation flow users abandon sessions. |
| AN-15 | **Re-recording Rate** | % of voice messages re-recorded (indicates UX friction or audio quality issues). |
| AN-16 | **Exercise Completion Rate** | % of generated exercises that users actually attempt. |
| AN-17 | **Share Rate** | % of evaluations where users share results. |
| AN-18 | **Referral Conversion** | % of new users who arrive via shared links. |

### 15.4 Revenue Analytics (Pre-Monetization Tracking)

| ID | Metric | Description |
|----|--------|-------------|
| AN-19 | **Free Tier Usage Pattern** | Understanding how free users consume evaluations to inform premium pricing. |
| AN-20 | **Engagement Depth** | Correlation between evaluation frequency and feature usage depth. |

---

## 16. Edge Cases

### 16.1 Voice Message Edge Cases

| # | Edge Case | Expected Behavior |
|---|-----------|-------------------|
| EC-01 | User sends a text message instead of voice | Bot responds: "I need to hear your voice! Please record and send a voice message for this question." |
| EC-02 | Voice message is less than 2 seconds | Bot responds: "That was very short! Please record a longer response — at least a few sentences." |
| EC-03 | Voice message is silent or near-silent | Bot responds: "I couldn't hear anything in your message. Please check your microphone and try again." |
| EC-04 | Voice message contains music, noise, or non-speech | Bot responds: "I need to hear spoken English for the evaluation. Please record yourself speaking." |
| EC-05 | Voice message is in a language other than English | Bot responds: "The evaluation is in English. Please record your response in English." |
| EC-06 | Voice message is extremely noisy/unintelligible | Bot responds: "The audio quality is too low for an accurate evaluation. Please try recording in a quieter environment." |
| EC-07 | User sends an audio file instead of a voice message | Bot processes the audio file if it's a valid format; otherwise requests a voice message. |
| EC-08 | Voice message exceeds maximum duration | Bot accepts it but truncates analysis to the first X minutes with a note. |
| EC-09 | User sends multiple voice messages for one question | Bot processes only the last one (most recent) and notes: "I'll evaluate your most recent recording." |
| EC-10 | User sends a forwarded voice message | Bot processes it but may add a disclaimer about originality. |
| EC-11 | User is in a group chat | Bot responds only to direct messages, ignores group messages unless explicitly added as admin. |
| EC-12 | User sends a video note (round video) | Bot extracts audio from the video and processes it. |

### 16.2 Evaluation Flow Edge Cases

| # | Edge Case | Expected Behavior |
|---|-----------|-------------------|
| EC-13 | User abandons session mid-evaluation | Bot saves partial progress. Next interaction: "Would you like to continue where you left off or start fresh?" |
| EC-14 | User sends answer to a previous question after moving to the next | Bot ignores the late response and continues with the current question. |
| EC-15 | User skips a question (doesn't respond for 5 minutes) | Bot sends a gentle reminder after 2 minutes, then auto-advances after 5 minutes with a note: "Moving on to the next question." |
| EC-16 | User asks the bot to repeat the question | Bot sends the question again (max 2 repeats per question). |
| EC-17 | User asks the bot to explain the question in simpler terms | Bot provides a simplified paraphrase of the question. |
| EC-18 | User gives a one-word answer | Bot accepts it but notes in the evaluation: "Response was very brief; this impacts fluency and coherence scores." |
| EC-19 | User tries to trick the bot (speaks gibberish intentionally) | Detection via low ASR confidence and low pronunciation scores. Bot notes: "Could not fully analyze the response." |
| EC-20 | User switches to another language mid-response | Bot processes the English portions and notes code-switching. |
| EC-21 | User's response is clearly scripted/read | Anti-cheating detection triggers. Bot notes potential scripted content. |
| EC-22 | User starts a new evaluation while one is in progress | Bot asks: "You have an evaluation in progress. Would you like to continue it or start a new one?" |

### 16.3 Technical Edge Cases

| # | Edge Case | Expected Behavior |
|---|-----------|-------------------|
| EC-23 | AI processing service is down | Bot queues the request, notifies user: "We're experiencing high demand. Your evaluation will be ready in [estimated time]." |
| EC-24 | Telegram API is unreachable | Bot retries with exponential backoff. Logs the failure for monitoring. |
| EC-25 | User's Telegram client doesn't support voice messages | Bot provides a text-based alternative (reduced scope) or directs to a web app. |
| EC-26 | Multiple users send voice messages simultaneously at scale | Queue system processes them in order; no user receives another user's results. |
| EC-27 | User's voice message file_id is already cached (replay) | Bot detects duplicate file_id and re-processes (or returns cached result if within same session). |
| EC-28 | Rate limit is hit for a user | Bot responds: "You've reached your daily limit of X evaluations. Come back tomorrow or upgrade for unlimited access." |
| EC-29 | User sends a very long message text (not voice) | Bot ignores text during evaluation and requests a voice message. |
| EC-30 | Database is temporarily unavailable | Bot returns a friendly error: "Something went wrong. Please try again in a moment." Does not lose any queued work. |

### 16.4 User Behavior Edge Cases

| # | Edge Case | Expected Behavior |
|---|-----------|-------------------|
| EC-31 | User creates multiple accounts | System limits free tier per Telegram user ID. No cross-account sharing. |
| EC-32 | User tries to access premium features without subscribing | Bot explains the feature and offers subscription upgrade. |
| EC-33 | User requests refund | Bot directs to support channel; admin handles manually. |
| EC-34 | User is a minor (under 18) | System collects minimal data; parental consent not required for free tier but noted. |
| EC-35 | User sends inappropriate content | System logs and blocks the user. Admin reviews and decides on permanent ban. |

---

## 17. Assumptions

| # | Assumption | Risk if Invalid |
|---|------------|-----------------|
| A01 | Telegram remains the dominant messaging platform in target markets for the next 2 years. | May need to expand to WhatsApp/WeChat earlier. |
| A02 | Telegram's Bot API will continue to support voice message handling without significant breaking changes. | API changes could require rapid adaptation. |
| A03 | Third-party speech-to-text and pronunciation assessment APIs (Azure, Google, AWS) will remain available and maintain quality for non-native English speakers. | Dependency risk; may need to evaluate alternatives. |
| A04 | The target audience is comfortable interacting with bots for educational purposes. | May need onboarding education if adoption is slow. |
| A05 | AI-generated band scores can approximate human examiner scores with acceptable accuracy (within ±0.5 band). | If accuracy is poor, user trust will erode; may need human review layer. |
| A06 | Users will be willing to record voice messages on Telegram for educational assessment. | Some users may be uncomfortable; text fallback may see higher adoption. |
| A07 | The question bank can be created to effectively mirror real IELTS questions without copyright or legal issues. | Questions must be original/paraphrased, not copied from official IELTS materials. |
| A08 | Users will find value in AI feedback even knowing it's not from a human examiner. | Perceived accuracy affects retention; transparent disclaimers are essential. |
| A09 | Audio quality from mobile devices in target markets (varying microphone quality) will be sufficient for analysis. | Poor audio quality could limit assessment accuracy. |
| A10 | Users in target markets have reliable enough internet connections to send voice messages of 30–120 seconds. | Data/connection constraints could limit voice message size. |
| A11 | IELTS band score estimation from AI can be presented as an "estimate" without regulatory issues related to certified testing. | Legal review needed; strong disclaimers required. |

---

## 18. Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|-----------|--------|------------|
| R01 | **AI scoring inaccuracy** — Users receive band scores that diverge significantly from their actual level, eroding trust. | High | Critical | Validate against human examiners. Provide confidence intervals. Always present scores as estimates. Continuously calibrate. |
| R02 | **Audio quality variability** — Poor microphones, background noise, and compressed audio degrade analysis quality. | High | High | Implement audio quality checks. Guide users to optimal recording conditions. Use noise-robust ASR models. |
| R03 | **Accent bias** — ASR and pronunciation models may perform worse for certain accents, leading to unfair scoring. | Medium | Critical | Use diverse training data. Test with speakers from all target demographics. Provide accent-specific feedback. Monitor score distributions by detected accent. |
| R04 | **Telegram API changes** — Telegram modifies Bot API in ways that break voice message handling or introduce new limitations. | Low | High | Abstract Telegram-specific code. Maintain a thin adapter layer. Monitor Telegram developer changelog. |
| R05 | **Third-party API cost escalation** — Speech processing APIs increase pricing, making the business model unsustainable. | Medium | High | Negotiate volume pricing early. Evaluate self-hosted alternatives. Maintain cost monitoring and alerts. |
| R06 | **Low user retention** — Users try the bot once but don't return because the feedback isn't actionable enough or the experience feels gimmicky. | High | Critical | Invest heavily in feedback quality and exercise personalization. Implement engagement nudges. A/B test feedback formats. |
| R07 | **Scalability bottlenecks** — Voice processing is compute-intensive; sudden viral growth could overwhelm infrastructure. | Medium | High | Design for auto-scaling from day 1. Implement queue-based processing. Load test before launch. |
| R08 | **Privacy concerns** — Users or regulators raise concerns about voice data collection and storage. | Medium | High | Minimize data retention. Implement easy deletion. Clear privacy policy. GDPR compliance from day 1. |
| R09 | **Competitive response** — ELSA, SpeechAce, or Telegram-native competitors launch similar features. | Medium | Medium | Move fast. Build a moat through question bank quality, assessment accuracy, and community. |
| R10 | **Legal/regulatory issues** — Presenting AI-generated "IELTS scores" could be seen as misrepresentation. | Low | Critical | Always label scores as "estimated" and "not affiliated with IELTS." Include clear disclaimers. Legal review before launch. |
| R11 | **Abuse/spam** — Bad actors use the bot for non-educational purposes, consume resources, or send inappropriate content. | Medium | Medium | Implement rate limiting. Content moderation on voice messages. Account blocking capability. |
| R12 | **User language barrier** — Non-English speaking users may not understand English-only bot instructions. | Medium | Medium | Support interface localization in Phase 2. Use simple A2-level English for instructions. |

---

## 19. Success Metrics

### 19.1 North Star Metric

**Weekly Active Evaluations (WAE):** The number of completed evaluation sessions per week. This captures both user acquisition and engagement in a single metric.

### 19.2 Key Performance Indicators (KPIs)

| Category | Metric | MVP Target (Month 3) | Growth Target (Month 6) |
|----------|--------|----------------------|------------------------|
| **Acquisition** | New users per week | 800 | 2,000 |
| **Acquisition** | Total registered users | 10,000 | 30,000 |
| **Engagement** | DAU / MAU ratio | 25% | 30% |
| **Engagement** | Evaluations per active user per week | 3 | 4 |
| **Engagement** | Average session duration (Full Mode) | 12 minutes | 13 minutes |
| **Retention** | D1 retention | 45% | 50% |
| **Retention** | D7 retention | 30% | 35% |
| **Retention** | D30 retention | 15% | 20% |
| **Quality** | Session completion rate | 75% | 85% |
| **Quality** | Processing success rate | 95% | 98% |
| **Quality** | Average processing time | <30 seconds | <20 seconds |
| **Satisfaction** | User-reported satisfaction (via in-bot rating) | 4.0/5.0 | 4.3/5.0 |
| **Satisfaction** | Score accuracy (AI vs. user self-assessment correlation) | r ≥ 0.7 | r ≥ 0.8 |
| **Growth** | Organic referral rate | 10% | 20% |
| **Growth** | Viral coefficient (K-factor) | 0.3 | 0.5 |

### 19.3 Qualitative Success Indicators

- Users describe the bot as "like a real examiner" in feedback or social media.
- Teachers recommend the bot to students unprompted.
- Users share evaluation results on social media voluntarily.
- The bot appears in "IELTS preparation" recommendation lists on Telegram channels and forums.

---

## 20. User Experience Principles

### 20.1 Core Principles

| # | Principle | Description |
|---|-----------|-------------|
| UX-01 | **Examiner, Not Chatbot** | Every interaction should feel like talking to a professional examiner, not chatting with an AI. Language is formal but warm. Structure is clear. There is no unnecessary small talk during evaluations. |
| UX-02 | **Zero Friction to First Value** | A new user should receive their first evaluation result within 3 minutes of discovering the bot. Onboarding is minimal and purposeful. |
| UX-03 | **Encouraging, Never Demoralizing** | Feedback always leads with positives. Weaknesses are framed as "opportunities for improvement." The tone is that of a supportive coach, not a harsh critic. |
| UX-04 | **Specific, Not Generic** | Feedback must reference the user's actual speech ("You said 'I goed' — the correct form is 'I went'"), never generic advice ("Work on your grammar"). |
| UX-05 | **Progress is Visible** | Users should always be able to see how they're improving. Every interaction should reinforce forward momentum, even if incremental. |
| UX-06 | **Respect the User's Time** | Evaluations are focused and efficient. No unnecessary steps. Results are delivered quickly. The user should never feel like the bot is wasting their time. |
| UX-07 | **Accessible to All Levels** | The bot should be usable by a complete beginner (A1) who barely understands English instructions. Onboarding and navigation should use simple language. |
| UX-08 | **Consistency Builds Trust** | The bot's behavior, tone, and formatting should be consistent across all interactions. Users should never be surprised by a change in personality or format. |

### 20.2 Interaction Design Guidelines

| Guideline | Detail |
|-----------|--------|
| **Message Length** | Keep individual messages concise. Split long reports into multiple messages. Use formatting (emojis, line breaks) for scannability. |
| **Response Time Feedback** | Always show a processing indicator while analyzing audio. Never leave the user staring at a sent message with no feedback. |
| **Error Recovery** | Errors should be self-explanatory and lead to immediate resolution. "Sorry, that didn't work. Please try recording again in a quiet room." |
| **Progressive Disclosure** | Don't overwhelm new users with all features at once. Introduce features as the user progresses (e.g., progress tracking after 2+ sessions). |
| **Confirmation Before Action** | For destructive actions (reset progress, delete account), always confirm before executing. |
| **Consistent Button Labels** | Use short, action-oriented labels for inline keyboard buttons (e.g., "Start Evaluation" not "Click here to begin a new speaking evaluation session"). |

### 20.3 Visual & Tonal Guidelines

| Element | Guideline |
|---------|-----------|
| **Tone of Voice** | Professional, warm, and encouraging. Like a kind but honest teacher. Never robotic, sarcastic, or condescending. |
| **Emoji Usage** | Use emojis purposefully for visual hierarchy and warmth (🎯 for scores, ✅ for strengths, ⚠️ for improvements, 📊 for data). Don't overuse. |
| **Progress Bars** | Use Unicode block characters to create visual progress bars for dimension scores (████████░░). |
| **Numbers & Data** | Always present data in context. Don't just say "Speech rate: 142 WPM" — say "Speech rate: 142 WPM (Good — native speakers average 130–160 WPM)." |
| **Personalization** | Use the user's name occasionally (not every message). Reference their history and specific speech. |

---

## 21. MVP Scope Summary

### In Scope (MVP)

- Telegram bot with `/start`, `/evaluate`, `/progress`, `/help`, `/settings` commands
- Three evaluation modes: Quick Check, Full Mock, Focused Practice
- Voice message processing pipeline (ASR, pronunciation, fluency, grammar, vocabulary, coherence)
- IELTS band score estimation (0–9) and CEFR level mapping
- Multi-message structured evaluation reports with scores, feedback, and exercises
- Question bank with 500+ IELTS-realistic questions
- User profiles with session history and progress tracking
- Basic onboarding flow (3 questions)
- Audio quality validation and language detection
- Rate limiting for free tier
- Basic admin dashboard for monitoring and content management

### Not in Scope (MVP)

- Live/real-time conversational mode
- Payment processing and premium tier
- Multi-language interface
- Teacher dashboard
- Gamification (leaderboards, badges, streaks)
- IELTS Writing/Listening/Reading modules
- Voice playback with highlighted segments
- PDF certificate generation
- LMS integration
- Community features

---

## 22. Out-of-Scope Features

The following features are explicitly out of scope for the current product iteration and should not be considered during MVP development:

1. **Real-time streaming speech analysis** — The MVP processes complete voice messages, not live audio streams.
2. **Multi-turn conversational assessment** — MVP uses structured Q&A; freeform conversation is a Phase 2+ feature.
3. **Video analysis** — No facial expression, body language, or lip-reading analysis.
4. **Speaking with a human examiner** — No hybrid human-AI evaluation in MVP.
5. **Official IELTS score equivalence** — The bot provides estimates only, with clear disclaimers that results are not official.
6. **Offline functionality** — The bot requires an internet connection and Telegram.
7. **WhatsApp, WeChat, or other platform support** — MVP is Telegram-only.
8. **Native mobile app** — MVP is accessed through Telegram, not a standalone app.
9. **Multi-speaker analysis** — MVP evaluates individual speakers only (no group conversation analysis).
10. **Accent conversion or accent training** — The bot assesses pronunciation for intelligibility, not accent modification.

---

## 23. Open Questions

| # | Question | Impact | Owner | Status |
|---|----------|--------|-------|--------|
| OQ-01 | What is the acceptable accuracy threshold for AI band score vs. human examiner? Is ±0.5 band sufficient, or do we need ±0.25? | Directly impacts assessment credibility and user trust. | Product + AI Team | Open |
| OQ-02 | Should the MVP support any non-English interface languages, or English-only with simple A2-level instructions? | Affects initial market penetration in non-English-dominant countries. | Product | Open |
| OQ-03 | What is the acceptable cost per evaluation? This determines the free tier limits and premium pricing. | Directly impacts unit economics and free tier generosity. | Product + Finance | Open |
| OQ-04 | Should the bot have a web app interface (Telegram WebApp) for richer UI, or stick to chat-only for MVP? | WebApp increases development scope but improves UX for reports and progress. | Product + Eng | Open |
| OQ-05 | How should we handle users who consistently receive low scores? Should we provide motivational content or redirect to beginner resources? | Impacts retention and user experience for struggling learners. | Product + UX | Open |
| OQ-06 | What is the legal exposure of presenting AI-estimated IELTS band scores? Do we need specific disclaimers or legal review? | Risk mitigation. | Legal | Open |
| OQ-07 | Should the bot support voice message forwarding (user forwards a recording from another chat)? | Affects anti-cheating measures. | Product | Open |
| OQ-08 | Do we need a content moderation pipeline for voice messages (detecting inappropriate content, hate speech, etc.)? | Safety and compliance. | Product + Trust & Safety | Open |
| OQ-09 | What accent models need to be validated before launch? Which demographics are highest priority? | Affects assessment fairness and accuracy for target markets. | AI Team | Open |
| OQ-10 | Should the question bank include IELTS General Training topics in addition to Academic, or is one sufficient for MVP? | Affects question bank scope and user segmentation. | Product | Open |
| OQ-11 | What is the expected voice message duration distribution in our target markets? Does it affect our processing pipeline design? | Infrastructure planning. | Eng | Open |
| OQ-12 | Should we launch with a single bot or create separate bots for different evaluation modes/experiences? | Architecture and user experience. | Product + Eng | Open |

---

## 24. Recommendations Before Development Starts

### 24.1 Validate AI Accuracy First

Before writing any code, **invest in a validation study.** Have 50–100 IELTS test-takers record speaking samples. Have certified IELTS examiners score them. Use this dataset to benchmark AI scoring accuracy. If the AI cannot achieve ±0.5 band accuracy for 80%+ of cases, the product's credibility is at risk from day one.

**Action:** Commission a pilot study with 50 speakers across proficiency levels (Band 4–8) and at least 5 accent groups from target markets.

### 24.2 Define the Scoring Algorithm Before Building

The band scoring algorithm is the product's core value. Document exactly how scores are weighted, how confidence intervals are calculated, and how the four IELTS criteria map to AI-measured features. This should be a living document reviewed by both AI engineers and IELTS assessment experts.

**Action:** Create a detailed scoring specification document with example inputs and expected outputs for 20+ sample responses at various band levels.

### 24.3 Design the Question Bank with Assessment Experts

Questions are not just prompts — they are assessment instruments. Partner with IELTS preparation experts or former examiners to design questions that accurately probe different proficiency levels and map to IELTS Part 1/2/3 expectations.

**Action:** Engage an IELTS content specialist to design and validate the initial 500+ question bank.

### 24.4 Conduct a Telegram Bot Feasibility Spike

Validate key technical assumptions: voice message download reliability, processing latency, concurrent user handling, and the end-to-end user experience on different devices and network conditions. Build a minimal prototype that processes one voice message and returns a band score.

**Action:** Build and test a throwaway prototype focused on the voice message → score pipeline within 2 weeks.

### 24.5 Plan the Data Feedback Loop from Day One

The product's long-term accuracy improvement depends on collecting user feedback on the AI's assessments. Design the feedback mechanism (e.g., "Was this feedback helpful?" / "Does this score feel accurate?") into the MVP, not as an afterthought.

**Action:** Include a feedback rating widget in every evaluation report. Design the data pipeline for collecting and analyzing this feedback.

### 24.6 Establish a Content Moderation Policy

Voice messages are user-generated content. Establish clear policies for: what content is prohibited, how flagged content is handled, whether voice messages are reviewed by humans, and how users are notified of policy violations.

**Action:** Draft a content moderation policy document. Implement basic automated detection before launch.

### 24.7 Legal Review of "IELTS Band Score" Positioning

The use of "IELTS band score" terminology carries legal and brand implications. IELTS is a registered trademark of the British Council, IDP: IELTS Australia, and Cambridge Assessment English. Consult legal counsel on acceptable terminology and required disclaimers.

**Action:** Engage legal counsel for a trademark and liability review. Prepare disclaimer language for the bot.

### 24.8 Design for Accessibility from the Start

While voice is the primary input, consider users with speech impairments, those in environments where recording isn't possible, and users with low digital literacy. Even in MVP, a text-based fallback (with reduced assessment scope) would significantly widen the addressable market.

**Action:** Define the text-based fallback scope and assess if it's feasible for MVP or should be a fast-follow.

### 24.9 Plan for Localization Early

Even if MVP launches English-only, design the bot's message templates and UI strings for easy translation. Store all user-facing strings in a localization-ready format from day one.

**Action:** Use string externalization for all bot messages. Identify the top 5 languages for Phase 2 localization.

### 24.10 Build a Community Channel

Create a Telegram channel or group alongside the bot for: sharing tips, collecting user feedback, announcing features, and building a community around English speaking improvement. This becomes a valuable feedback loop and organic growth channel.

**Action:** Create and seed a Telegram channel before bot launch. Invite beta users to join.

---

*End of Document*

**Document Version History:**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | June 27, 2026 | Product Team | Initial PRD creation |
