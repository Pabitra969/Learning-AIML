# M10: Customers & CRM — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** M10 (Customer Intelligence)
> **Target:** Merchants / Marketing Managers
> **Depends On:** M3 (Stores), M8 (Conversations)

---

## 1. Objective

The **M10** module transforms anonymous visitors into identified customers. It is a lightweight Customer Relationship Management (CRM) system designed to track a visitor's journey across all store interactions. It manages identity resolution (merging profiles when an email is provided) and generates behavioral segments based on chat history and intent.

---

## 2. Tech Stack & Library Versions

| Layer | Library | Version | Detail |
| :--- | :--- | :--- | :--- |
| **Logic** | NestJS | `11.1.x` | Identity resolution and merging logic. |
| **Database** | PostgreSQL | `18.x` | Relational customer & activity data. |
| **Storage** | S3 / MinIO | `3.x` | Customer avatar and export storage. |
| **Processing** | BullMQ | `5.71.x` | Background profile merging and segmentation. |

---

## 3. User Stories

| ID | As a... | I want to... | So that... |
| :--- | :--- | :--- | :--- |
| **M10-US1** | Merchant | View a list of all identified customers | I can see my growing lead database. |
| **M10-US2** | Merchant | See a full timeline of a customer's chats | I can understand their history before responding. |
| **M10-US3** | Merchant | Automatically tag customers as "Leads" or "High Value" | I can prioritize my support and marketing efforts. |
| **M10-US4** | Merchant | Export customer data (CSV) | I can use it in my primary email marketing tool. |
| **M10-US5** | Merchant | Search for a customer by email or name | I can quickly pull up their support record. |

---

## 4. Identity Resolution (The "Merge" Rule)

Identity management follows a strict **Email-First** visibility rule:

1.  **Anonymous Baseline:** Every new visitor from **W1** starts as an anonymous `visitor_uuid` record in the database.
2.  **Session Persistence:** If they re-visit from the same browser/tab (via `LocalStorage`), the session is linked to the same `visitor_uuid`.
3.  **Identity Trigger:** When a visitor submits an email address (via Lead Form in W1, or via a chat message that the AI extracts), the system triggers the **Merge Workflow**.
4.  **The Merge Logic:**
    *   If the email already exists in the `customers` table:
        *   The current `visitor_uuid` and its entire `activity_history` are **moved** into the existing customer profile.
    *   If the email is new:
        *   A new `customer` record is created.
        *   The current `visitor_uuid` is linked to this new ID.

---

## 5. UI / Screen Description

### 5.1. Customer List (`/customers`)
- **Main Table:** Name, Email, Total Conversations, Last Seen, and Store Tags (e.g., "Frequent Buyer", "Support Needed").
- **Search & Filters:** Filter by date added, conversation count, and custom segmentation tags.

### 5.2. Customer Detail Profile (`/customers/:id`)
- **Header:** Customer name, email, phone, location (GeoIP based).
- **Activity Timeline:** A vertical feed combining:
  - Chat Sessions (with links to M8 transcripts).
  - Knowledge Source Views (what docs they read).
  - Product Clicks (what they clicked in chat).
- **Control Panel:** Manually edit details, add custom tags, or "Delete for GDPR Compliance".

---

## 6. Functional Flow: Automated Segmentation

1.  **AI Analysis:** After each `CLOSED` conversation (M8), a background worker analysis the transcript.
2.  **Intent Tagging:** AI assigns tags (e.g., `INTENT_SUPPORT`, `INTENT_SALES`, `SENTIMENT_NEGATIVE`).
3.  **Dynamic Segmenting:** If a customer meets a condition (e.g., "more than 3 conversations with negative sentiment"), the `segment` table updates their status.
4.  **Platform Alerts:** If a "High Value" segment customer opens a new chat, the merchant receives a priority alert (C1).

---

## 7. Database Entities

### Table: `customers`
| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | |
| `merchantId` | UUID | FK -> `merchants` | |
| `email` | VARCHAR(255) | Unique per Merchant, Indexed | |
| `name` | VARCHAR(255) | | |
| `phone` | VARCHAR(50) | | |
| `tags` | JSONB (Array) | | |
| `metadata` | JSONB | | GeoIP, first_source, etc. |
| `lastActive` | TIMESTAMP | | |
| `createdAt` | TIMESTAMP | DEFAULT NOW() | |

### Table: `customer_visitors`
Map `visitor_uuid` (from W1) to `customer_id`. One customer can have multiple visitor IDs (e.g., phone browser vs laptop).

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `visitorId` | UUID | PK (from W1) | |
| `customerId` | UUID | FK -> `customers` | |

---

## 8. API Specification

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/customers` | JWT | Get all customers (paginated). |
| `GET` | `/api/v1/customers/:id` | JWT | Detailed profile view. |
| `PUT` | `/api/v1/customers/:id` | JWT | Update customer tags/metadata. |
| `GET` | `/api/v1/customers/:id/sessions`| JWT | List sessions associated with this customer. |
| `POST` | `/api/v1/customers/export` | JWT | Export data to CSV/JSON. |

---

## 9. Business Rules & Compliance

1.  **Strict Email Merging:** No automatic merging based on IP/Device fingerprint alone. Email submission is the mandatory "trusted" anchor for identity.
2.  **Data Retention:** Merchants can set a retention policy (default: 3 years). After this, PII (name, email) is pseudonymized.
3.  **GDPR/CCPA:** Support for "Right to be Forgotten"—merchants can delete a customer, which scrubs their record and all connected conversation PII.
4.  **Auto-Tags:** Are generated after every conversation closure but can be manually overridden by a merchant.

---

## 10. Acceptance Criteria

- ✅ Customer record created/retrieved automatically upon email entry.
- ✅ Past anonymous sessions are successfully merged into the identified profile.
- ✅ Search works by both name and email address.
- ✅ Timeline view correctly displays all past transcripts.
- ✅ Segmentation tags update as intent is discovered in chats.
- ✅ Data exports contain all PII and metadata for the current merchant.
