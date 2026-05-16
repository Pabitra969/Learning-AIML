# M3: Store Management — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** M3 — Store Management
> **Target:** `merchant-web` + `api`
> **Depends On:** M2 (Authentication)
> **Redesign Sections:** §4.1 Account & Store Management, §4.2 Store Creation, §4.13 Multi-Store Portfolio Navigation

---

## 1. Objective
Implement the core store management module — the central navigation layer of the merchant experience. Every merchant can create and manage one or more stores. The left sidebar contains a "Stores" menu option. Clicking "Stores" opens the main `/stores` page where all connected stores are listed alongside a "Create Store" button. Clicking a store enters that store's context, showing all store-scoped features.

**Key Design Decision:** There is NO onboarding question about single vs multi-store. The platform always supports multiple stores. The left sidebar links to a dedicated "Stores" page rather than displaying the full list in the sidebar itself.

---

## 1.5 Tech Stack & Library Versions

| Component | Library | Version | Purpose |
|-----------|---------|---------|---------|
| Frontend | Next.js | `16.2.x` | App Router, React 19.2.x |
| State | Zustand | `5.0.x` | Active store + Portfolio state |
| Backend | NestJS | `11.1.x` | Core API |
| Database | PostgreSQL + TypeORM | `18.x` / `0.3.x` | Relational storage |

---

## 1.6 Environment Variables

| Variable | Purpose |
|----------|---------|
| `CREDENTIAL_ENCRYPTION_KEY` | 32-byte AES-256 key used for application-level encryption of platform credentials |
| `REDIS_URL` | Used for BullMQ queues (e.g., store health/sync jobs) |

---

## 2. User Stories

| ID | As a... | I want to... | So that... |
|----|---------|-------------|------------|
| M3-US1 | Merchant | Create a new store by providing URL and platform type | I can connect my storefront to the platform |
| M3-US2 | Merchant | Click "Stores" in the sidebar to view all my stores on a dedicated page | I can view and manage my entire portfolio |
| M3-US3 | Merchant | Click a store to see its dashboard, API keys, knowledge, products, etc. | I can manage each store individually |
| M3-US4 | Merchant | See connection health and sync status per store | I know if my integrations are working |
| M3-US5 | Merchant | Edit store settings (name) | I can update my store details |
| M3-US9 | Merchant | Configure my platform API credentials from the API Keys page | I can connect my store to start syncing data |
| M3-US6 | Merchant | Disconnect or delete a store | I can remove stores I no longer need |
| M3-US7 | Merchant | See a home dashboard with portfolio overview | I can view aggregate metrics across all stores |
| M3-US8 | Merchant | Navigate to the Stores page to access the "Create Store" button | The flow is organized and prevents sidebar clutter |

---

## 3. Functional Flows

### Flow 1: Post-Login Landing
```
1. Merchant logs in (M2 authentication complete)
2. Frontend fetches GET /api/stores
3. IF merchant has 0 stores:
   → Redirect to /stores/create (store creation wizard)
4. IF merchant has 1+ stores:
   → Land on /dashboard (portfolio home)
   → Merchant can navigate to the `/stores` page to view their store list
   → Each store card shows: name, platform icon, connection health dot (green/yellow/red)
5. Zustand ActiveStoreStore is set to null (no store selected yet = portfolio view)
```

### Flow 2: Store Creation Wizard
```
1. Merchant navigates to `/stores` and clicks "+ Create Store" OR goes directly to /stores/create
2. Step 1 — Platform Selection:
   - Choose: Shopify, WooCommerce, Custom
   - Display brief platform description and icon
3. Step 2 — Store Details:
   - Store name (required, min 2 chars, max 100)
   - Store URL (required, must be valid URL, unique per merchant)
   - NO credentials are collected at this stage
4. Step 3 — Confirmation:
   - Summary: platform type, store name, store URL
   - "Create Store" button
5. Backend creates store record → returns store object
   - connectionStatus is set to NOT_CONFIGURED (no credentials yet)
6. Frontend:
   - Sets ActiveStoreStore to new store
   - Redirects to /stores/{storeId}/dashboard
   - Shows success toast: "Store created! Configure your platform
     credentials in the API Keys page to enable syncing."

NOTE: Platform API credentials (Shopify API key/secret, WooCommerce
consumer key/secret, etc.) are configured INSIDE the store context
via the API Keys page. This keeps creation simple and lets merchants
set up credentials when they're ready.
```

