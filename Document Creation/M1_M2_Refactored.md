# ProvisCommerce AI
## Platform Rebuild

| | |
|---|---|
| **Milestones** | M1: Base Setup · M2: Authentication |
| **Version** | v3.0 (Fully Resolved) |
| **Date** | March 2026 |
| **Type** | Internal Engineering Reference |

---

## Executive Summary

| Milestone | Objective | Outcome |
|-----------|-----------|---------|
| **M1** | Base Setup & Scaffolding | Monorepo running, all apps scaffolded, CI/CD live, Docker dev environment provisioned |
| **M2** | Authentication Module | JWT auth with dual-token flow, rate limiting, account lockout, CSRF strategy, structured logging, and protected routes for all surfaces |

ProvisCommerce AI is a multi-tenant SaaS platform built as a Turborepo monorepo. M1 and M2 establish the complete technical foundation — infrastructure, tooling, and authentication — on which all feature modules (M3+) are built. This document supersedes v2.0 and resolves all open engineering questions from the v2 review.

---

## Architecture Overview

### Application Surfaces

| Surface | Stack | Purpose |
|---------|-------|---------|
| `merchant-web` | Next.js 16.2 (App Router) + React 19.2 | Store management, chatbot config, CRM |
| `admin-web` | Next.js 16.2 (App Router) + React 19.2 | Platform governance, monitoring, billing |
| `api` | NestJS 11.1 + TypeORM 0.3.x + PostgreSQL 18 (`pgvector`) | Business logic, REST APIs, database layer, vector hybrid search |
| `chat-widget` | Preact 10.29 + tsdown (ESM + IIFE) | Embeddable chatbot, Shadow DOM isolated |
| `packages/*` | TypeScript 5.8 | Shared types, UI components, ESLint/TS/Tailwind configs |

### Monorepo Structure

```
proviscommerce/
├── apps/
│   ├── merchant-web/
│   ├── admin-web/
│   ├── api/
│   └── chat-widget/
├── packages/
│   ├── ui/
│   ├── types/
│   └── config/
├── turbo.json
├── .env.example
├── package.json          ← packageManager: "pnpm@10.33.x" (pinned)
├── .nvmrc                ← Node version pinned (see §1.1)
├── docker-compose.yml    ← Local dev PostgreSQL + Redis (see §1.3)
├── pnpm-workspace.yaml
└── .env.example
```

---

## Milestone 1 — Base Setup & Scaffolding

Establish the monorepo, initialize all apps, and configure root-level tooling. No feature code is written in M1 — only infrastructure and scaffolding.

### 1.1  Turborepo Root Setup

| Task | Details |
|------|---------|
| **Initialize pnpm** | Create `pnpm-workspace.yaml` listing `apps/*` and `packages/*` |
| **Install Turborepo** | `pnpm add -D turbo` · `turbo.json` pipeline: `build`, `dev`, `lint`, `type-check` |
| **Root Scripts** | `dev` · `build` · `lint` · `type-check` |
| **Config Files** | `.gitignore` · `.env.example` · `tsconfig.base.json` · `.prettierrc` |
| **Node Version (Q2)** | Pin Node via `.nvmrc` (e.g. `22.22.0` LTS). Also set `"packageManager": "pnpm@10.33.0"` in root `package.json`. This locks both Node and pnpm for all contributors and CI. Developers use `nvm use` or `fnm use` on first checkout. |
| **pnpm Version (Q2)** | Exact pnpm version (`v10.33.0`) pinned in `packageManager` field. Corepack is enabled (`corepack enable`) so pnpm installs itself at the correct version automatically. |

### 1.2  Shared Packages

| Package | Contents |
|---------|---------|
| `@proviscommerce/types` | Auth types, API response shapes, enums, domain entities |
| `@proviscommerce/ui` | shadcn/ui base: Button, Input, Label, Card, Badge, Spinner |
| `@proviscommerce/config` | Shared ESLint, TypeScript, and Tailwind configurations |

