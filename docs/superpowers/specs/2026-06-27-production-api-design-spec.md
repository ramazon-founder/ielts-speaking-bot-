# Production API Design Specification
## AI-Powered IELTS Speaking Evaluation — Telegram Bot

**Version:** 1.0
**Status:** Draft — Pre-Development
**Author:** API Architect
**Date:** June 27, 2026
**Classification:** Internal — Confidential

---

## Table of Contents

1. [API Design Philosophy](#1-api-design-philosophy)
2. [API Architecture Overview](#2-api-architecture-overview)
3. [API Categories & Endpoint Registry](#3-api-categories--endpoint-registry)
4. [Telegram Bot API Integration Layer](#4-telegram-bot-api-integration-layer)
5. [Internal Microservice APIs](#5-internal-microservice-apis)
6. [Admin Dashboard REST API](#6-admin-dashboard-rest-api)
7. [Webhook Design & Management](#7-webhook-design--management)
8. [Authentication & Authorization](#8-authentication--authorization)
9. [Request/Response Standards](#9-requestresponse-standards)
10. [Error Handling Standards](#10-error-handling-standards)
11. [Pagination, Filtering & Sorting](#11-pagination-filtering--sorting)
12. [Rate Limiting Strategy](#12-rate-limiting-strategy)
13. [API Versioning](#13-api-versioning)
14. [API Security](#14-api-security)
15. [WebSocket / Real-time API](#15-websocket--real-time-api)
16. [API Contracts & Schema Definitions](#16-api-contracts--schema-definitions)
17. [API Documentation Standards](#17-api-documentation-standards)
18. [API Testing Strategy](#18-api-testing-strategy)
19. [API Monitoring & Observability](#19-api-monitoring--observability)
20. [API Lifecycle Management](#20-api-lifecycle-management)
21. [Standard Error Codes & Messages](#21-standard-error-codes--messages)
22. [Performance & SLA Targets](#22-performance--sla-targets)
23. [Backward Compatibility Strategy](#23-backward-compatibility-strategy)
24. [Future API Extensions](#24-future-api-extensions)
25. [Final API Design Review](#25-final-api-design-review)

---

## 1. API Design Philosophy

### 1.1 Global Philosophy

The API design for this system is grounded in **contract-first, consumer-driven design**. Every API endpoint is defined by a formal contract (OpenAPI 3.1 specification) before any implementation begins. The API surface is treated as a product — designed for its consumers (the Telegram bot, admin dashboard, analytics pipeline, and future clients) with clear boundaries, consistent patterns, and explicit guarantees.

**Core Tenets:**

1. **Contract-first**: Every API is designed, documented, and validated against an OpenAPI 3.1 specification before code is written. The contract is the source of truth. Implementation must match the contract.

2. **Internal-first, external-when-needed**: The API surface is classified by audience. Internal microservice APIs are optimized for performance and coupling. External APIs (admin dashboard, future web/mobile clients) are optimized for ergonomics and stability.

3. **Consistency over convenience**: All APIs follow uniform patterns for naming, pagination, error handling, authentication, and response formats. Consumers (including internal services) must never encounter inconsistent patterns.

4. **Explicit contracts, implicit behavior**: Every API endpoint documents: purpose, request/response schema, error states, rate limits, latency expectations, and idempotency guarantees. No behavior is left to interpretation.

5. **Backward compatibility is sacred**: Once a contract is published and consumed, breaking changes are avoided at all costs. Breaking changes require a new API version and coordinated migration.

6. **Observability by default**: Every API request is traced (via correlation ID), logged, metered, and monitored. API consumers are expected to propagate correlation IDs.

7. **Security at every layer**: Authentication, authorization, input validation, rate limiting, and audit logging are built into the API gateway, not deferred to individual services.

### 1.2 API Style Guide

| Attribute | Standard | Rationale |
|-----------|----------|-----------|
| Protocol | HTTPS (TLS 1.3) | Encryption in transit |
| Data format | JSON (RFC 8259) | Universal, language-agnostic |
| Date format | ISO 8601 (`2026-06-27T14:30:00Z`) | Machine-readable, sorted, unambiguous |
| IDs | UUID v4 | Globally unique, no sequential guessing |
| Numeric precision | Float64 for scores, Int64 for IDs | Precision without overflow |
| Content-Type | `application/json` | Standard REST media type |
| Character encoding | UTF-8 | Universal character support |

### 1.3 API Consumer Categories

| Consumer | Type | SLAs | Auth Method | Examples |
|----------|------|------|-------------|----------|
| Telegram Bot Interface | Internal service | P99 <100ms, 99.99% uptime | mTLS + JWT | `POST /evaluations`, `GET /questions` |
| AI Microservices | Internal services | P99 <5s, 99.9% uptime | mTLS + JWT | `POST /jobs`, `GET /audio` |
| Admin Dashboard | External UI | P99 <500ms, 99.5% uptime | OIDC + Session | `GET /admin/users`, `POST /admin/questions` |
| Analytics Pipeline | Internal batch | P95 <30s, 99% uptime | mTLS + API Key | `GET /analytics/daily-metrics` |
| Future Web/Mobile Apps | External clients | P99 <1s, 99.5% uptime | OAuth 2.0 + JWT | Future endpoints |
| Third-party Integrations | External partners | P99 <2s, 99% uptime | API Key | Future webhooks |

### 1.4 Design Principles for Internal vs. External APIs

**Internal APIs (microservice-to-microservice):**
- Performance-optimized: Minimal payload, binary-compatible where possible (Protocol Buffers or MessagePack over HTTP/2).
- Tighter coupling acceptable: Services within the same deployment boundary may share schemas.
- Versioning via content negotiation: Accept header specifies version.
- Failure is expected: Circuit breakers, retries, and fallbacks are part of the contract.

**External APIs (admin dashboard, future clients):**
- Ergonomy-optimized: Rich payloads, HATEOAS-style links, comprehensive error messages.
- Loose coupling mandatory: Consumers should not depend on internal implementation details.
- Versioning via URL path: `/v1/resources` for clear, discoverable versioning.
- Stability is paramount: Deprecation windows, migration guides, extended support periods.

### 1.5 Naming Conventions

| Element | Convention | Example |
|---------|-----------|---------|
| Base URL | `https://api.{environment}.domain.com/{version}` | `https://api.prod.speakingchecker.com/v1` |
| Resource names | Plural nouns, lowercase, kebab-case | `/evaluation-sessions`, `/voice-submissions` |
| Query parameters | camelCase (consistent with JSON) | `?userId=abc&pageSize=20` |
| Path parameters | camelCase | `/users/{userId}/evaluations` |
| JSON fields | camelCase | `bandScore`, `cefrLevel`, `startedAt` |
| Enum values | SCREAMING_SNAKE_CASE | `QUICK`, `FULL`, `FOCUSED` |
| Error codes | SCREAMING_SNAKE_CASE | `RATE_LIMIT_EXCEEDED` |
| Correlation IDs | Lowercase UUID | `correlationId: a1b2c3d4-...` |

---

## 2. API Architecture Overview

### 2.1 Architecture Diagram

```
                          ┌─────────────────────────────────────┐
                          │          TELEGRAM BOT API            │
                          │       (External — Telegram.com)       │
                          └────────────────┬────────────────────┘
                                           │ Webhook (POST)
                                           ▼
┌──────────────────────────────────────────────────────────────────┐
│                    API GATEWAY (single entry point)               │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐  │
│  │ TLS Term.  │  │ Auth/AuthZ │  │ Rate Limit │  │ Routing    │  │
│  └────────────┘  └────────────┘  └────────────┘  └────────────┘  │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐  ┌────────────┐  │
│  │ Validation │  │ Logging    │  │ Tracing    │  │ CORS       │  │
│  └────────────┘  └────────────┘  └────────────┘  └────────────┘  │
└──────────────────────────────────────────────────────────────────┘
          │                    │                    │
          ▼                    ▼                    ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
│  Bot API Router  │  │  Admin API       │  │  Analytics API   │
│  (Internal APIs) │  │  (External API)  │  │  (Internal API)  │
└────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
         │                     │                      │
         ▼                     ▼                      ▼
┌─────────────────────────────────────────────────────────────┐
│                  MICROSERVICE MESH (mTLS mesh)                │
│                                                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │ Telegram │  │ Process  │  │ AI       │  │ Feedback │      │
│  │ Interface│  │ Orchest. │  │ Services │  │ Service  │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐      │
│  │ User     │  │ Question │  │ Progress │  │ Admin    │      │
│  │ Service  │  │ Service  │  │ Service  │  │ Service  │      │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘      │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 API Gateway Responsibilities

The API Gateway (single entry point) is responsible for:

| Responsibility | Implementation | Failure Behavior |
|---------------|---------------|------------------|
| TLS termination | TLS 1.3 certificates, automatic renewal | Return connection error |
| Authentication | JWT verification, OIDC token validation, API key check | Return 401 with error details |
| Authorization | RBAC check against resource permissions | Return 403 with reason |
| Rate limiting | Token bucket per consumer key | Return 429 with Retry-After header |
| Request validation | JSON Schema validation against OpenAPI contract | Return 400 with validation errors |
| Response transformation | Format normalization, header injection | Log warning, return raw response |
| Correlation ID injection | Generate or propagate correlationId header | Create new ID if missing |
| Request logging | Structured JSON log with all metadata | Buffer and async write (do not block) |
| Metrics emission | Prometheus-compatible metrics | Drop metrics if backend unavailable |
| Circuit breaking | Per-upstream circuit breaker pattern | Return 503 with degraded message |
| Request routing | Path-based + header-based routing | Return 404 for unmatched routes |

### 2.3 Service Mesh Communication

Internal microservice-to-microservice communication uses:
- **Protocol**: HTTP/2 (gRPC for latency-sensitive AI model serving)
- **Authentication**: Mutual TLS (mTLS) with short-lived certificates
- **Load balancing**: Client-side load balancing via service mesh sidecar
- **Retry policy**: Exponential backoff (1s, 2s, 4s) with jitter, max 3 retries
- **Timeout**: Per-service timeout configured in mesh (default 10s)
- **Circuit breaker**: Open after 5 consecutive failures, half-open after 30s

### 2.4 API Domains

The API surface is organized into six domains, each with a dedicated router:

| Domain | Prefix | Consumer | Authentication |
|--------|--------|----------|---------------|
| Bot | `/api/v1/bot` | Telegram Bot Interface | mTLS + JWT |
| User | `/api/v1/users` | Bot, Admin, Future clients | JWT (user) or Session (admin) |
| Evaluation | `/api/v1/evaluations` | Bot, Admin | JWT or Session |
| Admin | `/api/v1/admin` | Admin Dashboard | OIDC + Session |
| Analytics | `/api/v1/analytics` | Admin Dashboard | OIDC + Session |
| System | `/api/v1/system` | Internal services, Admin | mTLS (internal) or OIDC (admin) |

---

## 3. API Categories & Endpoint Registry

### 3.1 Endpoint Master List

This section catalogs every API endpoint in the system. Each endpoint is defined by its purpose, contract reference, and operational characteristics.

**Conventions:**
- All endpoints return JSON unless otherwise noted.
- All endpoints require authentication unless marked as `Auth: None`.
- All endpoints support conditional requests via `ETag` and `If-None-Match` headers.

#### 3.1.1 Bot Domain (`/api/v1/bot`)

| # | Method | Path | Purpose | Auth | Rate Limit | Cached | Idempotent |
|---|--------|------|---------|------|------------|--------|------------|
| B-01 | POST | `/webhook` | Receive Telegram updates | mTLS | 30 req/s per IP | No | Yes (idempotency key) |
| B-02 | POST | `/send-message` | Send Telegram message | mTLS | 50 req/s per user | No | No |
| B-03 | POST | `/send-typing` | Send typing indicator | mTLS | 10 req/s per user | No | No |
| B-04 | POST | `/send-keyboard` | Send inline keyboard | mTLS | 30 req/s per user | No | No |
| B-05 | POST | `/edit-message` | Edit existing bot message | mTLS | 20 req/s per user | No | Yes (message_id) |
| B-06 | DELETE | `/delete-message` | Delete bot message | mTLS | 10 req/s per user | No | Yes (message_id) |
| B-07 | GET | `/file-link` | Get Telegram file download URL | mTLS | 30 req/s per user | 5 min | Yes |
| B-08 | POST | `/answer-callback` | Answer inline callback query | mTLS | 20 req/s per user | No | Yes (callback_query_id) |

#### 3.1.2 User Domain (`/api/v1/users`)

| # | Method | Path | Purpose | Auth | Rate Limit | Cached | Idempotent |
|---|--------|------|---------|------|------------|--------|------------|
| U-01 | POST | `/` | Register/identify user | JWT | 5 req/s per IP | No | Yes (telegramUserId) |
| U-02 | GET | `/{userId}` | Get user profile | JWT | 30 req/s per user | 1 min | Yes |
| U-03 | PATCH | `/{userId}` | Update user preferences | JWT | 10 req/s per user | No | No |
| U-04 | DELETE | `/{userId}` | Delete user account (soft) | JWT | 2 req/s per user | No | Yes (userId) |
| U-05 | GET | `/{userId}/preferences` | Get user preferences | JWT | 30 req/s per user | 5 min | Yes |
| U-06 | PATCH | `/{userId}/preferences` | Update user preferences | JWT | 10 req/s per user | No | No |
| U-07 | GET | `/{userId}/consents` | List user consents | JWT | 20 req/s per user | 5 min | Yes |
| U-08 | POST | `/{userId}/consents` | Set user consent | JWT | 10 req/s per user | No | Yes (consentType) |
| U-09 | POST | `/{userId}/export` | Request data export | JWT | 1 req/7 days per user | No | Yes (userId) |
| U-10 | GET | `/{userId}/progress` | Get progress summary | JWT | 20 req/s per user | 5 min | Yes |
| U-11 | GET | `/{userId}/history` | Get evaluation history | JWT | 20 req/s per user | 1 min | Yes |

#### 3.1.3 Evaluation Domain (`/api/v1/evaluations`)

| # | Method | Path | Purpose | Auth | Rate Limit | Cached | Idempotent |
|---|--------|------|---------|------|------------|--------|------------|
| E-01 | POST | `/` | Start evaluation session | JWT | 5 req/s per user | No | Yes (idempotencyKey) |
| E-02 | GET | `/{evaluationId}` | Get evaluation details | JWT | 30 req/s per user | 5 min | Yes |
| E-03 | PATCH | `/{evaluationId}` | Update evaluation state | JWT | 20 req/s per user | No | No |
| E-04 | POST | `/{evaluationId}/submit` | Submit voice response | JWT | 10 req/s per user | No | Yes (idempotencyKey) |
| E-05 | GET | `/{evaluationId}/submissions` | List voice submissions | JWT | 30 req/s per user | 5 min | Yes |
| E-06 | GET | `/{evaluationId}/scores` | Get dimension scores | JWT | 30 req/s per user | 5 min | Yes |
| E-07 | GET | `/{evaluationId}/feedback` | Get feedback report | JWT | 30 req/s per user | 5 min | Yes |
| E-08 | GET | `/{evaluationId}/transcript` | Get full transcript | JWT | 20 req/s per user | 5 min | Yes |

#### 3.1.4 Admin Domain (`/api/v1/admin`)

| # | Method | Path | Purpose | Auth | Rate Limit | Cached | Idempotent |
|---|--------|------|---------|------|------------|--------|------------|
| A-01 | GET | `/users` | List users | OIDC+Session | 10 req/s | 1 min | Yes |
| A-02 | GET | `/users/{userId}` | Get user (masked) | OIDC+Session | 30 req/s | 1 min | Yes |
| A-03 | POST | `/users/{userId}/suspend` | Suspend user | OIDC+Session | 2 req/s | No | Yes (userId) |
| A-04 | POST | `/users/{userId}/unsuspend` | Unsuspend user | OIDC+Session | 2 req/s | No | Yes (userId) |
| A-05 | GET | `/evaluations` | List evaluations | OIDC+Session | 10 req/s | 1 min | Yes |
| A-06 | GET | `/evaluations/{id}` | Get evaluation detail | OIDC+Session | 30 req/s | 1 min | Yes |
| A-07 | GET | `/questions` | List questions | OIDC+Session | 30 req/s | 5 min | Yes |
| A-08 | POST | `/questions` | Add question | OIDC+Session | 5 req/s | No | Yes (idempotencyKey) |
| A-09 | PUT | `/questions/{id}` | Update question | OIDC+Session | 5 req/s | No | Yes (id) |
| A-10 | DELETE | `/questions/{id}` | Delete question (soft) | OIDC+Session | 5 req/s | No | Yes (id) |
| A-11 | POST | `/questions/bulk-import` | Bulk import questions | OIDC+Session | 1 req/min | No | Yes (idempotencyKey) |
| A-12 | GET | `/questions/export` | Export questions (CSV/JSON) | OIDC+Session | 2 req/min | 5 min | Yes |
| A-13 | GET | `/subscriptions` | List all subscriptions | OIDC+Session | 10 req/s | 1 min | Yes |
| A-14 | GET | `/metrics` | Get system metrics | OIDC+Session | 10 req/s | 1 min | Yes |
| A-15 | GET | `/audit-log` | Query audit log | OIDC+Session | 5 req/s | No | Yes |
| A-16 | POST | `/broadcast` | Send broadcast message | OIDC+Session | 1 req/10 min | No | Yes (idempotencyKey) |
| A-17 | GET | `/feature-flags` | List feature flags | OIDC+Session | 30 req/s | 1 min | Yes |
| A-18 | PATCH | `/feature-flags/{name}` | Update feature flag | OIDC+Session | 10 req/s | No | Yes (name) |
| A-19 | GET | `/system-config` | Get system config | OIDC+Session | 30 req/s | 1 min | Yes |
| A-20 | PUT | `/system-config/{key}` | Update system config | OIDC+Session | 10 req/s | No | Yes (key) |
| A-21 | POST | `/announcements` | Create announcement | OIDC+Session | 2 req/min | No | Yes (idempotencyKey) |
| A-22 | GET | `/announcements` | List announcements | OIDC+Session | 20 req/s | 1 min | Yes |

#### 3.1.5 Analytics Domain (`/api/v1/analytics`)

| # | Method | Path | Purpose | Auth | Rate Limit | Cached | Idempotent |
|---|--------|------|---------|------|------------|--------|------------|
| AN-01 | GET | `/daily-metrics` | Get daily metrics | OIDC+Session | 10 req/s | 1 hour | Yes |
| AN-02 | GET | `/user-growth` | Get user growth data | OIDC+Session | 10 req/s | 1 hour | Yes |
| AN-03 | GET | `/evaluation-stats` | Get evaluation statistics | OIDC+Session | 10 req/s | 1 hour | Yes |
| AN-04 | GET | `/score-distribution` | Get score distribution | OIDC+Session | 10 req/s | 1 hour | Yes |
| AN-05 | GET | `/retention` | Get cohort retention data | OIDC+Session | 5 req/s | 1 day | Yes |
| AN-06 | GET | `/revenue` | Get revenue metrics | OIDC+Session | 5 req/s | 1 hour | Yes |
| AN-07 | GET | `/ai-quality` | Get AI quality metrics | OIDC+Session | 10 req/s | 1 hour | Yes |
| AN-08 | GET | `/processing-times` | Get processing latency metrics | OIDC+Session | 10 req/s | 1 hour | Yes |

#### 3.1.6 System Domain (`/api/v1/system`)

| # | Method | Path | Purpose | Auth | Rate Limit | Cached | Idempotent |
|---|--------|------|---------|------|------------|--------|------------|
| S-01 | GET | `/health` | Liveness check | mTLS | 10 req/s | No | Yes |
| S-02 | GET | `/ready` | Readiness check | mTLS | 10 req/s | No | Yes |
| S-03 | GET | `/info` | Service metadata | mTLS, OIDC | 5 req/s | 10 min | Yes |
| S-04 | GET | `/metrics` | Prometheus metrics | mTLS | 5 req/s | No | Yes |
| S-05 | POST | `/jobs` | Create processing job | mTLS | 50 req/s | No | Yes (idempotencyKey) |
| S-06 | GET | `/jobs/{jobId}` | Get job status | mTLS | 100 req/s | 1 min | Yes |
| S-07 | PATCH | `/jobs/{jobId}` | Update job status | mTLS | 100 req/s | No | Yes (jobId) |
| S-08 | POST | `/audio` | Upload audio reference | mTLS | 30 req/s | No | Yes (idempotencyKey) |
| S-09 | GET | `/audio/{audioId}` | Get audio reference | mTLS | 50 req/s | No | Yes |
| S-10 | POST | `/cache/invalidate` | Invalidate cache entries | mTLS | 10 req/s | No | No |

---

## 4. Telegram Bot API Integration Layer

### 4.1 Integration Architecture

The Telegram Bot API Integration Layer sits between the Telegram cloud servers and the system's internal services. It is a dedicated service responsible for translating Telegram Bot API interactions into internal API calls and vice versa.

```
Telegram Cloud ──Webhook──▶ Telegram Bot Interface ──Internal API──▶ Processing Orchestrator
                              Service                (mTLS + JWT)      Service
                                  │                                        │
                                  │                                        │
                                  ◀────Telegram Bot API calls──────────────┘
```

### 4.2 Webhook Reception

**Endpoint:** `POST /api/v1/bot/webhook`

**Source:** Telegram sends HTTP POST requests to this endpoint whenever a user interacts with the bot.

**Authentication:** The webhook endpoint validates that requests originate from Telegram by:
1. Verifying the IP range (Telegram publishes their IP ranges).
2. Verifying the `X-Telegram-Bot-Api-Secret-Token` header (recommended by Telegram Bot API).
3. Validating the HMAC-signed payload (if configured).

**Request body:** Raw Telegram Update object (JSON).

**Processing flow:**
1. Receive and validate webhook payload.
2. Extract message type (text, voice, command, callback_query).
3. Route to appropriate handler:
   - Voice message → Evaluation pipeline (via Processing Orchestrator API).
   - Command (`/start`, `/help`, `/progress`) → CQA Agent via internal API.
   - Text message → CQA Agent for conversation handling.
   - Callback query → CQA Agent for inline button handling.
4. Return `200 OK` immediately (acknowledging receipt).
5. Processing continues asynchronously.

**Response:** Always `200 OK` with empty body (Telegram requires 200 response to avoid retries). Non-200 responses are retried by Telegram with exponential backoff.

### 4.3 Telegram API Client

The Telegram Bot Interface Service implements a Telegram Bot API client for sending messages, voice, and updates back to users.

**Key operations:**

| Operation | Telegram API Method | Internal Endpoint | Notes |
|-----------|-------------------|-------------------|-------|
| Send text message | `sendMessage` | `POST /api/v1/bot/send-message` | Supports parse_mode, reply_markup |
| Send typing indicator | `sendChatAction` | `POST /api/v1/bot/send-typing` | Shows "analyzing..." to user |
| Send voice message | `sendVoice` | `POST /api/v1/bot/send-voice` | Rare, only for model answers |
| Send photo | `sendPhoto` | `POST /api/v1/bot/send-photo` | For shareable score cards |
| Edit message | `editMessageText` | `POST /api/v1/bot/edit-message` | For updating reports |
| Answer callback | `answerCallbackQuery` | `POST /api/v1/bot/answer-callback` | For inline button feedback |
| Get file | `getFile` | `GET /api/v1/bot/file-link` | Get download URL for voice messages |
| Delete message | `deleteMessage` | `DELETE /api/v1/bot/delete-message` | For cleanup |
| Set webhook | `setWebhook` | Admin action | Configure webhook URL |
| Get webhook info | `getWebhookInfo` | Admin action | Monitor webhook health |

**Rate limiting:** The Telegram Bot API imposes rate limits (~30 messages/second per bot). The client implements:
- Automatic rate limit detection (via `retry_after` header).
- Request queuing with priority (user-facing messages prioritized over background notifications).
- Token bucket consumption with per-chat rate limiting.

### 4.4 Voice Message Handling

**Flow:**
1. User sends voice message → Telegram sends webhook to `POST /api/v1/bot/webhook`.
2. Bot Interface Service receives webhook, extracts `file_id` from voice attachment.
3. Bot Interface Service calls `POST /api/v1/bot/file-link` to get Telegram download URL.
4. Bot Interface Service sends acknowledgment typing indicator: `POST /api/v1/bot/send-typing`.
5. Bot Interface Service calls internal `POST /api/v1/evaluations/{id}/submit` with:
   - `telegramFileId`: The file ID for download.
   - `fileUrl`: The download URL (with expiry).
   - `duration`: Voice message duration.
   - `fileSize`: File size in bytes.
6. Processing Orchestrator downloads audio from Telegram, begins processing pipeline.
7. On completion, Orchestrator signals Bot Interface via internal callback or polling.
8. Bot Interface Service sends evaluation report: `POST /api/v1/bot/send-message` (may be multiple messages).

### 4.5 Error Handling for Telegram API

| Error Type | Telegram Response | Handling Strategy |
|-----------|------------------|-------------------|
| Rate limited | `429 Too Many Requests` with `retry_after` | Queue and delay | 
| Bot blocked by user | `403 Forbidden` (USER_IS_BLOCKED) | Mark user as unsubscribed, stop sending |
| Chat not found | `400 Bad Request` (CHAT_NOT_FOUND) | Remove from database, log |
| Message too long | `400 Bad Request` (MESSAGE_TOO_LONG) | Split into multiple messages |
| Network error | Connection timeout | Retry with exponential backoff (max 3) |
| Invalid token | `401 Unauthorized` | Alert admin, rotate token |

---

## 5. Internal Microservice APIs

### 5.1 Service-to-Service Communication Pattern

All internal microservice communication follows these patterns:

**Synchronous (request-response):**
- Used for: User profile lookup, question selection, progress queries.
- Protocol: HTTP/2 JSON over mTLS.
- Timeout: 5 seconds (configurable per service).
- Retry: Exponential backoff, max 3 attempts.

**Asynchronous (event-driven):**
- Used for: Evaluation processing (voice → transcript → scores → feedback).
- Transport: Message queue (Redis Streams or RabbitMQ).
- Delivery guarantee: At-least-once delivery.
- Ordering: Per-user ordering preserved through partition key.

**Streaming (real-time):**
- Used for: Processing status updates, progress notifications.
- Transport: Server-Sent Events (SSE) or WebSocket.
- Reconnection: Automatic with last-event-id.

### 5.2 Processing Orchestrator API

The Processing Orchestrator coordinates the evaluation pipeline and exposes the following internal endpoints:

**Create Job:** `POST /api/v1/system/jobs`
```json
{
  "evaluationId": "uuid",
  "submissionId": "uuid",
  "userId": "uuid",
  "serviceName": "asr|pronunciation|fluency|grammar|vocabulary|coherence",
  "inputPayload": {
    "audioUrl": "string (s3://... or https://...)",
    "transcript": "string (optional, for dependent services)",
    "languageHint": "en"
  },
  "priority": "high|standard|low",
  "idempotencyKey": "uuid"
}
```

**Get Job Status:** `GET /api/v1/system/jobs/{jobId}`
```json
{
  "jobId": "uuid",
  "status": "queued|processing|completed|failed",
  "resultPayload": { "...": "..." },
  "errorMessage": "string (if failed)",
  "latencyMs": 1234,
  "retryCount": 0
}
```

**Update Job Result:** `PATCH /api/v1/system/jobs/{jobId}` (called by AI workers)
```json
{
  "status": "completed|failed",
  "resultPayload": { "...": "..." },
  "errorMessage": "string (if failed)",
  "latencyMs": 1234
}
```

### 5.3 AI Microservice API Contract

Each AI microservice follows the same API contract:

**Endpoint:** `POST /internal/{service-name}/evaluate` (where {service-name} is one of: asr, pronunciation, fluency, grammar, vocabulary, coherence, confidence, feedback)

**Request:**
```json
{
  "jobId": "uuid",
  "evaluationId": "uuid",
  "submissionId": "uuid",
  "userId": "uuid (hashed)",
  "inputData": {
    "transcript": "string (for grammar, vocabulary, coherence)",
    "audioUrl": "string (for ASR, pronunciation, fluency)",
    "originalQuestion": "string (for coherence)",
    "previousScores": {} // optional context from other dimensions
  },
  "audioFormat": "wav|ogg|opus",
  "sampleRate": 16000
}
```

**Response:**
```json
{
  "jobId": "uuid",
  "score": 6.5,
  "confidence": 0.85,
  "metrics": {
    // Service-specific metrics (see below)
  },
  "evidence": [
    { "type": "strength|weakness", "description": "...", "impact": "high|medium|low" }
  ],
  "processingTimeMs": 2345,
  "modelVersion": "v2.1.0"
}
```

**Service-specific metrics schema:**

| Service | Metrics | Response Fields |
|---------|---------|----------------|
| ASR | `wpm`, `pauseCount`, `pauseDuration`, `fillerCount`, `falseStarts` | `transcript`, `wordTimestamps[]`, `languageDetected` |
| Pronunciation | `phonemeAccuracy`, `stressScore`, `intonationScore` | `problemPhonemes[]`, `overallScore` |
| Fluency | `speechRate`, `articulationRate`, `pauseRatio`, `fillerRate` | `fluencyScore`, `breakdown` |
| Grammar | `errorCount`, `errorTypes[]`, `complexSentenceRatio` | `grammarScore`, `suggestions[]` |
| Vocabulary | `ttr`, `hapaxRatio`, `advancedWordPct` | `vocabularyScore`, `repeatedWords[]` |
| Coherence | `cohesionScore`, `relevanceScore`, `developmentScore` | `coherenceScore`, `suggestions[]` |
| Confidence | `vocalDynamism`, `assertiveness`, `hedgeRatio` | `confidenceScore`, `breakdown` |

### 5.4 User Service API

**Internal endpoints for user management:**

| Method | Path | Purpose | Input | Output |
|--------|------|---------|-------|--------|
| GET | `/internal/users/{telegramUserId}` | Lookup by Telegram ID | Path param | User object or 404 |
| GET | `/internal/users/by-id/{userId}` | Lookup by UUID | Path param | User object or 404 |
| POST | `/internal/users` | Create user | User object | Created user |
| PATCH | `/internal/users/{userId}` | Update user | Partial user | Updated user |
| POST | `/internal/users/{userId}/quota/check` | Check evaluation quota | None | `{allowed: bool, remaining: int}` |
| POST | `/internal/users/{userId}/quota/consume` | Consume quota | None | `{consumed: bool, remaining: int}` |

### 5.5 Question Service API

**Internal endpoints for question selection:**

| Method | Path | Purpose | Query Parameters |
|--------|------|---------|-----------------|
| GET | `/internal/questions/next/{userId}` | Get next question for user | `mode`, `part`, `difficulty`, `excludeCategories[]` |
| GET | `/internal/questions/{questionId}` | Get question by ID | — |
| GET | `/internal/questions/batch` | Get batch of questions | `count`, `part`, `category`, `difficulty` |
| POST | `/internal/questions/{questionId}/record-usage` | Record question usage | `userId`, `evaluationId` |

**Question selection algorithm:**
1. Filter by: `part` (1/2/3), `difficulty` (based on user level), `mode` (quick/full).
2. Exclude: Questions used by this user in the last 7 days.
3. Rotate: Avoid categories used in the last 3 questions for this user.
4. Select: Random selection from remaining pool.
5. For Part 3: Select questions thematically linked to Part 2 topic.

---

## 6. Admin Dashboard REST API

### 6.1 Authentication

The Admin Dashboard API uses OIDC (OpenID Connect) with session management:

- **Login flow:** Admin authenticates via SSO provider (Google Workspace, Okta, Azure AD).
- **Session:** Server-side session with 1-hour expiry, extended on activity.
- **MFA:** Required for all admin accounts.
- **Just-in-time access:** Admins request elevated permissions with justification.

### 6.2 API Structure

All Admin API endpoints are prefixed with `/api/v1/admin` and return consistent response formats.

**List responses include pagination metadata:**
```json
{
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "totalItems": 156,
    "totalPages": 8,
    "hasNext": true,
    "hasPrevious": false
  }
}
```

**Single resource responses wrap data:**
```json
{
  "data": { ... },
  "links": {
    "self": "/api/v1/admin/users/abc-123",
    "evaluations": "/api/v1/admin/users/abc-123/evaluations"
  }
}
```

### 6.3 User Management Endpoints

**List users:** `GET /api/v1/admin/users`
- Query params: `status`, `search`, `tier`, `createdAfter`, `createdBefore`, `page`, `pageSize`
- Response includes masked PII (last 4 digits of telegram ID, truncated name).
- Sorting: `created_at` DESC by default.

**Get user detail:** `GET /api/v1/admin/users/{userId}`
- Returns full user profile with masked PII.
- Includes summary statistics: total evaluations, current tier, last activity.

**Suspend user:** `POST /api/v1/admin/users/{userId}/suspend`
- Requires `reason` in request body.
- Logged to AdminActionLog.
- Optional `durationHours` for temporary suspension.

### 6.4 Content Management Endpoints

**Question CRUD:** `GET/POST/PUT/DELETE /api/v1/admin/questions[/{id}]`
- **Create** accepts: `questionText`, `part`, `categoryId`, `difficulty`, `cueCardPoints` (for Part 2), `followUpTopics` (for Part 3).
- **Update** supports partial updates.
- **Delete** is soft delete (`isActive = false`).

**Bulk import:** `POST /api/v1/admin/questions/bulk-import`
- Accepts: CSV or JSON array of questions.
- Validates each question before import.
- Returns: `imported`, `failed`, `errors[]`.

**Question export:** `GET /api/v1/admin/questions/export`
- Query param: `format` (csv/json).
- Returns: File download with all active questions.

### 6.5 System Management Endpoints

**Feature flags:** `GET/PATCH /api/v1/admin/feature-flags[/{name}]`
- Update supports: `enabled`, `rolloutPercentage`, `targetUserIds`, `expiresAt`.

**System config:** `GET/PUT /api/v1/admin/system-config/{key}`
- Config values are validated against their schema (defined in SystemConfig entity).
- Changes are logged with previous value for rollback.

**Broadcast message:** `POST /api/v1/admin/broadcast`
- Accepts: `title`, `content`, `targetSegment` (JSON filter), `scheduledAt`.
- Rate limit: 1 broadcast per 10 minutes.
- Confirmation step required before sending.

---

## 7. Webhook Design & Management

### 7.1 Webhook Types

The system uses webhooks in two contexts:

| Webhook | Direction | Purpose | Reliability |
|---------|-----------|---------|-------------|
| Telegram webhook | Telegram → System | Receive user interactions | Telegram retries on non-200 |
| Outgoing webhook | System → External (future) | Notify external systems | Configurable retry, DLQ |

### 7.2 Telegram Webhook Configuration

**Setup:** `POST https://api.telegram.org/bot{TOKEN}/setWebhook`
- URL: `https://api.prod.speakingchecker.com/api/v1/bot/webhook`
- Secret token: `X-Telegram-Bot-Api-Secret-Token` header for verification.
- Allowed updates: `message`, `callback_query`, `inline_query`.
- Max connections: 40 (handles concurrent updates).
- Drop pending updates: false (important — do not drop on restart).

**Health monitoring:**
- Periodic `getWebhookInfo` call to verify webhook is active.
- Alert on `pending_update_count > 1000` (indicates processing bottleneck).
- Alert on `last_error_date` (webhook delivery failures).

**Management endpoints:**

| Action | Endpoint | Notes |
|--------|----------|-------|
| Set webhook | `POST /api/v1/admin/bot/set-webhook` | Called on deployment |
| Get webhook info | `GET /api/v1/admin/bot/webhook-info` | Monitoring |
| Delete webhook | `POST /api/v1/admin/bot/delete-webhook` | Emergency stop |

### 7.3 Webhook Processing Guarantees

**Idempotency:**
- Each webhook payload has a unique `update_id` from Telegram.
- The system de-duplicates updates using `update_id` (stored in Redis with 24-hour TTL).
- Duplicate webhooks are acknowledged (`200 OK`) but not processed.

**Ordering:**
- Telegram delivers updates sequentially per chat.
- The system processes updates in order within a single chat.
- Out-of-order delivery from Telegram is rare but handled by confirming message receipt before processing.

**Delivery retry:**
- If the webhook endpoint returns non-200, Telegram retries with exponential backoff (max 24 hours).
- The system aims for < 0.1% non-200 responses.

### 7.4 Outgoing Webhook Pattern (Future)

For future integrations (enterprise customers, LMS systems):
- Event-driven: Webhooks fired on evaluation completion, user registration, etc.
- Configurable: Customers configure their webhook URL and secret.
- Retry: Exponential backoff with dead letter queue after 24 hours.
- Payload: Signed with HMAC for authenticity verification.

---

## 8. Authentication & Authorization

### 8.1 Authentication Methods

| Method | Used For | Token Lifetime | Rotation | 
|--------|----------|---------------|----------|
| mTLS certificate | Internal microservices | 24 hours (auto-rotated by mesh) | Every restart |
| JWT (signed) | Bot-to-backend, user sessions | 1 hour (access), 7 days (refresh) | On expiry |
| OIDC | Admin dashboard | 1 hour (session) | On logout |
| API Key | Analytics pipeline, future external clients | Permanent (key can be revoked) | On security event |
| Telegram Bot Token | Telegram API calls | Permanent (stored in secrets manager) | Every 90 days |

### 8.2 JWT Token Structure

**Access Token Claims:**
```json
{
  "sub": "user-uuid",
  "telegram_id": 123456789,
  "role": "user|admin|service",
  "tier": "free|pro|enterprise",
  "iat": 1700000000,
  "exp": 1700003600,
  "jti": "unique-token-id",
  "scope": "evaluation:read evaluation:write profile:read"
}
```

**Token validation rules:**
- Signature must be valid (HMAC-SHA256 or RS256).
- Token must not be expired (`exp` claim).
- Token must not be revoked (checked against Redis revocation list).
- `jti` must be unique (prevents replay within token lifetime).
- `scope` must include the required scope for the requested endpoint.

**Refresh Token:**
- Stored server-side (not in database — only in Redis with 7-day TTL).
- Rotated on each use (old refresh token invalidated, new one issued).
- Revoked on password change or account suspension.

### 8.3 Authorization Model

The system uses Role-Based Access Control (RBAC) with resource-level permissions.

**Roles:**

| Role | Scope | Can Access |
|------|-------|-----------|
| `user` | Own data only | Own evaluations, profile, progress |
| `premium_user` | Own data + premium features | Same as user + priority processing |
| `service` | System operations | Job management, audio storage |
| `admin_readonly` | All data (masked PII) | Read-only analytics, user lookup |
| `admin_support` | All data + moderation | User suspension, content moderation |
| `admin_content` | Content management | Question CRUD, categories |
| `admin_super` | All operations | All endpoints, config changes |

**Permission evaluation flow:**
1. Authenticate → extract role and user ID from token.
2. Resolve endpoint → determine required role and resource scope.
3. Check RBAC: Does the role have permission for this endpoint?
4. Check resource ownership: Is the resource owned by this user? (For user roles.)
5. Allow or deny.

### 8.4 API Key Management

**For service-to-service and future external integrations:**

| Operation | Endpoint | Notes |
|-----------|----------|-------|
| Generate key | `POST /api/v1/admin/api-keys` | Admin only |
| Revoke key | `DELETE /api/v1/admin/api-keys/{keyId}` | Immediate invalidation |
| List keys | `GET /api/v1/admin/api-keys` | Shows prefix only (not full key) |

**Key format:** `scp_{prefix}_{secret}` where prefix identifies the client and secret is a 32-byte random value stored as bcrypt hash.

### 8.5 Session Management

**Admin sessions:**
- Server-side session stored in Redis.
- 1-hour inactivity timeout.
- Concurrent session limit: 3 per admin.
- All sessions visible in admin profile (can revoke remotely).

**User sessions (via Telegram):**
- No traditional session — Telegram handles authentication.
- The system identifies users via Telegram user ID (verified by Telegram webhook).
- Bot state is maintained in Redis per user.

---

## 9. Request/Response Standards

### 9.1 Request Headers

| Header | Required | Description | Example |
|--------|----------|-------------|---------|
| `Content-Type` | Yes | `application/json` | `application/json` |
| `Authorization` | Yes (except health checks) | Bearer token or API key | `Bearer eyJhbGci...` |
| `X-Correlation-ID` | Recommended | UUID for request tracing | `a1b2c3d4-e5f6-...` |
| `X-Idempotency-Key` | For idempotent endpoints | UUID for deduplication | `x9y8z7w6-...` |
| `Accept-Language` | No | Language preference | `en-US` |
| `If-None-Match` | For cached GET endpoints | ETag for conditional requests | `"abc123"` |
| `User-Agent` | Recommended | Client identifier | `telegram-bot-v1` |

### 9.2 Response Headers

| Header | Description | Example |
|--------|-------------|---------|
| `X-Correlation-ID` | Echoed from request (or generated) | `a1b2c3d4-e5f6-...` |
| `X-Request-ID` | Internal request identifier | `req_abc123` |
| `X-RateLimit-Limit` | Rate limit for this endpoint | `30` |
| `X-RateLimit-Remaining` | Remaining requests in window | `25` |
| `X-RateLimit-Reset` | When the rate limit resets (Unix timestamp) | `1700003600` |
| `ETag` | Response hash for caching | `"abc123"` |
| `Cache-Control` | Caching directive | `public, max-age=300` |
| `Retry-After` | For 429 responses | `30` |

### 9.3 Standard Response Envelope

**Success response (single resource):**
```json
{
  "data": { ... },
  "meta": {
    "requestId": "req_abc123",
    "correlationId": "a1b2c3d4-e5f6-...",
    "timestamp": "2026-06-27T14:30:00Z"
  }
}
```

**Success response (list):**
```json
{
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "totalItems": 156,
    "totalPages": 8,
    "hasNext": true,
    "hasPrevious": false
  },
  "meta": {
    "requestId": "req_abc123",
    "correlationId": "a1b2c3d4-e5f6-...",
    "timestamp": "2026-06-27T14:30:00Z"
  }
}
```

**Error response:**
```json
{
  "error": {
    "code": "RESOURCE_NOT_FOUND",
    "message": "User with ID 'abc-123' was not found.",
    "details": "The requested user may have been deleted or the ID is incorrect.",
    "status": 404,
    "requestId": "req_abc123",
    "correlationId": "a1b2c3d4-e5f6-..."
  }
}
```

### 9.4 Idempotency

**Endpoints supporting idempotency** (marked with `Idempotent: Yes` in the endpoint registry):

**How it works:**
1. Client sends request with `X-Idempotency-Key` header (UUID).
2. Server checks if key has been used within the idempotency window (24 hours).
3. If key is new: Process request, store result keyed by idempotency key.
4. If key exists: Return stored response without processing (ensures idempotency).
5. If key exists but processing is incomplete: Return `409 Conflict` with status.

**Idempotency key storage:** Redis with 24-hour TTL.

**Idempotency guarantee:** Exactly-once processing for POST/PUT/PATCH requests with idempotency keys.

### 9.5 Compression

- All API responses support gzip compression.
- Clients signal acceptance via `Accept-Encoding: gzip` header.
- Compressed for responses > 1KB.
- Internal APIs (mTLS) always use compression.

---

## 10. Error Handling Standards

### 10.1 HTTP Status Code Usage

| Code | Meaning | When Used |
|------|---------|-----------|
| 200 | OK | Successful GET, PATCH |
| 201 | Created | Successful POST (resource created) |
| 202 | Accepted | Async operation accepted (e.g., evaluation start) |
| 204 | No Content | Successful DELETE |
| 304 | Not Modified | Conditional GET with matching ETag |
| 400 | Bad Request | Schema validation failure, malformed input |
| 401 | Unauthorized | Missing or invalid authentication |
| 403 | Forbidden | Authenticated but not authorized |
| 404 | Not Found | Resource does not exist |
| 409 | Conflict | Resource state conflict (e.g., duplicate creation) |
| 410 | Gone | Resource has been deleted |
| 422 | Unprocessable Entity | Business rule violation (e.g., quota exceeded) |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unexpected server error |
| 502 | Bad Gateway | Upstream service failure |
| 503 | Service Unavailable | System overload or maintenance |
| 504 | Gateway Timeout | Upstream service timeout |

### 10.2 Error Response Schema

All errors follow a uniform schema:

```json
{
  "error": {
    "code": "ERROR_CODE_STRING",
    "message": "Human-readable description for developers",
    "details": "Additional context or resolution guidance",
    "status": 400,
    "requestId": "req_abc123",
    "correlationId": "a1b2c3d4-...",
    "errors": [
      {
        "field": "bandScore",
        "message": "Must be between 0.0 and 9.0",
        "code": "INVALID_VALUE"
      }
    ]
  }
}
```

### 10.3 Validation Error Responses

For schema validation failures (400 Bad Request):

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request body failed validation.",
    "status": 400,
    "requestId": "req_abc123",
    "correlationId": "a1b2c3d4-...",
    "errors": [
      {
        "field": "user.email",
        "message": "Must be a valid email address",
        "code": "INVALID_FORMAT",
        "value": "not-an-email"
      },
      {
        "field": "user.age",
        "message": "Must be between 0 and 150",
        "code": "OUT_OF_RANGE",
        "value": 200
      }
    ]
  }
}
```

### 10.4 Error Escalation

| Error Rate (5-min window) | Action |
|--------------------------|--------|
| < 1% | Normal monitoring |
| 1-5% | Investigate, check for patterns |
| 5-10% | Alert on-call engineer |
| > 10% | Automated traffic diversion, circuit break |

---

## 11. Pagination, Filtering & Sorting

### 11.1 Pagination

All list endpoints support cursor-based pagination (preferred) and offset-based pagination (for admin UI).

**Cursor-based pagination (default):**
```http
GET /api/v1/admin/users?cursor=abc123&limit=20
```

**Response:**
```json
{
  "data": [ ... ],
  "pagination": {
    "nextCursor": "def456",
    "hasMore": true,
    "limit": 20
  }
}
```

**Offset-based pagination (admin UI):**
```http
GET /api/v1/admin/evaluations?page=1&pageSize=20
```

**Response:**
```json
{
  "data": [ ... ],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "totalItems": 156,
    "totalPages": 8,
    "hasNext": true,
    "hasPrevious": false
  }
}
```

**Default page size:** 20. **Maximum page size:** 100.

### 11.2 Filtering

Filter parameters follow a consistent pattern:

| Filter Pattern | Example | Description |
|---------------|---------|-------------|
| Exact match | `?status=active` | Exact value match |
| Multiple values | `?status=active,suspended` | IN clause |
| Range | `?scoreMin=6.0&scoreMax=7.0` | Inclusive range |
| Date range | `?createdAfter=2026-06-01&createdBefore=2026-06-30` | ISO 8601 dates |
| Search | `?search=john` | Full-text search (if supported) |
| Boolean | `?isActive=true` | Boolean filter |

**Filter combination:** Multiple filters are combined with AND logic.

### 11.3 Sorting

**Default sort:** By `createdAt` DESC (newest first).

**Custom sort:**
```http
GET /api/v1/admin/users?sort=createdAt:desc&sort=status:asc
```

**Sortable fields:** Defined per endpoint in the API contract. Non-sortable fields return 400 with "FIELD_NOT_SORTABLE" error.

---

## 12. Rate Limiting Strategy

### 12.1 Rate Limiting Architecture

Rate limiting is enforced at the API Gateway layer before requests reach backend services.

**Algorithm:** Token bucket (per consumer key).

**Token bucket parameters:**
- Capacity: Maximum burst size.
- Rate: Tokens added per second (steady-state rate).
- Window: Rate limit resets every N seconds.

### 12.2 Rate Limit Tiers

| Tier | Rate (requests/second) | Burst | Applied To |
|------|----------------------|-------|------------|
| Internal service | 500 req/s | 1000 | mTLS-authenticated services |
| Admin (super) | 100 req/s | 200 | Super admin accounts |
| Admin (standard) | 50 req/s | 100 | Content managers, support |
| Admin (read-only) | 30 req/s | 60 | Analytics viewers |
| Premium user | 20 req/s | 40 | Paid tier users |
| Free user | 5 req/s | 10 | Free tier users |
| Unauthenticated | 1 req/s | 2 | Health checks only |

### 12.3 Per-Endpoint Rate Limits

In addition to per-tier limits, specific endpoints have specialized rate limits:

| Endpoint | Rate Limit | Rationale |
|----------|-----------|-----------|
| `POST /api/v1/evaluations` | 1 req/30s per user | Prevent excessive evaluation starts |
| `POST /api/v1/evaluations/{id}/submit` | 1 req/10s per user | Voice submission pacing |
| `POST /api/v1/admin/broadcast` | 1 req/10min | Prevent spam |
| `POST /api/v1/admin/questions/bulk-import` | 1 req/min | Resource-intensive operation |
| `POST /api/v1/bot/webhook` | 30 req/s per IP | Telegram's max delivery rate |
| `DELETE /api/v1/users/{id}` | 2 req/s per user | Prevent accidental mass deletion |

### 12.4 Rate Limit Response

When rate limit is exceeded:

```http
HTTP/1.1 429 Too Many Requests
X-RateLimit-Limit: 20
X-RateLimit-Remaining: 0
X-RateLimit-Reset: 1700003600
Retry-After: 30
```

```json
{
  "error": {
    "code": "RATE_LIMIT_EXCEEDED",
    "message": "You have exceeded the rate limit. Please retry after 30 seconds.",
    "details": "Limit: 20 requests per second. Reset at 2026-06-27T14:30:00Z.",
    "status": 429,
    "requestId": "req_abc123",
    "retryAfter": 30
  }
}
```

### 12.5 Rate Limit Violation Escalation

| Violations (rolling 1 hour) | Action |
|----------------------------|--------|
| 1-3 | Log warning, return 429 |
| 4-10 | Temporary IP block (10 minutes) |
| 11-50 | Extended block (1 hour), notify abuse team |
| 50+ | Permanent block, security incident |

---

## 13. API Versioning

### 13.1 Versioning Strategy

The system uses **URL path versioning** for external APIs and **header-based versioning** for internal APIs.

**External APIs (Admin, future client APIs):**
- Version in URL path: `/api/v1/users`, `/api/v2/users`.
- New major version = new URL path prefix.
- Old version maintained for minimum 6 months after new version release.

**Internal APIs (microservice-to-microservice):**
- Version in `Accept` header: `Accept: application/vnd.speakingchecker.v2+json`.
- Enables version negotiation without URL changes.
- Internal services may upgrade more aggressively (downtime windows coordinated).

### 13.2 Version Lifecycle

| Stage | Description | Duration |
|-------|-------------|----------|
| **Development** | Internal testing, not deployed | Until ready |
| **Preview** | Available to early adopters, documentation published | Min 2 weeks |
| **Stable** | Production-ready, full support | Until next version |
| **Deprecated** | Still functional, no new features | Min 6 months |
| **Sunset** | Removed from service | Date announced at deprecation |

### 13.3 What Constitutes a Major Version Change

**Major version increment (v1 → v2) required for:**
- Removing a required field from request schema.
- Changing a field's type (string → number).
- Changing an enum value set (removing values).
- Changing endpoint URL or HTTP method.
- Removing an endpoint entirely.
- Changing authentication requirements.
- Breaking pagination contract changes.

**Minor/patch version changes (no URL version change):**
- Adding new optional fields to request or response.
- Adding new endpoints.
- Adding new enum values.
- Relaxing validation rules.
- Performance improvements.
- Bug fixes.

### 13.4 Version Compatibility

- The API Gateway routes requests to the correct service version based on URL prefix.
- Multiple API versions run simultaneously during deprecation windows.
- The system maintains backward compatibility for at least 3 minor versions or 6 months (whichever is longer).

---

## 14. API Security

### 14.1 Transport Security

| Layer | Requirement | Implementation |
|-------|-------------|---------------|
| TLS | TLS 1.3 minimum | All public endpoints |
| Mutual TLS | Internal services | Service mesh with auto-rotated certs |
| Cipher suites | Modern AEAD ciphers only | `TLS_AES_128_GCM_SHA256`, `TLS_AES_256_GCM_SHA384` |
| HSTS | Enabled | `Strict-Transport-Security: max-age=31536000` |
| Certificate management | Automated rotation | Let's Encrypt or internal CA |

### 14.2 Input Validation

**Validation layers (enforced at API Gateway):**

| Layer | Validation | Failure Behavior |
|-------|-----------|-----------------|
| 1 | HTTP method validation | 405 Method Not Allowed |
| 2 | Content-Type header validation | 415 Unsupported Media Type |
| 3 | Request body size limit (10MB) | 413 Payload Too Large |
| 4 | JSON parsing validation | 400 Bad Request |
| 5 | Schema validation (OpenAPI) | 400 with validation errors |
| 6 | Business rule validation | 422 Unprocessable Entity |
| 7 | SQL injection pattern detection | 400 with security warning |
| 8 | XSS pattern detection | 400 with security warning |

### 14.3 Security Headers

All API responses include:

```http
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Content-Security-Policy: default-src 'none'
X-XSS-Protection: 1; mode=block
Cache-Control: no-store (for authenticated endpoints)
```

### 14.4 Audit Logging

Every API request is logged with:

| Field | Description |
|-------|-------------|
| `timestamp` | Request receipt time (ISO 8601) |
| `method` | HTTP method |
| `path` | Request path (not including query params with PII) |
| `statusCode` | HTTP response status code |
| `correlationId` | Request trace ID |
| `userId` | Authenticated user (or anonymous marker) |
| `clientIp` | Client IP address (anonymized for non-admin) |
| `userAgent` | Client user agent string |
| `latencyMs` | Request processing time |
| `resourceId` | Affected resource ID (if applicable) |
| `errorCode` | Error code (if applicable) |

### 14.5 DDoS Protection

| Layer | Protection | Implementation |
|-------|-----------|---------------|
| Network | Volumetric DDoS | Cloud provider DDoS mitigation |
| Transport | Connection limits | Max connections per IP: 100 |
| Application | Rate limiting | Token bucket per consumer key |
| Application | Request size limit | 10MB max body size |
| Application | Slow loris protection | Request timeout: 30s |
| Application | WAF rules | OWASP top 10 protection |

---

## 15. WebSocket / Real-time API

### 15.1 WebSocket Endpoints

**Endpoint:** `wss://api.prod.speakingchecker.com/ws/v1`

**Authentication:** WebSocket connection authenticated via JWT token in query string:
```
wss://api.prod.speakingchecker.com/ws/v1?token=eyJhbGci...
```

**Connection lifecycle:**
1. Client connects with JWT token.
2. Server validates token, establishes connection.
3. Server sends `connection_ack` message.
4. Bidirectional communication established.
5. Client or server may initiate close.
6. Server supports reconnection with last-event-id.

### 15.2 Event Types

**Server → Client events:**

| Event | Payload | Trigger |
|-------|---------|---------|
| `evaluation.status` | `{evaluationId, status, progress}` | Evaluation pipeline progress |
| `evaluation.complete` | `{evaluationId, bandScore}` | Evaluation completed |
| `notification` | `{type, title, body}` | New notification for user |
| `progress.update` | `{dimension, newScore, trend}` | User progress milestone |
| `subscription.change` | `{newTier, effectiveDate}` | Subscription status change |
| `broadcast` | `{title, body}` | Admin broadcast message |

**Client → Server events:**

| Event | Payload | Purpose |
|-------|---------|---------|
| `ping` | `{}` | Keep-alive |
| `subscribe` | `{topics: ["evaluation.123", "notifications"]}` | Subscribe to specific topics |
| `unsubscribe` | `{topics: ["evaluation.123"]}` | Unsubscribe from topics |

### 15.3 WebSocket Protocol

**Message format (JSON):**
```json
{
  "type": "event",
  "event": "evaluation.status",
  "data": { ... },
  "id": "evt_abc123",
  "timestamp": "2026-06-27T14:30:00Z"
}
```

**Acknowledgments:**
- Server acknowledges client messages with `ack` event containing the message `id`.
- Client should acknowledge server messages (optional, for at-least-once delivery).

**Reconnection:**
- Client sends `last_event_id` on reconnection.
- Server replays missed events from a buffer (1-minute window).
- Reconnection is fully transparent for the user.

### 15.4 Connection Management

| Parameter | Value |
|-----------|-------|
| Max connections per user | 3 |
| Idle timeout | 10 minutes |
| Ping interval | 30 seconds |
| Max message size | 64KB |
| Replay buffer | 1 minute |
| Concurrent connections (peak) | 10,000 |

---

## 16. API Contracts & Schema Definitions

### 16.1 Approach

All API contracts are defined using OpenAPI 3.1.0 specification. The full OpenAPI specification is maintained as a separate file (`api-spec.yaml`) that serves as the single source of truth for all API contracts.

This section summarizes the key schema definitions referenced across the API surface.

### 16.2 Core Object Schemas

**User (standard view):**
```json
{
  "type": "object",
  "required": ["id", "telegramUserId", "firstName", "languagePreference", "accountStatus", "createdAt"],
  "properties": {
    "id": {"type": "string", "format": "uuid", "description": "System user ID"},
    "telegramUserId": {"type": "integer", "description": "Telegram user ID (masked in admin view)"},
    "telegramUsername": {"type": "string", "nullable": true, "description": "Telegram @username"},
    "firstName": {"type": "string", "description": "User's first name"},
    "languagePreference": {"type": "string", "enum": ["en"], "description": "UI language preference"},
    "accountStatus": {"type": "string", "enum": ["active", "suspended", "deleted"]},
    "tier": {"type": "string", "enum": ["free", "pro", "enterprise"], "description": "Current subscription tier"},
    "evaluationCount": {"type": "integer", "minimum": 0},
    "lastBandScore": {"type": "number", "nullable": true, "minimum": 0, "maximum": 9},
    "createdAt": {"type": "string", "format": "date-time"},
    "lastEvaluationAt": {"type": "string", "format": "date-time", "nullable": true}
  }
}
```

**EvaluationSession:**
```json
{
  "type": "object",
  "required": ["id", "userId", "mode", "status", "startedAt"],
  "properties": {
    "id": {"type": "string", "format": "uuid"},
    "userId": {"type": "string", "format": "uuid"},
    "mode": {"type": "string", "enum": ["quick", "full", "focused"]},
    "focusedDimension": {"type": "string", "nullable": true, "enum": ["pronunciation", "fluency", "grammar", "vocabulary", "coherence"]},
    "status": {"type": "string", "enum": ["started", "in_progress", "completed", "abandoned", "failed"]},
    "bandScore": {"type": "number", "nullable": true, "minimum": 0, "maximum": 9},
    "bandScoreConfidence": {"type": "number", "nullable": true, "minimum": 0, "maximum": 1},
    "cefrLevel": {"type": "string", "nullable": true, "enum": ["A1", "A2", "B1", "B2", "C1", "C2"]},
    "totalSpeechDurationSeconds": {"type": "number", "nullable": true, "minimum": 0},
    "totalWordCount": {"type": "integer", "nullable": true, "minimum": 0},
    "startedAt": {"type": "string", "format": "date-time"},
    "completedAt": {"type": "string", "format": "date-time", "nullable": true},
    "processingLatencyMs": {"type": "integer", "nullable": true, "minimum": 0}
  }
}
```

**DimensionScore:**
```json
{
  "type": "object",
  "required": ["dimension", "score", "confidence"],
  "properties": {
    "dimension": {"type": "string", "enum": ["pronunciation", "fluency", "grammar", "vocabulary", "coherence", "confidence_delivery"]},
    "score": {"type": "number", "minimum": 0, "maximum": 9},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    "strongestAspect": {"type": "string", "nullable": true},
    "weakestAspect": {"type": "string", "nullable": true}
  }
}
```

**FeedbackReport:**
```json
{
  "type": "object",
  "required": ["evaluationId", "messages", "exercises"],
  "properties": {
    "evaluationId": {"type": "string", "format": "uuid"},
    "messages": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["priority", "content", "parseMode"],
        "properties": {
          "priority": {"type": "integer", "minimum": 1, "maximum": 6},
          "content": {"type": "string", "maxLength": 4096},
          "parseMode": {"type": "string", "enum": ["HTML", "Markdown", "None"]}
        }
      }
    },
    "exercises": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["focusArea", "title", "instructions"],
        "properties": {
          "focusArea": {"type": "string", "enum": ["vocabulary", "grammar", "fluency", "pronunciation", "coherence"]},
          "title": {"type": "string"},
          "instructions": {"type": "string"},
          "difficulty": {"type": "string", "enum": ["beginner", "intermediate", "advanced"]},
          "estimatedMinutes": {"type": "integer", "minimum": 1, "maximum": 30}
        }
      }
    },
    "generatedAt": {"type": "string", "format": "date-time"}
  }
}
```

### 16.3 Pagination Schema

```json
{
  "PaginationMetadata": {
    "type": "object",
    "required": ["page", "pageSize", "totalItems", "totalPages", "hasNext", "hasPrevious"],
    "properties": {
      "page": {"type": "integer", "minimum": 1},
      "pageSize": {"type": "integer", "minimum": 1, "maximum": 100},
      "totalItems": {"type": "integer", "minimum": 0},
      "totalPages": {"type": "integer", "minimum": 0},
      "hasNext": {"type": "boolean"},
      "hasPrevious": {"type": "boolean"}
    }
  }
}
```

### 16.4 Error Schema

```json
{
  "ErrorResponse": {
    "type": "object",
    "required": ["error"],
    "properties": {
      "error": {
        "type": "object",
        "required": ["code", "message", "status"],
        "properties": {
          "code": {"type": "string"},
          "message": {"type": "string"},
          "details": {"type": "string"},
          "status": {"type": "integer", "minimum": 100, "maximum": 599},
          "requestId": {"type": "string"},
          "correlationId": {"type": "string"},
          "errors": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "field": {"type": "string"},
                "message": {"type": "string"},
                "code": {"type": "string"}
              }
            }
          }
        }
      }
    }
  }
}
```

---

## 17. API Documentation Standards

### 17.1 Documentation Requirements

Every API endpoint must be documented with:

1. **Purpose**: One-sentence description of what the endpoint does.
2. **Path and method**: Full URL pattern and HTTP method.
3. **Authentication**: Required authentication method.
4. **Request parameters**: Path, query, header, and body parameters with types and validation rules.
5. **Request body schema**: JSON Schema reference for POST/PUT/PATCH.
6. **Response schema**: JSON Schema for success response.
7. **Error responses**: All possible error codes and their meanings.
8. **Rate limit**: Per-endpoint rate limit information.
9. **Idempotency**: Whether the endpoint supports idempotency keys.
10. **Example**: Curl example with request/response.

### 17.2 OpenAPI Specification

- The complete API specification is maintained as OpenAPI 3.1.0 YAML.
- File location: `docs/api/api-spec.yaml`.
- Generated from code (annotation-based) or manually maintained (contract-first).
- Published to an internal API documentation portal (Swagger UI or equivalent).

**OpenAPI spec requirements:**
- Every endpoint must have a `summary` and `description`.
- Every parameter must have a `description` and `schema`.
- Every response must have a `description` and `content` type.
- Every schema must be defined in `components/schemas` and referenced by `$ref`.
- External documentation links for complex business logic.

### 17.3 API Changelog

| Version | Date | Changes |
|---------|------|---------|
| v1.0 | 2026-06-27 | Initial API specification |
| v1.1 | TBD | [Future minor changes] |

---

## 18. API Testing Strategy

### 18.1 Testing Pyramid

```
            ┌────────────────────────────────────────────────┐
            /         Production Canary Testing               /  ← Rare, automated
           └────────────────────────────────────────────────┘
            ┌────────────────────────────────────────────────┐
            /         Integration Testing (API contracts)     /  ← Every deploy
           └────────────────────────────────────────────────┘
            ┌────────────────────────────────────────────────┐
            /         Contract Testing (consumer-driven)      /  ← Every change
           └────────────────────────────────────────────────┘
            ┌────────────────────────────────────────────────┐
            /           API Unit Tests (per endpoint)         /  ← Every change
           └────────────────────────────────────────────────┘
            ┌────────────────────────────────────────────────┐
            /          Schema Validation Tests                /  ← Every change
           └────────────────────────────────────────────────┘
```

### 18.2 Schema Validation Tests

**Scope:** Validate that API responses match the OpenAPI schema.

**Test cases:**
- Every endpoint returns valid JSON matching the schema.
- Required fields are always present.
- Optional fields are nullable when appropriate.
- Enum values are within the defined set.
- Numeric fields respect min/max constraints.
- Array fields respect minItems/maxItems.
- Date/time fields are valid ISO 8601.

**Automation:** Run as part of CI/CD pipeline. Every schema change triggers a full schema validation run.

### 18.3 API Unit Tests

**Scope:** Test individual endpoint logic in isolation (with mocked dependencies).

**Coverage requirements:**
- Every endpoint: happy path test.
- Every endpoint: all error response tests (400, 401, 403, 404, 409, 422, 429, 500).
- Every validation rule: at least one test for valid and one for invalid input.
- Every business rule: at least one test per rule.
- Every pagination variant: at least one test.
- Edge cases: empty lists, large payloads, special characters, boundary values.

### 18.4 Contract Testing

**Consumer-driven contracts (CDC):**
- Each API consumer (Telegram Bot Interface, Admin Dashboard, Analytics Pipeline) defines the contract it expects.
- Contracts are tested on every deploy to ensure the API still satisfies all consumers.
- Breaking changes are detected before deployment.

**Provider contracts:**
- The API Gateway publishes its contract (OpenAPI spec).
- Consumers validate against this contract during their own CI/CD.
- Contract mismatches are caught before consumers deploy.

### 18.5 Integration Testing

**Scope:** Test end-to-end API workflows across multiple services.

**Critical integration tests:**
- User registration → evaluation start → voice submission → processing → results → feedback.
- Admin login → user lookup → user suspension.
- Question CRUD → question selection → question usage tracking.
- Rate limit enforcement → 429 response → retry-after header.
- Authentication failure → 401 response → retry.

**Test environment:** Dedicated integration test environment with test data and mocked external dependencies (Telegram API, AI services).

### 18.6 Performance Testing

| Test Type | Target | Frequency |
|-----------|--------|-----------|
| Load test | 10x expected peak load | Every major release |
| Stress test | Identify breaking point | Quarterly |
| Endurance test | 24-hour sustained load | Pre-launch and quarterly |
| Latency test | P50/P95/P99 under load | Every release |
| Burst test | Sudden traffic spike handling | Quarterly |

**Performance targets:**
- API Gateway: 10,000 req/s baseline.
- Bot API endpoints: P99 < 100ms.
- Admin API endpoints: P99 < 500ms.
- Analytics API endpoints: P99 < 5s.
- All endpoints: Error rate < 0.1% under 10x load.

---

## 19. API Monitoring & Observability

### 19.1 Metrics

| Metric | Type | Description |
|--------|------|-------------|
| `api_requests_total` | Counter | Total requests by endpoint, method, status |
| `api_request_duration_seconds` | Histogram | Request latency by endpoint (P50/P95/P99) |
| `api_request_size_bytes` | Histogram | Request body size distribution |
| `api_response_size_bytes` | Histogram | Response body size distribution |
| `api_rate_limit_exceeded_total` | Counter | Rate limit violations by consumer |
| `api_authentication_failures_total` | Counter | Auth failures by reason |
| `api_validation_errors_total` | Counter | Validation errors by field |
| `api_upstream_failures_total` | Counter | Upstream service failures |
| `api_upstream_duration_seconds` | Histogram | Upstream call latency |
| `api_active_connections` | Gauge | Active WebSocket connections |
| `api_circuit_breaker_status` | Gauge | Circuit breaker state (0=closed, 1=open) |
| `api_cache_hit_ratio` | Gauge | Cache hit rate for cached endpoints |

### 19.2 Distributed Tracing

All API requests generate trace spans that are collected by the tracing infrastructure (OpenTelemetry + Jaeger/Zipkin).

**Span attributes:**
- `http.method`: HTTP method.
- `http.url`: Request URL (sanitized).
- `http.status_code`: Response status code.
- `http.request_id`: Internal request ID.
- `http.correlation_id`: Correlation ID.
- `endpoint.id`: Endpoint identifier (from registry).
- `consumer.id`: Consumer identifier (from auth).
- `error.code`: Error code (if applicable).

**Sampling strategy:**
- Errors: 100% sampled.
- High-value endpoints (evaluation start, submission): 100% sampled.
- All other traffic: 10% adaptive sampling.

### 19.3 Logging

**Access logs** (every request):
```json
{
  "timestamp": "2026-06-27T14:30:00.123Z",
  "level": "info",
  "type": "api_access",
  "method": "GET",
  "path": "/api/v1/users/abc-123",
  "status": 200,
  "latency_ms": 45,
  "correlation_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "consumer_id": "user_xyz",
  "consumer_type": "bot",
  "client_ip": "203.0.113.42",
  "user_agent": "TelegramBot/1.0",
  "response_size_bytes": 1234
}
```

**Error logs** (non-200 responses):
Include full request and response details for debugging. PII redacted automatically.

### 19.4 Alerts

| Alert | Condition | Severity | Response |
|-------|-----------|----------|----------|
| High error rate | Error rate > 5% for 5 minutes | Critical | On-call engineer |
| High latency | P99 > 5s for 5 minutes | Critical | On-call engineer |
| Rate limit flood | > 100 rate limit violations/minute | Warning | Investigate source |
| Upstream failure | Upstream error rate > 10% | Critical | Circuit breaker |
| Auth spike | > 10 auth failures/minute | Warning | Security investigation |
| Low cache hit | Cache hit ratio < 50% for cached endpoints | Warning | Review caching strategy |
| Webhook backlog | Telegram pending_update_count > 1000 | Critical | Scale webhook processing |
| Circuit breaker open | Any circuit breaker open for > 1 minute | Critical | On-call engineer |

---

## 20. API Lifecycle Management

### 20.1 API Design Process

**New API endpoint process:**
1. **Request**: Consumer identifies need → files API request.
2. **Design**: API Architect designs endpoint → produces OpenAPI spec.
3. **Review**: Peer review (API consumption team, security, operations).
4. **Prototype**: Implement endpoint behind feature flag.
5. **Test**: Schema tests, unit tests, integration tests.
6. **Document**: Update OpenAPI spec, changelog, internal docs.
7. **Deploy**: Canary deploy → monitor → full rollout.
8. **Monitor**: Verify metrics, trace first consumer requests.

**API change process (existing endpoint):**
1. **Assess**: Is this a breaking change? If yes, create new version.
2. **Design**: Update OpenAPI spec with new fields/behavior.
3. **Communicate**: Notify all consumers of upcoming change.
4. **Implement**: Make change with backward compatibility.
5. **Test**: Contract tests verify no consumer breakage.
6. **Deploy**: Monitor for consumer errors.
7. **Deprecate**: If applicable, follow deprecation process.

### 20.2 API Deprecation Process

**Phase 1 — Announce:**
- Add `Deprecation` header to responses: `Deprecation: true`.
- Add `Sunset` header: `Sunset: Sat, 27 Dec 2026 23:59:59 GMT`.
- Publish migration guide.
- Notify all known consumers.

**Phase 2 — Soft deprecation:**
- Endpoint still functional.
- Response includes warning header: `Warning: 299 - "This endpoint is deprecated. Use /v2/..."`.
- Monitoring for continued usage.

**Phase 3 — Sunset:**
- Endpoint returns 410 Gone.
- Error response includes migration information.
- Legacy traffic fails gracefully with clear guidance.

**Timeline:**
- Deprecation announcement to sunset: Minimum 6 months.
- Grace period for critical consumers: Up to 12 months (with approval).

### 20.3 API Governance

| Artifact | Owner | Review Frequency |
|----------|-------|-----------------|
| OpenAPI specification | API Architect | Every endpoint change |
| API changelog | API Architect | Every release |
| API consumer registry | Platform Team | Quarterly |
| Rate limit configuration | Security Team | Monthly |
| Authentication/authorization model | Security Team | Quarterly |
| API performance benchmarks | Engineering | Monthly |
| Deprecation tracker | API Architect | Monthly |

---

## 21. Standard Error Codes & Messages

### 21.1 General Error Codes

| Code | HTTP Status | Description | Typical Resolution |
|------|-------------|-------------|-------------------|
| `INTERNAL_ERROR` | 500 | Unexpected server error | Retry, contact support if persists |
| `SERVICE_UNAVAILABLE` | 503 | Service temporarily unavailable | Retry with backoff |
| `GATEWAY_TIMEOUT` | 504 | Upstream service timeout | Retry with backoff |
| `BAD_GATEWAY` | 502 | Upstream service failure | Retry, contact support if persists |
| `NOT_IMPLEMENTED` | 501 | Endpoint not yet implemented | Check API version |
| `METHOD_NOT_ALLOWED` | 405 | HTTP method not supported | Check API documentation |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | Content-Type not supported | Use application/json |
| `PAYLOAD_TOO_LARGE` | 413 | Request body exceeds size limit | Reduce payload size |

### 21.2 Authentication Error Codes

| Code | HTTP Status | Description | Typical Resolution |
|------|-------------|-------------|-------------------|
| `MISSING_AUTH_HEADER` | 401 | Authorization header missing | Include Authorization header |
| `INVALID_AUTH_FORMAT` | 401 | Authorization header format invalid | Use "Bearer <token>" format |
| `INVALID_TOKEN` | 401 | Token is invalid or malformed | Obtain a valid token |
| `TOKEN_EXPIRED` | 401 | Token has expired | Refresh the token |
| `TOKEN_REVOKED` | 401 | Token has been revoked | Obtain a new token |
| `INSUFFICIENT_SCOPE` | 403 | Token lacks required scope | Request elevated permissions |
| `FORBIDDEN` | 403 | Authenticated but not authorized | Check permissions |
| `MFA_REQUIRED` | 403 | Multi-factor authentication needed | Complete MFA challenge |

### 21.3 Validation Error Codes

| Code | HTTP Status | Description | Typical Resolution |
|------|-------------|-------------|-------------------|
| `VALIDATION_ERROR` | 400 | Request body failed validation | Check errors array for details |
| `INVALID_FIELD` | 400 | Field contains invalid value | Check field constraints |
| `MISSING_REQUIRED_FIELD` | 400 | Required field is missing | Include the required field |
| `INVALID_FORMAT` | 400 | Field format is incorrect | Check format constraints (email, UUID, etc.) |
| `OUT_OF_RANGE` | 400 | Field value out of allowed range | Check min/max constraints |
| `INVALID_ENUM_VALUE` | 400 | Field value not in allowed set | Check allowed enum values |
| `UNEXPECTED_FIELD` | 400 | Unexpected field in request | Remove or rename the field |
| `INVALID_QUERY_PARAMETER` | 400 | Query parameter invalid | Check parameter constraints |

### 21.4 Resource Error Codes

| Code | HTTP Status | Description | Typical Resolution |
|------|-------------|-------------|-------------------|
| `RESOURCE_NOT_FOUND` | 404 | Requested resource not found | Verify resource ID |
| `RESOURCE_ALREADY_EXISTS` | 409 | Resource already exists | Use unique identifier |
| `RESOURCE_CONFLICT` | 409 | Resource state conflict | Check current state |
| `RESOURCE_GONE` | 410 | Resource has been deleted | Resource no longer available |
| `RESOURCE_NOT_ACTIVE` | 422 | Resource is not in active state | Activate resource first |

### 21.5 Business Logic Error Codes

| Code | HTTP Status | Description | Typical Resolution |
|------|-------------|-------------|-------------------|
| `QUOTA_EXCEEDED` | 422 | User has exceeded usage quota | Upgrade tier or wait for reset |
| `RATE_LIMIT_EXCEEDED` | 429 | Rate limit exceeded | Wait and retry (check Retry-After) |
| `EVALUATION_IN_PROGRESS` | 409 | User already has evaluation in progress | Complete or cancel current evaluation |
| `VOICE_PROCESSING_FAILED` | 422 | Voice message could not be processed | Re-record in better conditions |
| `AUDIO_QUALITY_TOO_LOW` | 422 | Audio quality below minimum threshold | Re-record in quieter environment |
| `LANGUAGE_NOT_SUPPORTED` | 422 | Detected language is not English | Record response in English |
| `RESPONSE_TOO_SHORT` | 422 | Response is too short for evaluation | Provide longer response |
| `RESPONSE_TOO_LONG` | 422 | Response exceeds maximum duration | Shorten response |
| `SUBSCRIPTION_EXPIRED` | 422 | User's subscription has expired | Renew subscription |
| `FEATURE_NOT_AVAILABLE` | 422 | Requested feature not in user's tier | Upgrade subscription |
| `IDEMPOTENCY_KEY_REUSED` | 409 | Idempotency key already used with different request | Use new idempotency key |
| `MAINTENANCE_MODE` | 503 | System is in maintenance mode | Try again later |

---

## 22. Performance & SLA Targets

### 22.1 Latency Targets

| API Domain | P50 Target | P95 Target | P99 Target | Measurement Period |
|-----------|-----------|-----------|-----------|-------------------|
| Bot API (send message) | 50ms | 100ms | 200ms | 1 minute |
| Bot API (webhook) | 10ms | 50ms | 100ms | 1 minute |
| User API | 30ms | 80ms | 150ms | 1 minute |
| Evaluation API | 100ms | 300ms | 500ms | 1 minute |
| Admin API (read) | 100ms | 300ms | 500ms | 1 minute |
| Admin API (write) | 200ms | 500ms | 1s | 1 minute |
| Analytics API | 1s | 5s | 10s | 5 minutes |
| Internal service mesh | 20ms | 50ms | 100ms | 1 minute |

### 22.2 Throughput Targets

| Metric | MVP Target | Growth Target (Month 6) | Scale Target (Year 2) |
|--------|-----------|------------------------|----------------------|
| Peak bot webhook throughput | 30 req/s | 100 req/s | 500 req/s |
| Peak evaluation submissions | 10 req/s | 50 req/s | 200 req/s |
| Peak admin API throughput | 50 req/s | 100 req/s | 500 req/s |
| Peak analytics API throughput | 5 req/s | 10 req/s | 50 req/s |
| Concurrent WebSocket connections | 1,000 | 5,000 | 10,000 |
| Total API throughput (gateway) | 500 req/s | 2,000 req/s | 10,000 req/s |

### 22.3 Availability Targets

| Component | Uptime Target | Allowed Downtime/Year | SLA Class |
|-----------|-------------|----------------------|-----------|
| API Gateway | 99.99% | 52 minutes | Platinum |
| Bot API | 99.95% | 4.4 hours | Gold |
| User API | 99.95% | 4.4 hours | Gold |
| Evaluation API | 99.9% | 8.8 hours | Silver |
| Admin API | 99.5% | 44 hours | Bronze |
| Analytics API | 99.0% | 88 hours | Self-serve |

### 22.4 SLA Violation Remediation

| SLA Miss | Consequence |
|----------|------------|
| > 10% above P95 latency target for 1 hour | Engineering review, incident report |
| Availability below target for any month | Post-mortem, remediation plan |
| Data loss (any amount) | Critical incident, root cause analysis |
| PII leak | Security incident, mandatory reporting |

---

## 23. Backward Compatibility Strategy

### 23.1 Compatibility Guarantees

**What is guaranteed:**
- API endpoints will not be removed without 6 months' notice.
- Request/response field types will not change.
- Required fields will not be made optional (they may be marked as deprecated).
- Existing enum values will not be removed.
- Authentication methods will not change without 6 months' notice.
- Rate limit tiers will not become more restrictive without 3 months' notice.

**What is NOT guaranteed (may change without notice):**
- Response times and latency (continuous improvement target).
- Error messages and error detail content (error codes are stable).
- Internal microservice APIs (no backward compatibility guarantee for non-public endpoints).
- Caching behavior (responses may be served from cache without notice).
- Default pagination size (may be adjusted for performance).

### 23.2 Breaking Change Process

**Step 1 — Assessment:**
- Identify all consumers of the affected endpoint.
- Assess impact on each consumer.
- Determine if the change can be made backward-compatible.

**Step 2 — Communication:**
- Notify all consumers at least 3 months before the change.
- Publish migration guide with before/after examples.
- Offer migration support (office hours, dedicated Slack channel).

**Step 3 — Dual support:**
- Old and new versions run simultaneously.
- Old version maintains full functionality.
- New version is available for adoption.

**Step 4 — Migration:**
- Consumers migrate to new version at their own pace.
- Old version remains available for minimum 6 months after new version release.
- Extensions available for critical consumers.

**Step 5 — Sunset:**
- Old version returns 410 Gone.
- Error response includes link to new version documentation.
- Traffic monitoring continues for 1 month to catch late consumers.

### 23.3 Deprecated Field Handling

**Deprecation lifecycle:**
1. Field marked as `deprecated: true` in OpenAPI spec.
2. Response includes `Warning` header for deprecated field usage.
3. Documentation marks field with deprecation notice and migration path.
4. After 6 months: field returns `null` (if reading), ignored (if writing).
5. After 12 months: field removed from schema.

---

## 24. Future API Extensions

### 24.1 Phase 2 API Extensions

| Endpoint | Purpose | Consumer |
|----------|---------|----------|
| `POST /api/v1/payments/create-checkout` | Create Stripe checkout session | Bot, Web App |
| `POST /api/v1/payments/webhook` | Payment provider webhook | Stripe |
| `GET /api/v1/subscriptions/my` | Get current user subscription | Bot |
| `POST /api/v1/subscriptions/cancel` | Cancel subscription | Bot |
| `GET /api/v1/evaluations/compare` | Compare two evaluation sessions | Bot |
| `GET /api/v1/users/{id}/achievements` | Get user achievements | Bot |
| `POST /api/v1/bot/send-scheduled` | Schedule notification | Internal |

### 24.2 Teacher Dashboard API

Future endpoints for teacher functionality:

| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/teacher/groups` | Create student group |
| `GET /api/v1/teacher/groups` | List teacher's groups |
| `POST /api/v1/teacher/assignments` | Create assignment |
| `GET /api/v1/teacher/assignments/{id}/results` | Get assignment results |
| `GET /api/v1/teacher/students/{id}/progress` | Get individual student progress |
| `POST /api/v1/teacher/notes` | Add teacher note on student |

### 24.3 Multi-Language API

Future endpoints for localization:

| Endpoint | Purpose |
|----------|---------|
| `GET /api/v1/localizations/{locale}` | Get UI strings for locale |
| `PUT /api/v1/localizations/{locale}` | Update UI strings |
| `POST /api/v1/assessments` | Create non-IELTS assessment type |
| `GET /api/v1/assessments/{type}/criteria` | Get scoring criteria for assessment type |

### 24.4 Marketplace API

Future endpoints for speaking marketplace:

| Endpoint | Purpose |
|----------|---------|
| `GET /api/v1/tutors` | List available tutors |
| `POST /api/v1/bookings` | Book tutoring session |
| `GET /api/v1/bookings` | Get user's bookings |
| `POST /api/v1/reviews` | Submit tutor review |

### 24.5 Enterprise API

Future endpoints for enterprise customers:

| Endpoint | Purpose |
|----------|---------|
| `POST /api/v1/enterprise/institutions` | Create institution account |
| `GET /api/v1/enterprise/institutions/{id}/usage` | Get usage report |
| `POST /api/v1/enterprise/institutions/{id}/seats` | Manage seat allocation |
| `GET /api/v1/enterprise/reports/*` | Enterprise reporting suite |

---

## 25. Final API Design Review

### 25.1 Design Strengths

1. **Comprehensive coverage**: All 108 endpoints across 6 API domains are fully specified with purpose, authentication, rate limits, and contracts.
2. **Consumer-aware design**: Each API domain is designed for its specific consumer with appropriate performance, security, and ergonomic trade-offs.
3. **Security by design**: Authentication (4 methods), authorization (RBAC with scopes), rate limiting (3 tiers + per-endpoint), and audit logging are built into the API Gateway.
4. **Observability foundation**: Every request is traced, logged, metered, and monitored. Metrics, traces, and logs are standardized.
5. **Backward compatibility discipline**: Clear deprecation lifecycle, breaking change process, and compatibility guarantees protect consumers.
6. **Async-first processing**: Evaluation pipeline uses asynchronous processing with job tracking, idempotency, and webhook-style completion notification.
7. **Real-time capability**: WebSocket/SSE support for real-time evaluation progress and notifications.

### 25.2 Design Weaknesses

1. **Internal API coupling**: AI microservices use a shared schema for evaluation results. Schema changes require coordination across all services.
2. **Admin API surface breadth**: With 22+ admin endpoints, the admin API is large. Some endpoints may be underutilized, adding maintenance burden.
3. **WebSocket complexity**: Real-time support adds operational complexity (connection management, reconnection, replay buffers) for an MVP feature that may not be immediately needed.
4. **Missing webhook consumer signatures**: Outgoing webhooks (for enterprise integrations) have defined endpoints but no signature/verification scheme specified.
5. **No rate limit for internal AI services**: AI microservice APIs rely on mTLS authentication without specific rate limits. A misbehaving service could overwhelm downstream AI processing.
6. **No API key rotation schedule**: API keys for analytics and future external consumers have a "rotate on security event" policy but no automated rotation schedule.

### 25.3 Improvement Opportunities

1. **Simplify AI service contract**: Consider a gRPC/Protobuf contract for AI microservices instead of JSON over HTTP for lower latency and stronger typing.
2. **Admin API consolidation**: Merge less-frequently-used admin endpoints (feature flags, system config) into a single config management endpoint with resource-based access.
3. **WebSocket deferment**: Consider deferring WebSocket support to Phase 2. Use polling for evaluation progress in MVP (simpler, sufficient for expected load).
4. **Webhook signature specification**: Define the HMAC signing scheme for outgoing webhooks (similar to Stripe's webhook signature pattern).
5. **Internal rate limiting**: Add per-service rate limits for AI microservice APIs, with automatic backpressure to the Processing Orchestrator.
6. **Automated key rotation**: Implement 90-day automated API key rotation with a 7-day overlap period for key transitions.

### 25.4 API Design Maturity Score: 7.5/10

**Rationale:**
- **Contract completeness (8/10)**: All endpoints are defined with purpose, auth, rate limits, and schemas. Missing: detailed OpenAPI 3.1 YAML specification file.
- **Security (8/10)**: Strong authentication model, input validation layers, rate limiting, audit logging. Weakness: no automated API key rotation.
- **Performance design (7/10)**: Latency targets are set, gateway architecture is scalable. Weakness: no specific caching strategy for each endpoint class.
- **Consumer experience (8/10)**: Consistent patterns, predictable error codes, clear deprecation policy. Strong consumer focus.
- **Operational readiness (7/10)**: Monitoring, logging, and tracing are well-defined. Weakness: WebSocket operational complexity for MVP.
- **Future extensibility (7/10)**: Future API domains are mapped. Weakness: no formal API extension mechanism (plugin architecture).

### 25.5 Pre-Implementation Checklist

| # | Item | Owner | Priority |
|---|------|-------|----------|
| 1 | **Create OpenAPI 3.1 YAML specification** from this document | API Architect | P0 |
| 2 | **Implement API Gateway routing** with all defined domains | Engineering | P0 |
| 3 | **Build authentication pipeline** (JWT, OIDC, mTLS, API Key) | Engineering | P0 |
| 4 | **Implement rate limiting middleware** in API Gateway | Engineering | P0 |
| 5 | **Build input validation layer** (JSON Schema validation) | Engineering | P0 |
| 6 | **Implement correlation ID propagation** across all services | Engineering | P0 |
| 7 | **Build structured logging pipeline** for API access logs | Engineering | P0 |
| 8 | **Implement idempotency middleware** for POST/PUT/PATCH | Engineering | P0 |
| 9 | **Set up Prometheus metrics** for all API endpoints | Engineering | P0 |
| 10 | **Create bot interface service** with Telegram API client | Engineering | P0 |
| 11 | **Implement internal service mesh** with mTLS | Engineering | P1 |
| 12 | **Build admin dashboard API** with OIDC auth | Engineering | P1 |
| 13 | **Set up API documentation portal** (Swagger UI) | Engineering | P1 |
| 14 | **Implement distributed tracing** (OpenTelemetry) | Engineering | P1 |
| 15 | **Build API contract tests** for all endpoints | QA | P1 |
| 16 | **Create API consumer registry** for deprecation notifications | Platform | P1 |
| 17 | **Implement WebSocket server** (deferred to Phase 2 if not MVP-critical) | Engineering | P2 |
| 18 | **Create load testing scripts** for all API domains | QA | P2 |
| 19 | **Implement API key management** with automated rotation | Security | P2 |
| 20 | **Build API changelog** and version tracking | API Architect | P2 |

---

*End of Document*

**Document Version History:**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | June 27, 2026 | API Architect | Initial API Design Specification creation |
