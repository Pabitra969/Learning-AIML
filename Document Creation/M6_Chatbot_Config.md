# M6: Chatbot Configuration

| | |
|---|---|
| **Module** | `ChatConfigModule` |
| **Focus** | Managing chatbot personality, boundaries, branding, and LLM settings |
| **Status** | 📄 Created |
| **Dependencies** | M1/M2 (Auth), M3 (Store Management) |

---

## 1. Module Overview

The Chatbot Configuration module allows merchants to customize how the AI agent behaves, speaks, and looks. It serves as the control center for the LLM's system prompt and the chat widget's visual branding. Instead of writing complex prompt engineering code themselves, merchants configure simple UI toggles, text fields, and dropdowns, which the backend synthesizes into an optimized LLM system prompt.

### Core Capabilities
- **Personality & Tone:** Define how the AI speaks (e.g., Professional, Friendly, Humorous).
- **Brand Identity:** Configure chatbot name, avatar, and primary colors (for widget rendering).
- **Boundaries (Guardrails):** Specify topics the AI must *never* discuss (e.g., competitors, politics).
- **Lead Generation:** Configure when and how the chatbot requests user emails.

---

## 2. User Stories

| ID | As a... | I want to... | So that... |
|----|---------|-------------|------------|
| M6-US1 | Merchant | Set my bot's name and upload an avatar | Customers recognize my brand in the chat widget |
| M6-US2 | Merchant | Choose a primary color for the widget | The chatbot matches my website's design |
| M6-US3 | Merchant | Set a default welcome message | I can greet customers proactively |
| M6-US4 | Merchant | Select the AI's tone of voice | The AI sounds like my brand (e.g., friendly vs. professional) |
| M6-US5 | Merchant | Specify topics the AI should not discuss | I prevent the AI from talking about competitors or irrelevant topics |
| M6-US6 | Merchant | Enable lead capture (email request) | I can build my mailing list from chat interactions |
| M6-US7 | Merchant | View a live preview of the chatbot widget | I can see how my settings look before saving |

---

## 3. Functional Flows

### Flow 1: Updating General Branding (Name, Avatar, Color)

```
1. Merchant navigates to /stores/{storeId}/chatbot and selects the "General" tab.
2. Merchant uploads a new avatar.
3. Frontend triggers POST /api/stores/{storeId}/chatbot-settings/avatar.
4. Backend uploads the image to cloud storage and returns the new image URL.
5. Merchant updates the Bot Name, Welcome Message, and Primary Color.
6. The *Live Preview Pane* instantly updates on the frontend to reflect changes locally.
7. Merchant clicks "Save".
8. Frontend triggers PATCH /api/stores/{storeId}/chatbot-settings.
9. Backend updates the chatbot_settings row and returns success.
```

### Flow 2: Configuring AI Behavior (Tone, Boundaries, Instructions)

```
1. Merchant opens the "Behavior & Rules" tab.
2. Merchant selects "Friendly" from the Tone dropdown.
3. Merchant types "competitor discounts" into the "Do Not Discuss" tag input and hits Enter.
4. Merchant writes custom instructions ("Use emojis often").
5. Merchant clicks "Save".
6. Frontend triggers PATCH /api/stores/{storeId}/chatbot-settings with the updated JSON payload.
7. Backend updates DB. Future chat sessions will compile this new configuration into the LLM system prompt.
```

### Flow 3: Enabling Lead Capture

```
1. Merchant opens the "Lead Capture" tab.
2. Merchant flips the "Enable Lead Capture" toggle to TRUE.
3. The custom "Lead Capture Statement" input field appears.
4. Merchant types "Enter your email to get 10% off!"
5. The *Live Preview Pane* shows the email input mock-up.
6. Merchant clicks "Save".
7. Backend updates DB; the actual chat widget will now prompt for emails (M7 logic).
```

---

## 4. Tech Stack & Library Versions

*Following the project standard, all new dependencies use their latest stable versions.*

| Component | Library | Version | Purpose |
|-----------|---------|---------|---------|
| **Runtime** | Node.js | `22.22.x LTS` | Execution environment |
| **Package Manager** | pnpm | `10.33.x` | Dependency management |
| **Frontend** | React | `19.2.x` | UI rendering |
| **Frontend** | Next.js (App Router) | `16.2.x` | Merchant dashboard framework |
| **State Mgt** | Zustand | `5.0.x` | Local form/config state |
| **Validation** | Zod | `3.24.x` | Schema validation (client & server) |
| **Forms** | React Hook Form | `7.55.x` | Form handling with Zod resolver |
| **Backend** | NestJS | `11.1.x` | API framework |
| **ORM** | TypeORM | `0.3.x` | Database mapping |
| **Database** | PostgreSQL | `18.x` | Data storage |

---

## 5. Database Schema

### Table: `chatbot_settings`

This table uses a 1:1 relationship with the `stores` table.