### 1.3  App Setup

| App | Key Dependencies | Notes |
|-----|-----------------|-------|
| `merchant-web` | `zustand` (v5.0.x) · `@tanstack/react-query` (v5.x) · `react-hook-form` (v7.55.x) · `zod` (v4.3.x) · `axios` (v1.8.x) | Root layout wraps `QueryClientProvider` + `Toaster`. Auth provider handles session restore. |
| `admin-web` | Same stack + admin-auth, impersonation, platform-health stores | Separate admin-auth Zustand store · separate axios instance |
| `api` (NestJS) | `@nestjs/typeorm` (v11.1.x) · `typeorm` (v0.3.x) · `pg` (v8.13.x) · `helmet` (v8.0.x) · `cors` · `class-validator` | Global prefix `/api` · TypeORM `synchronize: false` always · migrations folder configured |
| `chat-widget` | Preact 10.29 + tsdown | Shadow DOM mount · IIFE + ESM output |

### 1.4  Docker & Database Provisioning (Q3)

Every developer runs a **local PostgreSQL and Redis** instance via Docker Compose. There is **no shared dev database** — each dev environment is fully isolated.

```yaml
# docker-compose.yml (root of monorepo)
version: '3.9'
services:
  postgres:
    image: postgres:18-alpine
    ports:
      - "${POSTGRES_PORT:-5432}:5432"
    environment:
      POSTGRES_DB: proviscommerce_dev
      POSTGRES_USER: proviscommerce
      POSTGRES_PASSWORD: devpassword
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    ports:
      - "${REDIS_PORT:-6379}:6379"

volumes:
  postgres_data:
```

**Setup command:** `pnpm docker:up` → runs `docker compose up -d`
**Teardown:** `pnpm docker:down` → runs `docker compose down`

All database connection strings point to this local instance via `.env.local`.

### 1.5  Environment Management (Q4)

`.env.example` is committed to the repo with all required keys and safe placeholder values. The actual secret values are **distributed via 1Password** (team shared vault). Each developer copies `.env.example` to `.env.local` and fills in values from 1Password.

```
# .env.example
DATABASE_URL=postgresql://proviscommerce:devpassword@localhost:5432/proviscommerce_dev
REDIS_URL=redis://localhost:6379
JWT_MERCHANT_SECRET=REPLACE_FROM_1PASSWORD
JWT_ADMIN_SECRET=REPLACE_FROM_1PASSWORD
...
```

**Rules:**
- `.env.local` and `.env` are in `.gitignore` — never committed
- Production secrets are stored in the deployment platform (e.g. Railway / Vercel env vars)
- No secret should ever appear in source control or logs

### 1.6  Port Configuration (Q6)

Ports are **configurable via environment variables**, not hardcoded.

| App | Default Port | Env Override |
|-----|-------------|-------------|
| `merchant-web` | 3000 | `MERCHANT_WEB_PORT` |
| `admin-web` | 3001 | `ADMIN_WEB_PORT` |
| `api` | 3002 | `API_PORT` |

```json
// apps/merchant-web/package.json
{ "scripts": { "dev": "next dev -p ${MERCHANT_WEB_PORT:-3000}" } }
```

The defaults (3000/3001/3002) work for most developers. Override in `.env.local` if there are conflicts.

### 1.7  Chat Widget Verification (Q5)

"dist/ verified on build" means a **structural output check + a smoke render test**:

1. **File existence check** (CI step): asserts `dist/index.esm.js`, `dist/index.cjs.js`, and `dist/index.d.ts` exist after `pnpm build`
2. **Smoke render test**: a lightweight Playwright test mounts the widget in a headless browser and verifies:
   - The Shadow DOM container exists in the page
   - A chat icon/button renders without errors
   - No JS console errors on mount

This test runs in CI on every PR that touches `apps/chat-widget/**`.

### M1 Acceptance Criteria

