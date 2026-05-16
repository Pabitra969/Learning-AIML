# M5: Product Data Sources & Sync — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** M5 — Product Data Sources & Sync
> **Target:** `merchant-web` + `api`
> **Depends On:** M3 (Store Management — platform credentials required)
> **Redesign Sections:** §4.4 Product Data Sources

---

## 1. Objective

Sync the product catalog from a merchant's connected store (Shopify, WooCommerce, or Custom) into ProvisCommerce. Synced products feed three systems:

1. **AI Chatbot** — so it can answer product-specific questions (price, availability, description, variants)
2. **Customer Analytics** — product interest tracking, purchase history linkage
3. **Campaigns** — product-targeted messaging

Sync happens automatically on a schedule, can be triggered manually, and supports both full (initial) and delta (incremental) syncs. Merchants can browse, search, and filter their synced product catalog inside ProvisCommerce.

**Key Design Decision:** ProvisCommerce stores a **copy** of product data — it does not read from the merchant's platform in real time. This copy is updated via scheduled and manual syncs. It is the source of truth for the AI layer.

---

## 1.5 Tech Stack & Library Versions

| Component | Library | Version | Purpose |
|-----------|---------|---------|---------|
| Backend | NestJS | `11.1.x` | Core API, delegates heavy syncs to Python worker via BullMQ |
| Vector Engine | PostgreSQL (`pgvector`) | `18.x` / `0.8.x` | Native vector embedding storage for products to allow ultra-fast exact/semantic filtering |
| Queue | BullMQ (Python) | `5.71.x/bullmq` | Async job execution for incremental/full product ETL syncs |
| Database | PostgreSQL + TypeORM | `18.x` / `0.3.x` | Relational storage & vector index |

---

## 2. User Stories

| ID | As a... | I want to... | So that... |
| M5-US1 | Merchant | Trigger the first product sync after connecting my store | The chatbot gets my product catalog |
| M5-US2 | Merchant | See sync status and last sync time | I know if my product data is up to date |
| M5-US3 | Merchant | Manually re-trigger a sync | I can update products immediately after a catalog change |
| M5-US4 | Merchant | See which sync jobs failed | I can identify and fix data issues |
| M5-US5 | Merchant | Configure the auto-sync schedule | I control how often the catalog refreshes |
| M5-US6 | Merchant | Upload a CSV file of my product catalog | I can populate my Custom store without needing developer API integrations |

---

## 3. Functional Flows

### Flow 1: Initial Product Sync (First Run)

```
Precondition: Store has credentials configured (connectionStatus = HEALTHY via M3)

1. Merchant navigates to /stores/{storeId}/products
2. IF no products synced yet:
   Shows empty state with "Start Product Sync" button
3. Merchant clicks "Start Product Sync"
4. Frontend calls POST /api/stores/{storeId}/products/sync
5. Backend:
   a. Validates connectionStatus = HEALTHY
      If NOT_CONFIGURED → 400: "Please configure platform credentials first"
   b. Creates SyncJob record (type: FULL, status: QUEUED)
   c. Enqueues BullMQ job: product-sync queue
   d. Returns SyncJob summary
6. Frontend shows progress banner: "Syncing products..."
7. BullMQ job executes (Python Worker):
   Stage 1 — Fetch: Call platform API (paginated)
   Stage 2 — Transform: Map platform fields → ProvisCommerce schema
   Stage 3 — Embed: Generate text from (Name + Category + Desc), send to LiteLLM, get 1536-dim vector
   Stage 4 — Upsert: Save to products table (upsert by platformProductId), including embedding vector
   Stage 5 — Complete: Update SyncJob (status: COMPLETED, productCount, duration)
8. Frontend polls sync status every 5s OR receives WebSocket push
9. On completion: product list renders
10. SyncJob history updated
```

### Flow 2: Delta Sync (Incremental — Scheduled)

```
1. BullMQ cron job triggers nightly, evaluating schedules per store
2. For each store with a pending WEEKLY or MONTHLY sync interval:
3. Fetches only products updated since lastSyncAt timestamp
4. Upserts changed products only
5. Marks products no longer on platform as ARCHIVED
6. Creates SyncJob record (type: DELTA)
7. Updates store.lastProductSyncAt
8. Sends C1 notification only if syncedCount > 0 OR failedCount > 0
```

### Flow 3: Manual Re-Sync

```
1. Merchant clicks "Sync Now" button on Product Data page
2. Frontend calls POST /api/stores/{storeId}/products/sync
3. Backend checks for existing RUNNING sync:
   If yes → 409 "A sync is already in progress"
   If no  → enqueue job
4. Type defaults to DELTA (uses lastSyncAt)
   "Full Resync" option sends { type: "FULL" }
5. SyncJob shown in history with RUNNING status
```