### Flow 3: Entering Store Context
```
1. Merchant clicks a store name from the `/stores` list page
2. Zustand ActiveStoreStore updates to selected store
3. URL changes to /stores/{storeId}/dashboard
4. Sidebar navigation switches to store-scoped view:
   ├── 📊 Store Dashboard
   ├── 🤖 Chatbot
   │   ├── Configuration
   │   ├── Appearance
   │   ├── Deployment
   │   └── Playground
   ├── 📚 Knowledge Sources
   ├── 🛍️ Product Data
   ├── 💬 Conversations
   ├── 👥 Customers
   ├── 📣 Campaigns & Automations
   ├── 🔗 Integrations
   ├── 📊 Analytics
   ├── 🔑 API Keys
   └── ⚙️ Store Settings
   ├── ← Back to all stores
5. A "← Back to all stores" link is always visible at the top of the sidebar
6. Store switcher dropdown in the header shows current store name
   → Clicking it opens a dropdown with all stores for quick-switch
   
NOTE: Conversations, Customers, Campaigns, Integrations, Analytics
are all store-scoped. They do NOT appear on the portfolio/home sidebar.
```

### Flow 4: Store Settings — General Update
```
1. Merchant navigates to /stores/{storeId}/settings
2. Frontend fetches GET /api/stores/{storeId}
3. Displays editable form:
   - Store name (editable)
   - Store URL (read-only after creation — cannot be changed)
   - Platform type (read-only)
4. Merchant modifies store name → clicks "Save Changes"
5. Frontend calls PUT /api/stores/{storeId}
6. Backend validates, updates record, logs audit event
7. Success toast + page refresh with updated data
```

### Flow 5: API Keys Page — Platform Credentials
```
The API Keys page has TWO sections:
  Section 1: "Platform Connection" — platform API credentials
  Section 2: "Store API Keys" — ProvisCommerce API keys for this store

Platform Connection section:
1. Merchant navigates to /stores/{storeId}/api-keys
2. Frontend fetches GET /api/stores/{storeId}/credentials
3. IF no credentials configured:
   → Shows setup card: "Connect your {platformType} store to enable
     product sync, customer data, and order history."
   → Platform-specific credential form:
     • Shopify: API key, API secret, store subdomain (*.myshopify.com)
     • WooCommerce: Consumer key, Consumer secret
     • Custom: Optional webhook URL, optional API key
4. IF credentials already configured:
   → Shows masked credential values (first 4 + last 4 chars)
   → "Update Credentials" button to edit
   → "Test Connection" button to verify
   → Connection status badge: HEALTHY / WARNING / UNHEALTHY / NOT_CONFIGURED
   → Last tested timestamp
5. Merchant fills in / updates credentials → clicks "Save & Test Connection"
6. Frontend calls PUT /api/stores/{storeId}/credentials
7. Backend:
   a. Encrypts and saves credentials
   b. Automatically runs connection test
   c. Updates connectionStatus based on test result
   d. Logs audit event (credential change)
8. Response returns connection test result:
   → ✅ Connection successful — status badge turns green
   → ❌ Connection failed — error details shown, merchant can fix and retry
9. Merchant can also click "Test Connection" at any time to re-verify
   → POST /api/stores/{storeId}/test-connection
```

### Flow 6: Store Disconnection / Deletion
```
1. Merchant navigates to /stores/{storeId}/settings
2. In "Danger Zone" section:
   a. "Disconnect Store" — preserves store record but removes API credentials
      - Confirmation modal: "Disconnecting will stop all syncs. Your data will be preserved."
      - Backend: updates connectionStatus → DISCONNECTED, clears credentials
   b. "Delete Store" — permanently removes store and ALL associated data
      - Confirmation modal with text input: "Type store name to confirm deletion"
      - Warning: "This will permanently delete all knowledge sources, product data,
        conversations, and customer data associated with this store."
      - Backend: soft-delete store (status → DELETED), cascade soft-delete all child records
      - Hard-delete scheduled after 30-day grace period
3. After deletion: show success toast, redirect merchant back to the `/stores` list page
```