- `pnpm dev` runs all apps concurrently (default ports 3000, 3001, 3002 — configurable via env)
- `GET /api/health` returns `{ status: 'ok', timestamp: '...' }`
- `pnpm build`, `lint`, and `type-check` all pass across the monorepo
- CI pipeline triggers and passes on every PR
- `@proviscommerce/types` importable from all apps
- Database connection verified via `pnpm migration:run`
- No secrets in source control
- `.nvmrc` and `packageManager` field present and enforced
- `docker-compose.yml` present · `pnpm docker:up` starts Postgres + Redis without errors
- Chat widget: `dist/` files exist + smoke render test passes in headless browser

---

## Milestone 2 — Authentication Module

Implement end-to-end JWT authentication for merchants and admins using a dual-token pattern. All feature development is gated on this milestone.

### 2.1  Auth Architecture

#### Token Design

| | Access Token | Refresh Token |
|--|-------------|--------------|
| **TTL** | 15 minutes | 7 days |
| **Storage** | Zustand (memory only) | `httpOnly` cookie |
| **Sent as** | `Authorization: Bearer <token>` | Cookie (automatic) |
| **Rotation** | Issued on every refresh | Rotated on every use (see §2.1.1) |
| **Secret** | `JWT_MERCHANT_SECRET` (merchants) · `JWT_ADMIN_SECRET` (admins) | Same — separate per user type |

Merchant and Admin are **fully isolated**: separate JWT secrets, separate DB entities, separate Passport strategies and guards.

#### 2.1.1  Refresh Token Race Condition Strategy (Q8)

When two browser tabs get a 401 simultaneously and both call `/auth/refresh`, a naive implementation fails the second call because the first call already rotated the token. The solution is a **client-side singleton mutex + server-side grace window**:

**Client-side mutex (merchant-web & admin-web):**
```typescript
// src/lib/auth/refresh-mutex.ts
let refreshPromise: Promise<string> | null = null;

export async function refreshWithMutex(): Promise<string> {
  if (!refreshPromise) {
    refreshPromise = callRefreshEndpoint().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise; // all tabs await the same promise
}
```

The Axios interceptor calls `refreshWithMutex()` instead of calling the endpoint directly. Only one refresh request fires; all other 401s queue and receive the new token when it resolves.

**Server-side grace window (belt-and-suspenders):**
The old refresh token remains valid for a **30-second grace window** after rotation. If a request arrives with the old token within the window, the server returns the same new token it issued on the first rotation. This handles edge cases where the client mutex fails (e.g. service workers, native fetch).

The `MerchantSession` table stores: `id`, `merchantId`, `tokenHash` (current), `previousTokenHash` (old), `previousTokenExpiresAt` (grace window expiry).

#### 2.1.2  Multi-Device Sessions (Q14)

Merchants **can be logged in on multiple devices simultaneously**. A single `refreshTokenHash` field on the `merchants` table would invalidate all sessions on new login — this is too aggressive.

**Solution: sessions table (not a single hash field)**

```
merchant_sessions
├── id (UUID, PK)
├── merchantId (FK)
├── tokenHash (bcrypt hash of refresh token)
├── previousTokenHash (for grace window)
├── previousTokenExpiresAt
├── userAgent
├── ipAddress
├── lastUsedAt
├── expiresAt
└── createdAt
```

- Each login creates a new session row
- Logout deletes only the current session row (other devices unaffected)
- "Sign out all devices" deletes all rows for that merchantId
- Admin has identical `admin_sessions` table

> **Note:** The current `merchants.refreshTokenHash` field in the entity table is replaced by this sessions table. The entity description below reflects the updated design.

### 2.2  Auth Flow Overview

The full request lifecycle for merchant and admin users:

