# M4: Knowledge Data Sources & Pipeline — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** M4 — Knowledge Data Sources & Pipeline
> **Target:** `merchant-web` + `api`
> **Depends On:** M3 (Store Management)
> **Redesign Sections:** §4.3 Knowledge Source Management, §11 RAG Pipeline (Stages 1–6), §4.13 Versioning & Rollback

---

## 1. Objective

Implement the knowledge ingestion system that feeds the AI chatbot's RAG (Retrieval-Augmented Generation) pipeline. Merchants can add multiple knowledge sources per store — website pages, uploaded files, sitemaps, or manually entered text. Each source is processed through a pipeline: crawl/extract → chunk → embed → store in Qdrant (vector DB). The system supports versioning so merchants can roll back to a previous knowledge state.

**Key Design Decision:** The AI chatbot can only answer accurately if it has well-structured, up-to-date knowledge. This module is the single source of truth for all content the chatbot draws from. Every source has a processing status, and merchants can monitor progress in real time.

---

| Component | Library | Version | Purpose |
|-----------|---------|---------|---------|
| Backend | NestJS | `11.1.x` | Core API, delegates jobs to Python worker via BullMQ |
| Queue | BullMQ (Python) | `5.71.x/bullmq` | Async job delegation from NestJS to Python workers |
| AI / RAG | LangChain (Python) | `0.3.x` | Chunking and embeddings orchestration inside worker |
| Vector DB | Qdrant | `1.17.x` | Storing and retrieving vector embeddings |
| File Parsing | pdfplumber / bs4 | `latest` | Extracting text from files and web inside Python worker |

---

## 2. User Stories

| ID | As a... | I want to... | So that... |
|----|---------|-------------|------------|
| M4-US1 | Merchant | Add a website URL as a knowledge source | The chatbot can answer questions about my website content |
| M4-US2 | Merchant | Upload a PDF or document file | The chatbot learns from my product manuals, FAQs, and guides |
| M4-US3 | Merchant | Add a sitemap URL to crawl multiple pages at once | I don't have to add each page one by one |
| M4-US4 | Merchant | Manually type or paste text as a knowledge source | I can add custom Q&A, policies, or copy without a file |
| M4-US5 | Merchant | See the processing status of each source | I know when the chatbot has learned from it |
| M4-US6 | Merchant | Re-sync a source to get the latest content | The chatbot stays up to date when my website changes |
| M4-US7 | Merchant | Delete a knowledge source | I can remove outdated or irrelevant content |
| M4-US8 | Merchant | See knowledge versions and roll back | I can restore a previous working knowledge state if something breaks |
| M4-US9 | Merchant | See a preview of what was extracted from a source | I can verify the chatbot is learning the right content |
| M4-US10 | Merchant | Configure the auto-refresh interval for a URL/Sitemap | The chatbot stays up to date on my terms without killing my server |

---

## 3. Functional Flows

### Flow 1: Adding a URL Source
```
1. Merchant navigates to /stores/{storeId}/knowledge
2. Clicks "Add Source" → selects "Website URL"
3. Enters URL → clicks "Add"
4. Frontend calls POST /api/stores/{storeId}/knowledge-sources
   with type: URL, url: "https://..."
5. Backend creates KnowledgeSource record (status: PENDING)
6. Enqueues BullMQ job: knowledge-ingest queue
7. Frontend shows source in list with status badge: "Processing..."
8. BullMQ job executes:
   Stage 1 — Fetch: HTTP GET the URL, extract HTML content
   Stage 2 — Clean: Strip HTML tags, navigation, footers
   Stage 3 — Chunk: Split into 512-token chunks (LlamaIndex)
   Stage 4 — Embed: Generate vector embeddings (LiteLLM → embedding model)
   Stage 5 — Store: Upsert chunks into Qdrant collection
              (namespace: storeId for tenant isolation)
   Stage 6 — Snapshot: Create KnowledgeVersion record
9. Source status updates to: READY
10. Frontend polls status every 5 seconds OR receives WebSocket push
11. Status badge changes to: "Ready ✅" + chunk count shown
```