### Flow 4: Sync Schedule Configuration

```
1. Merchant navigates to product page → "Sync Settings" section
2. Options: Sync Frequency dropdown (WEEKLY, MONTHLY, NEVER/MANUAL)
3. Frontend calls PUT /api/stores/{storeId}/product-sync-settings
4. Backend updates config, reschedules BullMQ repeatable job
```

### Flow 5: Manual CSV Product Import (Custom Stores)

```
Precondition: Store is a Custom platform store

1. Merchant navigates to /stores/{storeId}/products
2. Clicks "Import CSV" button (only visible for Custom stores)
3. Uploads CSV file (max 10MB) containing columns: SKU, Name, Description, Price, ImageURL, Category
4. Frontend POSTs multipart form to /api/stores/{storeId}/products/csv
5. Backend:
   a. Validates file signature (text/csv)
   b. Enqueues a CSV-parsing job to the Python BullMQ worker
6. Python Worker:
   a. Reads CSV (using pandas or built-in csv logic)
   b. Maps columns to the standard Product entity format
   c. Uses SKU or a generated hash if SKU is missing as the platformProductId
   d. Upserts products via bulk insert
7. Job finishes, frontend updates via WebSocket/polling.
```

---

## 4. Platform Field Mapping

### 4.1  Shopify → ProvisCommerce

| Shopify Field | ProvisCommerce Field | Notes |
|---------------|---------------------|-------|
| `id` | `platformProductId` | String |
| `title` | `name` | |
| `body_html` | `description` | Strip HTML |
| `handle` | `slug` | |
| `status` | `status` | `active` → ACTIVE, others → ARCHIVED |
| `images[0].src` | `imageUrl` | First image |
| `variants[0].price` | `price` | Base price |
| `variants` | `variants[]` | Full array (JSONB) |
| `tags` | `tags[]` | |
| `product_type` | `category` | |
| `vendor` | `vendor` | |
| `updated_at` | `platformUpdatedAt` | Delta sync filter |

### 4.2  WooCommerce → ProvisCommerce

| WooCommerce Field | ProvisCommerce Field | Notes |
|-------------------|---------------------|-------|
| `id` | `platformProductId` | Integer → String |
| `name` | `name` | |
| `description` | `description` | Strip HTML |
| `slug` | `slug` | |
| `status` | `status` | `publish` → ACTIVE, others → ARCHIVED |
| `images[0].src` | `imageUrl` | |
| `price` | `price` | |
| `variations` | `variants[]` | JSONB |
| `categories[0].name` | `category` | First category |
| `date_modified` | `platformUpdatedAt` | Delta sync filter |

### 4.3  Custom Platform

Custom store merchants have two ways to add products:
1. **Manual CSV Upload**: Directly dragging and dropping a product list into the dashboard.
2. **Webhook Push Model**: Developers push data via webhook to `POST /api/stores/{storeId}/products/webhook`

```json
{
  "event": "product.upsert",
  "product": {
    "platformProductId": "string",
    "name": "string",
    "description": "string",
    "price": "29.99",
    "imageUrl": "string (optional)",
    "status": "ACTIVE",
    "variants": [],
    "tags": [],
    "category": "string (optional)"
  }
}
```

Authenticated via HMAC-SHA256: `X-ProvisCommerce-Signature: sha256=<hmac>`

## 5. Screen / Page Descriptions

### 5.1  Sync History & Configuration Page — `/stores/{storeId}/products`

Note: Individual product details and catalog tables are NOT rendered on the dashboard. This page purely monitors sync infrastructure.

| Element | Description |
|---------|-------------|
| **Page Header** | "Product Sync" + "Sync Now" button + (For Custom Stores only: "Import CSV" button) |
| **Sync Settings** | Collapsible config: Sync Frequency Dropdown (Weekly, Monthly, Manual) |
| **History Table** | Type (Full/Delta/CSV) · status · products synced · products failed · duration · started at |
| **Status Badges** | QUEUED · RUNNING · COMPLETED · FAILED · PARTIAL |
| **Failed Details** | Expandable row — shows errors from the failed sync job |
| **Empty State** | Illustration + "Start First Product Sync" button |

---

## 5. API Endpoints

