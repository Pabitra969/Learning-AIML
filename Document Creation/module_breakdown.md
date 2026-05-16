# ProvisCommerce AI — Complete Module Breakdown (M3 onwards)

> **Context:** M1 (Base Setup & Scaffolding) and M2 (Authentication Module) are already built.
> All modules below follow the established engineering pattern:
> 1. Define types in `@proviscommerce/types`
> 2. Build NestJS module (entity → service → controller → DTO)
> 3. Generate and apply database migration
> 4. Build frontend pages connected via TanStack Query
> 5. Write integration tests before marking complete

## Master Tech Stack (March 2026 Stable)

All modules utilize the following core stack and pinned versions to ensure architectural consistency:

| Layer | Technology | Version | Key Features |
|-------|------------|---------|--------------|
| **Core Runtime** | Node.js | `22.22.x LTS` | Stable enterprise runtime |
| **Package Manager**| pnpm | `10.33.x` | Monorepo optimized, zero-dependency caching |
| **Monorepo** | Turborepo | `2.3.x` | Remote caching, task orchestration |
| **Merchant Web** | Next.js | `16.2.x` | App Router, Server Components |
| **Merchant UI** | React | `19.2.x` | Actions, unified state management |
| **Chat Widget** | Preact | `10.29.x` | Ultra-lightweight runtime (<50KB bundled) |
| **Styling** | Tailwind CSS | `4.2.x` | Native CSS-in-JS, Shadow DOM isolation |
| **Backend API** | NestJS | `11.1.x` | Enterprise TypeScript framework |
| **Database** | PostgreSQL | `18.x` | Native JSONB, pgvector 0.8.x support |
| **Doc Vector DB** | Qdrant | `1.17.x` | High-performance document RAG (M4) |
| **Prod Vector DB** | pgvector | `0.8.x` | Product semantic search (M5) |
| **Job Queue** | BullMQ | `5.71.x` | Cross-language worker support (TS/Python) |

---

## Module Categories

Modules are organized into **four categories** based on their target surface and shared infrastructure needs:

| Category | Prefix | Target Surface | Description |
|----------|--------|---------------|-------------|
| **Common** | `C` | Shared infrastructure | Backend services consumed by both Merchant & Admin apps |
| **Merchant** | `M` | `merchant-web` + `api` | Merchant-facing features |
| **Admin** | `A` | `admin-web` + `api` | Internal operations console features |
| **Widget** | `W` | `chat-widget` + `api` | Embeddable storefront chatbot |

---

## Master Module List

### Common / Shared Modules

| Module | Title | Redesign Sections | Depends On |
|--------|-------|-------------------|------------|
| **C1** | Notification & Alert Engine | §4.13 (Notification Center), §5.7 (Platform Alerts) | M2 |
| **C2** | Audit & Change History Engine | §4.13 (Audit & Change History), §5.5 (Audit) | M2 |

### Merchant Modules

| Module | Title | Redesign Sections | Depends On |
|--------|-------|-------------------|------------|
| **M3** | Store Management | §4.1, §4.2, §4.13 (Multi-Store Nav) | M2 |
| **M4** | Knowledge Data Sources & Pipeline | §4.3, §11 (Stages 1–6), §4.13 (Versioning & Rollback) | M3 |
| **M5** | Product Data Sources & Sync | §4.4 | M3 |
| **M6** | Chatbot Configuration & Appearance | §4.5, §4.13 (Prompt Versioning) | M3 |
| **M7** | Chatbot Deployment & Install Diagnostics | §4.6, §8, §4.13 (Install Diagnostics) | M6 |
| **M8** | Conversations, Inbox & Human Handoff | §4.7 | M6, W1 |
| **M9** | Flagged Messages & Answer Correction | §4.8 | M8 |
| **M10** | Customers & CRM | §4.9, §12 (Customer Intelligence) | M3 |
| **M11** | Automation & Campaigns | §4.10 | M10 |
| **M12** | Integrations Hub | §4.11 | M3 |
| **M13** | Analytics & Reporting | §4.12 | M3, M4, M5, M8, M10 |
| **M14** | Merchant Account Settings | §4.13 (Security, API Keys, Billing, Consent, Saved Filters) | M3, C1, C2 |

### Admin Modules

| Module | Title | Redesign Sections | Depends On |
|--------|-------|-------------------|------------|
| **A1** | Admin Dashboard & Merchant Governance | §5.1, §5.7 (Merchant Approval & Suspension) | M2, M3 |
| **A2** | Merchant Account & Subscription Management | §5.2, §5.7 (Secure Impersonation) | A1 |
| **A3** | Operational Monitoring & Tenant Health | §5.3, §5.7 (Tenant Health Dashboard) | A1 |
| **A4** | Connector, Sync & Job Monitoring | §5.7 (Connector Monitoring, Failed Jobs, Webhooks) | A3 |
| **A5** | AI & Quality Oversight | §5.4, §5.7 (AI Quality Monitoring & Policy Mgmt) | A1 |
| **A6** | Billing & Commercial Controls | §5.6 | A2 |
| **A7** | Audit, Security & Compliance | §5.5, §5.7 (Compliance, Data Retention) | A1, C2 |
| **A8** | Feature Flags & Plan-Based Gating | §5.7 (Feature Flags) | A1 |
| **A9** | Internal RBAC for Operations Staff | §5.7 (Internal RBAC) | M2 |
| **A10** | Incident Reporting & Postmortem | §5.7 (Incident Reporting) | A3 |
| **A11** | Platform-Wide Alert Configuration | §5.7 (Platform Alerts) | A3, C1 |
| **A12** | Operational Analytics Dashboard | §5.7 (Operational Analytics) | A1 |

