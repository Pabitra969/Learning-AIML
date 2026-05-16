# W1: Embeddable Chat Widget — FRD

> **Document Type:** Functional Requirements Document (FRD)
> **Module:** W1 (Web Widget - Base Setup & Interaction)
> **Target:** Storefront Visitors (Customers)
> **Depends On:** M6 (Chatbot Config), M7 (Deployment)

---

## 1. Objective

The **W1** module defines the visitor-facing component of the ProvisCommerce platform. It is a highly optimized, embeddable JavaScript application that provides customers with a real-time AI assistant for product discovery, order support, and lead capture. It must execute without affecting the performance or layout of the host merchant website.

---

## 2. Tech Stack & Library Versions

| Layer | Library | Version | Detail |
| :--- | :--- | :--- | :--- |
| **Core UI** | Preact | `10.29.x` | Ultra-lightweight (3KB) vs React for low bundle size. |
| **Styling** | Tailwind CSS | `4.2.x` | Shadow DOM isolated utility classes. |
| **State** | Zustand | `5.0.x` | Efficient, lightweight state store for UI and session. |
| **Realtime** | Socket.IO | `4.8.x` | Dedicated `/chat-hub` namespace connection. |
| **Persistence** | Browser Storage | `LocalStorage` | Cross-tab session & history synchronization. |

---

## 3. User Stories

| ID | As a... | I want to... | So that... |
| :--- | :--- | :--- | :--- |
| **W1-US1** | Visitor | See a floating chat bubble | I know help is available when browsing. |
| **W1-US2** | Visitor | Send a message to the AI | I can ask questions about products or store policies. |
| **W1-US3** | Visitor | See the bot's "typing" status | I have immediate confirmation that my query is being processed. |
| ****W1-US4** | Visitor | Restart my session or clear history | I can start a fresh conversation whenever I want. |
| **W1-US5** | Visitor | Fill out a lead form in-chat | I can be notified of sales, restocks, or support follow-ups. |
| **W1-US6** | Visitor | View recommended products | I can quickly navigate to items I'm interested in. |

---

## 4. Widget Lifecycle & Rendering

The widget is delivered as a single minified `widget.js` bundle (IIFE).

### 4.1. Initialization (Snippet Execution)
1.  **Detection:** Script looks for `data-store-id` attribute on itself.
2.  **Mounting:**
    *   Creates a `provis-chat-root` `<div>` in the host `document.body`.
    *   Attaches a **Shadow DOM** (`mode: open`) to strictly isolate CSS.
    *   Injects the `style` block containing the bundled **Tailwind 4.2** utility classes.
    *   Mounts the **Preact** application into the shadow root.
3.  **Handshake:** Initiates Socket.IO connection to `wss://api.proviscommerce.com/chat-hub?storeId={storeId}`.

### 4.2. Persistence & Session Hub
*   **Unique Session:** If no `provis_visitor_id` exists in `LocalStorage`, generate a UUID.
*   **History Persistence:** Chat history (last 50 messages) is stored in `LocalStorage` to allow instant rendering before the WebSocket connects.
*   **Cross-tab Sync:** If a visitor opens another tab of the same store, the widget listens to `storage` events to sync "read" status and message history in real-time.

---

## 5. UI States & Components

### 5.1. Launcher (Bubble)
*   **Location:** Bottom-right (configurable to bottom-left).
*   **Icon:** Merchant-defined avatar or default Provis icon.
*   **Unread Badge:** Displays count of AI messages not yet viewed.

### 5.2. Chat Panel (Main View)
*   **Header:** Shows Brand Logo, Assistant Name, "Online" status, Minimize button, and Reset button.
*   **Message List:**
    *   **AI Message:** Supports Markdown (bold, lists, links) + Product Cards.
    *   **Visitor Message:** Simple text bubble.
    *   **Typing Indicator:** Pulsing "..." bubble when the AI is processing.
*   **Composer:** Auto-expanding textarea (`max-rows: 5`) + Send Button.
*   **Branding:** Powered by ProvisCommerce (bottom-centered).