### Flow 7: Connection Health Monitoring
```
1. BullMQ scheduled job runs every 15 minutes per store
2. SKIP stores with connectionStatus = NOT_CONFIGURED or DISCONNECTED
   (no credentials to test — nothing to monitor)
3. For stores WITH credentials, checks:
   a. URL reachability (HTTP HEAD request)
   b. API credential validity (lightweight API call)
   c. Last successful sync timestamp vs current time
4. Updates store.connectionStatus:
   - HEALTHY: URL reachable + credentials valid + last sync < 24h
   - WARNING: URL reachable + credentials valid + last sync > 24h
   - UNHEALTHY: URL unreachable OR credentials invalid
5. If status changes from HEALTHY to UNHEALTHY:
   → Create CRITICAL notification via C1 (Notification Engine)
6. Frontend polls health status every 60 seconds OR receives WebSocket push
```

---

## 4. Screen / Page Descriptions

### 4.1 Portfolio Home — `/dashboard`
| Element | Description |
|---------|-------------|
| **Header** | "Welcome, {merchantName}" + notification bell + profile menu |
| **Store Summary Cards** | Grid of cards, one per store. Each shows: store name, platform icon, connection health dot, chatbot status badge ("Active" / "Not deployed"), last sync time, customer count |
| **Quick Stats** | Total stores, total conversations (all stores), total customers (all stores) |
| **Activity Feed** | Last 10 events across all stores (sync completed, new conversation, etc.) |

### 4.2 Store Creation Wizard — `/stores/create`
| Step | UI Elements |
|------|------------|
| **Step 1: Platform** | 3 large clickable cards: Shopify (with logo), WooCommerce (with logo), Custom Storefront |
| **Step 2: Details** | Form with store name + store URL only. Real-time URL format validation. NO credential fields |
| **Step 3: Confirm** | Summary card (platform, name, URL) + "Create Store" primary button + info note: "You can configure your platform API credentials after creation in the API Keys page" |
| **Progress** | Step indicator at top (1 → 2 → 3) |

### 4.3 Store Dashboard — `/stores/{storeId}/dashboard`
| Element | Description |
|---------|-------------|
| **Store Header** | Store name, platform badge, connection health indicator, "Settings" gear icon |
| **Connection Banner** | IF connectionStatus = NOT_CONFIGURED: prominent banner — "Connect your {platform} store to enable syncing. [Configure Connection →]" linking to API Keys page |
| **Key Metrics Row** | 4 metric cards: Active conversations, Customers, Knowledge sources, Products synced |
| **Chatbot Status** | Deployment status card: deployed/not deployed, last active, quick deploy button |
| **Recent Activity** | Last 10 events for this store |
| **Data Health** | Knowledge source freshness, product sync freshness, integration status |

### 4.4 API Keys — `/stores/{storeId}/api-keys`
This page has two sections:

| Section | Elements |
|---------|----------|
| **Platform Connection** | IF not configured: setup card with platform-specific credential fields (Shopify: API key, secret, subdomain · WooCommerce: consumer key, consumer secret · Custom: optional webhook URL) + "Save & Test Connection" button. IF configured: masked credential values, connection status badge, last tested timestamp, "Update Credentials" button, "Test Connection" button, "Disconnect" button |
| **Store API Keys** | Table: key name, prefix (first 8 chars), created date, last used, status (active/revoked). "Generate New Key" button → modal with key name input → displays full key ONCE (with copy button + warning). Per-key actions: Revoke (with confirmation), Rotate (24h overlap window) |

### 4.5 Store Settings — `/stores/{storeId}/settings`
| Section | Fields & Components |
|---------|--------------------|
| **General** | Store name (editable), Store URL (read-only), Platform type (read-only), Created date |
| **Danger Zone** | "Delete Store" button (with name-match confirmation) |