| Step | Action |
|------|--------|
| 1. Register / Login | Merchant submits credentials · Backend validates · Creates merchant_session row · Returns access token in body + refresh token as httpOnly cookie |
| 2. Token Issuance | Access token (15m) stored in Zustand memory · Refresh token (7d) in httpOnly cookie |
| 3. Authenticated Request | Every API call attaches `Authorization: Bearer <access_token>` |
| 4. Token Expiry (401) | Axios interceptor detects 401 · Calls `refreshWithMutex()` (singleton) |
| 5. Token Refresh | POST /auth/refresh with httpOnly cookie · Server validates session · Rotates token · Returns new access token |
| 6. Retry Original | Interceptor retries the original failed request with new access token |
| 7. Logout | POST /auth/logout · Server deletes current session row · Cookie cleared · Zustand + React Query cache cleared |

### 2.3  Security Design

#### Password Policy (Q9)

| Rule | Requirement |
|------|------------|
| **Minimum length** | 8 characters |
| **Complexity** | At least 1 uppercase, 1 lowercase, 1 number, 1 special character |
| **Maximum length** | 72 characters (bcrypt limit) |
| **Breached password check** | Checked against HaveIBeenPwned API (k-anonymity model — first 5 chars of SHA1 hash sent, no full password exposure). Reject if found in breach database. |
| **Common passwords** | Reject top-10,000 common passwords (local list, no API call) |
| **Validation** | Done server-side in `RegisterDto` via class-validator. Frontend shows inline errors from API response. |
| **Hash algorithm** | bcrypt, salt rounds: 12 (production) / 10 (development) |

#### Rate Limiting (Q10)

Implemented via `@nestjs/throttler` + Redis store (so limits work across multiple API instances).

| Endpoint | Limit | Window | Scope | On limit hit |
|----------|-------|--------|-------|-------------|
| `POST /auth/register` | 5 requests | 1 hour | Per IP | 429 Too Many Requests |
| `POST /auth/login` | 10 requests | 15 minutes | Per IP + Per email | 429 with `Retry-After` header |
| `POST /auth/refresh` | 30 requests | 15 minutes | Per IP | 429 |
| `POST /admin/auth/login` | 5 requests | 15 minutes | Per IP | 429 |

Rate limit state is stored in Redis with TTL-based keys. On limit hit, the response includes `Retry-After: <seconds>` header. Frontend displays: "Too many attempts. Please wait X minutes before trying again."

#### Account Lockout (Q11)

Rate limiting alone is the primary brute-force protection. In addition, **progressive lockout** is applied on the `merchants` table:

| Failed Attempts | Lockout Duration |
|----------------|-----------------|
| 5 consecutive | 15 minutes |
| 10 consecutive | 1 hour |
| 20 consecutive | 24 hours |
| 30+ | Permanent — requires email unlock link |

Fields on `merchants` (and `admins`) table: `failedLoginAttempts` (INTEGER, DEFAULT 0), `lockedUntil` (TIMESTAMP, NULLABLE).

Lockout is reset to 0 on successful login. Failed attempts counter is per-email (not per-IP — IP is handled by rate limiting separately).

#### CSRF Strategy (Q12)

Cookie `SameSite=Strict` is **not used**. Future milestones will require OAuth redirects (M12: Integrations) and cross-origin API calls that would break under Strict.

**Strategy: `SameSite=Lax` + Double-Submit CSRF Token**

- Refresh cookie: `HttpOnly=true`, `Secure=true` (prod), `SameSite=Lax`, `Path=/auth/refresh`
- On login, server also sets a **non-HttpOnly** `csrf-token` cookie (readable by JS)
- All state-mutating requests must include `X-CSRF-Token: <value>` header
- Server validates `X-CSRF-Token` header matches the csrf-token cookie value
- The `X-CSRF-Token` header cannot be set by cross-origin requests, providing CSRF protection even with Lax

```typescript
// api — CSRF validation middleware
@Injectable()
export class CsrfGuard implements CanActivate {
  canActivate(ctx: ExecutionContext): boolean {
    const req = ctx.switchToHttp().getRequest();
    const cookieToken = req.cookies['csrf-token'];
    const headerToken = req.headers['x-csrf-token'];
    return cookieToken && cookieToken === headerToken;
  }
}
```

