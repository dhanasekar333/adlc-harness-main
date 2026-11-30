---
name: layout-architecture
description: "Layouts, HOC providers, route groups, auth-guard. Files: `**/layout.*`, `**/hoc/**`, `**/routes.ts`, `**/middleware.ts`. Enforces root→providers→auth-gated stack."
---

# Layout Architecture (Generic)

## Layer Stack

| Layer | File | Role |
|-------|------|------|
| Root layout | framework root layout file | Document wrapper, global styles, loads providers HOC |
| Provider HOC | `<components>/hoc/main-layout.{tsx,jsx,vue,svelte}` | Framework interactivity marker — global state, toasts, error boundaries. No visual UI. |
| Auth-gated layout | `(authenticated)/layout.*` (or per-role `layout.*`) | Authenticated pages — renders Header + `<main>` + Footer + optional Sidebar |
| Public layout | `(public)/layout.*` | Unauthenticated pages — no chrome. No redirect logic. |

`()` denotes a framework route group (a folder that organizes routes without affecting the URL). Naming: use `(authenticated)` / `(public)`, or per-role folders — both patterns are valid; pick one and stay consistent.

**Order is strict.** Root → Providers → Auth-gated or Public. Auth-gated and Public are siblings under root, gated by `proxy.ts` / `middleware.ts`.

---

## Component Placement Rules

- **Header** → `<components>/hoc/header.{tsx,jsx,vue,svelte}` — rendered in auth-gated layout only
- **Footer** → `<components>/hoc/footer.*` — rendered in auth-gated layout only
- **Sidebar** → `<components>/hoc/sidebar.*` — rendered in auth-gated layout only
- **Providers / global state** → `<components>/hoc/main-layout.*` only
- **New authenticated page** → route under `(authenticated)/<feature>/page.*`
- **New public page** → route under `(public)/<feature>/page.*`
- **Page UI component** → `<components>/<feature>/index.{tsx,jsx,vue,svelte}` (the route file imports from here)

Rule: HOC folder holds chrome and providers. Feature folder holds page UI. Route folder holds the page entry that imports from feature.

---

## Auth-Gated Layout Structure (with sidebar)

```tsx
// (authenticated)/layout.tsx
import { Header } from '<components>/hoc/header';
import { Sidebar } from '<components>/hoc/sidebar';
import { Footer } from '<components>/hoc/footer';

export default function AuthenticatedLayout({ children }: { children: React.ReactNode }) {
  return (
    <>
      <Header />
      <div className="flex">
        <Sidebar />
        <main className="flex-1">{children}</main>
      </div>
      <Footer />
    </>
  );
}
```

No auth checks. No cookie reads. No redirects. Pure structure.

---

## Provider HOC

```tsx
// <components>/hoc/main-layout.tsx
'use client';

import { Provider } from 'react-redux';
import { ToastContainer } from 'react-toastify';
import { store } from '<store>';

export function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <Provider store={store}>
      {children}
      <ToastContainer />
    </Provider>
  );
}
```

Allowed inside `main-layout.*`:
- Global state provider (Redux / Zustand / Pinia / Vuex / Svelte stores)
- Toast / notification portals
- Theme / locale providers
- Error boundaries
- Data-fetching client (React Query / SWR / Apollo client)

**Not allowed:** Header, Footer, Sidebar, page chrome, route logic, redirect logic, auth checks. Visual chrome lives in `(authenticated)/layout.*`.

In frameworks without a `'use client'` directive (Svelte, Vue), the equivalent is to keep this component as the single mount point for global state — same separation principle.

---

## Multi-Role Projects

When project has **multiple roles** (e.g. customer + admin, teacher + student, buyer + seller):

- **Remove** the `(authenticated)/` directory
- **Create a folder per role** directly under the app root:

```
app/
├── (public)/               ← unauthenticated pages (login, signup, landing)
│   └── login/
│       └── page.tsx
├── <role-a>/               ← all <role-a> pages
│   ├── layout.tsx          ← <role-a> layout (Header/Sidebar/Footer for <role-a>)
│   └── <feature>/
│       └── page.tsx
└── <role-b>/                  ← all <role-b> pages
    ├── layout.tsx          ← <role-b> layout (Header/Sidebar/Footer for <role-b>)
    └── <feature>/
        └── page.tsx
```

Each role folder has its **own `layout.*`** — different roles can have different Header/Sidebar/Footer.

Page components still go in `<components>/<role>/<feature>/index.*`.

Route constants must be updated per role:

```ts
// src/utils/routes.ts (or constants.ts)
export const PUBLIC_PATH   = { LOGIN: '/login' };
export const ROLE_A_PATH   = { HOME: '/<role-a>/dashboard' };
export const ROLE_B_PATH   = { HOME: '/<role-b>/dashboard' };
```

Auth guard in `proxy.ts` / `middleware.ts` handles role-based redirects — **never** in layout files.

---

## Auth Guard — `proxy.ts` / `middleware.ts`

All authentication-based redirects are handled in the framework's edge middleware (`proxy.ts` for Next.js, `middleware.ts` for SvelteKit, `+middleware.ts` for Nuxt, route loaders for Remix with care), **not** in layout files.