### Flow 2: Adding a Sitemap Source
```
1. Merchant selects "Sitemap URL" → enters sitemap URL
2. Backend validates URL is a valid XML sitemap
3. Backend parses sitemap → extracts all page URLs
4. Creates ONE KnowledgeSource record (type: SITEMAP)
   + creates child crawl URLs stored in source.metadata.urls[]
5. Enqueues one BullMQ job PER page URL (fan-out)
6. Progress shown as: "Processing 12/45 pages..."
7. After all pages processed → source status: READY
   Individual page failures are tracked in source.metadata.failedUrls[]
```

### Flow 3: Uploading a File
```
1. Merchant selects "File Upload"
2. Drag & drop area accepts: PDF, DOCX, TXT, MD, CSV
3. File size limit: 10MB per file, 5 files at once
4. Frontend calls POST /api/stores/{storeId}/knowledge-sources/upload
   (multipart/form-data)
5. Backend:
   a. Validates file type and size
   b. Uploads file to Cloudflare R2 (object storage)
   c. Creates KnowledgeSource record (status: PENDING, storageKey: R2 key)
   d. Enqueues BullMQ job with R2 key reference
6. BullMQ job:
   Stage 1 — Fetch: Download from R2
   Stage 2 — Parse: PDF → text (pdf-parse), DOCX → text (mammoth)
   Stage 3 — Chunk → Embed → Store (same as URL flow)
7. Source status: READY
```

### Flow 4: Adding Manual Text
```
1. Merchant selects "Manual Text"
2. Text area editor (supports markdown)
3. Label field: "Support FAQ", "Return Policy", etc.
4. Merchant types/pastes content → clicks "Save & Process"
5. Backend creates KnowledgeSource record (type: MANUAL, content stored in DB)
6. Enqueues pipeline job (same chunking/embedding flow)
7. Source status: READY
```

### Flow 5: Re-syncing a Source
```
1. Merchant clicks "Re-sync" on an existing URL or Sitemap source
2. Confirmation: "This will re-fetch and re-process the source
   with the latest content. The current version will be saved
   as a snapshot before updating."
3. Backend:
   a. Creates KnowledgeVersion snapshot of current state
   b. Deletes existing Qdrant vectors for this sourceId
   c. Enqueues fresh ingest job
4. Source status → PROCESSING → READY
5. Version history updated
```

### Flow 6: Deleting a Knowledge Source
```
1. Merchant clicks "Delete" on a source → confirmation modal
2. Frontend calls DELETE /api/stores/{storeId}/knowledge-sources/{sourceId}
3. Backend:
   a. Soft-deletes KnowledgeSource record (status → DELETED)
   b. Enqueues BullMQ cleanup job:
      - Deletes Qdrant vectors for this sourceId (filtered delete)
      - Deletes file from R2 (if file-based source)
   c. Creates audit event via C2
4. Merchant sees source removed from list
```

### Flow 7: Viewing Knowledge Versions & Rollback
```
1. Merchant navigates to /stores/{storeId}/knowledge → "Versions" tab
2. Shows version history: date, source count, chunk count, who triggered
3. Each version marked as: "Current" | "Snapshot"
4. Merchant clicks "Rollback to this version" → confirmation modal
5. Backend:
   a. Identifies all sourceIds in that version snapshot
   b. Clears current Qdrant vectors for the store
   c. Re-processes all sources in the target version
   d. Updates knowledge_versions.current flag
6. Frontend: success toast + version list updates
```

### Flow 8: Scheduled Auto-Refresh
```
1. BullMQ cron job runs daily (e.g., nightly)
2. For each store, it evaluates the `autoRefreshInterval` of URL and SITEMAP sources:
   a. If `DAILY`: Enqueues re-sync job every night
   b. If `WEEKLY`: Enqueues re-sync job once a week (e.g., Sunday)
   c. If `NEVER`: Skips source
3. After completion → creates notification via C1:
   "Knowledge sources refreshed: {n} updated, {m} failed"
4. Updates source.lastSyncedAt timestamp
```

---

## 4. Screen / Page Descriptions

### 4.1 Knowledge Sources List — `/stores/{storeId}/knowledge`

| Element | Description |
|---------|-------------|
| **Page Header** | "Knowledge Sources" title + "Add Source" button (dropdown: URL, Sitemap, File Upload, Manual Text) |
| **Tab Bar** | "Sources" (default) \| "Versions" |
| **Source Table** | Columns: Source name/label, Type icon (🌐 URL / 📄 File / 🗺️ Sitemap / ✏️ Manual), Status badge, Chunks, Last synced, Actions |
| **Status Badges** | `PENDING` (grey) → `PROCESSING` (blue spinner) → `READY` (green) → `FAILED` (red) → `OUTDATED` (yellow) |
| **Empty State** | Illustration + "Add your first knowledge source to start teaching your chatbot" |
| **Source Actions** | Re-sync (URL/Sitemap only), Preview extracted content, Delete |
| **Stats Bar** | Total sources: N | Total chunks: N | Last updated: {time} |