---

## 5. API Endpoints

### Store CRUD
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/stores` | Merchant JWT | Create a new store (name, URL, platform only) |
| `GET` | `/api/stores` | Merchant JWT | List all merchant's stores |
| `GET` | `/api/stores/:storeId` | Merchant JWT | Get store details |
| `PUT` | `/api/stores/:storeId` | Merchant JWT | Update store general settings (name) |
| `DELETE` | `/api/stores/:storeId` | Merchant JWT | Soft-delete store |

### Platform Connection (Credentials) — managed from API Keys page
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/stores/:storeId/credentials` | Merchant JWT | Get credentials status (masked values) |
| `PUT` | `/api/stores/:storeId/credentials` | Merchant JWT | Save / update platform credentials |
| `DELETE` | `/api/stores/:storeId/credentials` | Merchant JWT | Disconnect — clear credentials |
| `POST` | `/api/stores/:storeId/test-connection` | Merchant JWT | Test store connection with saved creds |

### Store API Key Management
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `POST` | `/api/stores/:storeId/api-keys` | Merchant JWT | Generate new API key |
| `GET` | `/api/stores/:storeId/api-keys` | Merchant JWT | List API keys (masked) |
| `DELETE` | `/api/stores/:storeId/api-keys/:keyId` | Merchant JWT | Revoke API key |
| `POST` | `/api/stores/:storeId/api-keys/:keyId/rotate` | Merchant JWT | Rotate key (overlap window) |

### Request / Response Examples

**POST /api/stores** — *Create store (no credentials)*
```json
// Request — simple, no credentials
{
  "name": "My Shopify Store",
  "url": "https://my-store.myshopify.com",
  "platformType": "SHOPIFY"
}

// Response (201 Created)
{
  "id": "uuid",
  "merchantId": "uuid",
  "name": "My Shopify Store",
  "url": "https://my-store.myshopify.com",
  "platformType": "SHOPIFY",
  "connectionStatus": "NOT_CONFIGURED",
  "connectionTestedAt": null,
  "chatbotDeploymentStatus": "NOT_DEPLOYED",
  "lastSyncAt": null,
  "createdAt": "2026-03-31T10:00:00Z",
  "updatedAt": "2026-03-31T10:00:00Z"
}
```

**PUT /api/stores/:storeId/credentials** — *Save platform credentials (from API Keys page)*
```json
// Request — Shopify example
{
  "apiKey": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "apiSecret": "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "storeSubdomain": "my-store"
}

// Request — WooCommerce example
{
  "consumerKey": "ck_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "consumerSecret": "cs_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
}

// Response (200 OK) — includes auto-run connection test result
{
  "connectionStatus": "HEALTHY",
  "connectionTestedAt": "2026-03-31T10:05:00Z",
  "testResult": {
    "status": "SUCCESS",
    "details": {
      "urlReachable": true,
      "credentialsValid": true,
      "apiVersion": "2026-01",
      "shopName": "My Store",
      "productCount": 128
    }
  }
}

// Response (200 OK — credentials saved but connection failed)
{
  "connectionStatus": "UNHEALTHY",
  "connectionTestedAt": "2026-03-31T10:05:00Z",
  "testResult": {
    "status": "FAILED",
    "details": {
      "urlReachable": true,
      "credentialsValid": false,
      "error": "Invalid API credentials. The API key or secret is incorrect.",
      "errorCode": "INVALID_CREDENTIALS"
    }
  }
}
```

**GET /api/stores/:storeId/credentials** — *Get credential status (masked)*
```json
// Response — credentials configured
{
  "isConfigured": true,
  "platformType": "SHOPIFY",
  "maskedCredentials": {
    "apiKey": "xxxx...xxxx",
    "apiSecret": "xxxx...xxxx",
    "storeSubdomain": "my-store"
  },
  "connectionStatus": "HEALTHY",
  "connectionTestedAt": "2026-03-31T10:05:00Z"
}

// Response — credentials NOT configured
{
  "isConfigured": false,
  "platformType": "SHOPIFY",
  "maskedCredentials": null,
  "connectionStatus": "NOT_CONFIGURED",
  "connectionTestedAt": null
}
```