### Product Sync
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/stores/:storeId/products/sync` | Merchant JWT | Trigger full or delta sync |
| `POST` | `/api/stores/:storeId/products/csv` | Merchant JWT | Upload CSV for Custom stores |
| `GET` | `/api/stores/:storeId/products/sync-status` | Merchant JWT | Get current sync status |
| `GET` | `/api/stores/:storeId/products/sync-history` | Merchant JWT | List past sync jobs |

### Sync Settings
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/stores/:storeId/product-sync-settings` | Merchant JWT | Get sync schedule |
| `PUT` | `/api/stores/:storeId/product-sync-settings` | Merchant JWT | Update sync schedule |

### Webhook
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/stores/:storeId/products/webhook` | HMAC signature | Receive product push (Custom platform) |

### Request / Response Examples

**POST /api/stores/:storeId/products/sync**
```json
// Request (optional)
{ "type": "FULL" }

// Response (202 Accepted)
{
  "syncJobId": "uuid",
  "type": "FULL",
  "status": "QUEUED",
  "storeId": "uuid",
  "triggeredBy": "merchant@email.com",
  "createdAt": "2026-03-31T10:00:00Z"
}
```

**GET /api/stores/:storeId/products/sync-status**
```json
// Sync in progress
{
  "isRunning": true,
  "syncJobId": "uuid",
  "type": "DELTA",
  "status": "RUNNING",
  "productsFetched": 45,
  "productsUpserted": 12,
  "productsFailed": 0,
  "startedAt": "2026-03-31T10:00:00Z"
}

// No sync running
{
  "isRunning": false,
  "lastSync": {
    "type": "DELTA",
    "status": "COMPLETED",
    "productsSynced": 128,
    "completedAt": "2026-03-31T06:00:00Z",
    "durationMs": 4200
  }
}
```

**GET /api/stores/:storeId/products**
```json
{
  "data": [
    {
      "id": "uuid",
      "platformProductId": "8123456789",
      "name": "Classic White T-Shirt",
      "imageUrl": "https://cdn.shopify.com/.../tshirt.jpg",
      "price": "29.99",
      "category": "Apparel",
      "status": "ACTIVE",
      "chatbotVisible": true,
      "stockStatus": "IN_STOCK",
      "variantCount": 4,
      "lastSyncedAt": "2026-03-31T06:00:00Z"
    }
  ],
  "meta": { "total": 128, "page": 1, "pageSize": 50, "totalPages": 3 }
}
```

**PUT /api/stores/:storeId/product-sync-settings**
```json
// Request
{ "syncFrequency": "WEEKLY" }

// Response
{
  "syncFrequency": "WEEKLY",
  "nextSyncAt": "2026-03-31T16:00:00Z"
}
```

---

## 6. Database Entities

### Product

| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| storeId | UUID | FK → stores.id, indexed | |
| merchantId | UUID | FK → merchants.id | |
| platformProductId | VARCHAR(100) | NULLABLE, UNIQUE per storeId | Shopify ID, Woo ID, or CSV SKU. Can be NULL if manual entry lacks SKU |
| embedding | VECTOR(1536) | NULLABLE | Semantic embedding for hybrid search |
| name | VARCHAR(500) | NOT NULL | |
| slug | VARCHAR(500) | NULLABLE | |
| description | TEXT | NULLABLE | HTML stripped |
| imageUrl | VARCHAR(1000) | NULLABLE | |
| price | DECIMAL(12,2) | NULLABLE | |
| currency | VARCHAR(10) | DEFAULT 'USD' | |
| category | VARCHAR(200) | NULLABLE | |
| vendor | VARCHAR(200) | NULLABLE | |
| tags | TEXT[] | NULLABLE | |
| variants | JSONB | NULLABLE | Full variant array |
| status | ENUM | `ACTIVE`, `ARCHIVED`, DEFAULT `ACTIVE` | |
| chatbotVisible | BOOLEAN | DEFAULT true | false = excluded from AI |
| stockStatus | ENUM | `IN_STOCK`, `OUT_OF_STOCK`, `UNKNOWN`, DEFAULT `UNKNOWN` | |
| platformUpdatedAt | TIMESTAMP | NULLABLE | For delta sync |
| firstSyncedAt | TIMESTAMP | DEFAULT NOW() | |
| lastSyncedAt | TIMESTAMP | DEFAULT NOW() | |
| platformRaw | JSONB | NULLABLE | Original payload (debugging) |

**Indexes:**
- `idx_product_store_status`: (storeId, status, chatbotVisible)
- `idx_product_platform_id`: (storeId, platformProductId) UNIQUE
- `idx_product_search`: GIN on `name` (full-text)
- `idx_product_vector`: HNSW / IVFFlat on `embedding vector_cosine_ops`
- `idx_product_last_sync`: (storeId, lastSyncedAt)

### ProductSyncJob

| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| storeId | UUID | FK → stores.id, indexed | |
| type | ENUM | `FULL`, `DELTA`, NOT NULL | |
| status | ENUM | `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, `PARTIAL` | |
| triggeredBy | VARCHAR(200) | NOT NULL | Email or "system" |
| productsFetched | INTEGER | DEFAULT 0 | |
| productsUpserted | INTEGER | DEFAULT 0 | |
| productsFailed | INTEGER | DEFAULT 0 | |
| failedProductIds | JSONB | NULLABLE | Array of failed platform IDs |
| errorMessage | TEXT | NULLABLE | Top-level error |
| startedAt | TIMESTAMP | NULLABLE | |
| completedAt | TIMESTAMP | NULLABLE | |
| durationMs | INTEGER | NULLABLE | |
| createdAt | TIMESTAMP | DEFAULT NOW() | |