#### Cookie Domain & Path Scoping (Q13)

| Cookie | Path | SameSite | HttpOnly | Secure |
|--------|------|----------|----------|--------|
| `merchant_refresh_token` | `/auth/refresh` | Lax | ✅ | ✅ (prod) |
| `admin_refresh_token` | `/admin/auth/refresh` | Lax | ✅ | ✅ (prod) |
| `csrf-token` | `/` | Lax | ❌ (must be JS-readable) | ✅ (prod) |

Path-scoping the refresh cookie to `/auth/refresh` means the browser **only sends it on that specific endpoint** — reducing the attack surface window compared to a site-wide cookie.

### 2.4  NestJS Auth Module

#### File Structure

```
src/modules/auth/
├── auth.controller.ts          # Merchant auth endpoints
├── auth.service.ts
├── admin-auth.controller.ts    # Admin auth endpoints
├── admin-auth.service.ts
├── strategies/
│   ├── jwt.strategy.ts         # Merchant JWT strategy
│   └── jwt-admin.strategy.ts   # Admin JWT strategy
├── guards/
│   ├── jwt-auth.guard.ts
│   ├── jwt-admin.guard.ts
│   └── csrf.guard.ts           # CSRF validation
├── throttler/
│   └── auth-throttler.guard.ts # Per-email + per-IP rate limiting
├── dto/
│   ├── register.dto.ts         # name, email, password (with policy validation)
│   └── login.dto.ts
└── entities/
    ├── merchant.entity.ts
    ├── merchant-session.entity.ts
    ├── admin.entity.ts
    └── admin-session.entity.ts
```

#### Database Entities

| Merchant Fields | Admin Fields |
|----------------|-------------|
| `id` (UUID · PK) | `id` (UUID · PK) |
| `email` (unique, indexed) | `email` (unique, indexed) |
| `passwordHash` | `passwordHash` |
| `name` | `name` |
| `status` ACTIVE \| SUSPENDED | `role` SUPER_ADMIN \| OPERATIONS \| SUPPORT \| BILLING |
| `emailVerifiedAt` (NULLABLE) | `isActive` boolean |
| `failedLoginAttempts` (DEFAULT 0) | `failedLoginAttempts` (DEFAULT 0) |
| `lockedUntil` (NULLABLE) | `lockedUntil` (NULLABLE) |
| `mustChangePassword` (boolean) | `mustChangePassword` (boolean) |
| `createdAt` | `createdAt` |

**Sessions Table** (replaces `refreshTokenHash` on merchant/admin entity):

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID, PK | |
| `merchantId` / `adminId` | UUID, FK | |
| `tokenHash` | VARCHAR(255) | bcrypt hash of current refresh token |
| `previousTokenHash` | VARCHAR(255), NULLABLE | For 30s grace window |
| `previousTokenExpiresAt` | TIMESTAMP, NULLABLE | Grace window expiry |
| `userAgent` | TEXT | For display in "active sessions" list |
| `ipAddress` | VARCHAR(45) | IPv4/IPv6 |
| `lastUsedAt` | TIMESTAMP | Updated on every refresh |
| `expiresAt` | TIMESTAMP | Session TTL |
| `createdAt` | TIMESTAMP | |