**GET /api/stores**
```json
{
  "data": [
    {
      "id": "uuid-1",
      "name": "My Shopify Store",
      "url": "https://my-store.myshopify.com",
      "platformType": "SHOPIFY",
      "connectionStatus": "HEALTHY",
      "chatbotDeploymentStatus": "ACTIVE",
      "lastSyncAt": "2026-03-31T09:00:00Z",
      "customerCount": 1250,
      "conversationCount": 340,
      "knowledgeSourceCount": 5,
      "productCount": 128,
      "createdAt": "2026-03-01T10:00:00Z"
    },
    {
      "id": "uuid-2",
      "name": "WooCommerce Blog Shop",
      "url": "https://shop.myblog.com",
      "platformType": "WOOCOMMERCE",
      "connectionStatus": "WARNING",
      "chatbotDeploymentStatus": "NOT_DEPLOYED",
      "lastSyncAt": "2026-03-29T15:00:00Z",
      "customerCount": 450,
      "conversationCount": 87,
      "knowledgeSourceCount": 2,
      "productCount": 56,
      "createdAt": "2026-03-15T14:00:00Z"
    }
  ],
  "meta": { "total": 2 }
}
```

**POST /api/stores/:storeId/api-keys**
```json
// Request
{
  "name": "Production API Key"
}

// Response (201 Created) — plain key shown ONLY in this response
{
  "id": "uuid",
  "name": "Production API Key",
  "keyPrefix": "pk_live_a1b2",
  "key": "pk_live_a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p6q7r8s9t0",
  "createdAt": "2026-03-31T10:00:00Z",
  "expiresAt": null,
  "warning": "This is the only time the full key will be displayed. Store it securely."
}
```

**POST /api/stores/:storeId/test-connection**
```json
// Response (200 OK)
{
  "status": "SUCCESS",
  "platformType": "SHOPIFY",
  "testedAt": "2026-03-31T10:00:00Z",
  "details": {
    "urlReachable": true,
    "credentialsValid": true,
    "apiVersion": "2026-01",
    "shopName": "My Store",
    "productCount": 128
  }
}

// Response (200 OK — partial failure)
{
  "status": "FAILED",
  "platformType": "SHOPIFY",
  "testedAt": "2026-03-31T10:00:00Z",
  "details": {
    "urlReachable": true,
    "credentialsValid": false,
    "error": "Invalid API credentials. The API key or secret is incorrect.",
    "errorCode": "INVALID_CREDENTIALS"
  }
}
```

---

## 6. Database Entities

### Store
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK, auto-generated | |
| merchantId | UUID | FK → merchants.id, indexed | Owner merchant |
| name | VARCHAR(100) | NOT NULL | Display name |
| url | VARCHAR(500) | NOT NULL, unique per merchantId | Storefront URL |
| platformType | ENUM | `SHOPIFY`, `WOOCOMMERCE`, `CUSTOM`, NOT NULL | |
| credentials | JSONB | NULLABLE, encrypted at rest | Platform credentials — NOT set during creation. Configured later via API Keys page |
| connectionStatus | ENUM | `NOT_CONFIGURED`, `HEALTHY`, `WARNING`, `UNHEALTHY`, `DISCONNECTED`, DEFAULT `NOT_CONFIGURED` | Starts as NOT_CONFIGURED until credentials are saved |
| connectionTestedAt | TIMESTAMP | NULLABLE | Last connection test time |
| connectionError | TEXT | NULLABLE | Last connection error message |
| chatbotDeploymentStatus | ENUM | `NOT_DEPLOYED`, `ACTIVE`, `PAUSED`, `ERROR`, DEFAULT `NOT_DEPLOYED` | |
| lastSyncAt | TIMESTAMP | NULLABLE | Last successful product/data sync |
| status | ENUM | `ACTIVE`, `DELETED`, DEFAULT `ACTIVE`, indexed | Soft-delete flag |
| deletedAt | TIMESTAMP | NULLABLE | When soft-delete was triggered |
| createdAt | TIMESTAMP | DEFAULT NOW() | |
| updatedAt | TIMESTAMP | DEFAULT NOW(), auto-update | |

