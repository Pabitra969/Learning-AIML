# C1 + C2: Common / Shared Modules — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Modules:** C1 (Notification & Alert Engine) + C2 (Audit & Change History Engine)
> **Target:** Shared backend infrastructure consumed by Merchant & Admin apps
> **Depends On:** M2 (Authentication)

---

## C1: Notification & Alert Engine

### 1. Objective
Build a centralized notification system that proactively surfaces important platform events to both merchants (via merchant-web) and admins (via admin-web). Merchants should not need to log in to discover problems — the platform pushes alerts to them.

### 1.5 Tech Stack & Library Versions

| Component | Library | Version | Purpose |
|-----------|---------|---------|---------|
| Backend | NestJS | `11.1.x` | Core API and services |
| Realtime | Socket.IO | `4.8.x` | WebSocket pushed notifications |
| Queue | BullMQ | `5.71.x` | Email & Slack digest worker |
| Database | PostgreSQL + TypeORM | `18.x` / `0.3.x` | Audit trailing and alerts |

---

## 2. User Stories

| ID | As a... | I want to... | So that... |
|----|---------|-------------|------------|
| C1-US1 | Merchant | See in-app notifications when sync fails | I can fix data issues quickly |
| C1-US2 | Merchant | Receive email digests for critical alerts | I know about problems even when not logged in |
| C1-US3 | Merchant | Configure which notification types I receive | I only get relevant alerts |
| C1-US4 | Merchant | Mark notifications as read/unread | I can track what I've reviewed |
| C1-US5 | Admin | Receive platform-wide alerts (sync failures, queue backlogs) | I can proactively resolve issues |
| C1-US6 | Admin | Route alerts to Slack/email/PagerDuty | The right team gets notified immediately |

### 3. Notification Event Types

#### Merchant Notifications
| Event Category | Specific Events | Default Severity |
|---------------|----------------|-----------------|
| **Data Source** | Sync failed, Sync completed, Source stale (>7 days) | CRITICAL, INFO, WARNING |
| **Product Sync** | Sync failed, Import errors, Schema validation failed | CRITICAL, WARNING, WARNING |
| **Chatbot** | Deployment misconfigured, Widget not responding, Install issue detected | CRITICAL, CRITICAL, WARNING |
| **Campaign** | Delivery threshold hit, Campaign completed, Delivery failure spike | WARNING, INFO, CRITICAL |
| **Store** | Connection unhealthy, Credentials expired, Platform API error | CRITICAL, CRITICAL, WARNING |
| **Account** | Plan limit approaching (80%), Plan limit reached, Suspicious login | WARNING, CRITICAL, CRITICAL |

#### Admin Notifications
| Event Category | Specific Events | Default Severity |
|---------------|----------------|-----------------|
| **Platform** | Sync failure rate > threshold, Queue backlog > capacity, AI latency spike | CRITICAL, CRITICAL, WARNING |
| **Merchant** | New merchant signup, Merchant suspension triggered | INFO, WARNING |
| **Incident** | New incident created, Incident resolved | CRITICAL, INFO |

### 4. Functional Flow

#### Flow: Notification Creation & Delivery
```
1. A platform event occurs (e.g., sync job fails)
2. The originating service calls NotificationService.create({
     recipientId, recipientType (MERCHANT | ADMIN),
     category, event, severity, title, body, metadata
   })
3. NotificationService:
   a. Writes notification record to DB (status: UNREAD)
   b. Pushes real-time event via WebSocket to connected client
   c. Checks recipient's notification preferences
   d. If email delivery enabled for this category + severity:
      - Queues email via BullMQ `notification-email` queue
      - Email sent via configured SMTP/SendGrid
   e. If Slack webhook configured (admin only):
      - Queues Slack message via BullMQ `notification-slack` queue
4. Client receives WebSocket push → updates notification bell badge count
5. If recipient is offline, notification waits in DB until next login
```