#### API Endpoints

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/auth/register` | POST | Public | Register merchant · validates password policy · sends verification email |
| `/auth/login` | POST | Public | Login · rate limited per IP + email · returns access token + sets refresh cookie |
| `/auth/refresh` | POST | Public (httpOnly cookie) | Rotate refresh token · grace window for race conditions |
| `/auth/logout` | POST | Bearer token | Delete current session · clear cookie |
| `/auth/me` | GET | Bearer token | Return current merchant profile |
| `/admin/auth/login` | POST | Public | Admin login · rate limited · sets admin refresh cookie |
| `/admin/auth/refresh` | POST | Public (admin httpOnly cookie) | Rotate admin refresh token |
| `/admin/auth/logout` | POST | Admin bearer token | Delete admin session |
| `/admin/auth/me` | GET | Admin bearer token | Return current admin profile (Q7 — was missing in v2) |

> **Q7 resolved:** `GET /admin/auth/me` is now explicitly included. `admin-web` calls this on every load to populate the admin Zustand store and verify the session is still valid.

### 2.5  Admin Configuration (Q15 & Q16)

#### Admin Seed Script

The seed script lives at `apps/api/src/database/seeds/admin.seed.ts` and is run as a **standalone NestJS command**:

```bash
pnpm --filter api seed:admin
# or
npx ts-node -r tsconfig-paths/register src/database/seeds/admin.seed.ts
```

**Default seeded admin:**
- Email: `admin@proviscommerce.internal`
- Password: auto-generated (printed to stdout once, never stored in source)
- Role: `SUPER_ADMIN`
- `mustChangePassword: true` — first login prompts password change before any other action

The seed script is **idempotent** — running it twice does not create a duplicate. It upserts by email.

#### Admin Roles (Q16)

| Role | Permissions | Notes |
|------|------------|-------|
| `SUPER_ADMIN` | Full access — all merchants, billing, settings, team management | Only Super Admin can create/delete other admins |
| `OPERATIONS` | Merchant management, store monitoring, sync jobs, impersonation | Cannot access billing or platform settings |
| `SUPPORT` | Read-only access to merchant accounts and conversations | No write access |
| `BILLING` | Billing records, subscription management, plan changes | No access to merchant data |

Role-based guards (`RolesGuard`) are implemented in **M2** for the admin surface. The decorator `@Roles('SUPER_ADMIN', 'OPERATIONS')` is available immediately for use in later admin modules.

```typescript
// guards/roles.guard.ts
@Injectable()
export class RolesGuard implements CanActivate {
  constructor(private reflector: Reflector) {}
  canActivate(ctx: ExecutionContext): boolean {
    const required = this.reflector.get<string[]>('roles', ctx.getHandler());
    if (!required) return true; // no role restriction
    const { user } = ctx.switchToHttp().getRequest();
    return required.includes(user.role);
  }
}
```

### 2.6  Frontend Auth (merchant-web & admin-web)

| Layer | Implementation |
|-------|---------------|
| **Pages** | `app/(auth)/login` and `/register` — React Hook Form + Zod validation |
| **Zustand Store** | `{ user, accessToken, isAuthenticated }` — `clearSession()` on logout |
| **Axios Interceptors** | Request: attach `Authorization` + `X-CSRF-Token` headers. Response: on 401, call `refreshWithMutex()`, retry. On refresh failure, call `clearSession()` and redirect to `/login`. |
| **Protected Routes** | `app/(dashboard)/layout.tsx` — redirects to `/login` if no valid session |
| **Admin** | No registration flow · Accounts seeded · Separate `admin-auth` Zustand store · Separate axios instance with admin cookie |

#### Session Restoration UX (Q18)

On page refresh, the access token (held in Zustand memory) is lost. The sequence:

1. `app/(dashboard)/layout.tsx` renders immediately with a **loading skeleton** (not a full-page splash)
2. It calls `GET /auth/me` with no access token — gets 401
3. The Axios interceptor detects 401 → calls `POST /auth/refresh` silently with the stored httpOnly cookie
4. If refresh succeeds → access token restored → `GET /auth/me` retried → user data populated → skeleton replaced with real content
5. If refresh fails (expired/invalid) → `clearSession()` → redirect to `/login`

The user sees a brief skeleton shimmer (typically < 300ms on a fast connection). There is **no full-page splash screen**.

#### Email Verification Gate (Q17)

In M2, email verification is **not gated**. An unverified merchant can access the full dashboard immediately after registration. The only indication is a dismissible banner: "Please verify your email. Resend verification →"

The gate (blocking dashboard access until verified) is implemented in **M3** alongside the `emailVerifiedAt` field enforcement. This is explicitly deferred to avoid blocking M2 development.

M2 responsibilities:
- Send verification email on registration (via SendGrid / Resend — transactional email)
- Store `emailVerificationToken` + `emailVerificationExpiresAt` on merchant entity
- Provide `GET /auth/verify-email?token=...` endpoint to mark `emailVerifiedAt`

M3 responsibility:
- Enforce the gate in the dashboard layout

#### Error Messaging (Q19)

API errors are **mapped to frontend-specific copy** — raw API error messages are never displayed directly to users.

```typescript
// src/lib/auth/error-messages.ts
const AUTH_ERRORS: Record<string, string> = {
  'EMAIL_ALREADY_EXISTS':     'An account with this email already exists.',
  'INVALID_CREDENTIALS':      'Incorrect email or password.',
  'ACCOUNT_LOCKED':           'Your account is temporarily locked. Check your email or try again later.',
  'PASSWORD_TOO_WEAK':        'Password must be at least 8 characters with uppercase, lowercase, number, and special character.',
  'PASSWORD_BREACHED':        'This password has appeared in a data breach. Please choose a different one.',
  'TOO_MANY_REQUESTS':        'Too many attempts. Please wait {retryAfter} before trying again.',
  'EMAIL_NOT_VERIFIED':       'Please verify your email before continuing.',
};
```

For any unmapped error, the UI shows: "Something went wrong. Please try again." — never a raw stack trace or server message.

### 2.7  Environment Variables

| Variable | Default | Notes |
|----------|---------|-------|
| `JWT_MERCHANT_SECRET` | — | Min 32 chars · merchant tokens only |
| `JWT_ADMIN_SECRET` | — | Min 32 chars · must differ from merchant secret |
| `JWT_ACCESS_TOKEN_TTL` | `15m` | Short-lived access token |
| `JWT_REFRESH_TOKEN_TTL` | `7d` | Rotated on every refresh |
| `BCRYPT_SALT_ROUNDS` | `12` (prod) / `10` (dev) | Higher cost in production |
| `COOKIE_SECRET` | — | Signed cookie parser secret |
| `CSRF_TOKEN_SECRET` | — | CSRF token signing |
| `THROTTLE_TTL` | `60` | Rate limiter window (seconds) |
| `THROTTLE_LIMIT` | `10` | Rate limiter max requests per window |
| `HIBP_API_KEY` | — | HaveIBeenPwned API key for breached password check |
| `EMAIL_FROM` | — | Transactional email sender address |
| `EMAIL_PROVIDER_API_KEY` | — | SendGrid / Resend API key |
| `REDIS_URL` | `redis://localhost:6379` | Required for rate limiting + BullMQ |