### 4.2 Add Source Modal — (shared modal for all types)

| Type | Fields |
|------|--------|
| **URL** | URL input (with validation), Source label (optional, auto-fills from page title) |
| **Sitemap** | Sitemap URL input, auto-detects sitemap format (XML/HTML) |
| **File Upload** | Drag & drop zone, accepted types list, size limit info, multiple files |
| **Manual Text** | Label input, Markdown-enabled text area with preview toggle |

### 4.3 Source Detail / Preview — `/stores/{storeId}/knowledge/{sourceId}`

| Element | Description |
|---------|-------------|
| **Source Info** | Type, URL/filename, Created date, Last synced, Status |
| **Processing Log** | Step-by-step log of the pipeline: Fetched → Cleaned → Chunked (N chunks) → Embedded → Stored |
| **Extracted Content Preview** | First 5 chunks shown as text cards (with chunk index, token count) |
| **"View All Chunks"** | Paginated list of all extracted chunks for this source |
| **Re-sync Button** | Only for URL/Sitemap sources |

### 4.4 Knowledge Versions Tab

| Element | Description |
|---------|-------------|
| **Version Timeline** | Vertical list: version number, date created, trigger (manual / auto-sync), source count, chunk count |
| **Current Version** | Highlighted with "Current" badge |
| **Rollback Button** | Each past version has "Rollback to this version" button |
| **Rollback Confirmation** | Modal: "Rolling back will re-process all sources from this snapshot. This may take a few minutes." |

---

## 5. API Endpoints

### Knowledge Source Management
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/stores/:storeId/knowledge-sources` | Merchant JWT | List all knowledge sources |
| `POST` | `/api/stores/:storeId/knowledge-sources` | Merchant JWT | Add URL / Sitemap / Manual source |
| `POST` | `/api/stores/:storeId/knowledge-sources/upload` | Merchant JWT | Upload file source (multipart) |
| `GET` | `/api/stores/:storeId/knowledge-sources/:sourceId` | Merchant JWT | Get source detail + chunks preview |
| `DELETE` | `/api/stores/:storeId/knowledge-sources/:sourceId` | Merchant JWT | Delete source (clears vectors) |
| `POST` | `/api/stores/:storeId/knowledge-sources/:sourceId/resync` | Merchant JWT | Trigger re-sync for URL/Sitemap |

### Knowledge Versions
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/stores/:storeId/knowledge-versions` | Merchant JWT | List all knowledge versions |
| `POST` | `/api/stores/:storeId/knowledge-versions/:versionId/rollback` | Merchant JWT | Roll back to a specific version |

### Request / Response Examples

**POST /api/stores/:storeId/knowledge-sources** — *Add URL source*
```json
// Request
{
  "type": "URL",
  "url": "https://myshop.com/faq",
  "label": "FAQ Page"
}

// Response (201 Created)
{
  "id": "uuid",
  "storeId": "uuid",
  "type": "URL",
  "label": "FAQ Page",
  "url": "https://myshop.com/faq",
  "status": "PENDING",
  "chunkCount": null,
  "lastSyncedAt": null,
  "createdAt": "2026-03-31T10:00:00Z"
}
```

**POST /api/stores/:storeId/knowledge-sources** — *Add Sitemap*
```json
// Request
{
  "type": "SITEMAP",
  "url": "https://myshop.com/sitemap.xml",
  "label": "Full Site Sitemap"
}

// Response (201 Created)
{
  "id": "uuid",
  "type": "SITEMAP",
  "label": "Full Site Sitemap",
  "url": "https://myshop.com/sitemap.xml",
  "status": "PENDING",
  "metadata": {
    "totalUrls": 45,
    "processedUrls": 0,
    "failedUrls": []
  },
  "chunkCount": null,
  "lastSyncedAt": null,
  "createdAt": "2026-03-31T10:00:00Z"
}
```