#### Flow: Email Digest (Batch)
```
1. BullMQ cron job runs every 6 hours (configurable)
2. Queries all UNREAD notifications per merchant from last 6 hours
3. If count > 0, compiles email digest
4. Sends one email per merchant with summary table
5. Marks notifications as DIGEST_SENT (not READ — merchant must read in-app)
```

### 5. API Endpoints

#### Merchant Notification Endpoints
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/notifications` | Merchant JWT | List notifications (paginated, filterable) |
| `GET` | `/api/v1/notifications/unread-count` | Merchant JWT | Get unread count for badge |
| `PATCH` | `/api/v1/notifications/:id/read` | Merchant JWT | Mark single notification as read |
| `PATCH` | `/api/v1/notifications/read-all` | Merchant JWT | Mark all as read |
| `DELETE` | `/api/v1/notifications/:id` | Merchant JWT | Dismiss notification |
| `GET` | `/api/v1/notification-preferences` | Merchant JWT | Get notification preferences |
| `PUT` | `/api/v1/notification-preferences` | Merchant JWT | Update preferences |

#### Admin Notification Endpoints
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/admin/notifications` | Admin JWT | List admin notifications |
| `GET` | `/api/v1/admin/notifications/unread-count` | Admin JWT | Get unread count |
| `PATCH` | `/api/v1/admin/notifications/:id/read` | Admin JWT | Mark as read |
| `GET` | `/api/v1/admin/alert-config` | Admin JWT | Get alert routing config |
| `PUT` | `/api/v1/admin/alert-config` | Admin JWT | Update alert routing (Slack, email, PagerDuty) |

#### Request/Response Examples

**GET /api/v1/notifications?page=1&limit=20&severity=CRITICAL&isRead=false**
```json
{
  "data": [
    {
      "id": "uuid",
      "category": "DATA_SOURCE",
      "event": "SYNC_FAILED",
      "severity": "CRITICAL",
      "title": "Knowledge source sync failed",
      "body": "The website crawl for 'help.mystore.com' failed after 3 retries. Error: Connection timeout.",
      "metadata": {
        "sourceId": "uuid",
        "sourceName": "help.mystore.com",
        "errorCode": "CRAWL_TIMEOUT",
        "storeId": "uuid"
      },
      "isRead": false,
      "createdAt": "2026-03-31T10:00:00Z"
    }
  ],
  "meta": { "page": 1, "limit": 20, "total": 5 }
}
```

**PUT /api/v1/notification-preferences**
```json
{
  "preferences": [
    { "category": "DATA_SOURCE", "severity": "CRITICAL", "inApp": true, "email": true },
    { "category": "DATA_SOURCE", "severity": "WARNING", "inApp": true, "email": false },
    { "category": "DATA_SOURCE", "severity": "INFO", "inApp": true, "email": false },
    { "category": "CAMPAIGN", "severity": "CRITICAL", "inApp": true, "email": true },
    { "category": "CAMPAIGN", "severity": "INFO", "inApp": false, "email": false }
  ],
  "emailDigest": { "enabled": true, "intervalHours": 6 }
}
```

### 6. Database Entities

#### Notification
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK, auto-generated | |
| recipientId | UUID | FK → merchants.id OR admins.id, indexed | Who receives it |
| recipientType | ENUM | `MERCHANT`, `ADMIN` | |
| category | VARCHAR(50) | NOT NULL, indexed | e.g., `DATA_SOURCE`, `CHATBOT`, `CAMPAIGN` |
| event | VARCHAR(100) | NOT NULL | e.g., `SYNC_FAILED`, `DEPLOYMENT_ERROR` |
| severity | ENUM | `INFO`, `WARNING`, `CRITICAL`, indexed | |
| title | VARCHAR(255) | NOT NULL | Human-readable title |
| body | TEXT | NOT NULL | Detailed message |
| metadata | JSONB | NULLABLE | Event-specific data (sourceId, storeId, etc.) |
| isRead | BOOLEAN | DEFAULT false, indexed | |
| readAt | TIMESTAMP | NULLABLE | |
| emailSent | BOOLEAN | DEFAULT false | Whether email delivery was attempted |
| createdAt | TIMESTAMP | DEFAULT NOW(), indexed | |