### 2.8  TypeORM Migrations (Q22)

`synchronize: false` is set in all environments including development. Migrations are **generated from entities** using the TypeORM CLI:

```bash
# Generate migration from entity changes
pnpm --filter api migration:generate src/database/migrations/CreateMerchantsAndAdminsTables

# Run pending migrations
pnpm --filter api migration:run

# Revert last migration
pnpm --filter api migration:revert
```

**M2 initial migrations** (hand-reviewed after generation):
1. `CreateMerchantsTable` — merchants + email_verification fields + lockout fields
2. `CreateAdminsTable` — admins + role + lockout fields
3. `CreateMerchantSessionsTable` — sessions table (replaces refreshTokenHash)
4. `CreateAdminSessionsTable`

**Rules:**
- Migrations are committed to the repo in `src/database/migrations/`
- CI runs `migration:run` as part of the test pipeline against a fresh test database
- Never use `synchronize: true` — not even in development

### 2.9  Testing & Logging

#### Integration Test Scope (Q20)

**M2 tests are API-level only** (Jest + Supertest). No E2E browser tests in M2.

| Test Type | Tool | Scope |
|-----------|------|-------|
| **Unit tests** | Jest | Auth service, password policy, token logic |
| **Integration tests** | Jest + Supertest | All auth endpoints against a real test DB |
| **E2E tests** | Playwright (deferred to M3+) | Full browser flows — login page, dashboard redirect |

