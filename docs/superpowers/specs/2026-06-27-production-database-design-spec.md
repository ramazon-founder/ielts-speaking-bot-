# Production Database Design Specification
## AI-Powered IELTS Speaking Evaluation — Telegram Bot

**Version:** 1.0
**Status:** Draft — Pre-Development
**Author:** Distinguished Database Architect
**Date:** June 27, 2026
**Classification:** Internal — Confidential

---

## Table of Contents

1. [Database Design Philosophy](#1-database-design-philosophy)
2. [Domain Model](#2-domain-model)
3. [Entity Catalog](#3-entity-catalog)
4. [Attribute Specification](#4-attribute-specification)
5. [Relationship Design](#5-relationship-design)
6. [Database Constraints](#6-database-constraints)
7. [Index Strategy](#7-index-strategy)
8. [Transaction Design](#8-transaction-design)
9. [Partitioning Strategy](#9-partitioning-strategy)
10. [Data Lifecycle](#10-data-lifecycle)
11. [Audit Design](#11-audit-design)
12. [Security Model](#12-security-model)
13. [Analytics Model](#13-analytics-model)
14. [AI Data Model](#14-ai-data-model)
15. [Telegram Data Model](#15-telegram-data-model)
16. [Subscription & Billing Model](#16-subscription--billing-model)
17. [Administration Model](#17-administration-model)
18. [Performance Strategy](#18-performance-strategy)
19. [Backup & Recovery](#19-backup--recovery)
20. [Scalability Strategy](#20-scalability-strategy)
21. [Migration Strategy](#21-migration-strategy)
22. [Data Quality](#22-data-quality)
23. [Risks](#23-risks)
24. [Future Expansion](#24-future-expansion)
25. [Final Database Review](#25-final-database-review)

---

## 1. Database Design Philosophy

### 1.1 Normalization Strategy

The database follows a **hybrid normalization approach** — third normal form (3NF) for transactional/operational data and selective denormalization for read-optimized and analytical data.

**Operational schemas (3NF):**
- User profiles, subscriptions, sessions, evaluations, questions, and administrative data are normalized to 3NF.
- This ensures data integrity, minimizes update anomalies, and supports complex transactional workloads.
- Normalization is the default. Denormalization requires documented justification with measured performance evidence.

**Exceptions to 3NF:**
- Transient state data (session state, processing job state) uses denormalized structures because update patterns are append-heavy and consistency requirements are bounded by short TTLs.
- Analytics aggregates use purpose-built materialized views (not normalized base tables) because query patterns are fundamentally different from transactional access.
- Evaluation result payloads use document-style storage (JSONB equivalent) within relational tables because individual evaluations are write-once, read-rarely, and schema-flexible.

### 1.2 Denormalization Philosophy

Denormalization is applied only when:
1. The query performance improvement is measurable (>5x latency reduction).
2. The denormalized field is update-rare or append-only.
3. A documented consistency management strategy exists (application-level or trigger-based).
4. The denormalization does not cascade — a change in one denormalized field should not require updates across multiple tables.

**Approved denormalization patterns:**
- Pre-joined user dimensions on evaluation records (user_name, user_tier) for progress queries.
- Pre-computed score aggregates on user records (last_band_score, evaluation_count).
- Cached tier information on subscription records (tier_name, max_evaluations_per_day).

### 1.3 Consistency Model

The system uses a **tunable consistency model** with different guarantees for different data types:

| Data Type | Consistency Model | Rationale |
|-----------|------------------|-----------|
| User profiles | Strong (linearizable) | Profile changes must be immediately visible |
| Subscriptions | Strong (linearizable) | Tier changes affect rate limiting — inconsistency means revenue loss or abuse |
| Evaluation results | Eventual (within 1 second) | Write-once data — no concurrent updates |
| Session state | Read-committed | Transient state — staleness is bounded by TTL |
| Analytics | Eventual (within 5 minutes) | Reporting does not require real-time accuracy |
| Audit logs | Strong (sequential) | Audit trail must be immutable and ordered |

**Conflict resolution:**
- Last-writer-wins (LWW) for user profile fields.
- First-writer-wins for evaluation records (write-once semantics).
- Application-level merge for subscription state (explicit state machine).

### 1.4 Scalability Philosophy

**Horizontal-first:** The database design assumes that no single node can handle the full workload at scale. Every entity is designed with horizontal partitioning in mind from day one.

**Read-write separation:** Write-optimized primary stores are separated from read-optimized replicas and analytics stores. The write path is minimal — only essential data is written transactionally. Derived data is computed asynchronously.

**Data gravity awareness:** Entities that are frequently accessed together are co-located (same partition key, same node). This minimizes cross-node queries and reduces latency.

**Capacity budgeting:** Each entity has a documented expected growth rate (see Entity Catalog). When any entity reaches 70% of its allocated capacity, scaling is triggered automatically.

### 1.5 Maintainability Principles

1. **Schema as documentation**: Every table, column, index, and constraint has a documented purpose. Database comments are mandatory.
2. **Migration-forward**: All schema changes are forward-only. Backward compatibility is maintained for three versions.
3. **No magic numbers**: All configuration values (rate limits, TTLs, thresholds) are stored in configuration tables, not hardcoded in application code.
4. **Observable queries**: Every query pattern is documented with its expected frequency, execution time, and index usage.
5. **Automated enforcement**: Data quality rules are enforced in the database layer (constraints, triggers, checks), not solely in application code.

---

## 2. Domain Model

### 2.1 Domain Catalog

The system comprises **nine business domains**, each owning specific entities and data responsibilities.

| Domain | Purpose | Primary Entities | Owner |
|--------|---------|-----------------|-------|
| **User Domain** | Manages user identity, profiles, preferences | User, UserPreference, UserDevice | Product |
| **Telegram Domain** | Manages Telegram-specific interaction state | TelegramSession, BotState, ConversationHistory | Engineering |
| **Evaluation Domain** | Core evaluation pipeline and results | EvaluationSession, DimensionScore, Transcript, VoiceSubmission | AI/ML |
| **Feedback Domain** | Feedback generation and exercise management | FeedbackReport, ExerciseRecommendation, ExerciseAttempt | Product |
| **Assessment Domain** | Question bank and assessment content | Question, QuestionCategory, CueCard | Content |
| **Subscription Domain** | Billing, tiers, usage tracking | SubscriptionPlan, UserSubscription, PaymentTransaction, UsageQuota | Finance |
| **Administration Domain** | Admin users, roles, configuration, moderation | AdminUser, AdminRole, FeatureFlag, SystemConfig | Operations |
| **Analytics Domain** | Aggregated metrics and reporting | DailyMetric, DimensionTrend, UserCohort | Data |
| **Audit Domain** | Immutable audit trail | AuditLog, AdminAction, DataAccessLog | Security |

### 2.2 Domain Relationships

```
User Domain ───────→ Telegram Domain (one-to-one per user)
User Domain ───────→ Subscription Domain (one-to-many over time)
User Domain ───────→ Evaluation Domain (one-to-many)
User Domain ───────→ Feedback Domain (one-to-many)
User Domain ───────→ Administration Domain (optional, admin users)

Evaluation Domain ──→ Assessment Domain (many-to-one, questions used)
Evaluation Domain ──→ Feedback Domain (one-to-one per evaluation)
Evaluation Domain ──→ Analytics Domain (feeds aggregates)

Administration Domain → All other domains (cross-cutting visibility)

Audit Domain ───────→ All other domains (cross-cutting logging)
```

### 2.3 Domain Ownership

Each domain has a designated **Data Owner** responsible for:
- Data quality and integrity
- Access control decisions
- Retention policy enforcement
- Schema change approval

Domains are logical boundaries, not physical database boundaries. Multiple domains may coexist in the same database instance, but cross-domain queries are discouraged for performance isolation.

### 2.4 Domain Lifecycle

- **User, Telegram, Subscription, Administration**: Long-lived entities. Data persists until user deletion.
- **Evaluation, Feedback**: Medium-lived (2-year retention). Data persists for trend analysis and model retraining.
- **Assessment**: Effectively permanent. Questions may be deprecated but not deleted.
- **Analytics, Audit**: Rolling retention (see Section 10). Old data is archived or purged.

---

## 3. Entity Catalog

### 3.1 Entity Master List

This section lists every entity required by the system. For brevity, entities are grouped by domain. Detailed specifications follow in Sections 4 and 5.

| # | Entity Name | Domain | Primary Identifier | Business Key | Expected Growth (Year 1) |
|---|-------------|--------|-------------------|-------------|--------------------------|
| USR-01 | User | User | `user_id` (UUID) | `telegram_user_id` (unique) | 30,000 |
| USR-02 | UserPreference | User | `user_id` (PK, FK) | `user_id` | 30,000 |
| USR-03 | UserDevice | User | `device_id` (UUID) | `user_id` + `telegram_chat_id` | 35,000 |
| USR-04 | UserConsent | User | `consent_id` (UUID) | `user_id` + `consent_type` | 60,000 |
| TEL-01 | TelegramSession | Telegram | `session_id` (UUID) | `telegram_chat_id` | 500,000 |
| TEL-02 | BotState | Telegram | `state_id` (UUID) | `telegram_chat_id` (1 per active session) | 10,000 (concurrent) |
| TEL-03 | ConversationTurn | Telegram | `turn_id` (UUID) | `session_id` + `turn_number` | 5,000,000 |
| TEL-04 | Notification | Telegram | `notification_id` (UUID) | `user_id` + `created_at` | 1,000,000 |
| EVL-01 | EvaluationSession | Evaluation | `evaluation_id` (UUID) | `user_id` + `started_at` | 500,000 |
| EVL-02 | VoiceSubmission | Evaluation | `submission_id` (UUID) | `evaluation_id` + `question_number` | 2,000,000 |
| EVL-03 | TranscriptSegment | Evaluation | `segment_id` (UUID) | `submission_id` + `sequence` | 100,000,000 |
| EVL-04 | DimensionScore | Evaluation | `score_id` (UUID) | `evaluation_id` + `dimension` | 3,000,000 |
| EVL-05 | AudioFileReference | Evaluation | `audio_id` (UUID) | `submission_id` | 2,000,000 |
| EVL-06 | ProcessingJob | Evaluation | `job_id` (UUID) | `evaluation_id` + `service_name` | 12,000,000 |
| FDB-01 | FeedbackReport | Feedback | `feedback_id` (UUID) | `evaluation_id` (1:1) | 500,000 |
| FDB-02 | ExerciseRecommendation | Feedback | `exercise_id` (UUID) | `feedback_id` + `focus_area` | 1,500,000 |
| FDB-03 | ExerciseAttempt | Feedback | `attempt_id` (UUID) | `user_id` + `exercise_id` | 1,000,000 |
| ASM-01 | Question | Assessment | `question_id` (UUID) | Business key: `part` + `category` + `difficulty` + `sequence` | 500+ |
| ASM-02 | QuestionCategory | Assessment | `category_id` (UUID) | `category_name` (unique) | 15 |
| ASM-03 | CueCard | Assessment | `cue_card_id` (UUID) | `question_id` (1:1 for Part 2) | 200 |
| ASM-04 | QuestionUsage | Assessment | `usage_id` (UUID) | `question_id` + `user_id` + `used_at` | 2,000,000 |
| SUB-01 | SubscriptionPlan | Subscription | `plan_id` (UUID) | `plan_name` (unique) | 5 |
| SUB-02 | UserSubscription | Subscription | `subscription_id` (UUID) | `user_id` (1 active per user) | 35,000 |
| SUB-03 | PaymentTransaction | Subscription | `transaction_id` (UUID) | `user_subscription_id` + `billing_period` | 350,000 |
| SUB-04 | UsageQuota | Subscription | `quota_id` (UUID) | `user_id` + `quota_period_start` | 1,000,000 |
| SUB-05 | Invoice | Subscription | `invoice_id` (UUID) | `user_subscription_id` + `period_start` | 350,000 |
| ADM-01 | AdminUser | Administration | `admin_id` (UUID) | `admin_username` (unique) | 20 |
| ADM-02 | AdminRole | Administration | `role_id` (UUID) | `role_name` (unique) | 10 |
| ADM-03 | AdminPermission | Administration | `permission_id` (UUID) | `role_id` + `resource_pattern` | 100 |
| ADM-04 | FeatureFlag | Administration | `flag_id` (UUID) | `flag_name` (unique) | 50 |
| ADM-05 | SystemConfig | Administration | `config_id` (UUID) | `config_key` (unique) | 200 |
| ADM-06 | Announcement | Administration | `announcement_id` (UUID) | `created_at` | 500 |
| ADM-07 | ModerationAction | Administration | `action_id` (UUID) | `target_user_id` + `actioned_at` | 1,000 |
| ANL-01 | DailyMetric | Analytics | `metric_id` (UUID) | `metric_date` + `metric_name` | 10,000 |
| ANL-02 | DimensionTrend | Analytics | `trend_id` (UUID) | `user_id` + `dimension` + `trend_date` | 5,000,000 |
| ANL-03 | UserCohort | Analytics | `cohort_id` (UUID) | `cohort_date` + `cohort_size` | 365 |
| AUD-01 | AuditLog | Audit | `audit_id` (UUID) | `entity_type` + `entity_id` + `timestamp` | 10,000,000 |
| AUD-02 | AdminActionLog | Audit | `action_log_id` (UUID) | `admin_id` + `timestamp` | 100,000 |
| AUD-03 | DataAccessLog | Audit | `access_log_id` (UUID) | `actor_type` + `actor_id` + `timestamp` | 50,000,000 |

### 3.2 Entity Sensitivity Classification

Every entity is classified by data sensitivity, which determines encryption, access control, and retention requirements.

| Classification | Color | Examples | Encryption | Retention |
|---------------|-------|----------|------------|-----------|
| **Public** | Green | Question content, category names, plan names | None | Permanent |
| **Internal** | Yellow | Feature flags, system config, admin roles | At rest | Permanent |
| **Confidential** | Orange | Evaluation scores, progress trends, feedback | At rest | 2 years |
| **Sensitive** | Red | Audio files, transcripts, user preferences | At rest + field-level PII | Per consent |
| **Restricted** | Purple | PII (telegram ID mapping, payment info, consent records) | At rest + field-level encryption | Per regulation |

---

## 4. Attribute Specification

### 4.1 Common Patterns

All entities share the following common attributes unless explicitly noted:

| Attribute | Type | Required | Default | Notes |
|-----------|------|----------|---------|-------|
| `created_at` | Timestamp | Yes | `NOW()` | Immutable after creation |
| `updated_at` | Timestamp | Yes | `NOW()` | Updated on every mutation |
| `version` | Integer | Yes | `1` | Optimistic locking counter |

### 4.2 User Domain Attributes

**User (USR-01)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `user_id` | UUID (PK) | Yes | Auto-generated | Primary identifier |
| `telegram_user_id` | BigInt | Yes | Positive integer, unique | Telegram's user ID |
| `telegram_username` | String(255) | No | Nullable | Telegram @username |
| `first_name` | String(255) | Yes | Non-empty | User's first name from Telegram |
| `language_preference` | String(10) | Yes | ISO 639-1 | Default: `en` |
| `onboarding_goal` | String(50) | No | Enum: `ielts`, `general`, `work`, `study` | From onboarding |
| `onboarding_frequency` | String(50) | No | Enum: `daily`, `weekly`, `rarely`, `never` | From onboarding |
| `onboarding_self_level` | String(50) | No | Enum: `beginner`, `intermediate`, `advanced`, `unsure` | From onboarding |
| `account_status` | String(50) | Yes | Enum: `active`, `suspended`, `deleted` | Default: `active` |
| `estimated_cefr_level` | String(10) | No | Nullable, updated by evaluation engine | Inferred from evaluations |
| `last_evaluation_at` | Timestamp | No | Nullable | Updated on evaluation end |
| `evaluation_count` | Integer | Yes | Non-negative | Running total, default 0 |
| `deleted_at` | Timestamp | No | Nullable | Soft delete timestamp |

**UserPreference (USR-02)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `user_id` | UUID (PK, FK) | Yes | References User | 1:1 with User |
| `preferred_difficulty` | String(20) | No | Enum: `beginner`, `intermediate`, `advanced` | Default: `intermediate` |
| `focus_dimensions` | String[](100) | No | JSON array of dimension names | Default: `[]` |
| `notification_enabled` | Boolean | Yes | True/false | Default: `true` |
| `daily_reminder_time` | Time | No | Nullable | Local time for daily reminder |
| `audio_quality_threshold` | Float | No | 0.0-1.0 | Default: `0.5` |

**UserConsent (USR-04)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `consent_id` | UUID (PK) | Yes | Auto-generated | |
| `user_id` | UUID (FK) | Yes | References User | |
| `consent_type` | String(50) | Yes | Enum: `data_processing`, `voice_retention`, `marketing`, `research` | |
| `consent_granted` | Boolean | Yes | True/false | |
| `consent_version` | String(20) | Yes | Non-empty | Version of consent document |
| `granted_at` | Timestamp | Yes | `NOW()` | |
| `revoked_at` | Timestamp | No | Nullable | If consent is withdrawn |

### 4.3 Evaluation Domain Attributes

**EvaluationSession (EVL-01)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `evaluation_id` | UUID (PK) | Yes | Auto-generated | |
| `user_id` | UUID (FK) | Yes | References User | |
| `mode` | String(20) | Yes | Enum: `quick`, `full`, `focused` | |
| `focused_dimension` | String(20) | No | Nullable, required if mode=focused | |
| `status` | String(20) | Yes | Enum: `started`, `in_progress`, `completed`, `abandoned`, `failed` | State machine |
| `started_at` | Timestamp | Yes | `NOW()` | |
| `completed_at` | Timestamp | No | Nullable | |
| `band_score` | Float | No | 0.0-9.0 step 0.5 | Populated on completion |
| `band_score_confidence` | Float | No | 0.0-1.0 | |
| `cefr_level` | String(10) | No | Enum: A1-C2 | |
| `total_speech_duration_seconds` | Float | No | 0.0-900.0 | |
| `total_word_count` | Integer | No | Non-negative | |
| `abandon_reason` | String(100) | No | Nullable | If status=abandoned |
| `processing_latency_ms` | Integer | No | Non-negative | End-to-end processing time |

**VoiceSubmission (EVL-02)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `submission_id` | UUID (PK) | Yes | Auto-generated | |
| `evaluation_id` | UUID (FK) | Yes | References EvaluationSession | |
| `question_number` | Integer | Yes | 1-15 | Position in evaluation flow |
| `ielts_part` | Integer | Yes | 1, 2, or 3 | |
| `duration_seconds` | Float | Yes | 2.0-300.0 | Validated duration |
| `audio_quality_score` | Float | No | 0.0-1.0 | From quality check |
| `language_detected` | String(10) | Yes | ISO 639-1 | Default: `en` |
| `asr_confidence` | Float | No | 0.0-1.0 | |
| `word_count` | Integer | No | Non-negative | |
| `is_scripted` | Boolean | No | True/false | Anti-cheating flag |
| `processing_status` | String(20) | Yes | Enum: `pending`, `processing`, `completed`, `failed` | |

**TranscriptSegment (EVL-03)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `segment_id` | UUID (PK) | Yes | Auto-generated | |
| `submission_id` | UUID (FK) | Yes | References VoiceSubmission | |
| `sequence` | Integer | Yes | >= 1 | Word position |
| `word` | String(255) | Yes | Non-empty | Transcribed word |
| `start_time_ms` | Integer | Yes | >= 0 | Offset in audio |
| `end_time_ms` | Integer | Yes | > start_time_ms | |
| `confidence` | Float | Yes | 0.0-1.0 | ASR confidence for this word |
| `is_filler` | Boolean | Yes | True/false | Default: false |

**DimensionScore (EVL-04)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `score_id` | UUID (PK) | Yes | Auto-generated | |
| `evaluation_id` | UUID (FK) | Yes | References EvaluationSession | |
| `dimension` | String(20) | Yes | Enum: `pronunciation`, `fluency`, `grammar`, `vocabulary`, `coherence`, `confidence_delivery` | |
| `score` | Float | Yes | 0.0-9.0 | |
| `confidence` | Float | Yes | 0.0-1.0 | |
| `evidence_summary` | Text | No | Max 2000 chars | Concise evidence description |
| `strongest_aspect` | String(500) | No | Max 500 chars | |
| `weakest_aspect` | String(500) | No | Max 500 chars | |

**AudioFileReference (EVL-05)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `audio_id` | UUID (PK) | Yes | Auto-generated | |
| `submission_id` | UUID (FK) | Yes | References VoiceSubmission | |
| `storage_url` | String(1024) | Yes | Valid URL | Object storage path |
| `original_format` | String(20) | Yes | Enum: `ogg`, `opus`, `mp3`, `wav` | |
| `converted_format` | String(20) | Yes | `wav` | Always converted to WAV |
| `file_size_bytes` | BigInt | Yes | > 0 | |
| `storage_class` | String(20) | Yes | Enum: `hot`, `warm`, `cold` | Default: `hot` |
| `ttl_seconds` | Integer | Yes | > 0 | Auto-deletion TTL |

**ProcessingJob (EVL-06)**
| Attribute | Type | Required | Validation | Notes |
|-----------|------|----------|------------|-------|
| `job_id` | UUID (PK) | Yes | Auto-generated | |
| `evaluation_id` | UUID (FK) | Yes | References EvaluationSession | |
| `service_name` | String(50) | Yes | Enum: `asr`, `pronunciation`, `fluency`, `grammar`, `vocabulary`, `coherence`, `confidence`, `band_calculation`, `feedback` | |
| `status` | String(20) | Yes | Enum: `queued`, `processing`, `completed`, `failed`, `retrying` | |
| `started_at` | Timestamp | No | Nullable | |
| `completed_at` | Timestamp | No | Nullable | |
| `retry_count` | Integer | Yes | 0-3 | Max 3 retries |
| `error_message` | Text | No | Nullable | Failure reason |
| `latency_ms` | Integer | No | Nullable | Service processing time |

### 4.4 Derived and Computed Fields

| Entity | Field | Computation | Refresh |
|--------|-------|-------------|---------|
| User | `evaluation_count` | `COUNT(evaluation_id) WHERE status=completed` | On evaluation completion |
| User | `estimated_cefr_level` | Latest completed evaluation's CEFR | On evaluation completion |
| UserPreference | (none) | — | — |
| EvaluationSession | `total_speech_duration_seconds` | `SUM(duration_seconds)` from VoiceSubmission | On evaluation completion |
| EvaluationSession | `total_word_count` | `SUM(word_count)` from VoiceSubmission | On evaluation completion |

---

## 5. Relationship Design

### 5.1 One-to-One Relationships

| Entity A | Entity B | Direction | Ownership | Cascade Delete |
|----------|----------|-----------|-----------|---------------|
| User | UserPreference | User → UserPreference | Strong (User owns) | Yes |
| EvaluationSession | FeedbackReport | EvaluationSession → FeedbackReport | Strong (Session owns) | Yes |
| Question (Part 2) | CueCard | Question → CueCard | Strong (Question owns) | Yes |

### 5.2 One-to-Many Relationships

| Entity A (FK Side) | Entity B (PK Side) | Cardinality | Ownership | Delete Behavior |
|-------------------|-------------------|-------------|-----------|----------------|
| User | EvaluationSession | 1:N | User owns | Cascade (soft) |
| User | UserSubscription | 1:N | User owns | Cascade (soft) |
| User | UsageQuota | 1:N | User owns | Cascade |
| User | UserConsent | 1:N | User owns | Cascade |
| User | Notification | 1:N | User owns | Cascade |
| User | ExerciseAttempt | 1:N | User owns | Cascade |
| User | QuestionUsage | 1:N | User owns | Cascade |
| User | TelegramSession | 1:N | Telegram owns | Cascade |
| EvaluationSession | VoiceSubmission | 1:N | Session owns | Cascade |
| EvaluationSession | DimensionScore | 1:N | Session owns | Cascade |
| EvaluationSession | ProcessingJob | 1:N | Session owns | Cascade |
| VoiceSubmission | TranscriptSegment | 1:N | Submission owns | Cascade |
| VoiceSubmission | AudioFileReference | 1:N | Submission owns | Restrict (keep audio ref) |
| FeedbackReport | ExerciseRecommendation | 1:N | Report owns | Cascade |
| SubscriptionPlan | UserSubscription | 1:N | Plan has many | Restrict |
| Question | QuestionUsage | 1:N | Question has many | Restrict |
| Question | QuestionCategory | N:1 | Category has many | Restrict |
| AdminUser | AdminActionLog | 1:N | Admin owns | Cascade (soft) |

### 5.3 Many-to-Many Relationships

| Entity A | Entity B | Junction Entity | Attributes on Junction | Notes |
|----------|----------|----------------|----------------------|-------|
| AdminUser | AdminRole | AdminUserRole (ADM-07) | `assigned_at`, `assigned_by` | Junction for M:M |
| EvaluationDomain entities | AuditDomain | (AuditLog directly references by entity_id + entity_type) | — | Polymorphic audit |

### 5.4 Composition Rules

1. **Strong composition** (cascade delete): The child entity cannot exist without its parent. Used for all evaluation data (sessions own submissions own segments).
2. **Weak aggregation** (restrict delete): The child can exist independently. Used for questions and categories.
3. **Soft reference** (nullable FK): The reference is advisory. Used for optional linkages.

### 5.5 Cascade and Delete Behavior

**Soft delete pattern:**
- `User` uses soft delete (sets `deleted_at`, `account_status = 'deleted'`).
- Anonymization: On soft delete, PII fields (telegram_user_id, first_name) are anonymized but statistical data (scores, dimensions) are preserved for model training.
- Children (evaluations, feedback) are NOT cascade-deleted — they are retained for audit and research purposes, but FK references become dangling (acceptable because evaluation data is useful without active user context).

**Hard delete pattern:**
- `TranscriptSegment` uses hard delete when audio TTL expires and segment is no longer needed.
- `ProcessingJob` uses hard delete after 90 days.
- `ConversationTurn` uses hard delete after session TTL.

---

## 6. Database Constraints

### 6.1 Primary Keys

All primary keys use UUID v4 for the following reasons:
- **Global uniqueness**: Enables sharding without key collision across shards.
- **No sequential guessing**: Prevents information leakage about entity count.
- **Client-side generation**: Reduces database round-trips for ID generation.
- **Merge-friendly**: Enables offline or multi-region generation without conflict.

**Exception:** Enum-like entities (QuestionCategory, SubscriptionPlan, AdminRole) use natural keys for readability in code and queries.

### 6.2 Unique Constraints

| Entity | Constraint Fields | Rationale |
|--------|------------------|-----------|
| User | `telegram_user_id` | One Telegram account = one user |
| Question | `part` + `category_id` + `difficulty` + `sequence` | No duplicate questions |
| QuestionCategory | `category_name` | Unique category names |
| SubscriptionPlan | `plan_name` | Unique plan names |
| SubscriptionPlan | `tier_order` | Unique tier ordering |
| AdminUser | `admin_username` | Unique admin login |
| AdminRole | `role_name` | Unique role names |
| FeatureFlag | `flag_name` | Unique flag names |
| SystemConfig | `config_key` | Unique configuration keys |
| UserSubscription | `user_id` WHERE status='active' | Only one active subscription per user |
| UserConsent | `user_id` + `consent_type` | One consent record per type per user |

### 6.3 Business Constraints

| Constraint | Enforcement | Violation Behavior |
|------------|-------------|-------------------|
| Band score must be 0.0-9.0 step 0.5 | CHECK | Reject insert/update |
| Dimension score must be 0.0-9.0 | CHECK | Reject insert/update |
| Confidence must be 0.0-1.0 | CHECK | Reject insert/update |
| Evaluation mode must match focused_dimension: if mode='focused', focused_dimension must not be null | CHECK | Reject insert |
| Question difficulty must be A1-C2 | CHECK (enum) | Reject insert |
| Subscription end_date must be > start_date | CHECK | Reject insert/update |
| Payment amount must be > 0 | CHECK | Reject insert |
| User cannot have two active subscriptions | UNIQUE + partial index | Reject insert |
| Audio file duration must be 2-300 seconds | Application + CHECK | Reject with user guidance |
| Transcript must be plain text, max 10000 chars | Application | Truncate or reject |
| Feature flag rollout percentage must be 0-100 | CHECK | Reject |

### 6.4 Integrity Rules

1. **Referential integrity**: All foreign keys are enforced at the database level. No orphaned references are permitted except for soft-deleted users (intentional design).
2. **State machines**: Entities with status fields follow defined state transition rules enforced by application logic and optionally by database triggers.
3. **Immutable fields**: `created_at`, `evaluation_id`, `user_id` (on evaluation) are immutable after creation.
4. **Write-once semantics**: DimensionScore, TranscriptSegment, and ProcessingJob results are write-once — once inserted, they are never updated.

### 6.5 Validation Rules

All validation is enforced at the database level using CHECK constraints where possible, and at the application level for complex validations (e.g., audio file duration, ASR confidence ranges).

---

## 7. Index Strategy

### 7.1 Index Design Principles

1. **Query-driven**: Every index is justified by a documented query pattern. No speculative indexes.
2. **Composite first**: Single-column indexes are the exception, not the rule. Where queries filter/multiple fields, composite indexes are preferred.
3. **Covering indexes**: Frequently accessed queries should be satisfiable by a covering index (index-only scans).
4. **Write impact awareness**: Every index slows writes. High-write tables (TranscriptSegment, ProcessingJob) have minimal indexes.
5. **Periodic review**: Index usage is reviewed quarterly. Unused indexes are dropped.

### 7.2 Entity Indexes

For each entity, the following index patterns are defined:

**User (USR-01)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `user_id` | Lookup by ID |
| UX-01 | Unique | `telegram_user_id` | Lookup by Telegram ID |
| IX-01 | B-tree | `account_status` | Admin listing by status |
| IX-02 | B-tree | `created_at` | New user reporting |

**EvaluationSession (EVL-01)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `evaluation_id` | Lookup by ID |
| IX-01 | B-tree | `user_id`, `started_at` DESC | User history queries, /progress |
| IX-02 | B-tree | `status`, `started_at` | Admin monitoring of active sessions |
| IX-03 | B-tree | `band_score` | Score distribution analytics |
| IX-04 | B-tree | `started_at` | Time-based analytics, partitioning key |

**VoiceSubmission (EVL-02)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `submission_id` | Lookup by ID |
| IX-01 | B-tree | `evaluation_id`, `question_number` | Submissions for an evaluation |
| IX-02 | B-tree | `processing_status` | Job worker polling |

**TranscriptSegment (EVL-03)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `segment_id` | Lookup by ID |
| IX-01 | B-tree | `submission_id`, `sequence` | Ordered segments for an evaluation |
| *Note:* Minimal indexes due to high write volume (~100M/year). |

**DimensionScore (EVL-04)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `score_id` | Lookup by ID |
| UX-01 | Unique | `evaluation_id`, `dimension` | One score per dimension per evaluation |
| IX-01 | B-tree | `dimension`, `score` | Score distribution per dimension |

**FeedbackReport (FDB-01)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `feedback_id` | Lookup by ID |
| UX-01 | Unique | `evaluation_id` | 1:1 with evaluation |

**Question (ASM-01)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `question_id` | Lookup by ID |
| UX-01 | Unique | `part`, `category_id`, `difficulty`, `sequence` | Prevent duplicates |
| IX-01 | B-tree | `category_id`, `difficulty`, `part` | Question selection by CQA |
| IX-02 | Full-text | `question_text` | Admin content management search |

**UserSubscription (SUB-02)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `subscription_id` | Lookup by ID |
| UX-01 | Unique (partial) | `user_id` WHERE `status` = 'active' | Only one active subscription |
| IX-01 | B-tree | `user_id`, `started_at` DESC | User subscription history |
| IX-02 | B-tree | `end_date` WHERE `status` = 'active' | Expiration processing |

**AuditLog (AUD-01)**
| Index | Type | Columns | Query Pattern |
|-------|------|---------|---------------|
| PK | Primary | `audit_id` | Lookup by ID |
| IX-01 | B-tree | `entity_type`, `entity_id` | Audit trail for specific entity |
| IX-02 | B-tree | `actor_type`, `actor_id` | Actions by specific actor |
| IX-03 | B-tree | `created_at` | Time-range queries |

### 7.3 Search Optimization

**Full-text search is needed for:**
- Questions (admin content management)
- Transcripts (admin review, QA analysis)

**Full-text approach:**
- Question text: Use database-native full-text indexes (tsvector equivalent).
- Transcripts: Full-text search is not indexed due to volume. Admin transcript search uses a separate search index (Elasticsearch-alike) fed from the main database via change data capture.

### 7.4 Sorting Optimization

**Common sort patterns and covering indexes:**
- User progress sorted by `started_at DESC`: Covered by IX-01 on EvaluationSession (`user_id`, `started_at DESC`).
- Leaderboard sorted by `band_score DESC`, `evaluation_count ASC`: Requires composite index on `band_score`, `evaluation_count` (annual analytics query, not OLTP).
- Admin dashboard sorted by `processing_latency_ms DESC`: Covered by IX-03 on EvaluationSession (`status`, `started_at`).

### 7.5 Filtering Optimization

**Common filter patterns:**
- Active users with specific status: Covered by IX-01 on User.
- Evaluations in a date range: Covered by IX-04 on EvaluationSession.
- Pending processing jobs: Covered by IX-02 on ProcessingJob.
- Unread notifications: Covered by IX-01 on Notification.

### 7.6 Write Impact

**High-write tables (minimal indexes):**
- `TranscriptSegment` (100M/year): Only PK + one B-tree index. Write-heavy, append-only.
- `ProcessingJob` (12M/year): Only PK + one B-tree. Write-heavy, TTL-expired.
- `ConversationTurn` (5M/year): Only PK + one B-tree. Write-heavy, session-expired.

**Read-heavy tables (more indexes):**
- `Question` (500 rows): Full coverage. Read-mostly, write-rare.
- `User` (30K rows): Moderate indexes. Read-often, write-infrequent.
- `SubscriptionPlan` (5 rows): Fully indexed. Cacheable.

---

## 8. Transaction Design

### 8.1 Transaction Boundaries

| Operation | Entities Involved | Isolation Level | Duration | Notes |
|-----------|------------------|-----------------|----------|-------|
| User registration | User, UserPreference, UserConsent | Read Committed | <100ms | Single transaction |
| Evaluation completion | EvaluationSession, VoiceSubmission, DimensionScore, AudioFileReference, FeedbackReport | Read Committed | <500ms | Multiple atomic writes |
| Score update | EvaluationSession, DimensionScore, User (evaluation_count) | Read Committed | <200ms | Update aggregates |
| Subscription change | UserSubscription, UsageQuota | Serializable | <200ms | Prevent race conditions |
| Question bank update | Question, QuestionCategory | Read Committed | <500ms | Admin bulk operations |

### 8.2 Atomicity

**All-or-nothing operations:**
- Evaluation completion: All dimension scores must be written atomically. If one dimension fails, the entire evaluation is marked as failed (not partially completed).
- Subscription activation: Subscription record + initial quota record must be written atomically.
- User deletion: Profile anonymization + consent revocation must be atomic.

**Compensating transactions:**
- For long-running operations (evaluation processing), the system uses a saga pattern. Each processing step is independently committed. If a step fails, compensating actions are triggered (e.g., mark evaluation as failed, refund quota usage).

### 8.3 Consistency

**Immediate consistency requirements:**
- User profile updates
- Subscription tier changes
- Rate limit counter updates
- Consent updates

**Eventual consistency tolerance:**
- Evaluation score propagation to analytics
- Progress trend updates
- Cache invalidation for non-critical data

### 8.4 Isolation

**Phantom read prevention:**
- Subscription activation uses `SELECT ... FOR UPDATE` to prevent double-activation.
- Rate limit counter uses atomic increment operations (not read-then-write).
- Quota checks use pessimistic locking during evaluation start.

**Deadlock mitigation:**
- All transactions follow a consistent lock ordering: acquire locks in entity ID order (numeric/alphabetical).
- Transactions that touch multiple entities acquire locks in a predefined sequence (User → Subscription → Evaluation).
- Lock timeout of 5 seconds. Transactions exceeding this are rolled back and retried.

### 8.5 Recovery

**Transaction recovery:**
- Failed transactions are retried up to 3 times with exponential backoff.
- After 3 failures, the operation is abandoned and logged for manual review.
- The message queue system maintains delivery guarantees — unprocessed messages are re-queued.

**Long-running transaction risks:**
- Evaluation processing is NOT a single transaction. Each processing step is independently committed.
- Only the final aggregation (scores + feedback) is transactional.

### 8.6 Retry Philosophy

**Retryable failures:**
- Deadlock victim → retry
- Transient network error → retry
- Timeout → retry
- Serialization failure → retry

**Non-retryable failures:**
- Constraint violation → abandon (reject the operation)
- Data integrity violation → abandon and alert
- Business rule violation → abandon with user-facing error

### 8.7 Concurrency Strategy

**Optimistic locking:**
- Entities with `version` field use optimistic locking (version check on update).
- Used for: User profiles, question bank, feature flags, system config.

**Pessimistic locking:**
- Used for: Subscription activation, rate limit counters, quota checks.
- Short-duration locks (<200ms). Locked rows are the minimum needed.

**Atomic operations:**
- Rate limit counters use atomic increment/decrement (database-native).
- Usage counters use `UPDATE ... SET count = count + 1 WHERE ...` (no read-then-write).

---

## 9. Partitioning Strategy

### 9.1 Horizontal Partitioning

**Entities partitioned by time (range partitioning):**

| Entity | Partition Key | Partition Granularity | Retention | Rationale |
|--------|--------------|----------------------|-----------|-----------|
| EvaluationSession | `started_at` | Monthly | 2 years | Time-based queries, natural purge window |
| VoiceSubmission | `evaluation_id` (co-located) | — | Inherits from session | Co-located with parent |
| TranscriptSegment | `submission_id` (co-located) | — | Inherits from submission | Co-located with parent |
| DimensionScore | `evaluation_id` (co-located) | — | Inherits from session | Co-located with parent |
| AudioFileReference | `submission_id` (co-located) | — | Inherits from submission | Co-located with parent |
| ProcessingJob | `evaluation_id` (co-located) | — | 90 days | TTL cleanup |
| ConversationTurn | `session_id` | Daily | 7 days | Rapid TTL, time-series |
| AuditLog | `created_at` | Monthly | 1 year | Time-based retention |
| DataAccessLog | `created_at` | Daily | 90 days | High volume, rapid TTL |

**Entities partitioned by user (hash partitioning):**

| Entity | Partition Key | Shards | Rationale |
|--------|--------------|--------|-----------|
| User | `user_id` (hash) | 16 (expandable) | Even distribution |
| UserPreference | `user_id` (FK, inherited) | 16 | Co-located with user |
| UserConsent | `user_id` (FK, inherited) | 16 | Co-located with user |
| UserSubscription | `user_id` (FK, inherited) | 16 | Co-located with user |
| Notification | `user_id` (FK, inherited) | 16 | Co-located with user |
| ExerciseAttempt | `user_id` (FK, inherited) | 16 | Co-located with user |
| DimensionTrend | `user_id` (FK, inherited) | 16 | Co-located with user |

### 9.2 Vertical Partitioning

**Entities with vertical separation:**
- `User` profile fields vs. aggregated fields (`evaluation_count`, `last_band_score`): Aggregated fields are stored on the User record for fast access but updated asynchronously.
- `EvaluationSession` metadata vs. full feedback: Detailed feedback is stored in `FeedbackReport` (separate table) to keep `EvaluationSession` lean for progress queries.

**Justification:**
- Vertical separation reduces the width of frequently queried rows.
- It allows different access patterns (hot metadata vs. cold feedback) to have different caching and indexing strategies.

### 9.3 Archive Partitioning

| Entity | Archive Trigger | Archive Destination | Access Pattern |
|--------|----------------|---------------------|----------------|
| EvaluationSession | 6 months since `completed_at` | Warm storage (slower, cheaper) | Admin review only |
| VoiceSubmission | Inherited from session | Warm storage | Rare |
| TranscriptSegment | Inherited from submission | Cold storage (cheapest) | Extremely rare |
| AuditLog | 3 months | Warm storage | Compliance requests |
| DataAccessLog | 30 days | Cold storage | Audit investigations |

### 9.4 Historical Partitioning

Historical data partitioning is achieved by appending new partitions (monthly or daily) and detaching old partitions for archival.

**Partition lifecycle:**
1. **Hot partition** (current month): Active reads and writes. Full indexing.
2. **Warm partition** (1-6 months old): Read-only (except admin). Reduced index set.
3. **Cold partition** (6+ months old): Read-only. Minimal indexes. Compressed storage.
4. **Archived partition** (2+ years old): Detached from main table. Stored in archival storage.

### 9.5 Growth Strategy

| Scale | Users/Month | Evaluations/Month | Storage/Month | Strategy |
|-------|-------------|-------------------|---------------|----------|
| MVP (month 1-3) | 10,000 | 50,000 | ~5 GB | Single instance, monthly partitions |
| Growth (month 4-12) | 30,000 | 300,000 | ~30 GB | Read replicas, partition pruning |
| Scale (year 2) | 100,000 | 1,000,000 | ~100 GB | Sharding by user_id, separate analytics DB |
| Enterprise (year 3+) | 1,000,000 | 10,000,000 | ~1 TB | Multi-region, distributed database |

---

## 10. Data Lifecycle

### 10.1 Entity Lifecycle Matrix

| Entity | Creation | Updates | Archiving | Expiration/Deletion | Retention (Production) | Legal Hold |
|--------|----------|---------|-----------|---------------------|----------------------|------------|
| User | On /start | Profile changes | Never (stays hot) | Soft delete on /delete | Indefinite (anonymized) | GDPR right to deletion |
| UserPreference | With User | User changes preferences | Never | Cascade with User | Same as User | Same as User |
| UserConsent | On consent action | Revocation (revoked_at) | Never | Never (audit trail) | Permanent | Permanent |
| TelegramSession | On session start | State transitions | After session end | 30 min TTL | 30 minutes | N/A |
| BotState | On state change | On every interaction | Never | 30 min TTL | 30 minutes | N/A |
| ConversationTurn | On each message | Never (append-only) | After session | 30 min TTL | 30 minutes | N/A |
| Notification | On trigger | Read status | 30 days | 90 days | 90 days | N/A |
| EvaluationSession | On evaluation start | Status transitions | 6 months | 2 years | 2 years | 7 years (if legal hold) |
| VoiceSubmission | On voice receipt | Processing status | 6 months | 2 years | 2 years | 7 years |
| TranscriptSegment | On ASR complete | Never (write-once) | 6 months | 2 years | 2 years | 7 years |
| DimensionScore | On evaluation complete | Never (write-once) | 6 months | 2 years | 2 years | 7 years |
| AudioFileReference | On audio upload | Never | 24 hours | 90 days or per consent | 90 days | Per legal hold |
| ProcessingJob | On job creation | Status transitions | 90 days | 90 days | 90 days | N/A |
| FeedbackReport | On evaluation complete | Never (write-once) | 6 months | 2 years | 2 years | 7 years |
| ExerciseRecommendation | On feedback generation | Completion tracking | 6 months | 2 years | 2 years | N/A |
| ExerciseAttempt | On user attempt | Never | 6 months | 2 years | 2 years | N/A |
| Question | On admin creation | Content updates | Never (always hot) | Never (deprecated) | Permanent | N/A |
| QuestionUsage | On question use | Never | 6 months | 2 years | 2 years | N/A |
| SubscriptionPlan | On admin creation | Pricing/features | Never | Never | Permanent | N/A |
| UserSubscription | On activation | Status, renewals | 1 year after end | 3 years after end | 3 years | 7 years |
| PaymentTransaction | On payment | Refund status | Never | 7 years | 7 years | 7 years |
| UsageQuota | On period start | Counter updates | After period end | 1 year | 1 year | N/A |
| Invoice | On billing | Payment status | Never | 7 years | 7 years | 7 years |
| AdminUser | On admin creation | Profile changes | Never | On deactivation | Indefinite | N/A |
| AdminActionLog | On admin action | Never (append-only) | 1 year | 7 years | 7 years | 7 years |
| DataAccessLog | On data access | Never (append-only) | 30 days | 90 days | 90 days | 1 year |
| DailyMetric | On metric computation | Never (append-only) | 1 year | 3 years | 3 years | N/A |
| DimensionTrend | On evaluation complete | Never (append-only) | 1 year | 3 years | 3 years | N/A |

### 10.2 Legal Considerations

**GDPR compliance:**
- User deletion must remove or anonymize all PII within 30 days of request.
- Evaluation data (scores, dimensions, trends) is retained in anonymized form for research and model improvement.
- Voice recordings are deleted per consent (default: 90 days).
- User has the right to data export in machine-readable format.

**Right to deletion (practical approach):**
1. Anonymize User record (clear PII fields, retain UUID for referential integrity).
2. Delete audio files immediately (or within 24 hours).
3. Anonymize FeedbackReport (remove personalized content, keep statistical data).
4. Retain DimensionScore and EvaluationSession in anonymized form.
5. Retain AuditLog entries (attributed to anonymized user reference).

---

## 11. Audit Design

### 11.1 Audit Entities

The audit system comprises three entities:

**AuditLog (AUD-01)**
- Captures all data mutations across the system.
- Immutable, append-only.
- Retained for 1 year hot, 7 years cold.

**AdminActionLog (AUD-02)**
- Captures all administrative actions.
- Immutable, append-only.
- Retained for 7 years.

**DataAccessLog (AUD-03)**
- Captures data access events (who accessed what data, when).
- Immutable, append-only.
- Retained for 90 days.

### 11.2 Audit Events

**Data mutation events (AuditLog):**
- `ENTITY_CREATED`: New entity record created.
- `ENTITY_UPDATED`: Existing entity field(s) modified.
- `ENTITY_DELETED`: Entity soft-deleted or hard-deleted.
- `ENTITY_ANONYMIZED`: PII fields cleared (GDPR).

**Administrative events (AdminActionLog):**
- `ADMIN_LOGIN`: Admin authenticated.
- `ADMIN_ACTION`: Admin performed an operation.
- `USER_LOOKUP`: Admin viewed user data.
- `USER_MODERATION`: Admin moderated a user.
- `QUESTION_MODIFIED`: Admin added/edited/removed a question.
- `BROADCAST_SENT`: Admin sent an announcement.
- `CONFIG_CHANGED`: Admin modified system configuration.

**Data access events (DataAccessLog):**
- `USER_DATA_EXPORT`: User exported their data.
- `ANALYTICS_QUERY`: Analytics system queried user data.
- `SYSTEM_PROCESSING`: System accessed data for processing.
- `SUPPORT_VIEW`: Support staff viewed user data.

### 11.3 Audit Retention

| Audit Table | Hot Storage | Warm Storage | Cold Storage | Total Retention |
|-------------|-------------|--------------|--------------|-----------------|
| AuditLog | 30 days | 11 months | 6 years | 7 years |
| AdminActionLog | 90 days | Remaining | — | 7 years |
| DataAccessLog | 30 days | 60 days | — | 90 days |

### 11.4 Immutable History

**Audit immutability is ensured by:**
- Append-only writes: Audit records are never updated or deleted (except by legal purge order).
- Write-once storage: Audit tables have no UPDATE or DELETE privileges for application users.
- Hash chaining (optional): Each audit record can contain a hash of the previous record, creating a tamper-evident chain.
- Periodic verification: Automated jobs verify audit hash chain integrity.

### 11.5 Compliance Logging

**Logged events for compliance:**
- All consent grants and revocations (UserConsent).
- All data deletion requests and executions.
- All data export requests and deliveries.
- All administrative data access.
- All security events (failed auth, rate limit violations).

### 11.6 Administrative Actions

Every admin action is logged with:
- Admin user ID and username.
- Action type and description.
- Target entity type and ID.
- Previous value (for modifications).
- New value (for modifications).
- Timestamp (with microsecond precision).
- IP address and session ID.

---

## 12. Security Model

### 12.1 PII Classification

| PII Category | Fields | Classification | Masking Required? |
|-------------|--------|---------------|-------------------|
| Direct identifier | `telegram_user_id`, `telegram_username` | Restricted | Yes (admin view) |
| Personal attribute | `first_name` | Sensitive | Yes (admin view) |
| Behavioral data | `onboarding_goal`, `frequency`, `self_level` | Confidential | No |
| Voice recording | Audio file content | Sensitive | N/A (encrypted storage) |
| Transcript | Transcribed speech | Sensitive | No (used for evaluation) |
| Payment info | Payment method, amount | Restricted | Yes (tokenized) |

### 12.2 Sensitive Fields

Fields requiring special handling:

| Entity | Field | Handling |
|--------|-------|----------|
| User | `telegram_user_id` | Encrypted at rest. Not exposed in logs. |
| User | `first_name` | Encrypted at rest. Masked in admin UI (first 2 chars only). |
| AudioFileReference | `storage_url` | Signed URLs with 1-hour expiry. Not stored in logs. |
| PaymentTransaction | `payment_provider_id` | Tokenized reference only. No PAN stored. |

### 12.3 Encryption Requirements

| Layer | Requirement | Implementation |
|-------|-------------|---------------|
| In transit | TLS 1.2+ | All connections |
| At rest (disk) | AES-256 | All database storage |
| At rest (field) | AES-256-GCM | PII fields (telegram_user_id, first_name) |
| Backups | AES-256 | All backup files |
| Encryption keys | Managed KMS | Rotation every 90 days |

### 12.4 Access Boundaries

**Database access by role:**

| Role | Can Read | Can Write | Can Create Schema | Can Delete |
|------|----------|-----------|-------------------|------------|
| Application (read-write) | All operational tables | All operational tables | No | No (soft delete only) |
| Application (read-only) | All operational tables | No | No | No |
| Analytics (read-only) | All except Restricted fields | No | No | No |
| Admin dashboard | All except Restricted fields (masked) | Config, questions, announcements | No | No (soft delete only) |
| DBA (automated) | All (for backup) | No | Yes (migrations only) | Yes (partition cleanup only) |
| DBA (human) | All | All (emergency only) | Yes | Yes (logged) |

### 12.5 Data Masking

**Masking rules for admin UI:**
- `telegram_user_id`: Show last 4 digits only (`*******1234`).
- `first_name`: Show first 2 characters only (`Am***`).
- `telegram_username`: Full username visible (public information).
- Payment method: Show last 4 digits only.
- Audio files: Require explicit admin justification to access.

### 12.6 Administrative Visibility

- Admins can view user data only with a logged justification.
- Every admin data access is logged in DataAccessLog.
- Admins cannot view their own user data (no self-service).
- Bulk data exports by admins require two-person approval.

### 12.7 User Privacy

- Users control their data visibility (via consent).
- Users can export their data at any time.
- Users can delete their data at any time.
- No user data is shared with third parties without explicit consent.
- Anonymized, aggregated data may be used for model training by default (opt-out available).

---

## 13. Analytics Model

### 13.1 Learning Analytics

Entities supporting learner-level analytics:

| Entity | Purpose | Key Metrics | Refresh Frequency |
|--------|---------|-------------|-------------------|
| EvaluationSession | Individual evaluation | Band score, dimension scores, duration | Per evaluation |
| DimensionTrend | Dimension-level progress | Score trajectory, improvement rate | Per evaluation |
| ExerciseAttempt | Exercise completion | Completion rate, accuracy | Per attempt |
| FeedbackReport | Feedback quality | User rating (if collected) | Per evaluation |

**Key queries:**
- User's band score over time (line chart for /progress).
- User's dimension score trend (radar chart comparison).
- User's exercise completion rate (for engagement analysis).

### 13.2 Performance Analytics

Entities supporting performance measurement:

| Entity | Purpose | Key Metrics |
|--------|---------|-------------|
| EvaluationSession | Processing performance | Latency breakdown, success rate |
| ProcessingJob | Service-level performance | Per-service latency, error rate |
| AudioFileReference | Audio quality trends | SNR distribution, rejection rate |

**Key queries:**
- P50/P95/P99 processing latency over time.
- Per-service error rate breakdown.
- Audio quality score distribution.

### 13.3 Business Analytics

Entities supporting business measurement:

| Entity | Purpose | Key Metrics |
|--------|---------|-------------|
| DailyMetric | Aggregate daily KPIs | DAU, MAU, evaluations, completion rate |
| UserCohort | Cohort retention | D1/D7/D30 retention by cohort |
| UserSubscription | Revenue metrics | MRR, conversion rate, churn |
| PaymentTransaction | Revenue tracking | Revenue, refunds, avg transaction |

**Key queries:**
- Daily active users trend.
- Cohort retention curves.
- Monthly recurring revenue.
- Free-to-paid conversion rate.

### 13.4 AI Quality Analytics

Entities supporting AI quality monitoring:

| Entity | Purpose | Key Metrics |
|--------|---------|-------------|
| EvaluationSession + DimensionScore | Score distribution | Score correlation with human raters |
| ProcessingJob | AI service reliability | Error rate by service, retry rate |
| FeedbackReport | User satisfaction | Rating distribution over time |

**Key queries:**
- Score distribution across all users.
- Human vs. AI score correlation (requires external benchmark data).
- Service error rate trends (drift detection).

### 13.5 Teacher Analytics

Entities supporting teacher dashboard (future):

| Entity | Purpose | Key Metrics |
|--------|---------|-------------|
| EvaluationSession (by student group) | Student performance | Avg score, weakest dimension, improvement rate |
| ExerciseAttempt (by assignment) | Assignment completion | Completion rate, score improvement |

### 13.6 Usage Analytics

Entities supporting usage measurement:

| Entity | Purpose | Key Metrics |
|--------|---------|-------------|
| EvaluationSession | Mode distribution | Quick vs. Full vs. Focused usage |
| QuestionUsage | Question popularity | Usage count per question, topic coverage |
| Notification | Engagement | Notification open rate |

### 13.7 Progress Analytics

Entities supporting progress tracking:

| Entity | Purpose | Key Metrics |
|--------|---------|-------------|
| DimensionTrend | Per-dimension growth | Score change over time, rate of improvement |
| EvaluationSession | Evaluation frequency | Sessions per week, time between sessions |

---

## 14. AI Data Model

### 14.1 Evaluation Sessions

The AI evaluation pipeline produces and consumes data across these entities:

```
EvaluationSession (anchor)
    ├── VoiceSubmission (1:N) — audio files per question
    │       ├── TranscriptSegment (1:N) — word-level ASR output
    │       └── AudioFileReference (1:N) — storage metadata
    ├── DimensionScore (1:1 per dimension) — evaluation results
    ├── ProcessingJob (1:N) — pipeline tracking
    └── FeedbackReport (1:1) — generated feedback
            └── ExerciseRecommendation (1:N) — practice exercises
```

### 14.2 Scores Storage

Dimension scores are stored as individual records in `DimensionScore` rather than as a JSON blob on `EvaluationSession`. This provides:
- Ability to index and query individual dimensions.
- Clean separation of concerns (each dimension scored by a different service).
- Support for adding new dimensions without schema changes to EvaluationSession.
- Individual confidence tracking per dimension.

### 14.3 Pronunciation Analysis Data

Pronunciation analysis data is embedded in `DimensionScore` via `evidence_summary` and `weakest_aspect` fields. For detailed phoneme-level analysis:
- Phoneme data is stored as a JSON document in an adjacent `PronunciationDetail` table (EVL-07, optional, future).
- This keeps `DimensionScore` lightweight while allowing deep analysis on demand.

### 14.4 Fluency Analysis Data

Fluency metrics are stored in `DimensionScore.evidence_summary` as structured text:
- Speech rate (WPM)
- Articulation rate
- Pause metrics (count, avg duration, ratio)
- Filler word count
- False start count

For detailed temporal analysis (future), a `FluencyDetail` table stores per-segment fluency metrics.

### 14.5 Grammar Analysis Data

Grammar data stored in `DimensionScore.evidence_summary`:
- Error types and counts
- Complex sentence ratio
- Most frequent error category

### 14.6 Vocabulary Analysis Data

Vocabulary data stored in `DimensionScore.evidence_summary`:
- Type-token ratio
- Lexical sophistication index
- Most overused words
- Advanced vocabulary percentage

### 14.7 Coherence Analysis Data

Coherence data stored in `DimensionScore.evidence_summary`:
- Cohesive device count
- Relevance score
- Logical flow assessment

### 14.8 Confidence Metrics

Confidence and delivery data stored in `DimensionScore` with dimension='confidence_delivery':
- Vocal dynamism score
- Assertiveness score
- Hedge ratio
- Filled pause frequency

### 14.9 Feedback History

`FeedbackReport` stores the complete generated feedback as a structured JSON document:
- Message content (split for Telegram delivery)
- Exercise recommendations
- Follow-up action suggestions

Historical feedback is queried through `EvaluationSession.created_at` and `User.user_id` for progress tracking.

### 14.10 Personalised Exercises

Exercises are stored in `ExerciseRecommendation` with:
- Focus area (dimension)
- Title and instructions
- Difficulty level
- Estimated duration
- Completion tracking via `ExerciseAttempt`

### 14.11 Progress History

Progress history is derived from `DimensionTrend`, which stores per-dimension scores over time:
- One record per user per dimension per evaluation.
- Enables time-series trend queries without scanning the entire EvaluationSession table.
- Materialized from EvaluationSession via batch processing.

---

## 15. Telegram Data Model

### 15.1 Users

Telegram user data is stored in `User` (USR-01):
- `telegram_user_id` (BigInt, unique): Telegram's internal user ID.
- `telegram_username` (String, nullable): @username.
- `first_name` (String): Display name from Telegram profile.

No Telegram authentication tokens are stored. The bot authenticates via the Telegram Bot API token (server-side secret).

### 15.2 Sessions

`TelegramSession` (TEL-01) tracks user interaction sessions:
- Links Telegram chat ID to evaluation sessions.
- Stores session timing and state.
- TTL: 30 minutes of inactivity.
- One user may have multiple concurrent sessions (e.g., multiple chats).

### 15.3 Messages

`ConversationTurn` (TEL-03) records each message in a session:
- Bot messages and user messages.
- Message type (text, voice, command, callback).
- Full content (for evaluation, with TTL-limited retention).
- Turn sequence and timing.

### 15.4 Voice Submissions

Voice messages are processed into `VoiceSubmission` (EVL-02):
- Links Telegram message ID to evaluation question.
- Stores audio quality metrics.
- Tracks processing pipeline status.
- Audio file stored separately in `AudioFileReference` (object storage).

### 15.5 Commands

Bot commands are processed by the Conversation & Questions Agent (CQA) and logged in `ConversationTurn` with `message_type = 'command'`. Command routing is handled by the application layer, not stored in the database.

### 15.6 Bot State

`BotState` (TEL-02) tracks the current state of each user's interaction with the bot:
- Current state in the state machine (e.g., `awaiting_evaluation_mode`, `awaiting_part2_response`, `displaying_results`).
- Current evaluation session ID (if in evaluation).
- Current question index.
- State metadata (JSON).

State is stored in memory (Redis) for fast access, with `BotState` as the persistent backup.

### 15.7 Conversation History

`ConversationTurn` (TEL-03) stores the full conversation history for context-aware interactions:
- Bot sends (prompts, questions, acknowledgments).
- User sends (voice messages, text responses, commands).
- Interaction timing.

Retention: 30 minutes (session-based). After session end, history is summarized and stored with the evaluation for reference.

### 15.8 Notifications

`Notification` (TEL-04) manages outbound notifications:
- Reminder to practice.
- Evaluation complete alerts.
- Subscription expiry warnings.
- Achievement/milestone announcements.

Notifications have status tracking (pending, sent, delivered, read) and delivery channel (Telegram direct message, bot message).

---

## 16. Subscription & Billing Model

### 16.1 Plans

`SubscriptionPlan` (SUB-01) defines available subscription tiers:
| Attribute | Description |
|-----------|-------------|
| `plan_name` | Human-readable name (e.g., "Free", "Pro Monthly", "Pro Annual") |
| `tier_order` | Integer for tier comparison (0=free, 1=basic, 2=pro, etc.) |
| `billing_cycle` | Enum: `monthly`, `annual`, `one_time` |
| `price_cents` | Price in smallest currency unit (cents) |
| `currency` | ISO 4217 currency code |
| `max_evaluations_per_day` | Quota limit |
| `max_evaluations_per_month` | Monthly quota limit |
| `features` | JSON array of feature flags granted by this plan |
| `is_active` | Whether the plan is available for purchase |

Plans are effectively permanent — new versions replace old ones. Old plans are retained for historical subscription records.

### 16.2 Subscriptions

`UserSubscription` (SUB-02) tracks each user's subscription:
| Attribute | Description |
|-----------|-------------|
| `user_id` | References User |
| `plan_id` | References SubscriptionPlan |
| `status` | Enum: `active`, `cancelled`, `expired`, `trial` |
| `start_date` | Subscription start |
| `end_date` | Subscription end (null if indefinite) |
| `trial_end_date` | Trial period end (null if no trial) |
| `auto_renew` | Whether subscription auto-renews |
| `cancelled_at` | When user cancelled (null if active) |
| `cancellation_reason` | Optional user-provided reason |

Constraint: One active subscription per user. A partial unique index on `user_id WHERE status = 'active'` enforces this.

### 16.3 Payments

`PaymentTransaction` (SUB-03) records each payment:
| Attribute | Description |
|-----------|-------------|
| `user_subscription_id` | References UserSubscription |
| `payment_provider` | Provider name (tokenized, not stored directly) |
| `provider_transaction_id` | Provider's transaction ID (tokenized) |
| `amount_cents` | Amount charged |
| `currency` | Currency of charge |
| `status` | Enum: `pending`, `completed`, `failed`, `refunded` |
| `payment_method_type` | Enum: `card`, `wallet`, `upi`, `other` |
| `refunded_amount_cents` | Amount refunded (if applicable) |
| `refund_reason` | Reason for refund |

No sensitive payment data (PAN, CVV) is stored in the database. All payment processing uses tokenization through the payment provider.

### 16.4 Invoices

`Invoice` (SUB-05) tracks billing history:
| Attribute | Description |
|-----------|-------------|
| `user_subscription_id` | References UserSubscription |
| `period_start` | Billing period start |
| `period_end` | Billing period end |
| `amount_cents` | Invoice amount |
| `status` | Enum: `pending`, `paid`, `overdue`, `cancelled`, `refunded` |
| `paid_at` | When payment was received |
| `invoice_url` | URL to downloadable invoice PDF |

### 16.5 Trials

Trial periods are managed through `UserSubscription.trial_end_date`:
- New users are assigned a Free plan by default.
- On first interaction, a trial flag is set with a 7-day trial of the Pro plan.
- Trial conversion tracking is handled via analytics (not subscription entities).

### 16.6 Credits

Credits are managed through `UsageQuota` (SUB-04):
| Attribute | Description |
|-----------|-------------|
| `user_id` | References User |
| `quota_period_start` | Start of quota period |
| `quota_period_end` | End of quota period |
| `evaluations_used` | Count of evaluations in this period |
| `evaluations_limit` | Maximum allowed in this period |
| `bonus_credits` | Extra credits granted (promotions, referrals) |

Quota is reset at the start of each period. Unused quota does not roll over (standard model).

### 16.7 Usage Quotas

Quota enforcement flow:
1. User requests evaluation.
2. Application checks `UsageQuota.evaluations_used < UsageQuota.evaluations_limit`.
3. If within limit: increment `evaluations_used` atomically, proceed.
4. If at limit: reject with upgrade prompt.

Quota increments are atomic (`UPDATE ... SET evaluations_used = evaluations_used + 1 WHERE ...`) to prevent race conditions under concurrent access.

### 16.8 Renewals

Renewals are handled by a scheduled job:
1. Daily, scan `UserSubscription WHERE status = 'active' AND auto_renew = true AND end_date <= NOW() + 3 days`.
2. For each expiring subscription: attempt payment via payment provider.
3. On success: create new `UserSubscription` record, update `UsageQuota`.
4. On failure: send notification, retry daily for 7 days, then expire.

---

## 17. Administration Model

### 17.1 Admins

`AdminUser` (ADM-01) manages administrative accounts:
- Linked to a system user (not a Telegram user — admins use a web interface).
- Supports SSO/OIDC authentication with MFA.
- Admin accounts are separate from bot users.

### 17.2 Roles

`AdminRole` (ADM-02) defines role-based access control:
| Attribute | Description |
|-----------|-------------|
| `role_name` | Unique name (e.g., "super_admin", "content_manager", "support_agent") |
| `description` | Role purpose |
| `is_system_role` | Cannot be deleted if true |

System roles: `super_admin` (full access), `content_manager` (question bank), `support_agent` (user lookup, moderation), `analytics_viewer` (read-only analytics).

### 17.3 Permissions

`AdminPermission` (ADM-03) grants specific permissions:
| Attribute | Description |
|-----------|-------------|
| `role_id` | References AdminRole |
| `resource_pattern` | Pattern matching resources (e.g., `user:*`, `question:write`, `config:*`) |
| `effect` | Enum: `allow`, `deny` |
| `conditions` | JSON conditions (e.g., IP range, time of day) |

Permissions follow deny-override: if a deny rule matches, the action is blocked regardless of allow rules.

### 17.4 Feature Flags

`FeatureFlag` (ADM-04) controls gradual feature rollout:
| Attribute | Description |
|-----------|-------------|
| `flag_name` | Unique flag identifier |
| `description` | What the flag controls |
| `enabled` | Global on/off |
| `rollout_percentage` | 0-100, for gradual rollout |
| `target_user_ids` | JSON array for targeted rollout |
| `target_groups` | JSON with filter criteria (e.g., tier, region) |
| `expires_at` | Auto-disable date |

Feature flags are cached aggressively (1-minute TTL) because they are read on every request.

### 17.5 System Configuration

`SystemConfig` (ADM-05) stores key-value configuration:
| Attribute | Description |
|-----------|-------------|
| `config_key` | Unique key (e.g., `rate_limit.free.max_per_day`) |
| `config_value` | JSON value (flexible typing) |
| `description` | What this config controls |
| `updated_by` | Admin who last changed it |
| `is_encrypted` | Whether value is encrypted at rest |

Configuration changes are logged in AdminActionLog. Previous values are preserved for rollback.

### 17.6 Moderation

`ModerationAction` (ADM-07) tracks user moderation:
| Attribute | Description |
|-----------|-------------|
| `target_user_id` | References User |
| `action_type` | Enum: `warning`, `temporary_suspend`, `permanent_ban`, `content_removal` |
| `reason` | Reason for action |
| `duration_hours` | Suspension duration (if temporary) |
| `actioned_by` | References AdminUser |
| `appealed` | Whether user appealed |
| `appeal_outcome` | If appealed: `upheld`, `overturned`, `modified` |

### 17.7 Support Actions

Support actions are logged in `AdminActionLog` with action type `SUPPORT_ACTION`:
- Includes context of the support interaction.
- Links to affected entities (user, evaluation, feedback).
- Tracks resolution status.

### 17.8 Announcements

`Announcement` (ADM-06) manages broadcast messages:
| Attribute | Description |
|-----------|-------------|
| `title` | Broadcast title |
| `content` | Message content (markdown supported) |
| `target_segment` | JSON filter for user targeting (e.g., `{"tier": "free", "region": "IN"}`) |
| `status` | Enum: `draft`, `scheduled`, `sending`, `sent`, `cancelled` |
| `scheduled_at` | When to send |
| `sent_at` | When actually sent |
| `sent_count` | Number of users who received it |

---

## 18. Performance Strategy

### 18.1 Read Optimization

**Primary read patterns and optimization:**
1. **User progress (/progress command)**: Queries last 20 EvaluationSession records by user_id. Optimized by composite index `(user_id, started_at DESC)` and limiting result set to 20 rows.
2. **Question selection (CQA agent)**: Queries questions by part + category + difficulty. Optimized by composite index on these fields. Question bank is small (<1000 rows) — fully cacheable.
3. **Admin dashboard**: Queries evaluation counts, active users, processing times. Optimized by pre-aggregated DailyMetric table and materialized views.
4. **Evaluation detail view**: Queries single evaluation + all submissions + all scores. Optimized by primary key lookup and limited child rows (<15 submissions, <6 scores).

**Read replicas:**
- Analytics queries execute against read replicas, never the primary.
- Admin UI queries execute against read replicas.
- User-facing progress queries execute against read replicas (canonical data writes to primary, async replication to replicas).

### 18.2 Write Optimization

**Primary write patterns and optimization:**
1. **Evaluation creation (batch write)**: On evaluation completion, ~28 rows are written atomically (1 evaluation + up to 15 submissions + 6 dimension scores + 1 feedback + up to 3 exercises). This is the most write-intensive operation.
2. **Transcript ingestion**: Word-level segments are written in bulk (up to 300 words per submission). Optimized by batch insert (single statement, multiple rows).
3. **Status updates**: Individual field updates (evaluation status, job status). Optimized by targeted index on status fields.

**Write batching:**
- Transcript segments are buffered in memory and flushed in batches of 100 segments.
- Processing job status updates are batched where possible.
- Evaluation completion writes are wrapped in a single transaction (not batched across evaluations).

### 18.3 Caching Boundaries

| Data | Cache | TTL | Invalidation |
|------|-------|-----|-------------|
| Questions (all) | Application cache | 5 minutes | On question bank update |
| Subscription plans | Application cache | 1 hour | On plan change |
| Feature flags | Application cache | 1 minute | On flag toggle |
| User profile | Redis | 1 hour | On profile update |
| Active session state | Redis | 30 minutes | On session timeout |
| Daily metrics | Materialized view | 1 hour | Hourly refresh |
| Score trends | Materialized view | 1 hour | Hourly refresh |
| Question usage stats | Application cache | 1 hour | On new usage |

**Cache-aside pattern:**
- Application checks cache first.
- On cache miss: query database, populate cache, return result.
- On write: invalidate cache, then write to database.

### 18.4 Hot Data

**Hot data** (frequently accessed, must be fast):
- Active user profiles (last 7 days of activity).
- Currently active evaluation sessions.
- Question bank (whole set, small).
- Subscription plans (whole set, tiny).
- Feature flags (whole set, tiny).
- Recent user progress (last 5 evaluations).

**Hot data strategy:**
- Keep in Redis cache.
- Index for single-row lookups.
- Hot partitions on fast storage (SSD/NVMe).

### 18.5 Cold Data

**Cold data** (rarely accessed, can be slower):
- Completed evaluation details (>30 days old).
- Transcript segments (>30 days old).
- Audit logs (>3 months old).
- Historical analytics (>6 months old).

**Cold data strategy:**
- Move to warm partition (detached from hot table).
- Compress for storage efficiency.
- Move to cheaper storage tier (HDD, object storage).
- Remove from caches.

### 18.6 Query Optimization

**Query optimization rules:**
1. All queries must use an index. Sequential scans on production tables are forbidden (exception: tiny lookup tables <100 rows).
2. SELECT * is forbidden in application queries. Only select needed columns.
3. JOINs across more than 4 tables are avoided. Decompose into multiple queries if needed.
4. Subqueries in WHERE clauses are avoided. Use JOINs or CTEs instead.
5. Pagination uses keyset pagination (WHERE id > ? LIMIT ?), not offset pagination.
6. Full-text search on large tables goes through a search index, not the OLTP database.

### 18.7 Connection Strategy

**Connection pool configuration:**
- Application (read-write): Fixed pool of 20 connections per instance.
- Application (read-only): Fixed pool of 10 connections per instance.
- Admin dashboard: Fixed pool of 5 connections per instance.
- Analytics: Fixed pool of 10 connections per instance.
- Background workers: Configurable pool per worker type.

**Connection management:**
- Connections are pooled using a connection pooler (PgBouncer equivalent).
- Idle connection timeout: 300 seconds.
- Connection reset after error: immediate.
- Health check query every 30 seconds.

---

## 19. Backup & Recovery

### 19.1 Backup Policy

| Backup Type | Frequency | Retention | Storage | Point-in-Time Recovery |
|-------------|-----------|-----------|---------|----------------------|
| Full (weekly) | Every Sunday 02:00 UTC | 4 weeks | Encrypted object storage | No |
| Incremental (daily) | Daily 02:00 UTC | 7 days | Encrypted object storage | No |
| Continuous WAL | Every 5 minutes | 24 hours | Fast local storage | Yes (to 5-minute granularity) |
| Transaction log | Every 15 minutes | 7 days | Encrypted object storage | Yes (to 15-minute granularity) |

**Backup contents:**
- All operational tables (full schema + data).
- Excludes: Cache data (Redis), temporary audio files (object storage), log files.

**Backup verification:**
- Weekly restore test on non-production environment.
- Automated backup integrity check (checksum verification) every backup.

### 19.2 Recovery Strategy

**Recovery Time Objective (RTO):**
- Critical data (users, subscriptions): 1 hour.
- Operational data (evaluations, feedback): 4 hours.
- Analytics data: 24 hours.

**Recovery Point Objective (RPO):**
- User/subscription data: 5 minutes.
- Evaluation data: 15 minutes.
- Analytics data: 1 hour.

### 19.3 Disaster Recovery

**Regional failure scenario:**
1. Failover to standby region (pre-configured replica).
2. Update DNS to point to standby region.
3. Verify data consistency.
4. Resume operations.

**RTO for regional failover:** 15 minutes.
**RPO for regional failover:** 5 minutes (synchronous replication for critical data within region, asynchronous across regions).

### 19.4 Point-in-Time Recovery

**Procedure:**
1. Restore latest full backup to recovery environment.
2. Apply WAL logs up to target timestamp.
3. Verify recovered data integrity.
4. Promote recovery environment to production.

**Supported recovery timestamps:**
- Any time within the last 24 hours (5-minute granularity).
- Any daily backup point within the last 7 days (end-of-day granularity).
- Any weekly backup point within the last 4 weeks.

### 19.5 Data Verification

**Automated verification:**
- Row count comparison between primary and replica (daily).
- Checksum verification of backed-up files (per backup).
- Sample data comparison between backup and source (weekly).
- Trial restore execution (weekly).

### 19.6 Restore Validation

**Validation criteria:**
1. Schema integrity: All tables, indexes, constraints present.
2. Data integrity: No NULL violations, no constraint violations.
3. Referential integrity: All foreign keys valid.
4. Business continuity: Last 100 user registrations present.
5. Audit continuity: Audit log sequence uninterrupted.

**Restore test schedule:**
- Full restore test: Quarterly.
- Partial restore test (single table): Monthly.
- Point-in-time recovery test: Quarterly.

---

## 20. Scalability Strategy

### 20.1 Scale: 100 Users (MVP Day 1)

**Characteristics:**
- ~100 evaluations per day.
- ~500 MB total data.
- Single database instance.
- No read replicas needed.

**Database configuration:**
- 2 CPU cores, 4 GB RAM.
- 50 GB SSD storage.
- Monthly partitions (by evaluation start date).

**Bottlenecks:** None. Single instance easily handles the load.

### 20.2 Scale: 10,000 Users (MVP Month 3 Target)

**Characteristics:**
- ~3,000 evaluations per day.
- ~30 GB total data.
- Single database instance with read replica.

**Database configuration:**
- 4 CPU cores, 16 GB RAM.
- 200 GB SSD storage.
- Read replica for analytics queries.
- Connection pooling enabled.

**Bottlenecks & mitigations:**
- **Write throughput**: Not a concern at this scale (~10 writes/second).
- **Read throughput**: Progress queries go to read replica. Main instance handles writes + critical reads.
- **Storage**: Monthly partitions keep hot data on fast storage. Old partitions moved to warm storage.
- **Index maintenance**: Weekly REINDEX during low-traffic periods (03:00 UTC Sunday).

### 20.3 Scale: 100,000 Users (Year 1 Target)

**Characteristics:**
- ~30,000 evaluations per day.
- ~300 GB total data.
- Primary + 2 read replicas.

**Database configuration:**
- 8 CPU cores, 32 GB RAM (primary).
- 4 CPU cores, 16 GB RAM (replicas).
- 1 TB SSD storage (primary).
- Automated partition management.

**Bottlenecks & mitigations:**
- **Write throughput (~100 writes/second)**: Batch writes for transcripts. Write-optimized storage.
- **Read throughput**: Read replicas distribute load. Analytics queries go to dedicated replica.
- **Hot data size**: Only current month partitions on fast storage. Previous month on standard SSD.
- **Cache pressure**: Increase Redis cache size. Add cache for user profiles and questions.
- **Connection count**: Connection pooler with 100+ max connections.

### 20.4 Scale: 1 Million Users (Year 2)

**Characteristics:**
- ~300,000 evaluations per day.
- ~3 TB total data.
- Database sharding required.

**Database configuration:**
- Hash sharding by `user_id` (8-16 shards).
- Each shard: 8 CPU cores, 32 GB RAM.
- 2 read replicas per shard.
- Dedicated analytics database (separate from OLTP).

**Bottlenecks & mitigations:**
- **Cross-shard queries**: Avoided by design. User data is self-contained per shard.
- **Admin queries (cross-shard)**: Use analytics database with replicated data.
- **Global analytics**: Dedicated analytics database populated via CDC.
- **Hot shards**: Rebalance shards if distribution becomes skewed.
- **Connection overhead**: Shard-aware connection routing at application layer.

### 20.5 Scale: 10 Million Users (Year 3+)

**Characteristics:**
- ~3,000,000 evaluations per day.
- ~30 TB total data.
- Multi-region distributed database.

**Database configuration:**
- 64+ shards across 3+ regions.
- Regional primary for write locality.
- Cross-region async replication for global reads.
- Global analytics data warehouse.

**Bottlenecks & mitigations:**
- **Cross-region latency**: User data is regional (user stays in nearest region).
- **Global queries**: Analytics data warehouse handles cross-region queries.
- **Compliance**: Regional data residency for GDPR and local regulations.
- **Operational complexity**: Automated shard management and failover.

---

## 21. Migration Strategy

### 21.1 Schema Evolution

**Principles:**
- All schema changes are additive-first. Columns are added, not removed (deprecated columns are soft-dropped after migration period).
- Backward compatibility: Schema version N supports application version N-1 through N+1.
- Zero-downtime migrations: All migrations execute without locking the entire table.

**Migration types:**
- **Additive** (ADD COLUMN, CREATE INDEX): Safe, online.
- **Nullable additive** (ADD COLUMN with default NULL): Safe, online.
- **NOT NULL additive** (ADD COLUMN with default value): Safe, online, but requires long-running update.
- **Destructive** (DROP COLUMN, DROP TABLE): Requires two-phase process (soft drop → hard drop).

### 21.2 Backward Compatibility

- Old application versions can read data written by new schema (additive fields appear as NULL).
- New application versions can read data written by old schema (missing fields use defaults).
- The application handles gracefully: unknown fields are ignored, missing fields use defaults.

### 21.3 Rolling Migrations

**Procedure:**
1. Apply migration to a staging environment.
2. Run automated tests against staging.
3. Apply migration to production in read-only mode first.
4. Verify data integrity.
5. Enable writes to migrated schema.
6. Monitor for 24 hours.

**Rolling migration types:**
- **Online migration**: Table stays available during migration (only additive operations).
- **Offline migration**: Table is locked briefly (for destructive operations).

### 21.4 Data Migration

**Large table migration (>1 million rows):**
- Batch processing: Migrate in chunks of 10,000 rows.
- Each batch commits independently.
- Progress is tracked (checkpointing).

**Validation:**
- Row count comparison pre/post migration.
- Sample data comparison (1000 random rows).
- Constraint validation.

### 21.5 Rollback Strategy

**Types of rollback:**
1. **Schema rollback**: Revert to previous migration. Only possible if (a) no data was transformed irreversibly, or (b) reverse migration script exists.
2. **Application rollback**: Deploy previous application version. The database must support both old and new schema for at least one release cycle.

**Rollback triggers:**
- Error rate increase >1%.
- Data integrity violation detected.
- Performance degradation >20% on critical queries.
- Migration execution time exceeds 2x estimate.

### 21.6 Versioning

**Database version tracking:**
- Schema version stored in `schema_version` table.
- Every migration records: version number, description, applied_at, checksum, duration_ms.
- Application checks schema version on startup and refuses to run if version is incompatible.

**Version compatibility matrix:**
| App Version | Min DB Schema | Max DB Schema |
|-------------|---------------|---------------|
| v1.0.x | v1 | v2 |
| v1.1.x | v2 | v3 |
| v2.0.x | v3 | v5 |

---

## 22. Data Quality

### 22.1 Validation

**Automated validation checks (run hourly):**
1. **Referential integrity**: No orphaned foreign keys (except intentional design patterns).
2. **NULL checks**: Required fields are non-null.
3. **Range checks**: Numeric fields within defined ranges.
4. **Enum checks**: String fields contain valid enum values.
5. **Uniqueness**: Unique constraints are satisfied.
6. **State machine**: Status transitions follow valid paths.

**Validation reporting:**
- Violations are logged to the admin dashboard.
- Persistent violations (>1 hour) trigger alerts.
- Critical violations (data loss risk) trigger immediate investigation.

### 22.2 Duplicate Detection

**Duplicate detection strategy:**
- **Evaluation duplicates**: Check for same `user_id` + `started_at` within 5-second window. Likely a retry/duplicate submission.
- **User duplicates**: One Telegram user ID = one account. Additional accounts from same Telegram ID are rejected.
- **Question usage duplicates**: Same `question_id` + `user_id` within 24 hours is a duplicate (prevent question reuse within session).

**Duplicate resolution:**
- Likely duplicates: Ignore (do not insert).
- Possible duplicates: Log warning, process normally.
- Confirmed duplicates: Reject with error.

### 22.3 Integrity Monitoring

**Continuous monitoring (every 5 minutes):**
1. **Replication lag**: Monitor replica lag. Alert if > 10 seconds.
2. **Deadlock rate**: Monitor deadlock frequency. Alert if > 1/minute.
3. **Constraint violation rate**: Monitor constraint violation errors. Alert if > 1/hour.
4. **Transaction abort rate**: Monitor abort rate. Alert if > 5% of transactions.

**Daily monitoring:**
1. **Data growth**: Compare table sizes day-over-day. Alert on unexpected growth.
2. **Index bloat**: Monitor index size vs. table size. Flag indexes needing rebuild.
3. **Vacuum status**: Monitor dead tuple ratio. Trigger VACUUM when >20%.

### 22.4 Consistency Monitoring

**Cross-entity consistency checks (run daily):**
1. `User.evaluation_count` == `COUNT(evaluation_id FROM EvaluationSession WHERE status = 'completed')`.
2. `UserSubscription` end_date matches plan's billing cycle.
3. `EvaluationSession.band_score` is consistent with `DimensionScore` average.
4. No `ExerciseAttempt` without `ExerciseRecommendation`.

### 22.5 Data Repair

**Automated repair actions:**
- **Orphaned children**: If a parent evaluation is deleted, its children are cascade-deleted.
- **Inconsistent counters**: `User.evaluation_count` is recalculated from `EvaluationSession` on detection of inconsistency.
- **Broken state machines**: Stuck processing jobs are retried or failed after timeout.
- **Missing indexes**: Automated indexing job rebuilds indexes with high bloat.

**Manual repair:**
- Admin-triggered recalculation of aggregates.
- Admin-triggered re-evaluation of specific evaluations (for QA).
- Admin-triggered cleanup of orphaned data.

### 22.6 Quality Metrics

| Metric | Target | Measurement | Frequency |
|--------|--------|-------------|-----------|
| Referential integrity | 100% valid | Zero orphaned FKs | Hourly |
| Constraint compliance | >99.9% | Constraint violations / total operations | Daily |
| Data accuracy | >99.5% | Sampling: compare DB values to source of truth | Weekly |
| Duplicate rate | <0.1% | Duplicate inserts / total inserts | Daily |
| Repair rate | <0.5% | Automated repairs / total operations | Daily |
| Consistency score | >99% | Cross-entity consistency checks passed | Daily |

---

## 23. Risks

### 23.1 Performance Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **Index bloat** on high-write tables (TranscriptSegment) | High | Medium | Weekly REINDEX during low traffic. Monitor index size. |
| **Sequential scans** due to missing indexes on new query patterns | Medium | High | Query performance monitoring. Index recommendations. |
| **Deadlock storm** during concurrent evaluation completions | Low | High | Lock ordering discipline. Retry logic. Short transaction duration. |
| **Connection pool exhaustion** during traffic spikes | Medium | High | Pool monitoring. Auto-scaling of application instances. |
| **Cache stampede** on question cache invalidation | Low | Medium | Cache warming on invalidation. Stale-while-revalidate pattern. |

### 23.2 Scaling Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **Shard imbalance** with hash partitioning | Low | Medium | Monitor shard size. Rebalance if any shard > 20% above average. |
| **Cross-shard queries** becoming necessary | Medium | High | Enforce data locality by design. Analytics database for global queries. |
| **Migration complexity** at multi-terabyte scale | Medium | High | Test migration procedures at scale. Automate migration execution. |
| **Partition management overhead** with growing table count | Medium | Low | Automated partition creation/drop. Monitoring for partition limits. |

### 23.3 Consistency Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **Replica lag** causing stale read on progress queries | Medium | Low | Acceptable for progress display. User profile reads from primary. |
| **Counter inconsistency** (evaluation_count drifts) | Medium | Medium | Daily reconciliation job. Acceptable within 24 hours. |
| **Cache inconsistency** (stale user data shown) | Low | Medium | Cache invalidation on write. Short TTL (1 hour). |
| **Eventual consistency window** during partition recovery | Low | Low | Documented in SLA. Applications handle stale reads gracefully. |

### 23.4 Operational Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **Backup failure** (corrupted backup) | Low | Critical | Multiple backup types. Restore test weekly. Off-site backup copy. |
| **Storage exhaustion** on primary node | Medium | Critical | Automated monitoring at 70%/80%/90% thresholds. Auto-scaling storage. |
| **Long-running migration** causing downtime | Medium | High | Online migrations. Rollback plan. Staged rollout. |
| **Human error** (accidental data deletion) | Low | Critical | RBAC with least privilege. No direct production access. Point-in-time recovery. |

### 23.5 Security Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **PII leakage** through analytics queries | Medium | High | Data masking for Restricted fields. PII detection on query results. |
| **Unauthorized data access** by compromised application | Low | Critical | Application uses dedicated service account with minimal permissions. |
| **SQL injection** through user input | Low | Critical | Parameterized queries only. Input sanitization. Regular security audits. |
| **Credential exposure** in logs or backups | Low | Critical | Secrets management. Log scrubbing. Encrypted backups. |

### 23.6 Maintenance Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **Schema-technical debt** accumulating over time | Medium | Medium | Quarterly schema review. Drop deprecated columns. |
| **Index proliferation** slowing writes | Medium | Medium | Quarterly index usage review. Drop unused indexes. |
| **Partition bloat** from abandoned partitions | Low | Low | Automated partition management. Retention policy enforcement. |

### 23.7 Data Growth Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| **Transcript storage** growing faster than expected | Medium | Medium | Compress old transcripts. Reduce retention if needed. |
| **ProcessingJob** records accumulating | High | Low | Hard delete after 90 days. Currently low impact (small rows). |
| **User data** from inactive users consuming storage | Medium | Low | Archive inactive users (>1 year) to cold storage. |
| **Audit log** growing unbounded | High | Medium | Aggressive retention (90 days hot, 1 year warm). Compress old records. |

---

## 24. Future Expansion

### 24.1 Teacher Dashboard

**New entities required:**
- `TeacherStudentGroup` — Links teacher to a group of students.
- `Assignment` — Teacher-created speaking assignments.
- `StudentAssignment` — Assignment status per student.
- `TeacherNote` — Teacher notes on student performance.

**Schema impact:**
- New domain with 4-5 entities.
- `User.user_type` extended to support `teacher` role.
- New indexes for group-level queries.

### 24.2 Mobile App

**New entities required:**
- `MobileDevice` — Device registration for push notifications.
- `AppSession` — Mobile-specific session tracking.

**Schema impact:**
- `Notification` entity enhanced with push notification data.
- Existing `UserDevice` extended for mobile-specific attributes.

### 24.3 Web Dashboard

**New entities required:**
- `WebSession` — Web-specific session tracking.
- `SavedReport` — User-saved evaluation reports.

**Schema impact:**
- New entities are additive. No schema changes to existing entities.
- Web dashboard queries use existing APIs, not direct database access.

### 24.4 TOEFL

**New entities required:**
- `AssessmentType` — Enum for `IELTS`, `TOEFL`, `PTE`, `Duolingo`.
- `ScoringCriterion` — Per-assessment-type scoring criteria.
- `ScoreMapping` — Mapping from internal dimensions to external score scales.

**Schema impact:**
- `EvaluationSession.mode` extended to include TOEFL-specific modes.
- `DimensionScore` is naturally extensible to TOEFL dimensions.
- `Question` gains `assessment_type` FK.

### 24.5 Duolingo English Test

**Schema impact:**
- Same as TOEFL (24.4). Modular assessment design means new test types are additive.

### 24.6 Cambridge Exams

**Schema impact:**
- Same as TOEFL (24.4). Cambridge has different score scales and format, but the data model is compatible.

### 24.7 Conversation Practice

**New entities required:**
- `ConversationSession` — Free-form conversation practice (not structured evaluation).
- `ConversationTurnAI` — AI-generated responses.

**Schema impact:**
- New child entities under existing User domain.
- Existing `ConversationTurn` may be extended or a new entity created (design decision).

### 24.8 Speaking Marketplace

**New entities required:**
- `TutorProfile` — Human tutor profiles.
- `Booking` — Tutoring session booking.
- `TutorReview` — Student reviews of tutors.
- `Payout` — Tutor payment tracking.

**Schema impact:**
- Significant new domain with 5+ entities.
- Existing `User` may serve as both student and tutor (user_type extended).

### 24.9 Institution Accounts

**New entities required:**
- `Institution` — School, university, language center.
- `InstitutionAdmin` — Institution-level administrator.
- `InstitutionGroup` — Group within institution (class, cohort).
- `InstitutionLicense` — License agreement and seat count.

**Schema impact:**
- New domain with 4+ entities.
- `User` gains `institution_id` FK.
- `UserSubscription` business logic extended for institution licensing.

### 24.10 Multi-language Assessment

**Schema impact:**
- `Question` gains `language` attribute.
- `TranscriptSegment` allows non-English text.
- `UserPreference.language_preference` becomes more significant.
- New language-specific assessment modules follow the same schema pattern.

### 24.11 Enterprise Customers

**Schema impact:**
- Same as Institution Accounts (24.9) with additional:
  - `EnterpriseContract` — Legal contract data.
  - `EnterpriseSSOConfig` — SSO configuration per enterprise.
  - `AuditReport` — Enterprise-specific audit reporting.

---

## 25. Final Database Review

### 25.1 Design Strengths

1. **Comprehensive domain coverage**: All 9 business domains are fully modeled with clear boundaries and ownership.
2. **Scalability path**: The design supports growth from 100 to 10 million users with documented transition points.
3. **Consistency model clarity**: Each entity has a defined consistency guarantee, enabling appropriate trade-offs.
4. **Security by design**: PII classification, field-level encryption, data masking, and RBAC are built in from day one.
5. **Data lifecycle management**: Every entity has a documented retention, archival, and deletion policy.
6. **Auditability**: Every data mutation and admin action is logged with immutable audit trails.
7. **Extensibility**: New exam types, assessment dimensions, and features can be added without schema changes to existing entities.

### 25.2 Design Weaknesses

1. **Operational complexity**: The partition, shard, and replication strategy requires sophisticated operational tooling. Without it, manual management will be error-prone.
2. **Cross-entity consistency gaps**: Counter fields (evaluation_count) are eventually consistent. Users may briefly see stale counts.
3. **Missing detail tables**: PronunciationDetail, FluencyDetail, GrammarDetail, VocabularyDetail, CoherenceDetail tables are specified as future additions, not part of the current schema. Deep analysis data will be embedded in text fields (evidence_summary), limiting queryability.
4. **Soft delete ambiguity**: User soft delete leaves orphaned references that applications must handle gracefully. This adds complexity to query logic.
5. **No explicit archive schema**: The design specifies archive destinations (warm, cold) but does not define the schema of archived data. This must be defined before implementation.
6. **Analytics latency**: The analytics model relies on batch processing with up to 1-hour latency. Real-time dashboards are not supported.

### 25.3 Improvement Opportunities

1. **Add detail tables now**: Implement PronunciationDetail, FluencyDetail, GrammarDetail, VocabularyDetail, CoherenceDetail as optional JSONB columns on DimensionScore, to be promoted to separate tables when query patterns justify it.
2. **Define archive schema**: Specify the schema for archived partitions — either same-schema (compressed) or denormalized (aggregated).
3. **Real-time analytics pipeline**: Add a streaming analytics path (Kafka → real-time dashboard) for critical business metrics (DAU, evaluations in progress, error rate).
4. **Connection pool alerting**: Add proactive alerting when connection pool utilization exceeds 70%.
5. **Schema documentation automation**: Implement automated schema documentation generation from database comments.
6. **Cross-shard query detection**: Add query analysis that warns when a query would require cross-shard data access.

### 25.4 Database Maturity Score: 8.0/10

**Rationale:**
- **Domain modeling (9/10)**: Comprehensive, well-bounded domains with clear ownership. All entities are accounted for.
- **Scalability design (8/10):** Clear path from 100 to 10M users. Partitioning and sharding strategies are well-defined. Minor gap: no explicit archive schema.
- **Security (9/10):** PII classification, encryption, masking, RBAC — all thoroughly covered. The security model is enterprise-grade.
- **Operational readiness (7/10):** Backup, recovery, migration, and monitoring are designed but untested. Tooling infrastructure is not yet built.
- **Data lifecycle (8/10):** Every entity has a documented lifecycle. Retention and deletion policies are defined. Minor gap: soft delete ambiguity.
- **Extensibility (8/10):** Future features are mapped to schema additions. Existing entities are broadly compatible with new requirements.

**What is needed to reach 9/10:**
1. Define the archive schema for cold storage partitions.
2. Implement detail tables (PronunciationDetail, etc.) in the initial schema, even if as optional JSONB columns.
3. Build and validate the automated partition management tooling.
4. Conduct a load test at the 10,000-user scale to validate index and query performance.
5. Implement automated schema documentation generation.
6. Complete a disaster recovery drill (full regional failover test).

### 25.5 Pre-Implementation Checklist

| # | Item | Owner | Priority |
|---|------|-------|----------|
| 1 | **Finalize archive schema definition** (warm/cold partition structure) | Database Architect | P0 |
| 2 | **Implement detail columns/entities** for pronunciation, fluency, grammar, vocabulary, coherence | Database Architect | P0 |
| 3 | **Build automated partition management tooling** (create, detach, drop) | Engineering | P0 |
| 4 | **Build backup automation** (scheduled full, incremental, WAL) with verification | Engineering | P0 |
| 5 | **Implement connection pooling** with monitoring and alerting | Engineering | P0 |
| 6 | **Conduct load test at 10,000-user scale** | Engineering + QA | P0 |
| 7 | **Implement RBAC and encryption** (field-level, at-rest) | Engineering + Security | P0 |
| 8 | **Build automated schema migration tooling** with rollback support | Engineering | P0 |
| 9 | **Conduct disaster recovery drill** | Engineering + Ops | P1 |
| 10 | **Implement data quality monitoring** (hourly integrity checks) | Engineering + Data | P1 |
| 11 | **Build read replica configuration** and connection routing | Engineering | P1 |
| 12 | **Implement audit logging** with immutable storage | Engineering | P1 |
| 13 | **Conduct security audit** of database access patterns | Security | P1 |
| 14 | **Document query patterns** for all critical operations | Engineering | P2 |
| 15 | **Set up schema documentation automation** | Engineering | P2 |

---

*End of Document*

**Document Version History:**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | June 27, 2026 | Distinguished Database Architect | Initial creation of Production Database Design Specification |
