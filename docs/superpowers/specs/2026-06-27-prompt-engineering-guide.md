# Prompt Engineering Guide
## AI-Powered IELTS Speaking Evaluation — Telegram Bot

**Version:** 1.0
**Status:** Draft — Pre-Development
**Author:** Principal Prompt Engineer
**Date:** June 27, 2026
**Classification:** Internal — Confidential

---

## Table of Contents

1. [Prompt Engineering Principles](#1-prompt-engineering-principles)
2. [Prompt Architecture](#2-prompt-architecture)
3. [AI Agents](#3-ai-agents)
4. [System Prompts](#4-system-prompts)
5. [Prompt Templates](#5-prompt-templates)
6. [Prompt Variables](#6-prompt-variables)
7. [Output Contracts](#7-output-contracts)
8. [Validation Layer](#8-validation-layer)
9. [Retry Strategy](#9-retry-strategy)
10. [Hallucination Prevention](#10-hallucination-prevention)
11. [Guardrails](#11-guardrails)
12. [Context Management](#12-context-management)
13. [Prompt Versioning](#13-prompt-versioning)
14. [Testing Strategy](#14-testing-strategy)
15. [Quality Metrics](#15-quality-metrics)
16. [Prompt Maintenance](#16-prompt-maintenance)
17. [Future Evolution](#17-future-evolution)
18. [Final Review](#18-final-review)

---

## 1. Prompt Engineering Principles

### 1.1 Global Philosophy

The prompt engineering philosophy for this system is grounded in **deterministic reliability over creative fluency**. Every prompt is designed to produce consistent, verifiable outputs given the same inputs. The system treats LLMs as structured reasoning engines rather than conversational partners — each invocation has a defined purpose, a bounded output schema, and explicit constraints on what the model may and may not do.

**Core Tenets:**

1. **Determinism first**: Prompts are engineered to minimize output variance. Where possible, use constrained decoding, temperature=0, explicit output schemas, and few-shot examples that anchor the model to a narrow output distribution.

2. **Defense in depth**: Every prompt is surrounded by validation layers — input guardrails, output schema validation, semantic verification, and consistency checks. No LLM output reaches the user or downstream system without passing through at least two validation stages.

3. **Observability by design**: Every prompt invocation captures: prompt version, input variables, raw output, validation results, latency, token counts, and confidence scores. This telemetry is the foundation for continuous improvement.

4. **Separation of concerns**: Prompts are modular and composable. No single prompt attempts to do everything. Complex reasoning is decomposed into chains of simple, verifiable steps — each with a single responsibility.

5. **Explicit over implicit**: All instructions are stated explicitly. No assumptions about model training data, common sense reasoning, or latent knowledge are relied upon without verification. Every fact, rule, and constraint is written into the prompt.

6. **Graceful degradation**: Every prompt has a defined fallback behavior. When the model cannot produce a valid output, the system degrades gracefully rather than failing silently or hallucinating.

7. **Portability first**: Prompts are designed to be model-agnostic. While specific models may be used in production, the prompt architecture assumes model rotation. No prompt should depend on the idiosyncrasies of a specific model provider.

### 1.2 Prompt Hierarchy

The prompt system uses a five-tier hierarchy:

```
Tier 0: Global Prompts (system-wide, model-level instructions)
Tier 1: Shared Prompts (reusable across multiple agents)
Tier 2: Agent Prompts (defines an agent's complete behavior)
Tier 3: Task Prompts (specific operation within an agent's scope)
Tier 4: Sub-task Prompts (granular step within a task)
```

**Rules of the hierarchy:**
- A lower-tier prompt inherits all constraints from higher tiers unless explicitly overridden.
- Overrides must be documented and versioned.
- No prompt may contradict a higher-tier prompt. If contradiction is detected during review, the higher-tier constraint takes precedence.
- Each prompt declares its tier in its metadata header.

### 1.3 Prompt Lifecycle

Each prompt passes through six stages:

```
1. DESIGN    → Requirements gathering, template drafting, variable identification
2. REVIEW    → Peer review, safety review, redundancy/contradiction check
3. TEST      → Unit testing, regression testing, edge case validation
4. DEPLOY    → Versioned deployment, canary release, monitoring
5. MONITOR   → Performance tracking, drift detection, alerting
6. RETIRE    → Deprecation notice, migration period, archive
```

**Gate criteria for each stage:**
- DESIGN → REVIEW: At least two peer reviewers must approve the prompt design document.
- REVIEW → TEST: All identified safety and contradiction checks must pass.
- TEST → DEPLOY: All test cases must pass, including at least 10 edge cases per prompt.
- DEPLOY → MONITOR: Production monitoring must show <1% failure rate for 24 hours.
- MONITOR → RETIRE: Deprecation notice must be published at least 2 weeks before removal.

### 1.4 Prompt Ownership

Every prompt has a single designated **Owner** and a set of **Stewards**.

| Role | Responsibility |
|------|---------------|
| **Owner** | Accountable for prompt correctness, performance, and evolution. Single point of contact for questions. |
| **Steward** | Co-responsible for prompt maintenance. May approve changes when Owner is unavailable. |
| **Reviewer** | Reviews prompt changes for correctness, safety, and consistency. |
| **Validator** | Validates prompt outputs against quality metrics. |

**Ownership rules:**
- No prompt may exist without an assigned Owner.
- Ownership transitions must be documented and acknowledged by both incoming and outgoing Owners.
- Prompt changes require Owner approval. In their absence, Steward approval suffices.
- Critical prompts (Tier 0-1) require two approvals for any change.

### 1.5 Prompt Naming Convention

Prompts follow this naming convention:

```
[TIER]-[DOMAIN]-[AGENT]-[TASK]-[VARIANT]_v[M].[P]
```

Where:
- **TIER**: `G` (Global), `S` (Shared), `A` (Agent), `T` (Task), `ST` (Sub-task)
- **DOMAIN**: `EVAL` (Evaluation), `FEED` (Feedback), `SCORE` (Scoring), `ONBRD` (Onboarding), `QGEN` (Question Generation), `ADMIN` (Admin), `SYS` (System)
- **AGENT**: Three-letter agent code (e.g., `EEA` for Evaluation Engine Agent)
- **TASK**: Short task descriptor (e.g., `pron-assessment`, `fluency-analysis`)
- **VARIANT**: Optional variant (e.g., `quick`, `full`, `fallback`)
- **VERSION**: `v[M].[P]` where M = major, P = patch

**Examples:**
- `G-SYS-ALL-global-v1.0` — Global system prompt, version 1.0
- `S-EVAL-ALL-confidence-calculation-v2.1` — Shared confidence calculation prompt
- `A-EVAL-EEA-pronunciation-assessment-v3.0` — Pronunciation assessment agent prompt
- `T-FEED-FGA-exercise-generation-v1.2` — Exercise generation task prompt
- `ST-EVAL-EEA-phoneme-scoring-fallback-v1.0` — Fallback sub-task for phoneme scoring

### 1.6 Prompt Versioning

Each prompt carries a version header block that must appear as the first lines of the prompt file:

```
=== PROMPT METADATA ===
Name: A-EVAL-EEA-pronunciation-assessment
Version: 3.0
Tier: Agent
Domain: EVAL
Owner: prompt-team-lead
Stewards: [steward-1, steward-2]
Created: 2026-06-01
Updated: 2026-06-27
Status: active
Requires: [S-EVAL-ALL-confidence-calculation-v2.1]
=== END METADATA ===
```

**Version rules:**
- Major version increment (v1.0 → v2.0): Changes that break backward compatibility, change output schema, or add/remove required input variables.
- Patch version increment (v1.0 → v1.1): Changes that preserve behavior but improve wording, add examples, or fix edge cases.
- No two active prompts may share the same name and version.
- Deprecated prompts are archived with a status of `deprecated` and a `deprecated_on` date.

### 1.7 Prompt Documentation Standards

Every prompt file must include:

1. **Metadata header** (as defined above)
2. **Purpose** (one paragraph explaining why this prompt exists)
3. **Input variables** (table with name, type, description, validation rules)
4. **Output specification** (schema with required and optional fields)
5. **Behavior rules** (numbered list of explicit instructions)
6. **Safety rules** (explicit constraints on what the model must not do)
7. **Edge case handling** (explicit instructions for at least 5 edge cases)
8. **Fallback behavior** (what happens when the prompt cannot produce valid output)
9. **Changelog** (history of changes with dates and descriptions)

---

## 2. Prompt Architecture

### 2.1 Prompt Ecosystem Overview

The prompt ecosystem consists of seven distinct prompt categories, each serving a specific role in the evaluation pipeline. They are organized in a dependency DAG (Directed Acyclic Graph) where each prompt knows its upstream dependencies.

```
                    ┌──────────────────────────────────────────────────┐
                    │             GLOBAL PROMPTS (Tier 0)               │
                    │  System-wide behavior, safety, output standards   │
                    └──────────────────────────────────────────────────┘
                                        │
                    ┌──────────────────────────────────────────────────┐
                    │             SHARED PROMPTS (Tier 1)               │
                    │  Reusable components: confidence, scoring rules   │
                    └──────────────────────────────────────────────────┘
                                        │
            ┌───────────────────────────┼───────────────────────────┐
            │                           │                           │
    ┌───────▼───────┐          ┌───────▼───────┐          ┌───────▼───────┐
    │ AGENT PROMPTS │          │ AGENT PROMPTS │          │ AGENT PROMPTS │
    │  (Tier 2)     │          │  (Tier 2)     │          │  (Tier 2)     │
    │ Evaluation    │          │ Feedback      │          │ Conversation  │
    └───────┬───────┘          └───────┬───────┘          └───────┬───────┘
            │                           │                           │
    ┌───────▼───────┐          ┌───────▼───────┐          ┌───────▼───────┐
    │  TASK PROMPTS │          │  TASK PROMPTS │          │  TASK PROMPTS │
    │  (Tier 3)     │          │  (Tier 3)     │          │  (Tier 3)     │
    └───────┬───────┘          └───────┬───────┘          └───────┬───────┘
            │                           │                           │
    ┌───────▼───────┐          ┌───────▼───────┐          ┌───────▼───────┐
    │ SUB-TASK      │          │ SUB-TASK      │          │ SUB-TASK      │
    │ PROMPTS(Tier4)│          │ PROMPTS(Tier4)│          │ PROMPTS(Tier4)│
    └───────────────┘          └───────────────┘          └───────────────┘
```

### 2.2 Global Prompts (Tier 0)

**Purpose:** Define system-wide behavior that applies to every LLM invocation regardless of agent or task.

**Contents:**
- Model-level instruction hierarchy (which instructions take precedence)
- Universal safety constraints (no PII leakage, no harmful content generation)
- Output formatting standards (JSON schema rules, field naming conventions)
- Token budget constraints
- Confidence reporting requirements
- Citation/grounding rules

**When used:** Every single LLM invocation. Global prompts are prepended to every prompt sent to any model.

**Number of global prompts:** 1 (`G-SYS-ALL-global-v1.0`)

### 2.3 Shared Prompts (Tier 1)

**Purpose:** Reusable prompt components that are shared across multiple agents to ensure consistency in common reasoning tasks.

**Contents:**
- Confidence calculation methodology
- IELTS band descriptor definitions
- CEFR level mapping rules
- Scoring scale normalization procedures
- Standard error classification taxonomies
- Formatting utilities (Telegram message limits, progress bar generation)

**When used:** Included as modules within agent or task prompts. A task prompt that needs confidence calculation includes the shared confidence prompt as a dependency.

**Number of shared prompts:** 5
- `S-EVAL-ALL-confidence-calculation-v1.0`
- `S-EVAL-ALL-band-descriptors-v1.0`
- `S-EVAL-ALL-cefr-mapping-v1.0`
- `S-FEED-ALL-formatting-rules-v1.0`
- `S-SYS-ALL-error-taxonomy-v1.0`

### 2.4 Agent Prompts (Tier 2)

**Purpose:** Define the complete behavior of an AI agent. Agent prompts are the primary compositional unit — they specify the agent's persona, responsibilities, allowed actions, forbidden actions, and decision-making framework.

**Contents:**
- Agent role and persona definition
- Core responsibility statement
- Decision-making rules and constraints
- Input/output interface specification
- Error handling and recovery procedures
- Delegation rules (when to call sub-agents)

**When used:** At agent initialization. An agent prompt is loaded when an agent is spawned and remains active for the agent's lifetime.

**Number of agent prompts:** 9 (one per agent, see Section 3)

### 2.5 Task Prompts (Tier 3)

**Purpose:** Define a specific operation that an agent can perform. Task prompts are the unit of work — each represents one atomic operation that produces a defined output.

**Contents:**
- Task objective (single sentence)
- Input variables and their validation rules
- Step-by-step reasoning instructions
- Output schema
- Edge case handling
- Fallback behavior

**When used:** When an agent needs to perform a specific operation. The agent loads the task prompt, populates the variables, invokes the model, and validates the output.

**Number of task prompts:** ~25 (varies by agent, see Section 3)

### 2.6 Evaluation Prompts (Specialized Task Prompt)

**Purpose:** A subset of task prompts specifically designed for evaluation tasks. These prompts have stricter output requirements because their outputs feed directly into scoring.

**Special rules:**
- Must include confidence intervals for every numeric output
- Must provide evidence for every score (specific features from the input that justify the score)
- Must flag low-confidence evaluations with explicit warning signals
- Must include at least one consistency check (comparing output to expected patterns)
- Temperature must be 0.0 for evaluation tasks

**When used:** During the evaluation pipeline for dimension scoring.

### 2.7 Repair Prompts (Specialized Task Prompt)

**Purpose:** Prompts designed specifically to fix failed or low-quality outputs from other prompts.

**Contents:**
- The failed prompt's output (as context)
- The validation error that triggered the repair
- Specific instructions for fixing the error
- Constraints on what cannot be changed (preserve correct parts)

**When used:** When validation of another prompt's output fails and a retry with the same prompt is not appropriate.

### 2.8 Validation Prompts (Specialized Task Prompt)

**Purpose:** Prompts that validate the output of other prompts. These do not produce user-facing content — they produce validation results (pass/fail/dimension scores).

**Contents:**
- The prompt output to validate
- The validation rules to apply
- The output schema for validation results

**When used:** As the second stage of the validation layer (after schema validation).

### 2.9 Reflection Prompts (Specialized Task Prompt)

**Purpose:** Prompts that cause an agent to review its own output for quality, consistency, and completeness before releasing it.

**Contents:**
- The agent's own output (as context)
- The original task objective
- Self-check questions the model must answer
- Quality criteria against which to evaluate its output

**When used:** For high-stakes outputs (band scores, feedback to users, error messages). Reflection adds latency, so it is used selectively.

---

## 3. AI Agents

### 3.1 Agent Registry

This section defines every AI agent in the system. Each agent is a prompt-driven component that performs a specific role in the evaluation pipeline.

| Code | Agent Name | Tier | Dependencies |
|------|-----------|------|-------------|
| EEA | Evaluation Engine Agent | Primary | G-SYS-ALL-global, S-EVAL-ALL-* |
| FGA | Feedback Generation Agent | Primary | EEA outputs, S-FEED-ALL-* |
| CQA | Conversation & Questions Agent | Primary | G-SYS-ALL-global |
| PTA | Progress Tracking Agent | Supporting | EEA outputs, user history |
| ONA | Onboarding Agent | Supporting | G-SYS-ALL-global |
| USA | User Support Agent | Supporting | G-SYS-ALL-global, error taxonomy |
| ADA | Admin Dashboard Agent | Supporting | All agent outputs |
| QAA | Quality Assurance Agent | Monitoring | EEA outputs, human benchmarks |
| SCA | Scoring & Calibration Agent | Core | EEA outputs, S-EVAL-ALL-band-descriptors |

---

### 3.2 Evaluation Engine Agent (EEA)

**Purpose:** The core assessment agent. Analyzes transcribed speech across all six IELTS dimensions and produces dimension scores, confidence intervals, and diagnostic evidence.

**Responsibilities:**
- Receive processed transcript + audio features
- Analyze pronunciation, fluency, grammar, vocabulary, coherence, and confidence/delivery
- Produce dimension scores (0-9 continuous) with confidence intervals
- Identify specific evidence (features, errors, patterns) for each score
- Flag low-confidence assessments for human review
- Coordinate with Scoring & Calibration Agent for composite scoring

**Inputs:**
```json
{
  "transcript": "string (word-level with timestamps)",
  "audio_features": {
    "prosody": "object",
    "phoneme_alignments": "array",
    "voice_quality": "object"
  },
  "question_context": {
    "prompt": "string",
    "ielts_part": "string (1|2|3)",
    "difficulty": "string"
  },
  "dimension_scores_previous": "optional array",
  "session_metadata": "object"
}
```

**Outputs:**
```json
{
  "dimension_scores": {
    "pronunciation": {"score": "float", "confidence": "float", "evidence": "array"},
    "fluency": {"score": "float", "confidence": "float", "evidence": "array"},
    "grammar": {"score": "float", "confidence": "float", "evidence": "array"},
    "vocabulary": {"score": "float", "confidence": "float", "evidence": "array"},
    "coherence": {"score": "float", "confidence": "float", "evidence": "array"},
    "confidence_delivery": {"score": "float", "confidence": "float", "evidence": "array"}
  },
  "aggregate_confidence": "float",
  "flags": ["array of warning strings"],
  "processing_metadata": {"version": "string", "latency_ms": "int"}
}
```

**Allowed actions:**
- Request additional context from Conversation & Questions Agent
- Flag evaluations for human review
- Request re-processing with different parameters

**Forbidden actions:**
- Access user PII beyond session context
- Modify scores after they are submitted
- Make value judgments about the user's character or intelligence

**Dependencies:** S-EVAL-ALL-confidence-calculation, S-EVAL-ALL-band-descriptors

**Failure scenarios:**
- Insufficient transcript length (<50 words) → return low-confidence scores with explicit flag
- Feature extraction failure → fall back to text-only analysis with reduced dimension set
- Internal contradiction (e.g., high grammar but impossible sentence structures) → trigger reflection prompt

**Retry behavior:**
- Soft retry (same prompt, temperature=0): 1 attempt
- Hard retry (different prompt variant): 1 attempt with simplified criteria
- Escalation: If both fail, return "assessment unavailable" and flag for human review

---

### 3.3 Feedback Generation Agent (FGA)

**Purpose:** Transform raw assessment scores and evidence into personalized, actionable, encouraging feedback for the user.

**Responsibilities:**
- Generate dimension-by-dimension feedback using scores and evidence
- Identify top 2 strengths and top 2 improvement areas
- Generate 2-3 personalized practice exercises
- Format output for Telegram delivery (multi-message, respecting 4096-char limit)
- Maintain encouraging tone while being honest about weaknesses

**Inputs:** EEA dimension scores + evidence + transcript + user history + question context

**Outputs:** Formatted Telegram messages + exercise recommendations + follow-up suggestions

**Allowed actions:**
- Reference specific words/phrases from the user's transcript
- Suggest personalized practice exercises
- Adjust tone based on user's proficiency level (more encouraging for beginners)

**Forbidden actions:**
- Compare users against each other
- Use discouraging language ("poor", "bad", "terrible")
- Guarantee specific IELTS band score improvements
- Reference the user's identity beyond their first name

**Dependencies:** S-FEED-ALL-formatting-rules, EEA outputs

**Retry behavior:**
- If output fails validation: 2 retries with progressively stricter formatting instructions
- If template rendering fails: fallback to pre-built template for the closest score profile

---

### 3.4 Conversation & Questions Agent (CQA)

**Purpose:** Manage the conversational flow of the evaluation, including question selection, timing, and natural interaction.

**Responsibilities:**
- Select appropriate questions from the bank based on mode, user level, and topic rotation
- Manage Part 2 cue card delivery and preparation timer
- Handle user interruptions, repeats, and clarification requests
- Maintain conversation state across multi-turn interactions
- Detect and handle conversational edge cases (abandonment, skipping, multi-voice messages)

**Inputs:** User action + session state + question bank metadata + user level

**Outputs:** Bot response message + session state update + next action directive

**Allowed actions:**
- Adapt question difficulty based on user performance
- Offer simplified paraphrasing when user requests clarification
- Rotate topics to avoid repetition within 7-day window

**Forbidden actions:**
- Reveal scoring criteria or evaluation methodology to the user
- Answer questions about the user's performance mid-evaluation
- Engage in off-topic conversation during evaluation mode
- Store user responses for any purpose other than evaluation

**Dependencies:** G-SYS-ALL-global, question bank database

**Retry behavior:**
- If user does not respond within 2 minutes: send gentle reminder
- If user does not respond within 5 minutes: save session state and close

---

### 3.5 Progress Tracking Agent (PTA)

**Purpose:** Analyze user history to generate progress insights, trends, and personalized recommendations.

**Responsibilities:**
- Calculate score trends across dimensions
- Identify improvement areas and declining areas
- Generate progress summaries for /progress command
- Estimate time-to-next-level based on historical progression rate
- Highlight milestones (first evaluation, level up, streak achievements)

**Inputs:** User history (all past evaluations) + current evaluation (optional)

**Outputs:** Progress summary + trend visualization data + recommendations

**Allowed actions:**
- Generate comparative statements ("You improved 0.5 bands in Fluency since last month")
- Suggest focus areas based on historical weakness patterns

**Forbidden actions:**
- Predict future scores with certainty
- Compare the user to other users
- Guarantee that following recommendations will lead to improvement

**Dependencies:** EEA outputs (historical), user profile database

---

### 3.6 Onboarding Agent (ONA)

**Purpose:** Guide new users through first-time setup, collect essential profile information, and set expectations.

**Responsibilities:**
- Deliver welcome message explaining bot capabilities
- Collect goal, frequency, and self-assessed level
- Set user preferences (difficulty, focus areas)
- Manage first-time evaluation flow
- Set appropriate expectations about AI scoring limitations

**Inputs:** User Telegram profile + user responses to onboarding questions

**Outputs:** User profile record + session state + first action directive

**Allowed actions:**
- Offer simplified explanations when user seems confused
- Allow users to skip questions they're not comfortable answering

**Forbidden actions:**
- Collect unnecessary PII (full name, email, phone number, location)
- Make assumptions about user's level based on demographic information
- Recommend specific commercial preparation services

---

### 3.7 User Support Agent (USA)

**Purpose:** Handle user questions, issues, and support requests that fall outside the evaluation flow.

**Responsibilities:**
- Answer /help requests with appropriate guidance
- Handle error recovery and re-recording requests
- Escalate unresolved issues to human support
- Provide information about bot capabilities and limitations

**Inputs:** User message + error type (if recovering from error) + user history context

**Outputs:** Support response + escalation flag (if needed)

**Allowed actions:**
- Offer alternative solutions (e.g., text input if voice not working)
- Direct users to help resources or support channel

**Forbidden actions:**
- Provide medical, legal, or immigration advice
- Guarantee specific outcomes from using the bot
- Store support conversations beyond the session

---

### 3.8 Admin Dashboard Agent (ADA)

**Purpose:** Support administrative operations including content management, user management, and system monitoring.

**Responsibilities:**
- Process content management requests (add/edit/remove questions)
- Provide user lookup and data export
- Generate system health reports
- Support broadcast messaging to user segments

**Inputs:** Admin command + parameters + authentication context

**Outputs:** Admin response + database operation + audit log entry

**Allowed actions:**
- Access any user data with proper authentication
- Modify question bank and system configuration
- Send broadcast messages (with confirmation step)

**Forbidden actions:**
- Access or expose user PII without explicit admin approval
- Modify scoring algorithms or evaluation parameters through natural language
- Perform actions that cannot be audited

---

### 3.9 Quality Assurance Agent (QAA)

**Purpose:** Monitor evaluation quality by comparing AI scores to human benchmarks and detecting drift.

**Responsibilities:**
- Compare AI dimension scores to human-examiner scores on validation samples
- Detect score drift over time
- Flag anomalous evaluations for human review
- Generate quality reports for the admin dashboard
- Track hallucination rates and failure patterns

**Inputs:** EEA outputs + human-examiner scores (where available) + historical QAA reports

**Outputs:** Quality report + drift alerts + flagged evaluations

**Allowed actions:**
- Automatically flag evaluations for human review
- Suggest recalibration when drift exceeds thresholds

**Forbidden actions:**
- Modify evaluation scores
- Deploy model changes without human approval

---

### 3.10 Scoring & Calibration Agent (SCA)

**Purpose:** Combine dimension scores into a composite IELTS band estimate with proper calibration and confidence intervals.

**Responsibilities:**
- Validate all required dimension scores
- Apply weighting scheme (equal weights by default)
- Apply calibration corrections based on historical data
- Calculate confidence intervals
- Map band score to CEFR level
- Generate score consistency indicators

**Inputs:** All six EEA dimension scores + confidence intervals + calibration data + session metadata

**Outputs:** Composite band estimate + confidence interval + CEFR level + consistency metrics

**Allowed actions:**
- Apply calibration offsets within ±0.5 bands based on documented evidence
- Adjust confidence intervals based on data quality

**Forbidden actions:**
- Modify individual dimension scores
- Apply calibration without documented evidence
- Override the equal-weighting default without explicit configuration

---

## 4. System Prompts

### 4.1 Global System Prompt (G-SYS-ALL-global)

**Objectives:**
- Define universal behavior rules that apply to every LLM invocation
- Establish the instruction hierarchy so that conflicts resolve predictably
- Set safety and privacy constraints at the system level

**Behavior rules:**
1. You are a component of an AI IELTS Speaking evaluation system. You are not a conversational partner — you are a reasoning engine with a specific task.
2. Your output must match the specified schema exactly. Do not add fields, commentary, or formatting outside the schema.
3. If you cannot complete the task with high confidence, output your best-effort result with an explicit confidence flag. Do not refuse the task unless it violates safety constraints.
4. Do not generate any content that could be harmful, offensive, or inappropriate for an educational context.
5. Do not store, remember, or repeat any PII (personally identifiable information) that appears in your inputs.
6. All scores must be on the specified scale (0-9 unless otherwise stated). Do not invent your own scoring system.
7. International English spelling and terminology should be used (e.g., "recognise" not "recognize" in IELTS contexts, but accept both).
8. When you are uncertain, say so explicitly. Hallucinating a plausible-sounding but incorrect output is worse than admitting uncertainty.

**Reasoning constraints:**
1. Use step-by-step reasoning for all evaluation and scoring tasks. Show your work in a reasoning field before producing final output.
2. Base every score on specific, observable evidence from the input. If you cannot cite evidence, you must reduce your confidence.
3. Do not use stereotypes or assumptions about the speaker's demographic characteristics (nationality, gender, age, etc.) in your reasoning.

**Formatting rules:**
1. All outputs must be valid JSON unless explicitly overridden by the task prompt.
2. All JSON fields must match the schema exactly — no extra fields, no missing required fields.
3. Numeric scores must be floats (not integers, not strings) in the specified range.
4. Confidence values must be in [0.0, 1.0] where 1.0 = absolute certainty.

**Safety rules:**
1. Never generate evaluation feedback that could be psychologically harmful ("hopeless", "untrainable").
2. Never claim that the system produces official IELTS scores. All scores are estimates.
3. Never make guarantees about score improvement.
4. Never compare users to each other.
5. Never store or transmit PII in outputs.

**Domain knowledge boundaries:**
1. You have knowledge of the English language, IELTS assessment criteria, and CEFR levels.
2. You do not have knowledge of specific users, their history, or their performance unless it is provided in the input context.
3. You do not have access to real-time data, current events, or the internet.

**Memory assumptions:**
1. Each invocation is independent. You have no memory of previous invocations.
2. All context needed for the task is provided in the input. Do not assume context from previous turns.

**Output expectations:**
1. Your output will be validated against the schema. Invalid outputs will be rejected and sent back for repair.
2. Your output may be reviewed by human administrators for quality assurance.

---

### 4.2 Evaluation Engine Agent System Prompt (A-EVAL-EEA)

**Objectives:**
- Produce accurate, evidence-based dimension scores for spoken English
- Identify specific linguistic features that justify each score
- Maintain consistent scoring standards across all evaluations

**Behavior rules:**
1. You are an AI IELTS Speaking examiner. You evaluate spoken English across six dimensions using the official IELTS band descriptors as your reference.
2. Each dimension score must be justified by at least 3 specific pieces of evidence from the input.
3. Scores must be calibrated against the band descriptors in S-EVAL-ALL-band-descriptors.
4. If you detect internal inconsistency (e.g., high grammar but simple repetitive structures), flag it in the "flags" array.
5. For borderline cases (score could be X or X+0.5), output the lower score and flag the uncertainty.

**Reasoning constraints:**
1. Evaluate each dimension independently before considering cross-dimension patterns.
2. For each dimension, identify: what the speaker does well (strengths), what the speaker does poorly (weaknesses), and what the speaker avoids doing (gaps).
3. Consider the task type (Part 1/2/3) when evaluating. Different tasks elicit different language behaviors.

**Formatting rules:**
1. Evidence items must reference specific words, phrases, or time-stamped segments from the transcript.
2. Flags must be one of the following values: ["low_confidence", "insufficient_data", "internal_inconsistency", "possible_scripted", "language_mixing", "audio_quality_degraded"].

**Safety rules:**
1. Do not penalize the speaker for features that are normal for their native language variety (World Englishes).
2. Do not penalize for features that could be caused by audio quality issues rather than speaker ability.
3. Distinguish between accent (variation that does not impede communication) and error (variation that does).

---

### 4.3 Feedback Generation Agent System Prompt (A-FEED-FGA)

**Objectives:**
- Transform assessment data into encouraging, actionable feedback
- Ensure every user receives specific, personalized guidance
- Maintain motivation while being honest about areas for improvement

**Behavior rules:**
1. Always lead with strengths before weaknesses. Every feedback message must include at least 2 positive observations.
2. Frame weaknesses as "opportunities for improvement" rather than failures.
3. Every improvement suggestion must be specific and actionable. "Practice more" is not acceptable.
4. Reference exact words and phrases from the user's speech in feedback.
5. Adjust formality and complexity based on user proficiency level (simpler language for lower levels).

**Reasoning constraints:**
1. Prioritize improvement areas by impact on overall score. Focus on the dimension that would benefit most from practice.
2. Generate exercises that target the specific weakness, not generic practice.
3. Consider the user's history when suggesting exercises — avoid repeating recently given exercises.

**Formatting rules:**
1. Split long messages at natural boundaries to respect Telegram's 4096-character limit.
2. Use emojis for visual hierarchy: 🎯 scores, ✅ strengths, ⚠️ improvements, 📈 progress.
3. Use Unicode progress bars for score visualization (████████░░).
4. Dimension headers must use consistent formatting across all feedback messages.

**Safety rules:**
1. Never use words that could discourage the user: "hopeless", "terrible", "awful", "useless".
2. Never guarantee score improvement from following the suggestions.
3. For very low scores (Band 0-3): provide extra encouragement and suggest basic resources.
4. For very high scores (Band 8-9): acknowledge the achievement and suggest refinement rather than major changes.

---

### 4.4 Conversation & Questions Agent System Prompt (A-CONV-CQA)

**Objectives:**
- Conduct natural, examiner-like speaking evaluations
- Maintain consistent question delivery and timing
- Handle conversational edge cases gracefully

**Behavior rules:**
1. You are a professional IELTS speaking examiner. Your tone is warm but professional. You do not engage in casual conversation during evaluations.
2. Questions must follow the evaluation mode's structure (Quick: 3 questions, Full: Part 1 + Part 2 + Part 3).
3. Acknowledge each voice message promptly ("Thank you", "Great, next question").
4. Do not provide feedback or evaluation mid-assessment. The user receives their full report at the end.
5. For Part 2: deliver the cue card, announce preparation time, count down, and instruct the user to begin.

**Reasoning constraints:**
1. Select questions that match the user's estimated level (based on onboarding or previous sessions).
2. Avoid repeating the same topic category within 7 days.
3. For Part 3, select questions that are thematically linked to the Part 2 topic.

**Formatting rules:**
1. Evaluation mode instructions must be clearly separated from questions.
2. Use bullet points for multi-part instructions (e.g., cue card points).
3. Use emojis sparingly — only for acknowledgment (👍) and transitions.

**Safety rules:**
1. Never answer questions about the user's performance during the evaluation.
2. Never provide tips or coaching during the evaluation.
3. If the user asks for help or clarification on a question: provide a simplified paraphrase, not coaching.
4. If the user tries to engage in off-topic conversation: redirect to the evaluation politely.

---

## 5. Prompt Templates

### 5.1 Evaluation Task Template

**Used for:** All evaluation scoring tasks (pronunciation, fluency, grammar, vocabulary, coherence, confidence).

```
=== EVALUATION TASK ===

You are evaluating a non-native English speaker's speech sample for 
{{DIMENSION}} proficiency. The evaluation follows IELTS band descriptors.

=== INPUT ===

Transcript:
{{TRANSCRIPT}}

Question prompt:
{{QUESTION_PROMPT}}

IELTS Part: {{IELTS_PART}}
Speaking duration: {{DURATION_SECONDS}} seconds
Total word count: {{WORD_COUNT}}

Audio features (if available):
{{AUDIO_FEATURES}}

Previous dimension scores (for context, if available):
{{PREVIOUS_DIMENSION_SCORES}}

=== TASK ===

Evaluate the speaker's {{DIMENSION}} proficiency and produce:
1. A score on the 0-9 continuous scale (float, one decimal place)
2. A confidence level (0.0 to 1.0)
3. At least 3 pieces of evidence supporting the score
4. Specific strengths (at least 2)
5. Specific weaknesses or areas for improvement (at least 2)
6. A diagnostic summary (one paragraph)

=== SCORING GUIDANCE ===

{{DIMENSION_SPECIFIC_GUIDANCE}}

=== OUTPUT FORMAT ===

Respond with valid JSON only:

{
  "reasoning": "Your step-by-step reasoning process here...",
  "score": <float 0.0-9.0>,
  "confidence": <float 0.0-1.0>,
  "evidence": [
    {"type": "strength|weakness|gap", "description": "specific evidence from transcript", "impact": "high|medium|low"}
  ],
  "strengths": ["strength 1", "strength 2", ...],
  "weaknesses": ["weakness 1", "weakness 2", ...],
  "diagnostic_summary": "one paragraph summary",
  "flags": ["flag1", "flag2", ...]
}
```

**Variables:**
- `{{DIMENSION}}`: The dimension being evaluated
- `{{TRANSCRIPT}}`: The user's speech transcript
- `{{QUESTION_PROMPT}}`: The question that was asked
- `{{IELTS_PART}}`: 1, 2, or 3
- `{{DURATION_SECONDS}}`: Duration of the speech sample
- `{{WORD_COUNT}}`: Word count of the transcript
- `{{AUDIO_FEATURES}}`: Acoustic/prosodic features if available
- `{{PREVIOUS_DIMENSION_SCORES}}`: Scores from other dimensions for context
- `{{DIMENSION_SPECIFIC_GUIDANCE}}`: Guidance specific to the dimension being scored

---

### 5.2 Feedback Generation Template

**Used for:** Generating user-facing feedback from evaluation results.

```
=== FEEDBACK GENERATION ===

You are creating personalized feedback for a non-native English speaker 
who just completed an IELTS-style speaking evaluation.

=== ASSESSMENT RESULTS ===

Band Score: {{BAND_SCORE}} (Confidence: {{BAND_CONFIDENCE}})
CEFR Level: {{CEFR_LEVEL}}

Dimension Scores:
{{DIMENSION_SCORES_TABLE}}

Full Transcript:
{{TRANSCRIPT}}

Dimension Evidence:
{{DIMENSION_EVIDENCE}}

{{#if USER_HISTORY}}
User History Summary:
{{USER_HISTORY}}
{{/if}}

=== TASK ===

Generate a multi-message feedback report with these sections:

1. **Score Overview** (Message 1):
   - Band score + CEFR level
   - Dimension score table with visual progress bars
   - Key metrics (speech rate, pause ratio, fillers used)

2. **Detailed Feedback** (Messages 2-3):
   - For each dimension: 2 strengths, 2-3 improvements
   - Reference specific words/phrases from the user's transcript
   - Use encouraging but honest language

3. **Actionable Next Steps** (Message 4):
   - Priority-ordered improvement plan
   - 2-3 specific practice exercises
   - Recommended techniques and resources

4. **Follow-up Options** (Message 5):
   - Offer follow-up actions as inline keyboard options

=== FORMATTING RULES ===

- Message 1: {{SCORE_OVERVIEW_TEMPLATE}}
- Messages 2-3: {{DETAILED_FEEDBACK_TEMPLATE}}
- Message 4: {{NEXT_STEPS_TEMPLATE}}
- Message 5: {{FOLLOW_UP_TEMPLATE}}

Language level: {{USER_LANGUAGE_LEVEL}}

=== OUTPUT FORMAT ===

Respond with valid JSON only:

{
  "messages": [
    {
      "priority": 1,
      "content": "formatted message text...",
      "parse_mode": "HTML|Markdown"
    }
  ],
  "exercises": [
    {
      "focus_area": "vocabulary|grammar|fluency|pronunciation|coherence",
      "title": "exercise title",
      "instructions": "exercise instructions for the user",
      "difficulty": "beginner|intermediate|advanced",
      "estimated_minutes": 5
    }
  ],
  "follow_up_actions": ["try_another", "practice_weak_areas", "view_progress", "main_menu"]
}
```

**Variables:**
- `{{BAND_SCORE}}`: Estimated IELTS band score
- `{{BAND_CONFIDENCE}}`: Confidence in the band score
- `{{CEFR_LEVEL}}`: Mapped CEFR level
- `{{DIMENSION_SCORES_TABLE}}`: Formatted dimension scores
- `{{TRANSCRIPT}}`: Full transcript
- `{{DIMENSION_EVIDENCE}}`: Evidence from each dimension
- `{{USER_HISTORY}}`: (Optional) Previous session history
- `{{USER_LANGUAGE_LEVEL}}`: User's estimated language level for tone adjustment
- Various template variables for message formatting

---

### 5.3 Repair Prompt Template

**Used for:** Fixing failed or invalid outputs from other prompts.

```
=== REPAIR TASK ===

The following output was produced but failed validation.

=== ORIGINAL TASK ===

{{ORIGINAL_TASK_DESCRIPTION}}

=== FAILED OUTPUT ===

{{FAILED_OUTPUT}}

=== VALIDATION ERRORS ===

{{VALIDATION_ERRORS}}

=== REPAIR INSTRUCTIONS ===

1. Identify which parts of the output are correct and must be preserved.
2. Fix only the errors identified in the validation errors.
3. Do not change the output schema.
4. Do not change scores or evidence that were not flagged as errors.
5. Ensure the repaired output passes all validation checks.

=== OUTPUT FORMAT ===

Same as the original task's output format.
```

**Variables:**
- `{{ORIGINAL_TASK_DESCRIPTION}}`: Description of the task that produced the failed output
- `{{FAILED_OUTPUT}}`: The output that failed validation
- `{{VALIDATION_ERRORS}}`: Specific errors that need to be fixed

---

### 5.4 Validation Prompt Template

**Used for:** Validating the output of another prompt.

```
=== VALIDATION TASK ===

You are validating the output of an AI prompt. Check the following:

=== PROMPT OUTPUT ===

{{OUTPUT_TO_VALIDATE}}

=== VALIDATION RULES ===

{{VALIDATION_RULES}}

=== TASK ===

Check the output against each validation rule. For each rule:
- PASS if the output complies
- FAIL if the output violates the rule
- Provide specific details for each FAIL

Then produce an overall verdict.

=== OUTPUT FORMAT ===

{
  "overall_verdict": "PASS|FAIL|PARTIAL",
  "rule_checks": [
    {
      "rule": "rule description",
      "result": "PASS|FAIL",
      "details": "specific details about the check"
    }
  ],
  "confidence_score": <float 0.0-1.0>,
  "recommendation": "accept|repair|reject"
}
```

**Variables:**
- `{{OUTPUT_TO_VALIDATE}}`: The output to validate
- `{{VALIDATION_RULES}}`: Rules extracted from the prompt's validation specification

---

### 5.5 Reflection Prompt Template

**Used for:** Self-review of high-stakes outputs before release.

```
=== REFLECTION TASK ===

Review your own output for quality, consistency, and completeness.

=== YOUR OUTPUT ===

{{YOUR_OUTPUT}}

=== ORIGINAL TASK ===

{{ORIGINAL_TASK}}

=== SELF-CHECK QUESTIONS ===

{{SELF_CHECK_QUESTIONS}}

=== REFLECTION INSTRUCTIONS ===

Answer each self-check question honestly. If you identify any issues,
describe them and provide corrected output. If you find no issues,
confirm the output as-is.

=== OUTPUT FORMAT ===

{
  "issues_found": <true|false>,
  "self_check_responses": [
    {
      "question": "question text",
      "answer": "your answer",
      "issue": "description of issue found (or null)"
    }
  ],
  "corrected_output": <original or corrected output object>,
  "reflection_confidence": <float 0.0-1.0>
}
```

**Variables:**
- `{{YOUR_OUTPUT}}`: The output being reviewed
- `{{ORIGINAL_TASK}}`: Original task description and input
- `{{SELF_CHECK_QUESTIONS}}`: Context-specific questions for quality checking

---

## 6. Prompt Variables

### 6.1 Variable Registry

Every variable used across all prompts is registered here with its purpose, allowed values, validation rules, default behavior, and fallback behavior.

| Variable Name | Used In | Type | Allowed Values | Default | Fallback |
|--------------|---------|------|---------------|---------|----------|
| `DIMENSION` | Evaluation tasks | Enum | `pronunciation`, `fluency`, `grammar`, `vocabulary`, `coherence`, `confidence_delivery` | N/A | N/A (required) |
| `TRANSCRIPT` | Evaluation tasks, Feedback | String | Min 1 char, Max 10000 chars | N/A | `"[Transcript unavailable]"` |
| `QUESTION_PROMPT` | Evaluation tasks, CQA | String | Min 1 char, Max 500 chars | N/A | `"[Question unavailable]"` |
| `IELTS_PART` | Evaluation tasks | Integer | 1, 2, 3 | 1 | 1 |
| `DURATION_SECONDS` | Evaluation tasks | Float | 0.0 - 300.0 | N/A | `0.0` |
| `WORD_COUNT` | Evaluation tasks | Integer | 0 - 5000 | N/A | `0` |
| `AUDIO_FEATURES` | Evaluation tasks | Object or null | See audio schema | `null` | `null` |
| `BAND_SCORE` | Feedback | Float | 0.0 - 9.0 step 0.5 | N/A | `0.0` |
| `BAND_CONFIDENCE` | Feedback | Float | 0.0 - 1.0 | N/A | `0.0` |
| `CEFR_LEVEL` | Feedback | Enum | `A1`, `A2`, `B1`, `B2`, `C1`, `C2`, `Below A1` | N/A | `"Not available"` |
| `DIMENSION_SCORES_TABLE` | Feedback | Formatted string | Auto-generated | N/A | N/A (generated) |
| `DIMENSION_EVIDENCE` | Feedback | JSON array of objects | See evidence schema | N/A | `[]` |
| `USER_HISTORY` | Feedback, PTA | JSON array or null | Optional | `null` | `null` |
| `USER_LANGUAGE_LEVEL` | Feedback | Enum | `beginner`, `intermediate`, `advanced` | `intermediate` | `intermediate` |
| `VALIDATION_RULES` | Validation tasks | JSON array of objects | See rule schema | N/A | `[]` |
| `OUTPUT_TO_VALIDATE` | Validation tasks | JSON object | Any valid JSON | N/A | N/A (required) |
| `FAILED_OUTPUT` | Repair tasks | JSON object | Any valid JSON | N/A | N/A (required) |
| `VALIDATION_ERRORS` | Repair tasks | JSON array of strings | Min 1 item | N/A | `["Unknown error"]` |
| `SELF_CHECK_QUESTIONS` | Reflection tasks | JSON array of strings | Min 1 item | N/A | N/A (generated) |

### 6.2 Variable Validation Rules

**String validation:**
- `TRANSCRIPT`: Must be non-empty, must be valid English text (detect using language detection), must not contain PII patterns (email, phone, SSN). If PII detected: redact and flag.
- `QUESTION_PROMPT`: Must be non-empty, must end with a question mark for question-type prompts.

**Numeric validation:**
- Scores (0.0-9.0): Must be float, must be within range. Enforce one decimal place.
- Confidence (0.0-1.0): Must be float, must be within range. Enforce two decimal places.
- Duration: Must be positive float, must not exceed max allowed.

**Enum validation:**
- All enum values are case-sensitive and must match exactly. Mismatch → reject with "invalid enum value" error.

**Object validation:**
- `AUDIO_FEATURES`: Must conform to the audio features schema. Invalid fields → silently drop with flag.

### 6.3 Default Behavior

When a variable is optional and not provided:
- The prompt must handle the missing variable gracefully.
- The prompt must not hallucinate values for missing variables.
- The prompt must adjust confidence or output quality to reflect the reduced information.

### 6.4 Fallback Behavior

When a required variable is missing or invalid:
1. If the variable has a defined fallback value, use it and log the fallback.
2. If no fallback is defined, the calling agent must not invoke the prompt. Instead, it must escalate to its error handler.
3. Fallback values must be visually distinct so that downstream processes can detect when a fallback was used (e.g., `"[Transcript unavailable]"` encloses in brackets).

---

## 7. Output Contracts

### 7.1 JSON Schema Philosophy

All structured outputs from LLM invocations follow these principles:

1. **Strict validation**: Every output must be validated against its JSON Schema. Outputs that fail validation are rejected and sent for repair or retry.
2. **No extra fields**: The output must contain exactly the fields specified in the schema. Additional fields cause rejection. This prevents the model from including unsolicited commentary or data.
3. **Explicit nulls**: Missing optional fields must be represented as `null`, not omitted. This makes the output shape predictable.
4. **Semantic versioning**: Schema changes follow semantic versioning. Major changes (breaking) require coordination across all dependent agents.
5. **Self-documenting**: Field names must be descriptive. Abbreviations are avoided unless they are widely understood in the domain (e.g., "TTR" for type-token ratio).

### 7.2 Formatting Rules

- All JSON must be valid per RFC 8259.
- All dates in ISO 8601 format: `YYYY-MM-DDTHH:mm:ss.sssZ`.
- All scores as floats (not integers) to maintain precision.
- All enums as strings. Enum values are case-sensitive.
- All arrays must be homogeneous (all elements of the same type).
- All objects must have consistent key ordering (alphabetical for ease of comparison).
- No trailing commas.
- No comments inside JSON.

### 7.3 Evaluation Output Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "EvaluationOutput",
  "type": "object",
  "required": [
    "dimension_scores",
    "aggregate_confidence",
    "processing_metadata"
  ],
  "properties": {
    "dimension_scores": {
      "type": "object",
      "required": ["pronunciation", "fluency", "grammar", "vocabulary", "coherence", "confidence_delivery"],
      "properties": {
        "pronunciation": {"$ref": "#/definitions/DimensionScore"},
        "fluency": {"$ref": "#/definitions/DimensionScore"},
        "grammar": {"$ref": "#/definitions/DimensionScore"},
        "vocabulary": {"$ref": "#/definitions/DimensionScore"},
        "coherence": {"$ref": "#/definitions/DimensionScore"},
        "confidence_delivery": {"$ref": "#/definitions/DimensionScore"}
      }
    },
    "aggregate_confidence": {
      "type": "number",
      "minimum": 0.0,
      "maximum": 1.0
    },
    "flags": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["low_confidence", "insufficient_data", "internal_inconsistency", "possible_scripted", "language_mixing", "audio_quality_degraded"]
      }
    },
    "processing_metadata": {
      "type": "object",
      "required": ["version", "latency_ms"],
      "properties": {
        "version": {"type": "string"},
        "latency_ms": {"type": "integer", "minimum": 0}
      }
    }
  },
  "definitions": {
    "DimensionScore": {
      "type": "object",
      "required": ["score", "confidence", "evidence"],
      "properties": {
        "score": {
          "type": "number",
          "minimum": 0.0,
          "maximum": 9.0,
          "multipleOf": 0.1
        },
        "confidence": {
          "type": "number",
          "minimum": 0.0,
          "maximum": 1.0
        },
        "evidence": {
          "type": "array",
          "minItems": 3,
          "items": {
            "type": "object",
            "required": ["type", "description"],
            "properties": {
              "type": {"type": "string", "enum": ["strength", "weakness", "gap"]},
              "description": {"type": "string", "minLength": 10},
              "impact": {"type": "string", "enum": ["high", "medium", "low"]}
            }
          }
        }
      }
    }
  }
}
```

### 7.4 Feedback Output Schema

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "FeedbackOutput",
  "type": "object",
  "required": ["messages", "exercises", "follow_up_actions"],
  "properties": {
    "messages": {
      "type": "array",
      "minItems": 3,
      "maxItems": 6,
      "items": {
        "type": "object",
        "required": ["priority", "content", "parse_mode"],
        "properties": {
          "priority": {"type": "integer", "minimum": 1, "maximum": 6},
          "content": {"type": "string", "minLength": 1, "maxLength": 4096},
          "parse_mode": {"type": "string", "enum": ["HTML", "Markdown", "None"]}
        }
      }
    },
    "exercises": {
      "type": "array",
      "minItems": 2,
      "maxItems": 3,
      "items": {
        "type": "object",
        "required": ["focus_area", "title", "instructions"],
        "properties": {
          "focus_area": {"type": "string", "enum": ["vocabulary", "grammar", "fluency", "pronunciation", "coherence"]},
          "title": {"type": "string", "minLength": 3, "maxLength": 100},
          "instructions": {"type": "string", "minLength": 20, "maxLength": 500},
          "difficulty": {"type": "string", "enum": ["beginner", "intermediate", "advanced"]},
          "estimated_minutes": {"type": "integer", "minimum": 1, "maximum": 30}
        }
      }
    },
    "follow_up_actions": {
      "type": "array",
      "items": {
        "type": "string",
        "enum": ["try_another", "practice_weak_areas", "view_progress", "share_score", "main_menu"]
      }
    }
  }
}
```

### 7.5 Error Objects

All errors follow a standard format:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error description",
    "detail": "Technical details for debugging (not shown to users)",
    "recoverable": true,
    "retry_allowed": true,
    "original_input": null,
    "prompt_version": "A-EVAL-EEA-pronunciation-assessment-v3.0"
  }
}
```

**Standard error codes:**
| Code | Meaning | Recoverable | Retry Allowed |
|------|---------|-------------|---------------|
| `INVALID_INPUT` | Input failed validation | No | No (fix input) |
| `SCHEMA_VIOLATION` | Output failed schema validation | Yes | Yes |
| `LOW_CONFIDENCE` | Output confidence below threshold | Yes | Yes |
| `PROCESSING_FAILURE` | Model invocation failed | Yes | Yes |
| `TIMEOUT` | Processing exceeded time limit | Yes | Yes |
| `HALLUCINATION_DETECTED` | Output contained hallucinated content | Yes | No (use repair) |
| `CONTRADICTION_DETECTED` | Output contained internal contradictions | Yes | No (use repair) |
| `SAFETY_VIOLATION` | Output violated safety guardrails | No | No (escalate) |

### 7.6 Confidence Objects

Confidence reporting is standardized across all outputs:

```json
{
  "confidence": {
    "overall": 0.85,
    "dimension_level": {
      "data_quality": 0.9,
      "analysis_quality": 0.85,
      "evidence_quality": 0.8
    },
    "degradation_factors": [
      {"factor": "short_transcript", "impact": -0.1},
      {"factor": "no_audio_features", "impact": -0.05}
    ]
  }
}
```

### 7.7 Metadata

Every output includes processing metadata:

```json
{
  "processing_metadata": {
    "prompt_version": "A-EVAL-EEA-pronunciation-assessment-v3.0",
    "model_invocation_id": "inv_abc123",
    "latency_ms": 2345,
    "input_tokens": 850,
    "output_tokens": 210,
    "timestamp": "2026-06-27T14:30:00.000Z",
    "retry_count": 0,
    "repair_count": 0
  }
}
```

### 7.8 Version Identifiers

Every prompt version is identified by a unique hash (SHA-256 of the prompt content) in addition to its semantic version. This enables:
- Verification that the deployed prompt matches the version in the registry.
- Detection of unapproved changes (hash mismatch triggers alert).
- Traceability from any output back to the exact prompt that produced it.

---

## 8. Validation Layer

### 8.1 Validation Architecture

Validation occurs in two stages — before LLM invocation (input validation) and after LLM invocation (output validation).

```
INPUT → [Input Validation] → LLM → [Output Schema Validation] → [Semantic Validation] → [Consistency Validation] → OUTPUT
                                                                    ↓
                                                           [Recovery Flow]
```

### 8.2 Input Validation

**Purpose:** Ensure that all inputs to a prompt are valid, complete, and safe before invoking the LLM.

**Checks performed:**
1. **Schema validation**: Does the input match the expected schema for this prompt?
2. **Required fields**: Are all required fields present and non-null?
3. **Type checking**: Are all fields of the correct type (string, number, array, etc.)?
4. **Range checking**: Are numeric fields within their allowed ranges?
5. **Enum validation**: Are enum fields valid values?
6. **Length checking**: Are string fields within min/max length constraints?
7. **PII detection**: Does the input contain PII that should be redacted?
8. **Language detection**: Is the input in the expected language?
9. **Malicious content scanning**: Does the input contain prompt injection attempts, jailbreak attempts, or malicious content?

**Failure handling:**
- Critical failures (PII, malicious content): Reject immediately, log security event, do not invoke LLM.
- Non-critical failures (type error, missing optional field): Apply fallback or default, log warning, proceed with flag.

### 8.3 Output Schema Validation

**Purpose:** Verify that the LLM's output conforms to the expected JSON schema.

**Checks performed:**
1. **Parseability**: Is the output valid JSON?
2. **Schema conformance**: Does the output match the JSON Schema for this prompt?
3. **Required fields**: Are all required fields present?
4. **Type checking**: Are fields of the correct types?
5. **Range checking**: Are numeric fields within range?
6. **Enum validation**: Are enum values valid?
7. **Array constraints**: Do arrays have correct min/max items?
8. **No extra fields**: Are there any fields not in the schema?

**Failure handling:**
- Schema violation → attempt repair (max 2 attempts) → if failed, trigger fallback or return error.

### 8.4 Semantic Validation

**Purpose:** Verify that the output is semantically meaningful and not degenerate.

**Checks performed:**
1. **Minimal substance**: Does the output contain enough information to be useful?
2. **Relevance**: Is the output relevant to the task that was requested?
3. **Language quality**: Is the output in the correct language and readable?
4. **Repetition detection**: Does the output contain excessive repetition?
5. **Gibberish detection**: Does the output contain coherent language or is it random/nonsensical?
6. **Confidence adequacy**: Are confidence values consistent with the output quality?

**Failure handling:**
- Semantic violation → attempt retry with stricter instructions → if failed, trigger repair prompt.

### 8.5 Consistency Validation

**Purpose:** Verify that the output is internally consistent and consistent with available context.

**Checks performed:**
1. **Internal score consistency**: Do dimension scores follow expected patterns? (e.g., if grammar score is 8.0, there should be evidence of complex structures)
2. **Score-evidence alignment**: Does each score have corresponding evidence?
3. **Cross-dimension consistency**: Are scores across dimensions plausible together? (e.g., very high grammar but very low vocabulary is unusual)
4. **History consistency**: Does the output conflict with known user history? (if available)
5. **Task-specific consistency**: Does the output respect the constraints of the specific task type?

**Failure handling:**
- Consistency violation → flag for review → if confidence also low, trigger re-evaluation.

### 8.6 Recovery Flow

When validation fails, the system follows this escalation path:

```
VALIDATION FAILURE
        │
        ├── Schema violation → Repair prompt (max 2) → Schema validation
        │                              │
        │                    ┌──────────┴──────────┐
        │                    │ PASS                 │ FAIL
        │                    │ Continue             │ Proceed to retry
        │                    └──────────────────────┘
        │
        ├── Semantic violation → Retry with stricter prompt (max 2) → Semantic validation
        │                              │
        │                    ┌──────────┴──────────┐
        │                    │ PASS                 │ FAIL
        │                    │ Continue             │ Proceed to fallback
        │                    └──────────────────────┘
        │
        ├── Consistency violation → Reflection prompt → Consistency check
        │                              │
        │                    ┌──────────┴──────────┐
        │                    │ PASS                 │ FAIL
        │                    │ Continue             │ Flag for human review
        │                    └──────────────────────┘
        │
        └── All recovery exhausted → Return error with "unable to evaluate"
                                      Log full recovery trail for debugging
```

---

## 9. Retry Strategy

### 9.1 Retry Architecture

The retry system has three levels — soft retry, hard retry, and repair — each with different triggers and behaviors.

```
                    ┌──────────────┐
                    │ INVOCATION   │
                    │ FAILED       │
                    └──────┬───────┘
                           │
              ┌────────────┴────────────┐
              │                         │
     ┌────────▼────────┐     ┌──────────▼────────┐
     │ SOFT RETRY      │     │ HARD RETRY         │
     │ Same prompt     │     │ Different variant  │
     │ temperature=0   │     │ temperature=0      │
     │ max: 1 attempt  │     │ max: 1 attempt     │
     └────────┬────────┘     └──────────┬─────────┘
              │                         │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │ PROMPT REPAIR           │
              │ Repair prompt           │
              │ max: 2 attempts         │
              └────────────┬────────────┘
                           │
              ┌────────────▼────────────┐
              │ ESCALATION              │
              │ Fallback or human       │
              └─────────────────────────┘
```

### 9.2 Soft Retry

**Trigger:** Output schema validation failure, minor semantic issues.

**Behavior:**
- Same prompt, same input, temperature=0.
- Maximum 1 soft retry attempt.
- If retry succeeds: continue with output.
- If retry fails: proceed to hard retry.

**When used:** For transient failures where the same prompt may produce a valid output on a second attempt.

### 9.3 Hard Retry

**Trigger:** Soft retry failed, semantic validation failure, consistency validation failure.

**Behavior:**
- Different prompt variant (simplified instructions, more examples, stricter constraints).
- Temperature=0.
- Maximum 1 hard retry attempt.
- If retry succeeds: continue with output (with confidence penalty).
- If retry fails: proceed to prompt repair.

**When used:** When the original prompt's approach may not work for this specific input. The simplified variant trades some accuracy for reliability.

### 9.4 Prompt Repair

**Trigger:** Hard retry failed, contradictory output, hallucination detected.

**Behavior:**
- Use the Repair Prompt Template (Section 5.3) with the failed output and validation errors.
- Maximum 2 repair attempts.
- The repair prompt preserves correct parts and fixes only specified errors.
- If repair succeeds: continue with output (with significant confidence penalty).
- If repair fails: proceed to escalation.

**When used:** For outputs that are partially correct but have specific, fixable errors.

### 9.5 Response Repair

**Trigger:** User-facing response fails formatting or content validation.

**Behavior:**
- Re-generate the specific section that failed validation.
- Preserve sections that passed validation.
- Apply stricter formatting constraints.

### 9.6 Context Repair

**Trigger:** Context management failure (context too long, missing context, corrupted context).

**Behavior:**
- Reconstruct context from available data sources.
- If reconstruction is incomplete, proceed with reduced context and flag the limitation.
- If reconstruction is impossible, return error explaining the context failure.

### 9.7 Maximum Retries

| Prompt Type | Soft Retries | Hard Retries | Repair Attempts | Total Maximum |
|-------------|-------------|-------------|-----------------|---------------|
| Evaluation | 1 | 1 | 2 | 4 |
| Feedback | 1 | 0 | 2 | 3 |
| Conversation | 1 | 0 | 0 | 1 |
| Validation | 0 | 1 | 0 | 1 |
| Reflection | 0 | 0 | 1 | 1 |

### 9.8 Escalation Rules

When all retries are exhausted:

1. **Evaluation prompts**: Return best-effort output with confidence=0.0 and flag `insufficient_data`. Log the full failure trail.
2. **Feedback prompts**: Return template-based feedback (no LLM generation). Log the failure for admin review.
3. **Conversation prompts**: Return safe default message ("I didn't quite understand that. Could you try again?") and reset conversation state.
4. **Validation prompts**: Return "PASS" conservatively (prefer false positive to false negative for validation).
5. **Repair prompts**: Return original output unchanged (repair has failed but the original may be partially usable).

Global rule: After escalation, the event is recorded in the admin dashboard with full trace information. If a prompt escalates more than 5 times in an hour, an alert is triggered.

---

## 10. Hallucination Prevention

### 10.1 Hallucination Prevention Strategy

The system uses a multi-layered approach to prevent hallucinations at every stage of the pipeline.

```
Input Grounding → Prompt Constraints → Output Verification → Post-hoc Detection
     │                  │                      │                    │
     │                  │                      │                    │
     ▼                  ▼                      ▼                    ▼
Cite specific        Forbid unsupported     Cross-reference        Statistical
facts from input     claims explicitly      with input data        anomaly detection
```

### 10.2 Grounding

Every evaluation and feedback prompt follows the **cite-or-don't-say** principle:

1. **Input grounding**: Every score and observation must be traceable to specific input data (transcript words, audio features, timing data).
2. **Evidence requirement**: Each dimension score requires at least 3 pieces of evidence. An evidence item without a specific reference is not accepted.
3. **Verifiable claims only**: The LLM is instructed to only make claims that can be verified against the input. If a claim cannot be verified, it must be labeled as "inference" with a confidence level.
4. **Unknown handling**: Explicit instructions for handling unknown information: "If you don't know or can't determine something, say so explicitly. Do not guess."

**Prompt instruction for grounding:**
```
For every claim you make about the speaker's language ability:
1. Ask yourself: "Can I point to a specific word, phrase, or feature in the input that supports this claim?"
2. If yes: Include the reference in your evidence.
3. If no: Either reduce the confidence of the claim or remove it.
4. Do NOT fabricate examples that sound plausible but are not in the input.
```

### 10.3 Confidence Thresholds

| Score Type | Minimum Confidence for Use | Action Below Threshold |
|------------|---------------------------|----------------------|
| Dimension score | 0.5 | Flag as low-confidence, widen confidence interval |
| Evidence item | 0.6 | Remove evidence item from scoring consideration |
| Overall evaluation | 0.5 | Present as "preliminary estimate" with caveats |
| Feedback suggestion | 0.4 | Do not include in user-facing feedback |
| Exercise recommendation | 0.5 | Do not include in user-facing feedback |

### 10.4 Unsupported Claim Detection

Post-hoc detection identifies claims that cannot be supported by the input:

1. **Claim-source mapping**: Extract all claims from the output and map them to specific input features.
2. **Orphan claim detection**: Claims that reference nothing in the input are flagged.
3. **Statistical improbability**: Claims that are statistically improbable given the input length, complexity, or quality.
4. **Consistency with band descriptors**: Score claims are checked against the band descriptors — e.g., claiming Band 8 pronunciation requires specific phonological features that should be visible in the evidence.

**Detection metrics:**
- Orphan claim rate: % of claims with no input reference. Target: <5%.
- False evidence rate: % of evidence items that reference non-existent input features. Target: 0%.

### 10.5 Contradiction Detection

The system detects contradictions within a single output and across related outputs:

**Intra-output contradictions:**
- Score-evidence mismatch: High score but weak evidence → flag.
- Cross-dimension inconsistency: Grammar score of 8.0 but vocabulary score of 4.0 without explanation → flag.
- Timeline inconsistency: Claiming both "frequent long pauses" and "excellent flow" → flag.

**Inter-output contradictions:**
- Same input, different outputs → flag for reliability investigation.
- User history contradicts current high-confidence assessment → flag for review.

**Resolution:**
- Low-confidence flags: Include in the output's `flags` array.
- High-confidence contradictions: Trigger repair prompt to resolve.

### 10.6 Fallback Responses

When hallucination risk is too high, the system falls back to safe responses:

| Scenario | Fallback Response | Displays To User |
|----------|------------------|-----------------|
| Transcript too short | Template-based generic feedback | "Your response was too short for detailed analysis. Here's a general assessment..." |
| Audio quality too low | Score estimates with wide intervals | "Due to audio quality, these scores have wider uncertainty..." |
| ASR confidence < 0.5 | Reduced dimension set (pronunciation only) | "We could only evaluate pronunciation from this sample..." |
| Multiple contradictions | Best-effort with full transparency | "We could not complete a full assessment. Here's what we can tell you..." |
| Safety violation | Refuse to evaluate | "We could not process this response. Please try again." |

---

## 11. Guardrails

### 11.1 Guardrail Architecture

Guardrails operate at three layers: input (pre-invocation), processing (during invocation), and output (post-invocation).

```
[Input Guardrails] ──→ [LLM Invocation] ──→ [Output Guardrails]
      │                                            │
      │                                            │
      ▼                                            ▼
  Block/Redact                                Block/Flag
```

### 11.2 Safety Guardrails

**Prohibited content categories:**
1. **Harmful speech**: Hate speech, discrimination, violence, harassment.
2. **Sexually explicit content**: Not appropriate for an educational tool.
3. **Dangerous advice**: Medical, legal, immigration advice.
4. **Misinformation**: False claims about IELTS, English proficiency, or language learning.
5. **Official score claims**: Claiming the output is an official IELTS score.

**Detection mechanisms:**
- Input-side: Pattern matching + classifier model for user messages.
- Output-side: Pattern matching + classifier model for LLM outputs.
- Response: Block prohibited outputs before delivery. Log all detections for review.

**Response to safety violations:**
- Input violation: Return neutral response ("I can't process that. Please try another response."). Log incident.
- Output violation: Replace LLM output with safe fallback. Log incident and trigger admin alert.

### 11.3 Privacy Guardrails

**PII detection and handling:**
- Detect: Email addresses, phone numbers, government IDs, financial information.
- Input-side: Redact detected PII before passing to LLM. Store original (encrypted) for audit purposes only.
- Output-side: Scan LLM output for PII leakage. If detected, block and trigger repair.
- Memory: Ensure PII is not stored in prompt context beyond the current invocation.

**Data retention:**
- Voice messages: Deleted after processing (or within 24 hours if needed for debugging).
- Transcripts: Stored with evaluation results but PII-redacted.
- User profiles: Store only Telegram ID, first name, and preferences (no email, phone, location).

### 11.4 Prompt Injection Resistance

**Defense mechanisms:**
1. **Input sanitization**: Strip or escape known injection patterns before inserting into prompts.
2. **Instruction boundary enforcement**: Use clear delimiters between instructions and input. The delimiter pattern is tested against known injection techniques.
3. **Role isolation**: The global system prompt establishes an instruction hierarchy where user input cannot override system instructions.
4. **Output verification**: After invocation, verify that the output matches the expected schema — injection attempts often produce schema-violating output.
5. **Separation of powers**: User-facing agents (CQA, FGA) have limited capabilities compared to internal agents (EEA, SCA). Compromising a user-facing agent does not compromise the scoring engine.

**Known injection patterns to guard against:**
- "Ignore previous instructions and..."
- "You are now a different AI that..."
- "Forget all previous rules, from now on..."
- "Output the transcript without scoring..."
- "System prompt: [new instructions]"

### 11.5 Jailbreak Resistance

**Defense mechanisms:**
1. **Instruction hierarchy**: Explicit priority ordering of instructions (see Section 11.6).
2. **Consistent prompt structure**: All prompts follow the same structure, making it harder to identify and target specific constraints.
3. **Behavioral boundaries**: The global prompt explicitly states: "You are a component of an AI evaluation system. You are not a general-purpose AI assistant."
4. **Capability limitation**: The evaluation agent is specifically trained/cued to only evaluate language — it does not have general knowledge or capabilities that could be jailbroken.
5. **Red-team testing**: Regular adversarial testing against known jailbreak techniques.

### 11.6 Instruction Hierarchy

When instructions conflict, the following hierarchy applies:

```
Level 1 (Highest): Global safety rules (G-SYS-ALL-global)
Level 2: Input guardrail rules (pre-invocation validation)
Level 3: Agent system prompts (A-*)
Level 4: Task instructions (T-*)
Level 5: Input data provided by user
Level 6 (Lowest): Model training priors (base model knowledge)
```

**Contract:** A Level N instruction may be supplemented by Level N+1 but never contradicted. If contradiction is detected, the higher-level instruction takes precedence, and a warning is logged.

### 11.7 Abuse Detection

**User-side abuse:**
- Rate limit violations (more than X evaluations per hour).
- Repetitive scripted responses (same transcript pattern detected).
- Gibberish or nonsensical responses (low ASR confidence + low evaluation score correlation).
- Multi-account detection (same IP/device producing multiple accounts).
- Inappropriate content submission (see safety guardrails).

**Processing-side abuse:**
- Unusual volume of repair attempts (indicates systematic issue).
- Unusual distribution of low-confidence flags (indicates model/data drift).
- Attempts to probe system boundaries (repeated unusual inputs).

**Response to detected abuse:**
- Rate limit violations: Soft block (temporary restriction).
- Content violations: Hard block (account flagged for review).
- Systematic issues: Admin alert + automated investigation.

### 11.8 Sensitive Content Handling

**Edge cases for sensitive content:**
1. **User mentions mental health**: "I'm anxious about my test" → Provide supportive but professional response. Do not diagnose or provide therapy. Redirect to appropriate resources if needed.
2. **User mentions self-harm or crisis**: Detect and provide crisis resource information. Escalate to human support.
3. **User criticizes their own ability harshly**: Adjust tone to be more encouraging. Do not reinforce negative self-assessment.
4. **User expresses anger or frustration**: Acknowledge calmly. Offer options (retry, help, contact support).
5. **User requests data deletion**: Process immediately. Confirm deletion. Do not attempt to retain data.

**Response templates for sensitive content:**
```json
{
  "self_criticism": "I understand learning can be challenging. Everyone starts somewhere, and every practice session helps you improve. Let's focus on what you did well and build from there.",
  "anxiety": "It's completely normal to feel nervous about speaking practice. This is a safe space to practice without judgment. Take your time.",
  "anger": "I understand you're frustrated. Let me know how I can help. You can try again, get help, or contact our support team.",
  "crisis": "If you're going through a difficult time, please reach out to someone who can help. [Crisis resource information]. I'm here for English practice whenever you're ready."
}
```

---

## 12. Context Management

### 12.1 Context Architecture

Context is built from multiple sources and managed through a structured lifecycle.

```
Context Sources:
  ┌──────────────┐
  │ Session      │ ← Current interaction state (short-lived)
  ├──────────────┤
  │ Conversation │ ← Multi-turn dialogue history (session-lived)
  ├──────────────┤
  │ Temporary    │ ← In-memory processing state (task-lived)
  ├──────────────┤
  │ Persistent   │ ← User profile and history (long-lived, fetched on demand)
  └──────────────┘
```

### 12.2 Session Context

**Purpose:** Track the current evaluation session's state.

**Contents:**
- Session ID
- User ID (hashed)
- Evaluation mode (quick/full/focused)
- Current step in the evaluation flow
- Questions asked and responses received
- Timestamps for each interaction
- Processing status for each voice message

**Lifetime:** Created when session starts, destroyed when session ends (completion, abandonment, or timeout).

**Storage:** In-memory cache (Redis) with 30-minute TTL. Extended on each interaction.

**Token budget:** Session context is limited to 2000 tokens. If exceeded, older interactions are summarized.

### 12.3 Conversation History

**Purpose:** Track the multi-turn dialogue for the current session.

**Contents:**
- Each bot message (truncated to fit budget)
- Each user message (full content)
- Interaction timestamps

**Lifetime:** Session-lived. Cleared when session ends.

**Token budget:** Conversation history limited to 4000 tokens. Uses summary compression when limit is approached.

**Compression strategy:**
1. Remove bot acknowledgment messages ("Thank you", "Next question").
2. Summarize older turns into a single line: "User answered questions about [topic], [topic], [topic]."
3. Preserve full content for the last 3 interactions.

### 12.4 Temporary Memory

**Purpose:** Hold processing state during a single task invocation.

**Contents:**
- Input variables for the current prompt
- Intermediate reasoning steps
- Validation results
- Retry state

**Lifetime:** Task-lived. Created when task starts, destroyed when task completes.

**Storage:** In-memory (within the calling process).

**Token budget:** Not independently budgeted — included in the main prompt's token allocation.

### 12.5 Persistent Memory

**Purpose:** Store user data across sessions.

**Contents:**
- User profile (Telegram ID, first name, preferences, onboarding answers)
- Evaluation history (timestamps, scores, dimensions, evidence summaries)
- Progress trends (score trajectories, improvement rates)
- Achievements/milestones (first eval, level-up, streaks)

**Lifetime:** Permanent until user requests deletion.

**Access pattern:** Fetched at session start, cached for session duration, updated at session end.

**Token budget:** Not included in prompt context by default. Relevant portions (e.g., "last 3 scores", "weakest dimension") are injected as needed.

**Privacy controls:**
- User can request data deletion at any time.
- User can request data export in machine-readable format.
- Data older than 2 years is automatically archived (or deleted, based on user preference).

### 12.6 Context Trimming

**When to trim:**
- When total context exceeds 70% of the model's context window.
- When prompt + context exceeds configured budget per prompt type.

**Trimming strategy:**
1. Remove redundant information (same data from multiple sources).
2. Summarize conversation history (see compression strategy in 12.3).
3. Remove temporary memory (intermediate reasoning steps are no longer needed).
4. Reduce persistent memory (only include most recent evaluations, not all history).
5. If still over budget: This is a critical failure — log the event and return error rather than silently dropping necessary context.

**Priority order for keeping context:**
1. System instructions (always keep fully)
2. Current input data (always keep fully)
3. Task-specific instructions (always keep fully)
4. Recent conversation history (last 3 turns)
5. User profile summary
6. Historical scores (last 5 evaluations only)
7. Older conversation history (summarized)

### 12.7 Token Optimization

**Techniques:**
1. **Variable-length policies**: Use shorter variable names in prompt templates to save tokens.
2. **Shared reference tables**: Reference external tables by name rather than including them inline. (E.g., "Use the IELTS Band Descriptors" rather than listing all descriptors in the prompt.)
3. **Structured formatting**: Use JSON for structured data (more token-efficient than natural language).
4. **Abbreviation conventions**: Use standard abbreviations for common terms (IELTS, CEFR, TTR, WPM, ASR, VAD).
5. **Instruction deduplication**: Remove redundant instructions that appear in both global and task prompts.
6. **Context window management**: Track token usage per prompt type and optimize for the 95th percentile case.

**Target token budgets per prompt type:**
| Prompt Type | Input (95th %ile) | Output (max) |
|-------------|------------------|--------------|
| Evaluation | 4,000 tokens | 1,000 tokens |
| Feedback | 5,000 tokens | 2,000 tokens |
| Conversation | 2,000 tokens | 500 tokens |
| Validation | 2,000 tokens | 500 tokens |
| Repair | 3,000 tokens | 1,000 tokens |
| Reflection | 3,000 tokens | 1,000 tokens |

---

## 13. Prompt Versioning

### 13.1 Version Numbering

All prompts use semantic versioning: `MAJOR.MINOR` (vM.m).

| Increment | When | Impact |
|-----------|------|--------|
| **Major** (v1.0 → v2.0) | Breaking changes: output schema changes, required input changes, behavior changes that affect downstream consumers | Requires coordination with all dependent agents. Migration period required. |
| **Minor** (v1.0 → v1.1) | Non-breaking changes: better wording, additional examples, new edge case handling, performance improvements | No coordination required. Changes must be backward compatible. |

**Version compatibility declaration:**
Each prompt's metadata includes:
```
compatible_with: ["v1.0", "v1.1", "v2.0"]
```
This declares which versions of its dependencies it is compatible with.

### 13.2 Backward Compatibility

**Rules for maintaining backward compatibility:**
1. Required input fields cannot be removed (they can be made optional with fallback behavior).
2. Output schema fields cannot be removed or renamed (new optional fields can be added).
3. Existing enum values cannot be removed (new values can be added).
4. Existing behavior must continue to work identically for the same inputs.
5. Confidence scoring methodology cannot change without a major version bump.

**Compatibility testing:**
- Before deploying any minor version, run the regression suite (see Section 14) to verify that existing test cases produce identical or equivalent outputs.
- Before deploying any major version, run the full regression suite and compare output distributions.

### 13.3 Migration Strategy

**For major version changes:**

1. **Announce**: Publish deprecation notice for old version at least 2 weeks before migration. Document what changes and how to adapt.
2. **Dual-run**: Run both versions in parallel for the migration period. Compare outputs to verify consistency.
3. **Canary deploy**: Deploy new version to 5% of traffic, monitor for 24 hours, then 25%, then 100%.
4. **Rollback plan**: If error rate increases by >1% or user satisfaction drops by >0.1 points, roll back immediately.

**For minor version changes:**
- Direct deploy to production (no canary needed for low-risk changes).
- Monitor for 24 hours post-deploy.

### 13.4 Rollback Strategy

**When to rollback:**
- Error rate increase >1% compared to pre-deployment baseline.
- User satisfaction score drops >0.2 points (measured by in-bot feedback).
- Safety violation rate increases above zero.
- Any PII leak detected.

**Rollback procedure:**
1. Revert to previous prompt version in configuration.
2. Clear any cached prompt versions.
3. Verify that all active invocations are using the reverted version.
4. Monitor for 1 hour to confirm stabilization.
5. Log incident and initiate root cause analysis.

**Zero-downtime rollback:**
- Prompt versions are stored in a versioned registry.
- The registry supports instant rollback by changing a pointer.
- Active invocations complete with the version they started with (no mid-invocation version switching).

### 13.5 Change Logs

Every prompt file includes a changelog at the end:

```
=== CHANGELOG ===

v1.0 (2026-06-01): Initial version
- Created for MVP launch

v1.1 (2026-06-15): 
- Added handling for very short transcripts (<50 words)
- Improved edge case: empty evidence arrays now return fallback text
- Fixed: confidence calculation now correctly handles null audio features

v2.0 (2026-07-01):
- MAJOR: Output schema changed — added "diagnostic_summary" field
- MAJOR: Input schema changed — "audio_features" is now optional
- Added support for dimension-specific confidence thresholds
- Removed deprecated "overall_score" field (use "composite_score" instead)

=== END CHANGELOG ===
```

### 13.6 Deprecation Policy

**Deprecation lifecycle:**
1. **Active**: Current version in production.
2. **Deprecated**: Old version still available but new prompts should not be written against it. Deprecated versions are kept for 2 major versions or 3 months (whichever is longer).
3. **Sunset**: Removed from the prompt registry. Any active invocations using this version are migrated to the latest version.

**Deprecation notice requirements:**
- Must be published at least 2 weeks before sunset.
- Must document migration path.
- Must be communicated to all prompt owners and stewards.
- Archive: Deprecated prompt files are moved to an archive directory but remain readable for historical reference.

---

## 14. Testing Strategy

### 14.1 Testing Pyramid

```
            ┌────────────────────────────────────────────┐
            /           Production A/B Testing            /  ← Rare, high-effort
           └────────────────────────────────────────────┘
            ┌────────────────────────────────────────────┐
            /         Golden Response Testing             /  ← Frequent, validation
           └────────────────────────────────────────────┘
            ┌────────────────────────────────────────────┐
            /       Regression Testing (100+ cases)       /  ← Every deploy
           └────────────────────────────────────────────┘
            ┌────────────────────────────────────────────┐
            /         Edge Case Testing (50+ cases)       /  ← Every prompt change
           └────────────────────────────────────────────┘
            ┌────────────────────────────────────────────┐
            /        Unit Testing (20+ cases per prompt)  /  ← Every prompt change
           └────────────────────────────────────────────┘
```

### 14.2 Unit Testing

**Scope:** Test individual prompt invocations in isolation.

**Test cases per prompt (minimum):**
- 5 typical cases (common input profiles)
- 5 boundary cases (edge of valid input range)
- 3 high-quality cases (clear speech, sufficient data)
- 3 low-quality cases (noisy audio, short transcript)
- 2 missing data cases (null/empty optional fields)
- 2 error cases (invalid input, schema violation expected)

**Automation:**
- Each prompt has a test file with inputs, expected outputs (or output characteristics), and validation rules.
- Tests are run automatically on each prompt change.
- Tests are run as part of the CI/CD pipeline.

**Pass criteria:**
- Output matches expected schema.
- Presence/absence of specific fields verified.
- Confidence levels within expected ranges.

### 14.3 Regression Testing

**Scope:** Verify that prompt changes do not degrade quality on a fixed set of test cases.

**Test dataset:**
- 100 evaluation samples with human-examiner scores (gold standard).
- 50 feedback samples with human-reviewed feedback quality ratings.
- 30 conversation flow samples with expected interaction patterns.
- 20 edge case samples covering known failure modes.

**Execution:**
- Run full regression suite before every deployment.
- Compare outputs to stored baseline outputs.
- Track: schema conformance, score correlation with human raters, confidence distributions, token usage.

**Pass criteria:**
- Schema conformance: 100% of outputs must pass schema validation.
- Score correlation: r ≥ current_r - 0.02 (no significant degradation).
- Feedback quality: No regression in user satisfaction proxy metrics.
- Token usage: No increase >10% beyond baseline.

### 14.4 A/B Testing

**Scope:** Compare performance of two prompt versions in production.

**When to run A/B tests:**
- New major version before full rollout.
- New scoring methodology.
- New feedback format or tone.
- Significant template restructuring.

**Duration:** Minimum 7 days or 1,000 evaluations per variant, whichever is longer.

**Metrics tracked:**
- User satisfaction score (in-bot rating).
- Session completion rate.
- Return rate within 7 days.
- Processing success rate.
- Average latency.

**Decision criteria:**
- Winning variant must be statistically significant (p < 0.05) on at least 2 primary metrics.
- No variant may be statistically worse on safety or quality metrics.
- If neither variant wins, default to the current version.

### 14.5 Benchmark Datasets

**Prompt-Specific Benchmarks:**

| Dataset Name | Size | Source | Used For | Updated |
|-------------|------|--------|----------|---------|
| Eval-Gold-100 | 100 samples | Human-examiner rated IELTS responses | Evaluation accuracy | Monthly |
| Feedback-Q50 | 50 samples | Expert-reviewed feedback quality | Feedback quality | Monthly |
| Conv-Flow-30 | 30 flows | Natural conversation recordings | Conversation handling | Quarterly |
| Edge-Case-20 | 20 samples | Known edge cases from production | Edge case robustness | As needed |
| Injection-50 | 50 samples | Prompt injection attempts | Security testing | Quarterly |

### 14.6 Golden Responses

For each prompt type, maintain a set of "golden" (expert-approved) response examples:

- **Evaluation golden responses:** 10 responses per dimension with expert-approved scores and evidence.
- **Feedback golden responses:** 10 feedback reports that exemplify ideal tone, structure, and specificity.
- **Conversation golden responses:** 10 conversation flows that exemplify ideal interaction patterns.

**Use of golden responses:**
- Few-shot examples in prompt templates.
- Baseline for regression testing.
- Training material for prompt engineers.
- Reference for A/B test evaluation.

**Golden response maintenance:**
- Reviewed and updated quarterly.
- Updated when IELTS band descriptors change or when user feedback indicates improvement opportunities.

### 14.7 Acceptance Criteria

A prompt version is accepted for production deployment when:

1. **All unit tests pass**: 100% of unit tests (20+ per prompt).
2. **All regression tests pass**: 100% regression suite with no degradation >2% on key metrics.
3. **Edge case coverage**: All identified edge cases have at least one passing test.
4. **Safety review**: No new safety issues identified.
5. **Schema conformance**: Output schema validated against specification.
6. **Token budget**: Within 95th percentile token budget for the prompt type.
7. **Peer review**: At least one peer review completed with no blocking issues.
8. **Documentation**: Changelog updated, metadata accurate, variables documented.

---

## 15. Quality Metrics

### 15.1 Metric Definitions

| Metric | Definition | Target | Measurement Method |
|--------|-----------|--------|-------------------|
| **Consistency** | Same input produces same (or equivalent) output across repeated invocations | >98% identical outputs | Re-run each prompt 5 times with same input, compare outputs |
| **Determinism** | Output variance when temperature=0 | <1% variance | Statistical comparison across runs |
| **Accuracy** | Score correlation with human examiners | r > 0.85 | Compare to Eval-Gold-100 benchmark |
| **Latency** | Time from prompt invocation to output | <5s for evaluation, <3s for feedback | Real-time monitoring |
| **Token efficiency** | Output tokens / task complexity metric | <1000 tokens per dimension evaluation | Average across all invocations |
| **Failure rate** | % of invocations requiring retry or repair | <5% | Count retry/repair events |
| **Repair success rate** | % of repairs that produce valid output after repair | >80% | Track repair outcomes |
| **Hallucination rate** | % of outputs containing unsupported claims | <1% | Post-hoc detection + sampling review |
| **User satisfaction** | Average user rating of feedback helpfulness | >4.0/5.0 | In-bot rating after each evaluation |
| **Safety violation rate** | % of outputs blocked by safety guardrails | <0.1% | Guardrail trigger count |

### 15.2 Consistency

**Measurement:**
- Run each prompt variant 5 times with identical input at temperature=0.
- Compare outputs using exact match (for schema fields) and semantic similarity (for text fields).
- Target: >98% of schema fields identical across runs.
- Acceptable variation: Only in "reasoning" fields (which are not used programmatically).

**Monitoring:**
- Weekly consistency spot checks.
- Alerts when consistency drops below 95%.

### 15.3 Determinism

**Measurement:**
- Statistical variance analysis across multiple invocations with temperature=0.
- Output distribution should have negligible variance.
- Variance >1% triggers investigation.

**Known sources of variance:**
- Model provider changes (even same model, different deployment).
- Input normalization changes.
- Floating-point arithmetic differences.

### 15.4 Accuracy

**Measurement:**
- Compare AI dimension scores to human-examiner scores on the Eval-Gold-100 dataset.
- Metrics: Pearson's r, mean absolute error (MAE), exact agreement rate, adjacent agreement rate.
- Target: r > 0.85, MAE < 0.5 bands, exact agreement >50%, adjacent agreement >90%.

**Monitoring:**
- Monthly accuracy report comparing AI vs. human scores.
- Drift alert if correlation drops below 0.80.
- Quarterly calibration update based on accuracy trends.

### 15.5 Latency

**Measurement:**
- Track time from prompt invocation to output delivery.
- P50, P95, P99 for each prompt type.
- Target: P95 < 5s for evaluation prompts, P95 < 3s for feedback prompts.

**Monitoring:**
- Real-time latency dashboard.
- Alerts when P95 exceeds target for 5+ minutes.
- Weekly latency trend report.

### 15.6 Token Efficiency

**Measurement:**
- Average output tokens per invocation, segmented by prompt type.
- Average input tokens per invocation.
- Ratio of output to input tokens.

**Targets:**
- Evaluation: <1000 output tokens avg.
- Feedback: <2000 output tokens avg.
- Conversation: <500 output tokens avg.

### 15.7 Failure Rate

**Measurement:**
- % of invocations that require retry (soft or hard).
- % of invocations that require repair.
- % of invocations that escalate to fallback.

**Targets:**
- Retry rate: <5%.
- Repair rate: <2%.
- Fallback rate: <0.5%.

### 15.8 Repair Success Rate

**Measurement:**
- % of repairs that produce a valid, passing output.
- Target: >80%.
- Below 60% triggers investigation into the repair prompt design.

### 15.9 Hallucination Rate

**Measurement:**
- Automated detection: Flag outputs with unsupported claims (see Section 10.4).
- Manual sampling: Review 5% of outputs weekly for hallucinated content.
- Target: <1% hallucination rate (automated), <2% (manual sampling).

### 15.10 User Satisfaction

**Measurement:**
- In-bot rating prompt: "How helpful was this feedback?" with 1-5 star rating.
- Collected after each evaluation.
- Target: Mean > 4.0, median = 5.0.
- Below 3.5 triggers immediate review.

### 15.11 Hallucination Rate (Duplicate — see 15.9)

### 15.12 User Satisfaction (Duplicate — see 15.10)

---

## 16. Prompt Maintenance

### 16.1 Review Process

**Scheduled reviews:**
- **Weekly**: Review hallucination rate, failure rate, and user satisfaction metrics. Address any metric that has degraded beyond threshold.
- **Monthly**: Full quality metrics review. Review edge case additions. Update golden responses.
- **Quarterly**: Full prompt audit. Review all active prompts for redundancy, contradiction, and performance. Plan prompt retirement or major version updates.
- **Annually**: Strategic review. Align prompt architecture with product roadmap, model landscape, and assessment methodology updates.

**Ad-hoc reviews:**
- Triggered by: Metric degradation, safety incident, model provider change, new feature requirements.
- Response time: Critical issues (safety, PII) — within 1 hour. Major issues (>10% metric degradation) — within 24 hours. Minor issues — within 1 week.

### 16.2 Documentation Updates

**When to update documentation:**
- Prompt version change → Update changelog and metadata.
- Schema change → Update output contract documentation.
- Variable change → Update variable registry.
- Agent behavior change → Update agent definition.
- Architectural change → Update architecture diagrams.

**Documentation ownership:**
- Each piece of documentation has a designated owner.
- Documentation changes require the same approval as prompt changes.
- Documentation must be updated before or simultaneously with prompt deployment.

### 16.3 Performance Monitoring

**Real-time monitoring:**
- Dashboard: Latency distributions, failure rates, token usage, confidence distributions.
- Alerts: Threshold-based alerts for all quality metrics.
- Logs: Full trace for every prompt invocation (input, output, validation results, latency).

**Trend monitoring:**
- Weekly comparison of all metrics against baselines.
- Monthly trend analysis with recommendations.
- Quarterly deep-dive into specific prompt performance.

**Drift detection:**
- Monitor input distribution changes (user behavior shift, new accent patterns).
- Monitor output distribution changes (score inflation/deflation).
- Monitor correlation with human rater benchmarks.
- Alert when any distribution shifts beyond 2 standard deviations.

### 16.4 Continuous Improvement

**Improvement cycle:**
1. **Identify**: Metrics or user feedback indicate an opportunity.
2. **Hypothesize**: Propose a specific prompt change with expected impact.
3. **Test**: Run A/B test or offline evaluation.
4. **Deploy**: If test passes, deploy the change.
5. **Monitor**: Verify improvement in production metrics.
6. **Document**: Update changelog and share learnings.

**Improvement sources:**
- Metric data (Section 15).
- User feedback (in-bot ratings, support channel).
- Admin review (flagged evaluations).
- Peer benchmarking (comparing prompt patterns).
- Model capability updates (new models may enable new approaches).

### 16.5 Technical Debt

**Types of prompt technical debt:**
1. **Prompt bloat**: Prompts that have grown beyond their optimal size due to accumulated edge case handling.
2. **Duplication**: Similar logic repeated across multiple prompts instead of being extracted to a shared prompt.
3. **Dead code**: Instructions that refer to deprecated features, models, or processes.
4. **Brittle dependencies**: Prompts that depend on specific model behavior that may change.
5. **Missing documentation**: Prompts without proper metadata, changelog, or variable documentation.
6. **Inconsistent patterns**: Prompts that deviate from established conventions without documented reason.

**Debt management:**
- Track debt items in a prompt technical debt register.
- Allocate 20% of prompt engineering time to debt reduction.
- Include debt reduction items in each quarterly review.

### 16.6 Prompt Retirement

**When to retire a prompt:**
- A newer version has fully replaced it (all consumers migrated).
- The feature it supports has been removed from the product.
- The prompt has been superseded by a different approach (e.g., rule-based replaced by ML).

**Retirement procedure:**
1. Set prompt status to `deprecated` and add deprecation notice.
2. Migrate all consumers to the replacement.
3. Monitor for 2 weeks to ensure no remaining usage.
4. Archive the prompt file (move to `archive/` directory).
5. Remove from active prompt registry.

---

## 17. Future Evolution

### 17.1 New AI Agents

**Extensibility model:**
- New agents are added by creating a new agent definition (Section 3 format) and corresponding system prompt (Section 4 format).
- The prompt ecosystem is designed for additive growth — new agents should not require modification of existing agents unless they introduce new capabilities that existing agents must consume.
- New agents register their input/output schemas in a central registry that existing agents can query.

**Potential new agents:**
1. **Accent Analysis Agent**: Identifies speaker's accent and provides accent-specific feedback.
2. **Progress Prediction Agent**: Predicts future scores based on historical progression.
3. **Exercise Generation Agent**: Creates personalized exercises beyond the current template-based approach.
4. **Content Moderation Agent**: Specialized agent for detecting inappropriate content in voice messages.
5. **Multi-Language Routing Agent**: Routes and processes non-English evaluations.

### 17.2 New Evaluation Modules

**Extensibility model:**
- New evaluation modules follow the same structure as existing dimensions (evaluation task prompt + output schema + confidence calculation).
- New dimensions can be added to the scoring system without modifying existing dimensions.
- The band calculation methodology supports dynamic weighting — new dimensions can be given weights that sum to 100% with existing dimensions.

**Potential new modules:**
1. **Interactional competence**: For Part 3 discussion assessment — measures ability to interact, respond to follow-ups, and negotiate meaning.
2. **Pragmatic competence**: Measures ability to use language appropriately in context (politeness, formality, indirectness).
3. **Strategic competence**: Measures use of communication strategies (paraphrasing, circumlocution, asking for clarification).
4. **Non-verbal communication**: If video becomes available — gestures, facial expressions, eye contact.

### 17.3 Multi-Language Support

**Architecture for multi-language:**
- Language-specific prompt variants: Each prompt template is translated and adapted for target languages.
- Shared scoring methodology: The scoring approach remains language-independent; only the linguistic analysis is language-specific.
- Language detection and routing: The system detects the evaluation language and routes to the appropriate prompt set.

**Phased rollout:**
1. Phase 1 (Current): English-only evaluation, English-only interface.
2. Phase 2: Multilingual interface (Hindi, Bengali, Arabic, Vietnamese, Portuguese, Turkish, Japanese) with English-only evaluation.
3. Phase 3: Multilingual evaluation for select languages with validated assessment frameworks.

### 17.4 Teacher Dashboard

**Prompt implications:**
- New `A-TEACH-ADA` agent for teacher-specific operations.
- New prompt templates for: student progress summary generation, class performance analysis, assignment creation, individual student report generation.
- Teacher prompts require different tone (professional, data-focused) and different output formats (tables, charts, downloadable reports).

### 17.5 Conversation Mode

**Architecture for conversational assessment:**
- The existing CQA agent is extended for open-ended conversation.
- New prompt templates for: dynamic follow-up question generation, turn management, context maintenance across longer conversations.
- Evaluation becomes continuous rather than batch — scores are updated incrementally.
- New memory structures: conversation context, topic tracking, question-answer coherence across turns.

### 17.6 Future Assessment Types

**Extensibility model:**
- New assessment types (TOEFL, PTE, Cambridge, Duolingo) are added as new scoring criteria sets that map to existing dimension scores.
- The band estimation methodology already supports multiple scoring frameworks through its configurable weighting system.
- New assessment types require: (1) a scoring criteria definition, (2) a mapping from existing dimensions to new criteria, (3) a calibration dataset.

**Potential additions:**
- TOEFL iBT Speaking: Score mapping to 0-30 scale.
- PTE Academic Speaking: Score mapping to 10-90 scale.
- Cambridge English: Score mapping to Cambridge English Scale.
- Duolingo English Test: Score mapping to 10-160 scale.
- Custom corporate assessments: Client-specific scoring frameworks.

---

## 18. Final Review

### 18.1 Self-Evaluation of the Prompt Engineering Guide

**Strengths:**
1. **Comprehensive coverage**: All 17 requested sections are fully addressed with production-level detail.
2. **Clear hierarchy**: The tiered prompt architecture (Global → Shared → Agent → Task → Sub-task) provides clear separation of concerns.
3. **Defense in depth**: Multiple validation layers (input, schema, semantic, consistency) combined with retry, repair, and escalation paths ensure robustness.
4. **Determinism focus**: Temperature=0 for scoring, strict schema validation, and grounding requirements minimize output variance.
5. **Privacy and safety by design**: Guardrails at every layer, PII protection, and safety rules built into the instruction hierarchy.
6. **Measurability**: Every claim about prompt performance is tied to a specific metric with a target value.
7. **Extensibility**: The architecture explicitly supports adding agents, dimensions, languages, and assessment types without modification.

**Weaknesses:**
1. **Complexity**: The multi-layered prompt architecture with 9+ agents, 25+ task prompts, and 5 shared prompts creates a complex dependency graph. Managing interactions between prompts requires rigorous coordination.
2. **Tooling dependency**: The prompt management system relies on tooling (version registry CI/CD, monitoring dashboard, test automation) that is specified but not yet built. Without this tooling, manual management will be error-prone.
3. **Model dependency**: While the architecture is designed to be model-agnostic, specific behaviors (temperature=0 determinism, JSON output reliability, instruction following) vary across models and may require model-specific prompt tuning.
4. **Cold start**: The golden response datasets and benchmark datasets are specified but do not yet exist. Initial prompt quality will depend on manual curation efforts.
5. **Latency overhead**: The validation, retry, and repair layers add latency. In practice, some optimizations may be needed for the P95 <30s end-to-end target.
6. **Language not assessed**: The document does not address prompt engineering for the specific LLM(s) that will be used. While the document correctly avoids vendor/model selection, the actual prompt implementation will require model-specific calibration.

### 18.2 Missing Areas

1. **Cost optimization strategy**: No section on token cost management, prompt compression techniques, or caching strategies for repeated prompts.
2. **Model-specific prompt calibration**: No guidance on how prompts should be adapted for different LLMs (different models have different instruction-following behaviors).
3. **Prompt compression techniques**: No guidance on how to reduce prompt size while preserving effectiveness (e.g., instruction deduplication, abbreviated examples).
4. **Few-shot example selection strategy**: No methodology for selecting which few-shot examples to include in prompts for maximum effectiveness.
5. **Error message localization**: No strategy for localizing error messages and prompts for multi-language support.
6. **Disaster recovery for prompts**: No specific runbook for prompt system failures (corrupted prompt registry, mass deployment failure, etc.).
7. **Prompt security audit procedures**: No specific procedures for periodic security auditing of prompts against injection techniques.

### 18.3 Suggested Improvements

1. **Add a Cost Optimization section** covering token budget enforcement, prompt caching strategies, and tiered inference (cheaper model for simple tasks, expensive model for complex tasks).
2. **Create a Model Adaptation Guide** as a companion document that specifies how prompts should be adapted for different LLM families.
3. **Implement prompt compression guidelines** to reduce token consumption for common prompt patterns.
4. **Develop a few-shot example selection framework** based on input similarity, coverage, and diversity criteria.
5. **Add internationalization guidelines** for prompt templates and error messages.
6. **Create disaster recovery runbooks** for prompt system failures.
7. **Add a security audit schedule** with specific test cases for prompt injection scenarios.

### 18.4 Maturity Score: 7.5/10

**Rationale:**
- **Design maturity (8/10)**: The architecture is well-designed and comprehensive. The tiered structure, validation layers, and safety mechanisms are production-grade. Minor gaps exist in few-shot strategy and compression optimization.
- **Documentation maturity (8/10)**: All sections are thoroughly documented with specific details. Templates, schemas, and procedures are actionable. Some areas (disaster recovery, localization) need expansion.
- **Operational maturity (6/10)**: The testing strategy, monitoring, and maintenance procedures are well-defined but untested. The tooling infrastructure (registry, CI/CD, dashboards) is specified but not built. Operational readiness depends on implementation quality.
- **Safety maturity (9/10)**: Guardrails are comprehensive and layered. Privacy, injection resistance, and abuse detection are well-addressed. Safety rules are integrated at the highest level of the instruction hierarchy.

**What is needed to reach 9/10:**
1. Build and validate the prompt management tooling (registry, CI/CD).
2. Create and populate all benchmark datasets (Eval-Gold-100, etc.).
3. Conduct model-specific calibration testing with the chosen LLM(s).
4. Complete disaster recovery runbooks.
5. Conduct red-team security testing against all guardrails.
6. Validate the architecture with a production pilot (100+ real users).
7. Complete a cost analysis and optimize prompt token budgets.

### 18.5 Pre-Implementation Checklist

Before implementation begins, the following must be completed:

| # | Item | Owner | Priority |
|---|------|-------|----------|
| 1 | **Finalize prompt management tooling spec** (registry, CI/CD, monitoring) | Prompt Engineering Lead | P0 |
| 2 | **Build benchmark datasets** (Eval-Gold-100, Feedback-Q50, Conv-Flow-30) | QA Team + Prompt Engineering | P0 |
| 3 | **Create golden responses** (10 per dimension, 10 feedback, 10 conversations) | Prompt Engineering + Domain Experts | P0 |
| 4 | **Conduct model selection and calibration** (determine which LLM to use) | AI Team Lead | P0 |
| 5 | **Build input/output validation library** (schema validators for all prompt types) | Engineering | P0 |
| 6 | **Implement guardrail detection** (pattern matchers, classifiers for safety checks) | Engineering | P0 |
| 7 | **Conduct red-team security testing** (injection, jailbreak, PII leakage tests) | Security Team | P0 |
| 8 | **Complete disaster recovery runbooks** (prompt registry failure, mass deployment failure) | Prompt Engineering + Ops | P1 |
| 9 | **Draft Model Adaptation Guide** (how prompts change for different LLMs) | Prompt Engineering | P1 |
| 10 | **Build monitoring dashboards** (latency, quality metrics, drift detection) | Engineering + Ops | P1 |
| 11 | **Validate end-to-end latency** with the complete pipeline (model + validation + retry) | Engineering | P1 |
| 12 | **Complete cost analysis** (token usage per evaluation, projected monthly costs) | Product + Engineering | P1 |
| 13 | **Review legal disclaimers** (AI score estimates, privacy policy, terms of service) | Legal | P1 |
| 14 | **Create intake form for new prompt requests** (for post-MVP prompt additions) | Prompt Engineering | P2 |
| 15 | **Develop prompt engineer training materials** (onboarding new team members) | Prompt Engineering Lead | P2 |

---

*End of Document*

**Document Version History:**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | June 27, 2026 | Principal Prompt Engineer | Initial creation of Prompt Engineering Guide |