**POST /api/stores/:storeId/knowledge-sources** — *Add Manual Text*
```json
// Request
{
  "type": "MANUAL",
  "label": "Return Policy",
  "content": "# Return Policy\n\nWe accept returns within 30 days..."
}

// Response (201 Created)
{
  "id": "uuid",
  "type": "MANUAL",
  "label": "Return Policy",
  "status": "PENDING",
  "chunkCount": null,
  "createdAt": "2026-03-31T10:00:00Z"
}
```

**GET /api/stores/:storeId/knowledge-sources/:sourceId** — *Detail with chunk preview*
```json
{
  "id": "uuid",
  "type": "URL",
  "label": "FAQ Page",
  "url": "https://myshop.com/faq",
  "status": "READY",
  "chunkCount": 18,
  "lastSyncedAt": "2026-03-31T10:05:00Z",
  "processingLog": [
    { "stage": "FETCH", "status": "SUCCESS", "durationMs": 320, "timestamp": "2026-03-31T10:00:01Z" },
    { "stage": "CLEAN", "status": "SUCCESS", "durationMs": 15, "timestamp": "2026-03-31T10:00:02Z" },
    { "stage": "CHUNK", "status": "SUCCESS", "chunks": 18, "durationMs": 45, "timestamp": "2026-03-31T10:00:02Z" },
    { "stage": "EMBED", "status": "SUCCESS", "durationMs": 2100, "timestamp": "2026-03-31T10:00:04Z" },
    { "stage": "STORE", "status": "SUCCESS", "durationMs": 180, "timestamp": "2026-03-31T10:00:05Z" }
  ],
  "chunkPreview": [
    { "index": 0, "text": "Welcome to our FAQ page. Here you'll find answers...", "tokenCount": 85 },
    { "index": 1, "text": "Q: What is your return policy? A: We accept returns...", "tokenCount": 92 }
  ]
}
```

**GET /api/stores/:storeId/knowledge-versions**
```json
{
  "data": [
    {
      "id": "uuid-v3",
      "versionNumber": 3,
      "isCurrent": true,
      "trigger": "MANUAL_RESYNC",
      "sourceCount": 6,
      "chunkCount": 142,
      "createdAt": "2026-03-31T10:00:00Z",
      "createdBy": "merchant@email.com"
    },
    {
      "id": "uuid-v2",
      "versionNumber": 2,
      "isCurrent": false,
      "trigger": "AUTO_REFRESH",
      "sourceCount": 5,
      "chunkCount": 118,
      "createdAt": "2026-03-30T02:00:00Z",
      "createdBy": "system"
    }
  ]
}
```

---

## 6. Database Entities

### KnowledgeSource
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| storeId | UUID | FK → stores.id, indexed | Owner store |
| merchantId | UUID | FK → merchants.id | |
| type | ENUM | `URL`, `SITEMAP`, `FILE`, `MANUAL`, NOT NULL | Source type |
| label | VARCHAR(200) | NULLABLE | Human-readable label |
| url | VARCHAR(1000) | NULLABLE | For URL/Sitemap types |
| storageKey | VARCHAR(500) | NULLABLE | R2 object key for FILE type |
| content | TEXT | NULLABLE | For MANUAL type |
| status | ENUM | `PENDING`, `PROCESSING`, `READY`, `FAILED`, `OUTDATED`, `DELETED`, DEFAULT `PENDING` | |
| chunkCount | INTEGER | NULLABLE | Number of vector chunks stored |
| processingLog | JSONB | NULLABLE | Stage-by-stage pipeline log |
| metadata | JSONB | NULLABLE | Sitemap: url list, failed urls. File: mime, size |
| errorMessage | TEXT | NULLABLE | Last error if status=FAILED |
| lastSyncedAt | TIMESTAMP | NULLABLE | When last successfully processed |
| autoRefreshInterval | ENUM | DEFAULT 'NEVER' | Options: `DAILY`, `WEEKLY`, `NEVER`. Controls scheduled scrape frequency |
| createdAt | TIMESTAMP | DEFAULT NOW() | |
| updatedAt | TIMESTAMP | DEFAULT NOW() | |

**Indexes:**
- `idx_ks_store_status`: (storeId, status)
- `idx_ks_store_type`: (storeId, type)
- `idx_ks_last_sync`: (storeId, lastSyncedAt) — for auto-refresh queries