### 5.3. Specialized In-Chat Components
*   **Lead Capture Card:** Form with fields (Name, Email, Phone) triggered by AI or "Contact Support" button.
*   **Product Card:**
    *   Thumbnail, Name, Price.
    *   Button A: **View Details** (Redirects to PDP).
    *   Button B: **Buy Now** (Adds to cart and redirects/opens cart).
*   **Quick Replies:** Horizontal scrolling chips for common questions (e.g., "Shipping policy?", "Track order?").

---

## 6. Functional Flows

### Flow 1: Established Handshake & Greeting
```mermaid
sequenceDiagram
    participant Visitor
    participant Widget
    participant Backend
    participant Qdrant/pgvector

    Visitor->>Widget: Loads Merchant Page
    Widget->>Backend: Socket.IO Connect (storeId, visitorId)
    Backend-->>Widget: Handshake OK (config: name, colors, greeting)
    Widget->>Widget: Render Panel (Minimized)
    Widget->>Widget: Display Greeting in Panel
    alt Auto-Expand is ON
        Widget->>Visitor: Auto-expand after X seconds
    end
```

### Flow 2: Real-time Hybrid AI Chat
```mermaid
sequenceDiagram
    participant Visitor
    participant Widget
    participant Backend

    Visitor->>Widget: Types "What is your return policy?"
    Widget->>Backend: emit('send_message', { content, metadata })
    Widget->>Widget: Render Visitor Bubble
    Backend-->>Widget: emit('bot_typing', true)
    Backend->>Backend: Hybrid Search (Docs + Products)
    Backend-->>Widget: emit('bot_message', { text, products: [] })
    Widget->>Widget: Clear "Typing" -> Render AI Bubble
```

---

## 7. Business Rules & Validation

1.  **Rate Limiting:**
    *   Client-side: Disable "Send" button for 500ms after each message to prevent accidental spam.
    *   Server-side: 10 messages per minute per session (enforced by `@nestjs/throttler`).
2.  **CORS & Origin:** Handshake will only succeed if the current `window.origin` is whitelisted in the Merchant's `store_domains` table.
3.  **Mobile Behavior:**
    *   On screens `< 768px`, the expanded chat panel takes **100% viewport height and width**.
    *   Browser "Back" button should close the widget instead of the page if possible (History API integration).
4.  **Accessibility:**
    *   `aria-label` on all interactive buttons.
    *   Keyboard navigation (`Tab` flow through composer and buttons).
    *   Screen reader support for bot messages.

---

## 8. API & Socket Event Specification

### Namespace: `/chat-hub`

| Event | Direction | Payload | Description |
| :--- | :--- | :--- | :--- |
| `connection` | Up | `query: { storeId, visitorId }` | Initial socket handshake. |
| `visit:ping` | Up | `{ url, timestamp }` | Tracks current page for product context. |
| `message:send` | Up | `{ content: string, msgId: uuid }` | Visitor sends a query. |
| `message:receive` | Down | `{ text: string, products: [], card: null \| 'lead_form' }` | AI response payload. |
| `bot:typing` | Down | `{ isTyping: boolean }` | Toggles UI typing state. |
| `session:sync` | Down | `{ history: Message[] }` | History restoration on refresh. |

---

## 9. Error Handling

| Scenario | Action |
| :--- | :--- |
| **WebSocket Disconnect** | Widget shows "Offline - Trying to reconnect..." banner. Composer disabled. |
| **Handshake Forbidden** | Error 403. Widget remains hidden; error logged to console for merchant debugging. |
| **Message Timeout** | If AI doesn't respond in 30s, show: "The AI is currently busy. Please try again in a moment." |
| **Mobile Keyboard Cover** | Auto-scroll the focused input into view on `focus` to prevent UI occlusion. |

---

## 10. Acceptance Criteria

- ✅ Widget mounts within 500ms of page load (FCP metrics).
- ✅ Bundle size remains **under 50KB gzip** (using Preact aliasing).
- ✅ CSS is strictly encapsulated; zero bleed into the merchant's site.
- ✅ Clicking "Buy Now" on a product card initiates cart addition.
- ✅ AI typing status reflects back-end processing state.
- ✅ Lead capture data is successfully saved to CRM (M10).
- ✅ Session persists correctly across full page reloads and multiple tabs.