**Indexes:**
- `idx_store_merchant`: (merchantId, status)
- `idx_store_status_health`: (status, connectionStatus)

**Important:** The `credentials` field is `NULL` after store creation. It is populated only when the merchant configures platform credentials via `PUT /api/stores/:storeId/credentials` (from the API Keys page). The `connectionStatus` starts as `NOT_CONFIGURED` and transitions to `HEALTHY` / `UNHEALTHY` only after credentials are saved and tested.

### StoreApiKey
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| storeId | UUID | FK → stores.id, indexed | |
| merchantId | UUID | FK → merchants.id | |
| name | VARCHAR(100) | NOT NULL | Human-readable key name |
| keyPrefix | VARCHAR(20) | NOT NULL | First 8 chars of key (for display) |
| keyHash | VARCHAR(255) | NOT NULL | bcrypt hash of the full key |
| status | ENUM | `ACTIVE`, `REVOKED`, `EXPIRED`, DEFAULT `ACTIVE` | |
| lastUsedAt | TIMESTAMP | NULLABLE | |
| expiresAt | TIMESTAMP | NULLABLE | For rotation overlap window |
| rotatedFromKeyId | UUID | NULLABLE, FK → store_api_keys.id | Links to previous key during rotation |
| createdAt | TIMESTAMP | DEFAULT NOW() | |
| revokedAt | TIMESTAMP | NULLABLE | |

---

## 7. Business Rules & Validation

| Rule | Description |
|------|-------------|
| **URL Uniqueness** | A merchant cannot have two stores with the same URL |
| **URL Format** | Must be a valid HTTPS URL (HTTP allowed only in development) |
| **Store Limit** | Configurable per plan tier. Default free tier: 3 stores. Backend enforces at creation |
| **No Credentials at Creation** | Store creation only requires name, URL, and platformType. Credentials are configured separately inside the store via the API Keys page (`PUT /api/stores/:storeId/credentials`) |
| **Credential Encryption** | Store credentials JSONB field is encrypted at rest using AES-256-GCM |
| **Credential Display** | API keys and store credentials are NEVER returned in full via GET endpoints — only masked (first 4 + last 4 chars) |
| **Auto-Test on Credential Save** | When credentials are saved via PUT, backend automatically runs a connection test and returns the result |
| **Soft Delete** | Store deletion is always a soft delete. Hard delete runs 30 days later via BullMQ scheduled job |
| **Cascade Soft Delete** | Deleting a store soft-deletes all child records: knowledge sources, products, conversations, API keys |
| **Connection Test Timeout** | Connection test has 10-second timeout. After timeout → status FAILED |
| **Health Check Skips Unconfigured** | Health check BullMQ job skips stores with connectionStatus = NOT_CONFIGURED or DISCONNECTED |
| **API Key Rotation** | Old key remains valid for 24 hours after rotation. After window, old key auto-revokes |
| **API Key Generation** | Full plaintext key is returned ONLY in the creation response. It is NEVER stored or retrievable again |
| **Health Check Frequency** | Connection health check runs every 15 minutes via BullMQ cron (only for stores with credentials) |
| **Name Validation** | Store name: 2–100 characters, alphanumeric + spaces + hyphens allowed |

---

## 8. Error Handling

| Error Scenario | HTTP Status | Error Code | User Message |
|---------------|------------|------------|-------------|
| Store name already exists for this merchant | 409 | `STORE_NAME_DUPLICATE` | "You already have a store with this name" |
| Store URL already exists for this merchant | 409 | `STORE_URL_DUPLICATE` | "This URL is already connected to another store" |
| Store limit reached for plan | 403 | `STORE_LIMIT_REACHED` | "Your current plan allows {limit} stores. Upgrade to add more" |
| Invalid store URL format | 400 | `INVALID_URL` | "Please enter a valid store URL (https://...)" |
| Connection test failed - timeout | 422 | `CONNECTION_TIMEOUT` | "Could not reach your store. Check the URL and try again" |
| Connection test failed - invalid creds | 422 | `INVALID_CREDENTIALS` | "The API credentials are invalid. Please verify and try again" |
| Connection test - no creds configured | 400 | `CREDENTIALS_NOT_CONFIGURED` | "Please configure your platform credentials first" |
| Store not found | 404 | `STORE_NOT_FOUND` | "Store not found" |
| Unauthorized store access | 403 | `STORE_ACCESS_DENIED` | "You don't have access to this store" |
| Delete confirmation mismatch | 400 | `DELETE_CONFIRM_MISMATCH` | "The store name you entered doesn't match" |