### ProductSyncSettings

| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| storeId | UUID | FK → stores.id, UNIQUE | One config per store |
| syncFrequency | ENUM | DEFAULT 'MANUAL' | Options: `WEEKLY`, `MONTHLY`, `MANUAL` |
| nextSyncAt | TIMESTAMP | NULLABLE | Next scheduled run |
| updatedAt | TIMESTAMP | DEFAULT NOW() | |

---

## 7. BullMQ Job Structure

### Queues

| Queue | Purpose | Concurrency |
|-------|---------|-------------|
| `product-sync` | Main sync pipeline per store | 3 concurrent |
| `product-webhook` | Custom platform webhook processing | 10 concurrent |

### Job Payload

```typescript
interface ProductSyncJob {
  storeId: string;
  syncJobId: string;
  type: 'FULL' | 'DELTA';
  triggeredBy: string;
  since?: string; // ISO timestamp — DELTA only
}
```

### Pagination Strategy

| Platform | Method | Page Size |
|----------|--------|-----------|
| Shopify | Cursor-based (`page_info` token) | 250 per page |
| WooCommerce | Offset (`page`, `per_page`) | 100 per page |
| Max products | Configurable per plan | 500 (Free) / 10,000 (Pro) / Unlimited (Enterprise) |

### Retry Policy

| Scenario | Retries | Backoff |
|----------|---------|---------|
| Platform API rate limited (429) | 5 | Exponential from 60s, respects `Retry-After` |
| Platform API error (5xx) | 3 | 5s, 20s, 60s |
| Single product upsert failure | 0 | Log to failedProductIds, continue |
| DB connection error | 3 | Fixed 2s |

---

## 8. Business Rules & Validation

| Rule | Description |
|------|-------------|
| **Credentials required** | Sync cannot start if connectionStatus ≠ HEALTHY. Returns 400. |
| **One sync at a time** | RUNNING sync → new request returns 409 |
| **Delta uses lastSyncAt** | Fetches products with `updated_at > lastProductSyncAt` |
| **Upsert by platformProductId** | Idempotent — safe to re-run without duplicates |
| **Archive on removal** | Products absent from FULL sync → ARCHIVED (not deleted) |
| **Exclude ≠ delete** | Excluded products stay in DB (analytics only), hidden from AI |
| **Max product limit** | Free: 500 · Pro: 10,000 · Enterprise: unlimited |
| **HTML stripping** | Description fields always have HTML stripped before storage |
| **Webhook HMAC validation** | Invalid signature → 401, security event logged |
| **Auto-sync skip unhealthy** | Scheduled sync skips stores with connectionStatus ≠ HEALTHY |
| **Sync history retention** | Last 90 days kept. Older records purged by cleanup job. |
| **chatbotVisible default** | All newly synced products default to `chatbotVisible = true` |
| **Draft/non-published products** | Shopify non-active + WooCommerce non-published → ARCHIVED |

---

## 9. Error Handling

| Error Scenario | HTTP | Error Code | User Message |
|---------------|------|------------|-------------|
| Credentials not configured | 400 | `CREDENTIALS_NOT_CONFIGURED` | "Configure platform credentials before syncing" |
| Sync already running | 409 | `SYNC_ALREADY_RUNNING` | "A sync is already in progress. Please wait." |
| Platform unreachable | 422 | `PLATFORM_UNREACHABLE` | "Could not connect to your store. Will retry automatically." |
| Platform rate limit | 429 | `PLATFORM_RATE_LIMITED` | "Rate limit reached. Sync will resume automatically." |
| Product limit reached | 403 | `PRODUCT_LIMIT_REACHED` | "Plan supports {limit} products. Upgrade to sync more." |
| Invalid webhook signature | 401 | `INVALID_WEBHOOK_SIGNATURE` | — (security event logged, no user message) |
| Partial sync failure (async) | — | — | C1 notification: "{n} products failed. View Sync History →" |