| Scenario | Where it's handled |
|----------|--------------------|
| Unauthenticated user visits an `(authenticated)` route | middleware → redirect to `/login` |
| Authenticated user visits a `(public)` route (e.g. `/login`) | middleware → redirect to role home |
| User with wrong role visits a role-restricted route | middleware → redirect to their role home |
| User with valid session hits any allowed route | pass through — layout renders |

Layout files are purely structural. **Never** add cookie checks or redirect logic inside layout files. Adding them creates double-redirect races with middleware and breaks SSR streaming.

Generic middleware skeleton:

```ts
// proxy.ts (Next.js) | middleware.ts (SvelteKit/Nuxt)
import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const PUBLIC_ROUTES = ['/login', '/signup'];
const ROLE_A_HOME   = '/<role-a>/dashboard';
const ROLE_B_HOME   = '/<role-b>/dashboard';

export function middleware(req: NextRequest) {
  const { pathname } = req.nextUrl;
  const session = req.cookies.get('session')?.value;

  const isPublic = PUBLIC_ROUTES.some((p) => pathname.startsWith(p));

  if (!session && !isPublic) {
    const url = req.nextUrl.clone();
    url.pathname = '/login';
    url.searchParams.set('next', pathname);
    return NextResponse.redirect(url);
  }

  if (session && isPublic) {
    const url = req.nextUrl.clone();
    url.pathname = ROLE_A_HOME; // read role from JWT to pick the right home
    return NextResponse.redirect(url);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico|api/health).*)'],
};
```

Adjust `matcher` per framework (e.g. SvelteKit uses a `config` export with `matcher` regex; Nuxt uses `routeRules`).

---

## Route Constants — always use, never hardcode

```ts
// <utils>/routes.ts (or constants.ts)
export const PUBLIC_PATH        = { LOGIN: '/login' };
export const AUTHENTICATED_PATH = { HOME:  '/home' };
```

Add new routes to these constants. **Do not hardcode path strings in components.** `<Link href={PUBLIC_PATH.LOGIN}>` not `<Link href="/login">`. Same for `router.push`, `redirect`, `<a href>`, SvelteKit `goto`, Nuxt `navigateTo`.

If a constant is missing, add it to `routes.ts` before importing it. Never spread string literals across the codebase.

---

## Pre-Write Checklist

Before writing or merging any layout/route/middleware file:

- [ ] New page placed in correct route group: `(authenticated)` / `(public)` / role folder — not at app root unless intentional
- [ ] Layout file has **zero** auth/cookie/redirect logic — those go in middleware
- [ ] `main-layout.*` contains only providers and portals — no visual chrome
- [ ] Header/Footer/Sidebar live in `<components>/hoc/` — not inline in layout
- [ ] All path strings in this file come from the routes/constants file — no hardcoded `/...` routes
- [ ] Multi-role project: role folders exist under app root, each with its own `layout.*`
- [ ] Middleware matcher excludes framework internals (`_next`, `favicon`, static assets) and any public asset paths
- [ ] Route constants updated when a new route is added (and exported per role for multi-role projects)

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Auth check in `layout.*` (`if (!session) redirect('/login')`) | Move to middleware. Layouts are structural. |
| `Header` rendered in `(public)/layout.*` | Public layout renders children only. No chrome. |
| Top-level interactivity marker on every layout | Layouts are static by default. Only `main-layout.*` carries global providers. |
| `router.push('/login')` literal in a component | Import `PUBLIC_PATH.LOGIN` from constants |
| Two layouts both wrapping the global state provider | Single `main-layout.*` mounted once at root |
| Sidebar rendered inside a page instead of in `(authenticated)/layout.*` | Sidebar is chrome — moves to HOC |
| New role page placed in `(authenticated)/` for a multi-role project | Multi-role: use `<role>/<feature>/page.*` directly |
| Middleware missing `matcher` config | Always include matcher — without it middleware runs on every static asset |
| Redirect logic in middleware AND in `layout.*` (double redirect) | Pick one. The rule: middleware only. |
| Hardcoded role redirect to `/dashboard` | Use `ROLE_A_PATH.HOME` or `ROLE_B_PATH.HOME` per role |

---

## Quick Reference

```
Layer order (strict)
  root layout → main-layout HOC → (authenticated) | (public) | <role>/

Where does X go?
  Header / Footer / Sidebar → <components>/hoc/
  Global state / toasts     → <components>/hoc/main-layout.*
  Authenticated page        → (authenticated)/<feature>/page.*
  Unauthenticated page      → (public)/<feature>/page.*
  Page UI                   → <components>/<feature>/index.*

Auth rules
  Cookie check / redirect   → middleware ONLY
  Layout files              → structural, no logic

Routes
  All path strings          → <utils>/routes.ts (or constants.ts)
  Per-role paths            → PUBLIC_PATH / ROLE_A_PATH / ROLE_B_PATH

Multi-role
  No (authenticated)/ directory
  One folder per role, each with its own layout.*
```