---

## 9. Zustand Stores (Frontend State)

### ActiveStoreStore
```typescript
interface ActiveStoreState {
  activeStore: Store | null;          // Currently selected store (null = portfolio view)
  setActiveStore: (store: Store) => void;
  clearActiveStore: () => void;       // Back to portfolio view
  isStoreContext: boolean;            // Computed: activeStore !== null
}
```

**Behavior:**
- Set when merchant clicks a store from the `/stores` page list
- Cleared when merchant clicks "← Back to all stores"
- Persisted to `sessionStorage` (survives page refresh within session)
- All store-scoped TanStack Query hooks use `activeStore.id` as part of their query key

### StoreListStore (optional cache)
```typescript
interface StoreListState {
  stores: StoreSummary[];              // Minimal store data for the /stores list page
  setStores: (stores: StoreSummary[]) => void;
  addStore: (store: StoreSummary) => void;
  removeStore: (storeId: string) => void;
  updateStoreHealth: (storeId: string, status: ConnectionStatus) => void;
}
```

---

## 10. TanStack Query Hooks

| Hook | Query Key | Endpoint | Usage |
|------|-----------|----------|-------|
| `useStores()` | `['stores']` | GET `/api/stores` | Sidebar store list + portfolio view |
| `useStore(storeId)` | `['stores', storeId]` | GET `/api/stores/{storeId}` | Store dashboard + settings |
| `useCreateStore()` | mutation | POST `/api/stores` | Store creation wizard |
| `useUpdateStore()` | mutation | PUT `/api/stores/{storeId}` | Store settings (general) |
| `useDeleteStore()` | mutation | DELETE `/api/stores/{storeId}` | Store deletion |
| `useStoreCredentials(storeId)` | `['stores', storeId, 'credentials']` | GET `/api/stores/{storeId}/credentials` | API Keys page — platform connection |
| `useSaveCredentials()` | mutation | PUT `/api/stores/{storeId}/credentials` | Save/update platform creds |
| `useClearCredentials()` | mutation | DELETE `/api/stores/{storeId}/credentials` | Disconnect store creds |
| `useTestConnection()` | mutation | POST `/api/stores/{storeId}/test-connection` | Connection test button |
| `useStoreApiKeys(storeId)` | `['stores', storeId, 'api-keys']` | GET `/api/stores/{storeId}/api-keys` | API Keys page — store keys |
| `useCreateApiKey()` | mutation | POST `/api/stores/{storeId}/api-keys` | Generate key |
| `useRevokeApiKey()` | mutation | DELETE `/api/stores/{storeId}/api-keys/{keyId}` | Revoke key |
| `useRotateApiKey()` | mutation | POST `/api/stores/{storeId}/api-keys/{keyId}/rotate` | Rotate key |

**Invalidation rules:**
- After `useCreateStore()` succeeds → invalidate `['stores']`
- After `useUpdateStore()` succeeds → invalidate `['stores']` and `['stores', storeId]`
- After `useDeleteStore()` succeeds → invalidate `['stores']`, clear ActiveStoreStore
- After `useSaveCredentials()` succeeds → invalidate `['stores', storeId, 'credentials']` and `['stores', storeId]`
- After `useClearCredentials()` succeeds → invalidate `['stores', storeId, 'credentials']` and `['stores', storeId]`
- After API key mutations → invalidate `['stores', storeId, 'api-keys']`

---

## 11. NestJS Module Structure

