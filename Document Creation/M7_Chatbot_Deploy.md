# M7: Chatbot Deployment & Widget

| | |
|---|---|
| **Module** | `WidgetModule` & `chat-widget` package |
| **Focus** | Generating the embeddable script, CORS security, and rendering the Shadow DOM widget |
| **Status** | 📄 Created |
| **Dependencies** | M6 (Chatbot Config), M3 (Stores) |

---

## 1. Module Overview

The Chatbot Deployment & Widget module focuses on getting the AI assistant onto the merchant's actual storefront. This module has two distinct components:
1. **The Backend Configuration:** Generating the snippet, managing Shopify Theme App Extensions, whitelisting domains (CORS), and tracking installation status.
2. **The Frontend Distribution:** The highly optimized, encapsulated JavaScript payload (`chat-widget`) built with **Preact** that mounts into the host website using a Shadow DOM.

---

## 2. Tech Stack & Library Versions

*Cross-verified via web search to ensure the absolute latest stable versions as of March 2026.*

| Component | Library | Version | Purpose |
|-----------|---------|---------|---------|
| **Widget UI** | Preact | `10.29.x` | Ultra-lightweight UI library (3KB) for the widget |
| **Styling** | Tailwind CSS | `4.2.x` | Shadow DOM isolated utility classes |
| **Bundler** | tsdown | `0.21.x` | Bundles widget to minified IIFE/ESM payload |
| **Realtime** | Socket.IO | `4.8.x` | Client & server pub/sub for live chat |
| **Rate Limiter**| `@nestjs/throttler`| `6.0.x` | WebSocket & API protection |
| **Backend** | NestJS | `11.1.x` | API and Socket Gateway |

---

## 3. User Stories

| ID | As a... | I want to... | So that... |
|----|---------|-------------|------------|
| M7-US1 | Merchant | Copy a simple install script | I can manually add the chatbot to any website |
| M7-US2 | Merchant | Use a "Turn On" toggle in Shopify | I can install the bot without touching a single line of code |
| M7-US3 | Merchant | Manage whitelisted domains | I can prevent unauthorized websites from using my bot |
| M7-US4 | Merchant | See a "Connected" status pulse | I know the integration is working perfectly |
| M7-US5 | Visitor | Open a floating chat bubble | I can ask questions about products while I browse |
| M7-US6 | Visitor | See the bot typing in real-time | I know the AI is processing my request |

---

## 4. Functional Flows

### Flow 1: Shopify One-Click Install (App Embed)

```
1. Merchant clicks "Install on Shopify" in the ProvisCommerce Dashboard.
2. Frontend deep-links to Shopify Theme Editor with the ProvisCommerce App Embed extension ID.
3. Merchant toggles the "ProvisCommerce Chat" switch to ON and clicks Save.
4. Shopify renders the script automatically across the site.
5. Widget initializes and sends 'installation_ping' to Backend.
```

### Flow 2: Manual Script Installation

```
1. Merchant copies the <script> snippet from the Deployment page.
2. Merchant pastes code into their site's <head> or <body>.
3. Visitor loads the page; widget.js fetches the StoreId from data-attributes.
4. Widget establishes Socket.IO handshake.
5. Backend validates the current Origin against 'store_domains' table.
6. Handshake successful → Widget expands into the Shadow DOM.
```

---

## 5. Database Schema

### Table: `store_domains`

Tracks the authorized domains where the chatbot is permitted to load. Used by the backend CORS middleware.

| Field | Type | Attributes | Description |
|-------|------|------------|-------------|
| `id` | UUID | Primary Key, Auto | Unique ID |
| `storeId` | UUID | Foreign Key | Link to `stores` table |
| `domain` | VARCHAR(255) | Indexed | Example: `www.mystore.com` (no protocol/paths) |
| `isVerified` | BOOLEAN | Default: false | True if the backend has successfully pinged it |
| `createdAt` | TIMESTAMP | Auto | Record creation |