### KnowledgeVersion
| Field | Type | Constraints | Description |
|-------|------|------------|-------------|
| id | UUID | PK | |
| storeId | UUID | FK → stores.id, indexed | |
| versionNumber | INTEGER | NOT NULL, auto-increment per store | |
| isCurrent | BOOLEAN | DEFAULT false, indexed | Only one version is current per store |
| trigger | ENUM | `MANUAL_ADD`, `MANUAL_RESYNC`, `AUTO_REFRESH`, `ROLLBACK`, `FILE_UPLOAD` | |
| sourceSnapshot | JSONB | NOT NULL | Array of sourceIds + their state at this version |
| sourceCount | INTEGER | NOT NULL | |
| chunkCount | INTEGER | NOT NULL | |
| qdrantCollectionSnapshot | VARCHAR(200) | NULLABLE | Qdrant collection/segment reference if applicable |
| createdAt | TIMESTAMP | DEFAULT NOW() | |
| createdBy | VARCHAR(200) | NOT NULL | Email or "system" |

**Indexes:**
- `idx_kv_store_current`: (storeId, isCurrent)
- `idx_kv_store_version`: (storeId, versionNumber)

---

## 7. RAG Pipeline — Detailed Stages

```
Input Source (URL / File / Sitemap / Manual Text)
        │
        ▼
Stage 1 — FETCH
  - URL/Sitemap: HTTP GET with timeout (15s), follow redirects
  - File: Download from Cloudflare R2
  - Manual: Read content from DB
  - Error: Mark source FAILED, log errorMessage
        │
        ▼
Stage 2 — CLEAN & EXTRACT
  - HTML: Readability-style extraction (remove nav, header, footer, scripts)
  - PDF: pdf-parse library → raw text
  - DOCX: mammoth → markdown text
  - TXT/MD: Direct use
  - CSV: Convert rows to natural language sentences
  - Error: Mark source FAILED
        │
        ▼
Stage 3 — CHUNK
  - Library: LlamaIndex SentenceSplitter
  - Chunk size: 512 tokens (configurable per store in advanced settings)
  - Overlap: 50 tokens (context continuity)
  - Each chunk records: sourceId, chunkIndex, tokenCount, text
  - Metadata attached: storeId, sourceId, sourceType, url/filename
        │
        ▼
Stage 4 — EMBED
  - Library: LiteLLM (model abstraction)
  - Default model: text-embedding-3-small (OpenAI)
  - Batch size: 100 chunks per API call
  - Retry: 3 attempts with exponential backoff
  - Each chunk → 1536-dimensional float vector
        │
        ▼
Stage 5 — STORE (Qdrant)
  - Collection: "{storeId}_knowledge" (per-tenant collection)
  - Point ID: deterministic hash(sourceId + chunkIndex) for
    idempotent upserts (safe to re-run)
  - Payload: { storeId, sourceId, sourceType, chunkIndex, text, url, label }
  - Filter: storeId ensures tenant isolation at query time
  - Operation: upsert (not insert) — safe for re-sync
        │
        ▼
Stage 6 — SNAPSHOT
  - Create/update KnowledgeVersion record
  - Update KnowledgeSource: status=READY, chunkCount, lastSyncedAt
  - Emit WebSocket event to frontend: source status update
```

---

## 8. BullMQ Job Structure

### Queues
| Queue | Purpose | Concurrency |
|-------|---------|-------------|
| `knowledge-ingest` | Main pipeline per source | 5 concurrent |
| `knowledge-cleanup` | Delete Qdrant vectors on source delete | 10 concurrent |
| `knowledge-refresh` | Scheduled auto-refresh | 3 concurrent |

### Job Payload: `knowledge-ingest`
```typescript
interface KnowledgeIngestJob {
  storeId: string;
  sourceId: string;
  type: 'URL' | 'SITEMAP' | 'FILE' | 'MANUAL';
  isResync: boolean;
  triggeredBy: string; // email or "system"
}
```

### Job Payload: `knowledge-cleanup`
```typescript
interface KnowledgeCleanupJob {
  storeId: string;
  sourceId: string;
  storageKey?: string; // R2 key if file-based
}
```

### Retry Policy
| Scenario | Retries | Backoff |
|----------|---------|---------|
| Network fetch failure | 3 | Exponential (1s, 4s, 16s) |
| Embedding API failure | 3 | Exponential |
| Qdrant write failure | 2 | Fixed 5s |
| File parsing failure | 0 | No retry — mark FAILED immediately |