### Widget Module

| Module | Title | Redesign Sections | Depends On |
|--------|-------|-------------------|------------|
| **W1** | Embeddable Chat Widget | §7, §8, §10, §11 (Stages 5–7, 13) | M6, M7 |

---

## Module Dependency Flow

```mermaid
graph TD
    subgraph "Already Built"
        M1[M1: Base Setup]
        M2[M2: Authentication]
    end

    subgraph "Common"
        C1[C1: Notification Engine]
        C2[C2: Audit Engine]
    end

    subgraph "Merchant Modules"
        M3[M3: Store Management]
        M4[M4: Knowledge Sources]
        M5[M5: Product Sync]
        M6[M6: Chatbot Config]
        M7[M7: Chatbot Deploy]
        M8[M8: Conversations]
        M9[M9: Flagged Messages]
        M10[M10: Customers & CRM]
        M11[M11: Campaigns]
        M12[M12: Integrations]
        M13[M13: Analytics]
        M14[M14: Merchant Settings]
    end

    subgraph "Admin Modules"
        A1[A1: Merchant Governance]
        A2[A2: Account & Subscription]
        A3[A3: Operational Monitoring]
        A4[A4: Connector & Job Monitor]
        A5[A5: AI Quality Oversight]
        A6[A6: Billing Controls]
        A7[A7: Audit & Compliance]
        A8[A8: Feature Flags]
        A9[A9: Internal RBAC]
        A10[A10: Incidents]
        A11[A11: Platform Alerts]
        A12[A12: Ops Analytics]
    end

    subgraph "Widget"
        W1[W1: Chat Widget]
    end

    M1 --> M2
    M2 --> M3
    M2 --> C1
    M2 --> C2

    M3 --> M4
    M3 --> M5
    M3 --> M6
    M6 --> M7
    M6 --> W1
    W1 --> M8
    M8 --> M9
    M3 --> M10
    M10 --> M11
    M3 --> M12
    M3 --> M13
    M3 --> M14
    C1 --> M14
    C2 --> M14

    M2 --> A9
    M3 --> A1
    A1 --> A2
    A1 --> A3
    A3 --> A4
    A1 --> A5
    A2 --> A6
    A1 --> A7
    C2 --> A7
    A1 --> A8
    A3 --> A10
    A3 --> A11
    C1 --> A11
    A1 --> A12
```

---

## Recommended Build Order

| Phase | Modules | Rationale |
|-------|---------|-----------|
| **Phase 1** | C1, C2, M3 | Common infrastructure + Store foundation |
| **Phase 2** | M4, M5 *(parallel)* | Data layer — knowledge + products feed the chatbot |
| **Phase 3** | M6 | Chatbot configuration (depends on store context) |
| **Phase 4** | M7, W1 *(parallel)* | Deploy chatbot + build the widget runtime |
| **Phase 5** | M8 | Conversations & inbox (depends on widget) |
| **Phase 6** | M9, M10 *(parallel)* | Flagged messages + CRM |
| **Phase 7** | M11, M12, M13 *(parallel)* | Campaigns, integrations, analytics |
| **Phase 8** | M14 | Merchant settings & account management |
| **Phase 9** | A9, A1 | Admin RBAC foundation + merchant governance |
| **Phase 10** | A2, A3 *(parallel)* | Account management + operational monitoring |
| **Phase 11** | A4, A5, A6 *(parallel)* | Connector monitoring, AI oversight, billing |
| **Phase 12** | A7, A8 *(parallel)* | Audit/compliance, feature flags |
| **Phase 13** | A10, A11, A12 *(parallel)* | Incidents, alerts, ops analytics |

---

## Individual Module FRD Documents

Each module gets its own detailed Functional Requirements Document (FRD) with:

- **Objective & Scope**
- **User Stories**
- **Functional Flows** (step-by-step user journeys)
- **Screen / Page Descriptions** (route, layout, components)
- **API Endpoints** (method, path, auth, request body, response, errors)
- **Database Entities** (fields, types, constraints, indexes, relations)
- **Business Rules & Validation**
- **Error Handling**
- **Acceptance Criteria**

### FRD Document Index