#### NotificationPreference
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| merchantId | UUID | FK → merchants.id, UNIQUE per category+severity | |
| category | VARCHAR(50) | NOT NULL | |
| minSeverity | ENUM | `INFO`, `WARNING`, `CRITICAL` | Minimum severity for this category |
| inAppEnabled | BOOLEAN | DEFAULT true | |
| emailEnabled | BOOLEAN | DEFAULT false | |

#### AdminAlertConfig
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| adminId | UUID | FK → admins.id | |
| channel | ENUM | `EMAIL`, `SLACK`, `PAGERDUTY` | |
| webhookUrl | VARCHAR(500) | NULLABLE | For Slack/PagerDuty |
| email | VARCHAR(255) | NULLABLE | For email channel |
| categories | JSONB | NOT NULL | Which categories route to this channel |
| isActive | BOOLEAN | DEFAULT true | |

### 7. Business Rules
- Notifications are **never deleted from DB** — only marked as read or dismissed (soft delete).
- Email delivery respects preference settings — if email is disabled for a category, no email is sent regardless of severity.
- Real-time WebSocket push uses a dedicated `notifications` channel per authenticated user.
- Admin alert configuration supports multiple channels simultaneously (e.g., CRITICAL → Slack + PagerDuty, WARNING → email only).
- Email digest batching: if no unread notifications in window, no digest email is sent.
- Notification metadata must include enough context to deep-link into the relevant screen (storeId, sourceId, etc.).

### 8. Frontend Components

#### Merchant-web
| Component | Location | Behavior |
|-----------|----------|----------|
| NotificationBell | Layout header (persistent) | Badge shows unread count. Click opens dropdown panel |
| NotificationDropdown | Overlay from bell | Last 10 notifications. "Mark all read" button. "View all" link |
| NotificationCenter page | `/notifications` | Full notification list with filters (category, severity, read/unread, date range) |
| NotificationPreferences | `/settings/notifications` | Toggle in-app + email per category and severity |

#### Admin-web
| Component | Location | Behavior |
|-----------|----------|----------|
| AdminNotificationBell | Layout header | Same pattern as merchant |
| AlertConfigPage | `/alerts` | Configure Slack, email, PagerDuty routing per category |

### 9. Acceptance Criteria
- ✅ Notification created when sync job fails → appears in merchant's bell within 2 seconds
- ✅ Unread badge count updates in real-time via WebSocket
- ✅ "Mark all as read" clears all unread notifications
- ✅ Email sent for CRITICAL notifications when email preference is enabled
- ✅ Email NOT sent when email preference is disabled, even for CRITICAL
- ✅ Email digest sent every 6 hours if unread notifications exist
- ✅ Notification preferences CRUD works correctly
- ✅ Admin alert routing to Slack webhook delivers correctly
- ✅ Notifications filterable by category, severity, read status, date range
- ✅ Notification deep-link metadata resolves to correct page

---

## C2: Audit & Change History Engine

### 1. Objective
Provide a traceable, immutable record of all consequential actions across the platform. Protects against accidental changes, helps debug operational issues, and gives both merchants and admins a clear picture of what changed and when.

### 2. User Stories

| ID | As a... | I want to... | So that... |
|----|---------|-------------|------------|
| C2-US1 | Merchant | See a history of all changes to my store config | I can debug what changed |
| C2-US2 | Merchant | See who/what modified my knowledge sources | I can trace accidental data loss |
| C2-US3 | Admin | See all merchant-facing and internal actions in audit logs | I can investigate support issues |
| C2-US4 | Admin | See all impersonation events with full detail | I maintain security compliance |
| C2-US5 | Admin | Filter audit logs by merchant, action type, date, admin user | I can quickly find relevant events |

### 3. Audited Action Categories