```
src/modules/store/
├── store.module.ts
├── store.controller.ts               ← Store CRUD (create, list, get, update, delete)
├── store.service.ts
├── store-credential.controller.ts     ← Platform credential CRUD + test-connection
├── store-credential.service.ts        ← Credential encryption, validation, saving
├── store-health.service.ts            ← Connection health check logic
├── store-connection.service.ts        ← Platform-specific connection testing
├── store-api-key.controller.ts        ← Store API key CRUD + rotation
├── store-api-key.service.ts
├── dto/
│   ├── create-store.dto.ts            ← name, url, platformType only
│   ├── update-store.dto.ts            ← name only
│   ├── save-credentials.dto.ts        ← platform-specific credential fields
│   ├── create-api-key.dto.ts
│   └── test-connection.dto.ts
├── entities/
│   ├── store.entity.ts
│   └── store-api-key.entity.ts
├── guards/
│   └── store-owner.guard.ts           ← Ensures merchant owns the store
├── adapters/
│   ├── shopify.adapter.ts             ← Shopify API connection testing
│   ├── woocommerce.adapter.ts         ← WooCommerce API connection testing
│   └── custom.adapter.ts              ← Generic URL reachability test
└── jobs/
    └── store-health-check.processor.ts  ← BullMQ cron (skips NOT_CONFIGURED stores)
```

---

## 12. Acceptance Criteria

### Store CRUD
- ✅ POST /api/stores creates store with name, URL, platformType only — NO credentials
- ✅ New store has connectionStatus = NOT_CONFIGURED
- ✅ GET /api/stores returns all merchant's stores with summary counts
- ✅ GET /api/stores/:storeId returns full store details (credentials never in this response)
- ✅ PUT /api/stores/:storeId updates store name, logs audit event
- ✅ DELETE /api/stores/:storeId soft-deletes store, returns 204
- ✅ Duplicate URL for same merchant returns 409
- ✅ Store limit enforced per plan tier

### Platform Connection (Credentials) — on API Keys page
- ✅ PUT /credentials saves platform credentials, auto-runs connection test
- ✅ GET /credentials returns masked credential values + connection status
- ✅ DELETE /credentials clears credentials, sets connectionStatus = DISCONNECTED
- ✅ Shopify adapter validates API key + secret via Shopify API
- ✅ WooCommerce adapter validates consumer key + secret via WooCommerce API
- ✅ Connection timeout at 10 seconds returns meaningful error
- ✅ Invalid credentials return specific error code but still save (merchant can fix later)
- ✅ POST /test-connection works only when credentials are configured, returns 400 otherwise

### API Key Management
- ✅ Full API key shown only once at creation time
- ✅ GET returns masked keys only (prefix visible)
- ✅ Revoked key returns 401 on future API calls
- ✅ Rotated key has 24h overlap window
- ✅ After overlap window, old key auto-revokes

### Frontend
- ✅ Left sidebar has a dedicated "Stores" link on every page
- ✅ `/stores` page has a "Create Store" button
- ✅ Validation: minimum 2 chars, URL must be actual URL
- ✅ Checking uniqueness of URL prior to save
- ✅ Clicking store in the list enters store context, updates URL
- ✅ Store Dashboard handles `NOT_CONFIGURED` gracefully
- ✅ Settings form allows updating name (not URL)
- ✅ Changing name updates frontend instantaneously (optimistic update)
- ✅ Delete store requires confirmation typing
- ✅ After store deletion, merchant redirects back to `/stores`
- ✅ API Keys page > Platform Connection shows setup form when no creds configured
- ✅ API Keys page > Platform Connection shows masked values + Test Connection when creds exist
- ✅ API Keys page > Store API Keys section shows key list with generate/revoke/rotate
- ✅ Store settings form pre-populates with current data
- ✅ Delete confirmation requires typing store name
- ✅ Page refresh preserves active store context (sessionStorage)

### Health Monitoring
- ✅ Health check BullMQ job runs every 15 minutes
- ✅ Health check SKIPS stores with connectionStatus = NOT_CONFIGURED or DISCONNECTED
- ✅ Status transitions (HEALTHY → UNHEALTHY) trigger notification via C1
- ✅ Sidebar health dot updates within 60 seconds of status change
