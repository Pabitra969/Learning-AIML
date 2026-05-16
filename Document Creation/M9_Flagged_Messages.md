# M9: Flagged Messages & Answer Correction — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** M9 (Quality Oversight)
> **Target:** Merchants / AI Ops Managers
> **Depends On:** M8 (Conversations), M4 (Knowledge Sources)

---

## 1. Objective

The **M9** module is the primary feedback loop for AI accuracy. It allows merchants to review "flagged" interactions—whether flagged automatically by the AI (low confidence) or manually by the visitor—and correct the AI's understanding. These corrections feed directly back into **M4 (Knowledge Sources)** to prevent future errors.

---

## 2. Tech Stack & Library Versions

| Component | Library | Version | Detail |
| :--- | :--- | :--- | :--- |
| **Logic** | NestJS | `11.1.x` | Backend services for flagging. |
| **AI Filter** | Zod | `3.24.x` | Structured correction payloads. |
| **Search** | Elasticsearch / Meilisearch | `8.x` | (Optional) Search for specific key-phrases. |
| **Backend** | TypeORM + Postgres | `0.3.x` / `18.x` | Audit tracking of corrections. |

---

## 3. User Stories

| ID | As a... | I want to... | So that... |
| :--- | :--- | :--- | :--- |
| **M9-US1** | Merchant | See a list of messages the AI was "unsure" about | I can proactively correct the bot's knowledge. |
| **M9-US2** | AI Manager | Review visitor "thumbs down" feedback | I know exactly where the AI is frustrating customers. |
| **M9-US3** | Merchant | Edit an AI's response and save it as "Correct" | The AI learns from the correction for similar future queries. |
| **M9-US4** | Merchant | Attach a correction to a specific Knowledge Source | I can update the documentation directly from the inbox. |

---

## 4. Flagging Lifecycle

### 4.1. Automatic Flagging (AI-Driven)
*   **Confidence Score:** If the AI's bridge model returns a confidence score below a merchant-defined threshold (e.g., 75%), the message is automatically marked as `FLAGGED_LOW_CONFIDENCE`.
*   **Sentiment Alert:** If the AI detects high frustration or profanity in the visitor's message, it marks it as `FLAGGED_NEGATIVE_SENTIMENT`.

### 4.2. Manual Flagging (Visitor-Driven)
*   Visitors can click a "👎" icon on any AI response in the **W1** widget.
*   The system collects an optional "What was wrong?" comment (e.g., "Out of stock", "Incorrect price").

---

## 5. UI / Screen Description

### 5.1. Flagged Messages Queue (`/ai-quality/flagged`)
- **Summary Header:** Metrics on "Daily Flag Rate" and "Accuracy Score" (Total messages vs. Flagged).
- **The Queue Table:**
  - **Visitor Message:** What was asked.
  - **AI Answer:** What was given.
  - **Flag Reason:** Low Confidence | Visitor Feedback | Negative Sentiment.
  - **Source Link:** Which PDF/URL the AI used to generate this (from M4).
- **The Correction Panel:**
  - **Left Side:** The original chat context.
  - **Right Side:** "How should the AI answer this next time?"
  - **RETRAIN Button:** Validates and commits the text to the persistent memory store.

---

## 6. Functional Flow: The "Correct & Retrain" Loop

```mermaid
sequenceDiagram
    participant Merchant
    participant M9 (Flagged Service)
    participant M4 (Knowledge Service)
    participant Qdrant

    Merchant->>M9: Selects Flagged Message
    Merchant->>M9: Types Correct Answer: "Standard shipping is $5, not $10."
    M9->>M4: Create Temporary Correction Chunk
    M4->>Qdrant: Update Vector with High-Priority Weight
    M9->>M9: Update Message Status: 'RESOLVED_CORRECTED'
    M4-->>Merchant: Show "Knowledge Base Updated" Toast
```

---

## 7. API Specification

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/flagged-messages` | JWT | Paginated queue of unresolved flags. |
| `POST` | `/api/v1/flagged-messages/:id/resolve`| JWT | Mark as "Discard" or "Approved as-is". |
| `POST` | `/api/v1/flagged-messages/:id/correct`| JWT | Submit a new correct answer. |
| `GET` | `/api/v1/ai-metrics` | JWT | Get accuracy/resolution stats. |

---

## 8. Business Rules

1.  **Impersonation Logic:** Corrections made by a human **always override** the original RAG document until the document itself is updated in **M4**.
2.  **Notification:** When a message is flagged as `NEGATIVE_SENTIMENT`, an notification is sent to **C1 (Alert Engine)** immediately for human review.
3.  **Accuracy Thresholds:** Merchants can set the "Sensitivity" of the AI. (High sensitivity = more flags / higher accuracy).
4.  **Ownership:** Every correction is audited in **C2 (Audit Engine)** with the admin's `actorId`.

---

## 9. Acceptance Criteria

- ✅ Flagged panel filters correctly by "Confidence" vs "Visitor Feedback".
- ✅ "Correct & Retrain" updates the AI response within 60 seconds (Sync to Vector DB).
- ✅ Accuracy metrics update in real-time as flags are resolved.
- ✅ Corrected messages provide a link to the corresponding Knowledge Source.
- ✅ Discarding a flag removes it from the "Pending" queue without affecting knowledge.