| Category | Specific Actions |
|----------|-----------------|
| **Authentication** | Login, logout, password change, 2FA enable/disable, session revocation |
| **Store** | Create, update settings, disconnect, delete, credential change |
| **Knowledge Source** | Create, update, delete, version create, rollback, re-index |
| **Product Sync** | Config change, manual import, schedule change |
| **Chatbot Config** | Appearance change, behavior change, prompt policy update, version promote |
| **Deployment** | Deploy, undeploy, domain allowlist change, test mode toggle |
| **Campaign** | Create, edit, approve, pause, resume, delete |
| **Integration** | Connect, disconnect, credential update, permission scope change |
| **Customer Data** | Export, segment create/delete, audience save |
| **Account** | Profile update, plan change, API key generate/revoke/rotate |
| **Admin** | Impersonation start/end, merchant suspend/activate, plan override, feature flag change |

### 4. Functional Flow

#### Flow: Audit Event Creation
```
1. A service performs a consequential action (e.g., merchant updates chatbot appearance)
2. Service calls AuditService.log({
     actorId, actorType (MERCHANT | ADMIN | SYSTEM),
     action, category, resourceType, resourceId,
     storeId (if store-scoped),
     before (previous state as JSON snapshot),
     after (new state as JSON snapshot),
     metadata (IP address, user agent, impersonation flag)
   })
3. AuditService writes immutable record to audit_events table
4. Record includes computed `diff` between before/after states
5. Record is NEVER updated or deleted — only appended
```

#### Flow: Merchant Views Audit History
```
1. Merchant navigates to /settings/audit
2. Frontend fetches GET /api/v1/audit-events?storeId=xxx
3. Table displays: timestamp, action description, category, changed resource, actor
4. Merchant clicks a row → expands to show before/after diff
5. Merchant can filter by: category, action type, date range, store
```

### 5. API Endpoints

#### Merchant Audit Endpoints
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/audit-events` | Merchant JWT | List audit events for merchant's stores |
| `GET` | `/api/v1/audit-events/:id` | Merchant JWT | Get single event with full before/after diff |

**Query Parameters for GET /api/v1/audit-events:**
- `storeId` (UUID, optional) — filter by specific store
- `category` (string, optional) — e.g., `KNOWLEDGE_SOURCE`, `CHATBOT_CONFIG`
- `action` (string, optional) — e.g., `CREATE`, `UPDATE`, `DELETE`
- `startDate` / `endDate` (ISO timestamp, optional) — date range filter
- `page` / `limit` — pagination (default limit: 50)

#### Admin Audit Endpoints
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/v1/admin/audit-events` | Admin JWT | List all audit events across all tenants |
| `GET` | `/api/v1/admin/audit-events/:id` | Admin JWT | Get single event with full detail |

**Additional Admin Query Parameters:**
- `merchantId` (UUID) — filter by merchant
- `actorType` (MERCHANT | ADMIN | SYSTEM) — filter by actor type
- `adminId` (UUID) — filter by specific admin actor
- `isImpersonation` (boolean) — filter impersonation events only

#### Response Example
**GET /api/v1/audit-events/:id**
```json
{
  "id": "uuid",
  "actorId": "uuid",
  "actorType": "MERCHANT",
  "actorEmail": "owner@store.com",
  "action": "UPDATE",
  "category": "CHATBOT_CONFIG",
  "resourceType": "chatbot_appearance",
  "resourceId": "uuid",
  "storeId": "uuid",
  "storeName": "My Shopify Store",
  "description": "Updated chatbot appearance settings",
  "before": {
    "primaryColor": "#3B82F6",
    "assistantName": "ShopBot",
    "greeting": "Hi! How can I help?"
  },
  "after": {
    "primaryColor": "#10B981",
    "assistantName": "StoreHelper",
    "greeting": "Welcome! Ask me anything about our products."
  },
  "diff": {
    "primaryColor": { "from": "#3B82F6", "to": "#10B981" },
    "assistantName": { "from": "ShopBot", "to": "StoreHelper" },
    "greeting": { "from": "Hi! How can I help?", "to": "Welcome! Ask me anything about our products." }
  },
  "metadata": {
    "ipAddress": "203.0.113.45",
    "userAgent": "Mozilla/5.0...",
    "isImpersonation": false
  },
  "createdAt": "2026-03-31T10:30:00Z"
}
```