---

## 9. Business Rules & Validation

| Rule | Description |
|------|-------------|
| **Source Limit** | Configurable per plan tier. Free: 5 sources per store. Pro: 50. Enterprise: unlimited |
| **File Size Limit** | Max 10MB per file |
| **Accepted File Types** | PDF, DOCX, TXT, MD, CSV only. Reject others with clear error |
| **URL Reachability** | URL must be publicly reachable (no auth-protected pages). 15-second fetch timeout |
| **No Duplicate URLs** | Same URL cannot be added twice to the same store. Returns 409 |
| **Sitemap Max URLs** | Max 500 URLs per sitemap. Larger sitemaps truncated with warning |
| **Chunk Size** | Default 512 tokens, 50 token overlap. Store-level override allowed |
| **Idempotent Vectors** | Re-sync uses upsert — deterministic point IDs prevent duplicates in Qdrant |
| **Tenant Isolation** | Qdrant filter by `storeId` on every retrieval query. No cross-store leakage |
| **Version Limit** | Keep last 10 versions per store. Older versions auto-purged |
| **Rollback Re-processes** | Rollback does NOT restore from a snapshot — it re-runs the pipeline on the saved source list |
| **Auto-Refresh Default** | Auto-refresh is OFF by default. Merchant must enable per source |
| **Manual Content Storage** | Manual text stored in DB (not R2). Limit: 50,000 characters per source |
| **Soft Delete** | Sources are soft-deleted in DB. Qdrant cleanup handled async by BullMQ job |

---

## 10. Error Handling

| Error Scenario | HTTP Status | Error Code | User Message |
|---------------|------------|------------|-------------|
| Source limit reached | 403 | `KNOWLEDGE_LIMIT_REACHED` | "Your plan allows {limit} knowledge sources. Upgrade to add more" |
| Duplicate URL | 409 | `DUPLICATE_URL` | "This URL is already added as a knowledge source" |
| Invalid URL format | 400 | `INVALID_URL` | "Please enter a valid URL" |
| URL not reachable | 422 | `URL_NOT_REACHABLE` | "Could not reach this URL. Make sure it's publicly accessible" |
| File too large | 413 | `FILE_TOO_LARGE` | "File exceeds 10MB limit" |
| Unsupported file type | 415 | `UNSUPPORTED_FILE_TYPE` | "Only PDF, DOCX, TXT, MD, CSV files are supported" |
| Sitemap too large | 422 | `SITEMAP_TOO_LARGE` | "Sitemap contains more than 500 URLs. Only the first 500 will be processed" |
| Manual content too long | 400 | `CONTENT_TOO_LONG` | "Manual text cannot exceed 50,000 characters" |
| Source not found | 404 | `SOURCE_NOT_FOUND` | "Knowledge source not found" |
| Pipeline FAILED (async) | — | — | In-app notification via C1: "Knowledge source '{label}' failed to process. View details →" |

---

## 11. Frontend State (TanStack Query)

| Hook | Query Key | Endpoint | Usage |
|------|-----------|----------|-------|
| `useKnowledgeSources(storeId)` | `['stores', storeId, 'knowledge-sources']` | GET `/api/stores/{storeId}/knowledge-sources` | Sources list page |
| `useKnowledgeSource(storeId, sourceId)` | `['stores', storeId, 'knowledge-sources', sourceId]` | GET `/api/stores/{storeId}/knowledge-sources/{sourceId}` | Source detail + preview |
| `useAddKnowledgeSource()` | mutation | POST `/api/stores/{storeId}/knowledge-sources` | Add URL/Sitemap/Manual |
| `useUploadKnowledgeFile()` | mutation | POST `/api/stores/{storeId}/knowledge-sources/upload` | File upload |
| `useDeleteKnowledgeSource()` | mutation | DELETE `/api/stores/{storeId}/knowledge-sources/{sourceId}` | Delete source |
| `useResyncKnowledgeSource()` | mutation | POST `/api/stores/{storeId}/knowledge-sources/{sourceId}/resync` | Re-sync |
| `useKnowledgeVersions(storeId)` | `['stores', storeId, 'knowledge-versions']` | GET `/api/stores/{storeId}/knowledge-versions` | Versions tab |
| `useRollbackVersion()` | mutation | POST `/api/stores/{storeId}/knowledge-versions/{versionId}/rollback` | Rollback |