| Field | Type | Attributes | Description |
|-------|------|------------|-------------|
| `id` | UUID | Primary Key, Auto-generate | Unique ID for the settings record |
| `storeId` | UUID | Foreign Key, Unique | Links to `stores.id` |
| `botName` | VARCHAR(100) | Default: 'AI Assistant' | Display name in the chat widget header |
| `avatarUrl` | VARCHAR(255) | Nullable | URL to the bot's avatar image |
| `primaryColor` | VARCHAR(7) | Default: '#000000' | Hex code for widget branding |
| `welcomeMessage` | TEXT | Default: 'Hi! How can I help?' | FIrst message sent when widget opens |
| `tone` | VARCHAR(50) | Default: 'PROFESSIONAL' | Enum: `PROFESSIONAL`, `FRIENDLY`, `CASUAL`, `AUTHORITATIVE` |
| `replyLength` | VARCHAR(50) | Default: 'CONCISE' | Enum: `CONCISE`, `MODERATE`, `DETAILED` |
| `doNotDiscuss` | TEXT[] | Default: [] | Array of topics/keywords to avoid |
| `customInstructions` | TEXT | Nullable | Additional custom rules written by merchant |
| `leadCaptureEnabled` | BOOLEAN | Default: false | Whether to ask for customer email |
| `leadCaptureMessage` | TEXT | Nullable | Custom message shown before asking for email |
| `createdAt` | TIMESTAMP | Auto | Record creation time |
| `updatedAt` | TIMESTAMP | Auto | Record update time |

---

## 6. API Specification

All paths are prefixed with `/api/stores/:storeId/chatbot-settings`.
All endpoints are protected by the `store-owner.guard` (M3).

### 6.1. Get Chatbot Settings
*   **Method:** `GET /`
*   **Auth:** Bearer Token (Merchant)
*   **Response:**
    *   `200 OK`: Returns the complete `chatbot_settings` object.
    *   *Note: If no settings exist yet, the API should return the default values structurally rather than a 404, or automatically create a default record upon store creation (preferred).*

### 6.2. Update Chatbot Settings
*   **Method:** `PATCH /`
*   **Auth:** Bearer Token (Merchant)
*   **Body (Zod Schema `UpdateChatbotSettingsDto`):**
    ```json
    {
      "botName": "Support Bot",
      "primaryColor": "#2563EB",
      "tone": "FRIENDLY",
      "doNotDiscuss": ["competitor pricing", "politics"],
      "leadCaptureEnabled": true,
      "customInstructions": "Always end responses with a smiley face."
    }
    ```
*   **Response:**
    *   `200 OK`: Returns the updated settings object.
    *   `400 Bad Request`: Validation failure (e.g., invalid hex color map).

### 6.3. Upload Avatar Image
*   **Method:** `POST /avatar`
*   **Auth:** Bearer Token (Merchant)
*   **Content-Type:** `multipart/form-data`
*   **Behavior:**
    *   Accepts `.png`, `.jpg`, `.jpeg`, `.webp`.
    *   Validates file size (max 2MB).
    *   Uploads to cloud storage (e.g., AWS S3 or Cloudflare R2).
    *   Saves the resulting URL to `avatarUrl`.
*   **Response:**
    *   `200 OK`: `{ "avatarUrl": "https://cdn.proviscommerce.com/..." }`

---

## 7. Business Logic & Processing

### 7.1. System Prompt Synthesis
The backend does **not** store a raw "system prompt" text blob that the user edits. Instead, it natively stores the semantic settings (`tone`, `doNotDiscuss`, `customInstructions`). 
When a chat session initiates (covered in M7), the system dynamically compiles these fields into the final LLM prompt.

*Example internal compilation logic:*
```text
You are an AI assistant for [Store Name]. Your name is [Bot Name].
Your tone must be [Tone]. Keep your answers [Reply Length].
CRITICAL BOUNDARIES: Under no circumstances should you discuss: [doNotDiscuss array joined by comma].
ADDITIONAL INSTRUCTIONS: [customInstructions].
```
This protects the base prompt architecture while allowing merchant flexibility.

### 7.2. Hex Color Validation
*   `primaryColor` must strictly validate against standard Hex color format (`^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$`).

---

## 8. Frontend / UI Requirements (`merchant-web`)

The Chatbot Configuration should be divided into intuitive tabs inside the dashboard (`/dashboard/[storeId]/chatbot`):

### 8.1. General & Brand Tab
*   **Inputs:** Bot Name, Welcome Message.
*   **Color Picker:** Visual color picker for `primaryColor` with a hex text fallback.
*   **Avatar Upload:** Drag-and-drop zone using standard HTML5 file APIs, instantly updating a preview.

### 8.2. Behavior & Rules Tab
*   **Tone Dropdown:** Select from Professional, Friendly, Casual, etc.
*   **Length Toggle:** Concise, Moderate, Detailed.
*   **Boundaries (Do Not Discuss):** A tag-input component where merchants type a topic and press 'Enter' to convert it to a pill/tag.
*   **Custom Instructions:** A resizable `<textarea>` for advanced users.

### 8.3. Lead Capture Tab
*   **Toggle Switch:** Enable/Disable lead capture.
*   **Conditional Field:** If enabled, show `leadCaptureMessage` input.

### 8.4. Live Preview Pane
*   A persistent right-hand column (desktop) or modal (mobile) demonstrating how the chat widget will look with the *current* unsaved settings applied. Uses the `@proviscommerce/ui` components to mock the widget view.

---

## 9. Next Steps Checklist
- [ ] Ensure `chatbot_settings` generation is hooked into the Store Creation lifecycle (M3) to initialize default settings automatically.
- [ ] Configure `multer` or similar NestJS 11 compatible file routing for the avatar upload.
- [ ] Create Zod schemas for validation matching the exact DB constraints.