### 6. Database Entity

#### AuditEvent
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK, auto-generated | |
| actorId | UUID | NOT NULL, indexed | Who performed the action |
| actorType | ENUM | `MERCHANT`, `ADMIN`, `SYSTEM` | |
| action | VARCHAR(50) | NOT NULL, indexed | `CREATE`, `UPDATE`, `DELETE`, `LOGIN`, `LOGOUT`, etc. |
| category | VARCHAR(50) | NOT NULL, indexed | `CHATBOT_CONFIG`, `KNOWLEDGE_SOURCE`, etc. |
| resourceType | VARCHAR(100) | NOT NULL | Entity type affected |
| resourceId | UUID | NULLABLE, indexed | Specific resource affected |
| storeId | UUID | NULLABLE, indexed | Store context (if store-scoped) |
| merchantId | UUID | NOT NULL, indexed | Merchant who owns the affected resource |
| description | VARCHAR(500) | NOT NULL | Human-readable summary |
| before | JSONB | NULLABLE | State snapshot before change |
| after | JSONB | NULLABLE | State snapshot after change |
| diff | JSONB | NULLABLE | Computed diff between before/after |
| metadata | JSONB | NULLABLE | IP, user agent, impersonation flag, etc. |
| createdAt | TIMESTAMP | DEFAULT NOW(), indexed | Immutable timestamp |

**Indexes:**
- `idx_audit_merchant_date`: (merchantId, createdAt DESC)
- `idx_audit_store_date`: (storeId, createdAt DESC)
- `idx_audit_category_date`: (category, createdAt DESC)
- `idx_audit_actor_date`: (actorId, createdAt DESC)

### 7. Business Rules
- Audit records are **append-only**. No UPDATE or DELETE operations are permitted on the `audit_events` table.
- The `before` and `after` fields capture full JSON snapshots of the changed resource. Sensitive fields (passwords, tokens) are NEVER included — they are replaced with `"[REDACTED]"`.
- The `diff` field is computed at write time by comparing `before` and `after` JSON objects.
- System-initiated actions (e.g., scheduled sync) use `actorType: SYSTEM` with `actorId` set to a well-known system UUID.
- Impersonation events always include `metadata.isImpersonation: true` and `metadata.impersonatingAdminId`.
- Audit data retention: configurable per tenant (default: 365 days). Data older than retention period can be archived to cold storage but never hard-deleted without compliance workflow.

### 8. Integration Pattern

Every NestJS service that performs a consequential action calls the AuditService:

```typescript
// Example: ChatbotConfigService.updateAppearance()
async updateAppearance(storeId: string, merchantId: string, dto: UpdateAppearanceDto) {
  const before = await this.configRepo.findOne({ storeId });
  const updated = await this.configRepo.save({ ...before, ...dto });

  await this.auditService.log({
    actorId: merchantId,
    actorType: ActorType.MERCHANT,
    action: AuditAction.UPDATE,
    category: AuditCategory.CHATBOT_CONFIG,
    resourceType: 'chatbot_appearance',
    resourceId: updated.id,
    storeId,
    merchantId,
    description: 'Updated chatbot appearance settings',
    before: this.sanitize(before),
    after: this.sanitize(updated),
  });

  return updated;
}
```

### 9. Acceptance Criteria
- ✅ Every store creation, update, and deletion is logged
- ✅ Every knowledge source CRUD + version rollback is logged
- ✅ Every chatbot config change is logged with before/after diff
- ✅ Every admin impersonation event is logged with admin identity
- ✅ Audit records cannot be modified or deleted via API
- ✅ Merchant can view their own audit events filtered by store, category, date
- ✅ Admin can view all audit events across all tenants
- ✅ Admin can filter by merchantId, actorType, category, isImpersonation
- ✅ Sensitive fields (passwords, tokens) are never stored in audit snapshots
- ✅ Audit log pagination works correctly for large datasets (>100k records)