**Polling & Real-time:**
- Sources with status `PENDING` or `PROCESSING` → poll every 5 seconds
- WebSocket event `knowledge_source:updated` → invalidate `['stores', storeId, 'knowledge-sources']`
- After any mutation → invalidate parent list query

---

## 12. NestJS Module Structure

```
src/modules/knowledge/
├── knowledge.module.ts
├── knowledge-source.controller.ts       ← Source CRUD + upload + resync
├── knowledge-source.service.ts
├── knowledge-version.controller.ts      ← Version list + rollback
├── knowledge-version.service.ts
├── knowledge-pipeline.service.ts        ← Orchestrates all pipeline stages
├── dto/
│   ├── add-knowledge-source.dto.ts      ← type, url, label, content
│   ├── upload-file.dto.ts
│   └── rollback-version.dto.ts
├── entities/
│   ├── knowledge-source.entity.ts
│   └── knowledge-version.entity.ts
├── guards/
│   └── store-owner.guard.ts             ← Reused from M3
├── pipeline/
│   ├── fetch.stage.ts                   ← Stage 1: Fetch content
│   ├── clean.stage.ts                   ← Stage 2: Extract clean text
│   ├── chunk.stage.ts                   ← Stage 3: LlamaIndex chunking
│   ├── embed.stage.ts                   ← Stage 4: LiteLLM embeddings
│   └── store.stage.ts                   ← Stage 5: Qdrant upsert
├── parsers/
│   ├── pdf.parser.ts                    ← pdf-parse
│   ├── docx.parser.ts                   ← mammoth
│   ├── csv.parser.ts                    ← text rows to sentences
│   └── html.parser.ts                   ← Readability extraction
└── jobs/
    ├── knowledge-ingest.processor.ts    ← BullMQ: main pipeline
    ├── knowledge-cleanup.processor.ts   ← BullMQ: vector cleanup
    └── knowledge-refresh.processor.ts  ← BullMQ: scheduled refresh
```

---

## 13. Acceptance Criteria

### Source Management
- ✅ POST /knowledge-sources creates record with status=PENDING
- ✅ BullMQ job enqueued immediately after source creation
- ✅ After successful pipeline — status=READY, chunkCount populated
- ✅ Failed pipeline — status=FAILED, errorMessage logged, notification via C1
- ✅ Duplicate URL returns 409
- ✅ Source limit enforced per plan tier
- ✅ DELETE soft-deletes DB record, async cleanup removes Qdrant vectors
- ✅ Re-sync creates version snapshot before clearing and re-ingesting

### File Upload
- ✅ PDF, DOCX, TXT, MD, CSV accepted; others rejected with 415
- ✅ Files > 10MB rejected with 413
- ✅ File stored in R2 before processing begins
- ✅ Processing pipeline runs same stages as URL sources

### Pipeline
- ✅ URL fetch respects 15s timeout
- ✅ HTML cleaned before chunking (nav/footer/scripts stripped)
- ✅ Chunks are 512 tokens with 50 token overlap
- ✅ Qdrant upsert uses deterministic point IDs (idempotent)
- ✅ All Qdrant points tagged with storeId for tenant isolation
- ✅ Re-sync upserts cleanly (no duplicate vectors)

### Versioning & Rollback
- ✅ KnowledgeVersion created after every successful ingest
- ✅ GET /knowledge-versions returns list in descending order
- ✅ POST /rollback re-processes sources from target version snapshot
- ✅ Max 10 versions kept per store; oldest auto-purged

### Frontend
- ✅ Sources list shows real-time status badge (polling or WebSocket)
- ✅ Sitemap source shows progress: "Processing N/M pages"
- ✅ Source detail shows step-by-step pipeline log
- ✅ Chunk preview shows first 5 extracted chunks
- ✅ Versions tab shows timeline with rollback button
- ✅ Empty state shown when no sources exist
- ✅ File drag-and-drop works; invalid files show inline error

### Auto-Refresh
- ✅ Auto-refresh cron job evaluates intervals nightly
- ✅ Merchant can toggle auto-refresh directly from the source list/settings (DAILY, WEEKLY, NEVER)
- ✅ Only enqueues sources matching their configured interval schedule
- ✅ Sends C1 notification on completion (success + failure count)