---

## 10. Frontend State (TanStack Query)

| Hook | Query Key | Endpoint | Usage |
|------|-----------|----------|-------|
| `useProducts(storeId, filters)` | `['stores', storeId, 'products', filters]` | GET `/api/stores/{storeId}/products` | Product list |
| `useProduct(storeId, productId)` | `['stores', storeId, 'products', productId]` | GET `/api/stores/{storeId}/products/{productId}` | Product detail |
| `useSyncStatus(storeId)` | `['stores', storeId, 'sync-status']` | GET `/api/stores/{storeId}/products/sync-status` | Progress banner |
| `useSyncHistory(storeId)` | `['stores', storeId, 'sync-history']` | GET `/api/stores/{storeId}/products/sync-history` | History tab |
| `useTriggerSync()` | mutation | POST `/api/stores/{storeId}/products/sync` | Sync Now button |
| `useExcludeProduct()` | mutation | PATCH `/api/stores/{storeId}/products/{id}/exclude` | Exclude |
| `useIncludeProduct()` | mutation | PATCH `/api/stores/{storeId}/products/{id}/include` | Re-include |
| `useSyncSettings(storeId)` | `['stores', storeId, 'product-sync-settings']` | GET `/api/stores/{storeId}/product-sync-settings` | Settings |
| `useUpdateSyncSettings()` | mutation | PUT `/api/stores/{storeId}/product-sync-settings` | Save config |

**Polling:** `useSyncStatus` polls every 5s while `isRunning = true`. WebSocket event `product_sync:updated` invalidates both sync-status and products list.

---

## 11. NestJS Module Structure

```
src/modules/product/
├── product.module.ts
├── product.controller.ts              ← Product list, detail, exclude/include
├── product.service.ts
├── product-sync.controller.ts         ← Trigger sync, sync status, sync history
├── product-sync.service.ts
├── product-webhook.controller.ts      ← Custom platform webhook ingestion
├── product-settings.controller.ts     ← Sync schedule config
├── dto/
│   ├── trigger-sync.dto.ts
│   ├── list-products.dto.ts           ← pagination, filters, search
│   └── update-sync-settings.dto.ts
├── entities/
│   ├── product.entity.ts
│   ├── product-sync-job.entity.ts
│   └── product-sync-settings.entity.ts
├── guards/
│   ├── store-owner.guard.ts           ← Reused from M3
│   └── webhook-hmac.guard.ts          ← Validates X-ProvisCommerce-Signature
├── adapters/
│   ├── shopify-product.adapter.ts     ← Shopify → canonical schema
│   ├── woocommerce-product.adapter.ts ← WooCommerce → canonical schema
│   └── custom-product.adapter.ts      ← Webhook payload → canonical schema
└── jobs/
    ├── product-sync.processor.ts      ← BullMQ: main sync pipeline
    ├── product-webhook.processor.ts   ← BullMQ: webhook processing
    └── product-refresh.processor.ts  ← BullMQ: scheduled auto-sync cron
```

---

## 12. Acceptance Criteria

### Sync Triggering
- ✅ POST /products/sync returns 400 if connectionStatus ≠ HEALTHY
- ✅ POST /products/sync returns 409 if sync already RUNNING
- ✅ POST /products/sync creates SyncJob (QUEUED) and enqueues BullMQ job
- ✅ Omitting `type` defaults to DELTA (uses lastSyncAt)
- ✅ `{ "type": "FULL" }` fetches all products regardless of lastSyncAt

### Full Sync
- ✅ All active products fetched across all pages
- ✅ Upserted by (storeId, platformProductId) — idempotent
- ✅ Shopify non-active → ARCHIVED · WooCommerce non-published → ARCHIVED
- ✅ Products absent in full sync but present previously → ARCHIVED
- ✅ Product limit enforced → sync stops + C1 notification

### Delta Sync
- ✅ Only fetches products updated since lastProductSyncAt
- ✅ Correctly upserts changed products
- ✅ Cron skips stores with connectionStatus ≠ HEALTHY
- ✅ C1 notification sent with synced/failed count

### Webhook (Custom Platform)
- ✅ Invalid HMAC signature → 401
- ✅ product.upsert creates/updates product record
- ✅ product.delete marks product ARCHIVED

### Sync Settings
- ✅ GET returns current config + nextSyncAt
- ✅ PUT updates frequency (WEEKLY/MONTHLY/MANUAL) and reschedules job

### Frontend
- ✅ Empty state with "Start Product Sync" prior to first sync
- ✅ Live progress banner after sync triggered
- ✅ Sync history table shows past jobs with expandable error reasons