*Note: The actual installation status (whether the widget script is detected on their live site) can be computed dynamically or stored as an `isInstalled` boolean on the `stores` table, updated via a webhook or health-check ping from the widget.*

---

## 6. Widget Architecture

### 6.1. The Embed Snippet (Fallback)
Merchants on custom platforms receive a simple `<script>` tag.

```html
<script 
  src="https://cdn.proviscommerce.com/widget.js" 
  data-store-id="YOUR_STORE_UUID" 
  async>
</script>
```

### 6.2. Shopify App Embed Block (Preferred)
For Shopify stores, we provide a `theme-app-extension`.
- **Extension Type:** `app_embed_block`
- **Target:** `head`
- **Settings:** Allows merchant to hide/show without code changes.

### 6.3. Shadow DOM Encapsulation
To ensure the widget CSS never breaks the merchant's website, the **Preact** application mounts strictly inside a Shadow DOM.

1. `widget.js` script executes.
2. Creates a container `<div id="provis-chat-wrapper">`.
3. Attaches `shadowRoot` (mode: open).
4. Injects bundled Tailwind CSS `v4.2.x` text directly into the shadow root.
5. Mounts **Preact `10.25.x`** tree inside the shadow root.

### 6.4. Build & Bundle Process
Using `tsdown`:
*   **Target:** ES2022.
*   **Format:** IIFE.
*   **Aliasing:** `react` → `preact/compat` to keep bundle size < 50KB total.

---

## 7. API Specification & Realtime Gateway

All HTTP endpoints are prefixed with `/api/stores/:storeId/deployment`.

### 5.1. Manage Domains
*   **Method:** `GET /domains` (List domains)
*   **Method:** `POST /domains` (Add a domain)
    *   **Body:** `{ "domain": "mystore.com" }`
*   **Method:** `DELETE /domains/:domainId` (Remove domain)
*   **Validation:** Domains must be stripped of `http://`, `https://`, and trailing slashes before saving using Zod `4.3.x`.

### 5.2. Socket.IO Gateway (`/chat-hub`)
Instead of REST polling, the chat widget communicates with the NestJS `11.1.x` backend via WebSockets.

#### Connection Security & Performance
*   **CORS:** Handshake origin must match `store_domains`.
*   **Rate Limiting:** NestJS `ThrottlerGuard` attached to `handleConnection` and `send_message`.
    *   **Handshake Limit:** 5 attempts per min per IP.
    *   **Message Limit:** 10 messages per min per session.
*   **Handshake Query:** `?storeId=UUID`

#### Emission Events (Widget -> Server)
*   `visitor_typing`
*   `send_message` (Validated payload via Zod)
*   `request_human` (Triggers notifications in admin panel)

#### Subscription Events (Server -> Widget)
*   `bot_typing`
*   `receive_message`
*   `session_restored`

---

## 8. Frontend / UI Requirements (`merchant-web`)

The deployment UI lives at `/dashboard/[storeId]/deployment`.

### 6.1. Code Snippet Section
*   A read-only block containing the `<script>` tag customized with the current `storeId`.
*   A "Copy to Clipboard" button.

### 6.2. Installation Status
*   A visual indicator (e.g., Red/Green traffick light pulse) showing "Not Installed" or "Installed & Active".
*   *Mechanism:* When the widget successfully mounts on a merchant's site and opens its Socket.IO connection, it fires an `installation_ping` event. The backend updates the `stores` table `isWidgetInstalled = true`.

### 6.3. Whitelisted Domains
*   A simple table/list to add and remove domains where the widget is allowed to run.
*   Inline form validation ensuring valid domain structures.

---

## 9. Next Steps Checklist
- [ ] Configure `tsdown` to alias react to preact for the widget bundle.
- [ ] Implement the `WebSocketGateway` with `ThrottlerGuard` for rate limiting.
- [ ] Create the Shopify App Extension template for App Embed Blocks.
- [ ] Build the Shadow DOM mounting logic optimized for Preact 10.