Integration test coverage required for M2:
- `POST /auth/register` — success, duplicate email, weak password, breached password
- `POST /auth/login` — success, wrong password, account locked, rate limit hit
- `POST /auth/refresh` — success, expired token, grace window (two concurrent refreshes)
- `POST /auth/logout` — success, clears session
- `GET /auth/me` — with valid token, without token (401)
- `GET /admin/auth/me` — with valid admin token, with merchant token (403)
- Session isolation: merchant token rejected on admin endpoints and vice versa

#### Structured Logging (Q21)

Auth events are logged in **structured JSON format** using the NestJS Logger + `pino` for production.

| Event | Log Level | Fields Logged |
|-------|-----------|--------------|
| Registration success | `INFO` | `{ event: 'auth.register', merchantId, email, ip }` |
| Login success | `INFO` | `{ event: 'auth.login', merchantId, ip, userAgent }` |
| Login failure (wrong password) | `WARN` | `{ event: 'auth.login.failed', email, ip, reason: 'INVALID_CREDENTIALS' }` |
| Account locked | `WARN` | `{ event: 'auth.account.locked', email, ip, lockedUntil }` |
| Token refresh success | `INFO` | `{ event: 'auth.refresh', sessionId, ip }` |
| Token refresh failure | `WARN` | `{ event: 'auth.refresh.failed', ip, reason }` |
| Logout | `INFO` | `{ event: 'auth.logout', sessionId, merchantId }` |
| Admin login | `INFO` | `{ event: 'admin.auth.login', adminId, role, ip }` |
| Rate limit hit | `WARN` | `{ event: 'auth.rate_limit', endpoint, ip, email? }` |

**NEVER log:** passwords, raw tokens, cookie values, or full request bodies.

Logs are shipped to the observability stack (e.g. Datadog / Loki) via the deployment platform.

---

## M2 Acceptance Criteria

- `POST /auth/register` creates merchant, sends verification email, returns access token
- `POST /auth/login` returns token on valid credentials · 401 on wrong password · 429 on rate limit · 423 on account lockout
- `GET /auth/me` requires valid token · returns 401 if absent or expired
- `GET /admin/auth/me` requires valid **admin** token · returns 403 if merchant token used
- `POST /auth/refresh` issues new access token and rotates refresh cookie
- Two concurrent refresh calls (race condition) resolve correctly — only one network request fired
- `POST /auth/logout` clears session row in DB and expires cookie
- Admin login works separately via `/admin/auth` endpoints
- Password policy enforced server-side: length, complexity, breached-password check
- Rate limiting active on login, register, and refresh endpoints (Redis-backed)
- Account lockout triggers after 5 failed attempts · auto-unlocks after TTL
- CSRF token issued on login · validated on state-mutating requests
- Refresh cookie scoped to `Path=/auth/refresh` and `SameSite=Lax`
- Multi-device sessions supported via `merchant_sessions` table
- `merchant-web` `/login` and `/register` pages functional with frontend error mapping
- `merchant-web` `/dashboard` protected — redirects to `/login` if unauthenticated
- Page refresh restores session silently via refresh cookie (skeleton UI, no splash)
- Logout clears Zustand store and all cached React Query data
- `admin-web` routes protected by admin guard + role guard
- DB migrations applied: `merchants`, `admins`, `merchant_sessions`, `admin_sessions` tables exist
- Seed script creates a working SUPER_ADMIN user with `mustChangePassword: true`
- SUPER_ADMIN forced to set new password on first login before proceeding
- No plain-text passwords in DB, logs, or API responses
- All auth events logged in structured JSON format
- Auth flows covered by integration tests (Jest + Supertest) — all scenarios listed in §2.9
- `migration:run` succeeds on fresh database in CI
