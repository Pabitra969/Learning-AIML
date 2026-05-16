# M8: Conversations, Inbox & Human Handoff — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** M8 (Conversations & Inbox)
> **Target:** Merchants / Support Agents (Merchant-web)
> **Depends On:** M6 (Chatbot Config), W1 (Widget)

---

## 1. Objective

The **M8** module provides merchants with a real-time "Inbox" interface to monitor AI-visitor interactions. It allows human agents to supervise active chats, view visitor intent, and manually take over conversations (Human Handoff) when the AI reaches its limits or the visitor requests a human.

---

## 2. Tech Stack & Library Versions

| Layer | Library | Version | Detail |
| :--- | :--- | :--- | :--- |
| **Frontend** | Next.js + React | `16.2.x` / `19.2.x` | Merchant-web dashboard components. |
| **Realtime** | Socket.IO (Server) | `4.8.x` | Socket-admin gateway to relay visitor messages. |
| **UI State** | TanStack Query | `5.x` | Efficient fetching and caching of chat lists. |
| **Alerts** | NestJS Mailer | `2.x` | Default email dispatch for handoff requests. |
| **Indexing** | PostgreSQL | `18.x` | Searchable message and session logs. |

---

## 3. User Stories

| ID | As a... | I want to... | So that... |
| :--- | :--- | :--- | :--- |
| **M8-US1** | Merchant | See a live list of active chats | I can monitor what visitors are asking. |
| **M8-US2** | Merchant | Receive an email when a human is requested | I can respond to critical queries without idling in the dashboard. |
| **M8-US3** | Merchant | Click a "Take Over" button | I can pause the AI and chat directly with the visitor. |
| **M8-US4** | Merchant | Leave internal notes on a conversation | I can collaborate with other team members on a case. |
| **M8-US5** | Merchant | View visitor context (page URL, cart items) | I can provide better support without asking repetitive questions. |

---

## 4. Functional Flows

### Flow 1: Human Handoff Request & Alerting
```mermaid
sequenceDiagram
    participant Visitor
    participant Widget
    participant Backend
    participant Merchant

    Visitor->>Widget: Clicks "Speak to Human"
    Widget->>Backend: emit('request_human')
    Backend->>Backend: Pause AI Logic
    Backend->>Backend: Write Unread Notification (C1)
    Backend->>Merchant: Send Email Alert (Primary)
    Backend-->>Merchant: Socket.IO relay ('handoff_requested')
    Merchant->>Backend: GET /api/conversations/[id]
    Merchant->>Backend: emit('take_over_chat')
    Backend-->>Widget: emit('agent_joined')
```

### Flow 2: Merchant "Ghost" Monitoring
1.  **Merchant** opens `/dashboard/[storeId]/inbox`.
2.  **Frontend** fetches active sessions from `GET /api/v1/conversations/active`.
3.  **Merchant** selects a session; **Socket.IO** joins the merchant to the specific `visitorId` room as a listener.
4.  As **Visitor** chats with **AI**, the **Merchant** sees messages appear in real-time but remains invisible until they click **"Send Message"** (which auto-triggers Take Over).

---

## 5. UI / Screen Description

### 5.1. Inbox Dashboard (`/inbox`)
- **Left Column: Conversation List**
  - Search by visitor name/email.
  - Tabs: **All**, **Active**, **Handoff Requested**, **Closed**.
  - Row details: Visitor avatar, last message snippet, timestamp, "AI status" (Pulsing blue = AI Thinking, Yellow = Awaiting Human).
- **Center Column: Chat Window**
  - Scrollable transcript with distinct styles for Visitor (Grey), AI (Blue), and Human Agent (Green).
  - Internal Notes toggle: Switch between "Visit Message" and "Private Note" (Yellow background).
- **Right Column: Visitor Sidebar**
  - **Identified Info:** Customer name, email (if M10 linked).
  - **Live Context:** Current page URL, browser/OS, location.
  - **Action Buttons:** Take Over, Close Session, Mark as Spam.

---

## 6. API Specification

| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/conversations` | JWT | Paginated list of sessions. |
| `GET` | `/api/v1/conversations/:id` | JWT | Full message history. |
| `POST` | `/api/v1/conversations/:id/takeover` | JWT | Disables AI for session, enables agent. |
| `POST` | `/api/v1/conversations/:id/hand-back` | JWT | Re-enables AI responding. |
| `PATCH` | `/api/v1/conversations/:id/status` | JWT | Update to `CLOSED` or `RESOLVED`. |
| `POST` | `/api/v1/conversations/:id/notes` | JWT | Add internal team note. |

---

## 7. Database Entity: `conversations`

| Field | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | UUID | PK | |
| `storeId` | UUID | FK -> `stores` | |
| `visitorId` | UUID | Indexed | Reference to W1 unique visitor. |
| `customerId` | UUID | FK -> `customers` | Link to M10 (if identified). |
| `status` | ENUM | `AI_ACTIVE`, `AWAITING_HUMAN`, `HUMAN_TAKEN_OVER`, `CLOSED` | |
| `lastMessage` | TEXT | | For snippet view. |
| `isReadByMerchant`| BOOLEAN | Default: false | |
| `metadata` | JSONB | | Browsing context, cart value. |
| `startedAt` | TIMESTAMP | DEFAULT NOW() | |
| `closedAt` | TIMESTAMP | NULLABLE | |

---

## 8. Business Rules & Validation

1.  **AI Pause Logic:** When `status` moves to `AWAITING_HUMAN` or `HUMAN_TAKEN_OVER`, the AI backend **must NOT** respond to `visitor_message` socket events.
2.  **Session Expiry:** Conversations inactivity threshold (default: 30 minutes). After this, status moves to `CLOSED`.
3.  **Email Alerts:**
    *   Sent immediately on `handoff_requested`.
    *   Rate limited: Max 1 email per 5 minutes per session (to prevent spam).
4.  **Internal Notes:** Are **NEVER** emitted to the `W1` widget. They are backend/admin-web only.

---

## 9. Acceptance Criteria

- ✅ Merchant sees visitor messages in real-time without refreshing.
- ✅ Merchant can toggle AI off to take over the chat.
- ✅ Email alert is sent correctly when visitor clicks "Speak to Human".
- ✅ Internal notes are visible to other logged-in admins but hidden from visitors.
- ✅ Visitor sidebar displays accurate real-time page URL.
- ✅ Session history is restored correctly when merchant clicks an inactive chat.