| Document | Module(s) | Status |
|----------|-----------|--------|
| [M1_M2_Refactored.md](./M1_M2_Refactored.md) | M1 + M2 | ✅ Resolved (v3.0) |
| [C1_C2_Common_Modules.md](./C1_C2_Common_Modules.md) | C1 + C2 | ✅ Resolved (v3.0) |
| [M3_Store_Management.md](./M3_Store_Management.md) | M3 | ✅ Resolved (v3.0) |
| [M4_Knowledge_Sources.md](./M4_Knowledge_Sources.md) | M4 | ✅ Resolved (v3.0) |
| [M5_Product_Sync.md](./M5_Product_Sync.md) | M5 | ✅ Resolved (v3.0) |
| [M6_Chatbot_Config.md](./M6_Chatbot_Config.md) | M6 | ✅ Resolved (v3.0) |
| [M7_Chatbot_Deploy.md](./M7_Chatbot_Deploy.md) | M7 | ✅ Resolved (v3.0) |
| [M8_Conversations.md](./M8_Conversations.md) | M8 | ✅ Resolved (v3.0) |
| [M9_Flagged_Messages.md](./M9_Flagged_Messages.md) | M9 | ✅ Resolved (v3.0) |
| [M10_Customers_CRM.md](./M10_Customers_CRM.md) | M10 | ✅ Resolved (v3.0) |
| [M11_Campaigns.md](./M11_Campaigns.md) | M11 | ⏳ Pending |
| [M12_Integrations.md](./M12_Integrations.md) | M12 | ⏳ Pending |
| [M13_Analytics.md](./M13_Analytics.md) | M13 | ⏳ Pending |
| [M14_Merchant_Settings.md](./M14_Merchant_Settings.md) | M14 | ⏳ Pending |
| [W1_Chat_Widget.md](./W1_Chat_Widget.md) | W1 | ✅ Resolved (v3.0) |
| [A1_Merchant_Governance.md](./A1_Merchant_Governance.md) | A1 | ⏳ Pending |
| [A2_Account_Subscription.md](./A2_Account_Subscription.md) | A2 | ⏳ Pending |
| [A3_Operational_Monitoring.md](./A3_Operational_Monitoring.md) | A3 | ⏳ Pending |
| [A4_Connector_Job_Monitor.md](./A4_Connector_Job_Monitor.md) | A4 | ⏳ Pending |
| [A5_AI_Quality.md](./A5_AI_Quality.md) | A5 | ⏳ Pending |
| [A6_Billing_Controls.md](./A6_Billing_Controls.md) | A6 | ⏳ Pending |
| [A7_Audit_Compliance.md](./A7_Audit_Compliance.md) | A7 | ⏳ Pending |
| [A8_Feature_Flags.md](./A8_Feature_Flags.md) | A8 | ⏳ Pending |
| [A9_Internal_RBAC.md](./A9_Internal_RBAC.md) | A9 | ⏳ Pending |
| [A10_Incidents.md](./A10_Incidents.md) | A10 | ⏳ Pending |
| [A11_Platform_Alerts.md](./A11_Platform_Alerts.md) | A11 | ⏳ Pending |
| [A12_Ops_Analytics.md](./A12_Ops_Analytics.md) | A12 | ⏳ Pending |

---

## Key Design Decisions (Updated)

### Store Navigation — Always Multi-Store
- **No onboarding question.** Every merchant can create one or more stores.
- **Left sidebar** always shows:
  - Store list (all connected stores)
  - "+ Create Store" button
- Clicking a store in the sidebar enters that store's context and shows: Dashboard, API Keys, Knowledge Sources, Product Data, Customer Analysis, Chatbot Config, Conversations, Analytics, etc.
- A **store switcher** is always accessible — no single-store vs multi-store branching.

### Merchant App Navigation Structure
```
Left Sidebar (persistent — Home / Portfolio level):
├── 🏠 Home Dashboard (portfolio overview of all stores)
├── 📦 Stores
│   ├── Store A  ← click to enter store context
│   ├── Store B
│   └── + Create Store
├── 🔔 Notifications
└── ⚙️ Settings (account-level settings)

When inside a Store context (e.g., Store A):
  Sidebar switches to store-scoped navigation:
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
├── ← Back to all stores (returns to portfolio view)
```

> **Note:** Conversations, Customers, Campaigns, Integrations, and Analytics
> are all **store-scoped** — they only appear after entering a specific store.

### Admin App Navigation Structure
```
Left Sidebar (persistent):
├── 🏠 Admin Dashboard
├── 👥 Merchants
│   ├── All Merchants
│   ├── Pending Approval
│   └── Suspended
├── 🏪 Stores (cross-tenant)
├── 📡 Monitoring
│   ├── Tenant Health
│   ├── Connectors & Sync
│   ├── Jobs & Webhooks
│   └── Queue Backlog
├── 🤖 AI Quality
│   ├── Flagged Messages (cross-tenant)
│   ├── Moderation Events
│   └── Prompt Policies
├── 💰 Billing
│   ├── Plans & Subscriptions
│   ├── Usage Overview
│   └── Billing Exceptions
├── 🔒 Security & Compliance
│   ├── Audit Logs
│   ├── Data Requests
│   └── Retention Policies
├── 🚨 Operations
│   ├── Incidents
│   ├── Alert Config
│   └── Feature Flags
├── 📊 Platform Analytics
├── 👤 Team (Internal RBAC)
└── ⚙️ Admin Settings
```
