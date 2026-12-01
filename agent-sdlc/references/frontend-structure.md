# Frontend structure: component placement

> **v2 naming decisions** (applied on top of the verbatim v1 text):
> - Route group for authenticated pages is `(authenticated)/`, not `(private)/`.
> - Next.js auth middleware file is `proxy.ts` (Next.js 16). `middleware.ts` is only for SvelteKit/Nuxt in the table below.
> Source: the former v1 component-placement skill, removed in the v1 cleanup (git tag `v2-before-v1-removal` has the original). This file is now the only copy; edit the rules here.

## Component Architecture (Generic)

## Two binding contracts

Every frontend file ships under two simultaneous contracts:

| Contract | Source | Covers |
|---|---|---|
| **Spec-binding** | project `CLAUDE.md` / design doc | copy, attributes, semantics, styling hooks from the spec |
| **Architecture** | this skill | structure, extraction, placement, reusability |

Both fire on every `**/components/**` write. Spec-binding wins on conflict with this skill; this skill wins on "where does this file live" and "is this extracted yet".

If the project has no spec-binding rule, only the architecture contract applies.

---

## Component Placement Decision

| Pattern appears in… | Where to put it |
|---------------------|-----------------|
| 2+ different modules (e.g. multiple role areas, distinct feature domains) | `<components>/ui/` — Global Reusable |
| 2+ pages within the same module | `<components>/<module>/ui/` — Modular Reusable |
| 1 page only | Inline in the page component |

`components` = the framework's components root. Examples: `src/components/`, `app/components/`, `lib/components/`. Use whatever the project convention is.

**DRY rule:** if the same JSX structure exists in 2+ files → extract into a single component. Never copy-paste.

When in doubt, search first:

```bash
## Before placing a new component, search for existing usages
rg "<ComponentName>" . --type-add 'web:*.{tsx,jsx,vue,svelte}' -t web -l
rg "className=\"<unique-class-here>\"" . --type-add 'web:*.{tsx,jsx,vue,svelte}' -t web -l
```

If `rg` returns ≥2 files → extract. If 1 file → inline acceptable.

---

## 4 Extraction Layers

### Layer 1 — Primitives → `<components>/ui/`

Atomic building blocks. No hardcoded text, colors, or icons — all data via props.

Examples: `badge`, `avatar-initials`, `icon-wrapper`, `breadcrumb`, `pagination`, `page-footer`.
- Props interface required, JSDoc on every prop
- Never import from a feature module — primitives are dependency-free

### Layer 2 — Compound Elements → `<components>/<module>/ui/`

Self-contained rows, cards, items used 2+ times within **one module**.

Examples per module (any domain): `<module>-card`, `<module>-list-item`, `<module>-detail-row`, `<module>-summary-tile`.
- Can compose Layer 1 primitives
- Cannot be imported across module boundaries without promotion to Layer 1

### Layer 3 — Section Widgets → `<components>/ui/` or `<components>/<module>/ui/`

Named UI sections that appear across modules (global) or across pages of one module.

Global: `widget-card`, `stat-display`, `section-header`, `info-box`, `page-header`.
Module-only: any widget reused 2+ times inside one module.

Each must own its layout (heading + body + actions) — caller does not compose internal parts.

### Layer 4 — Data Structures → `<components>/ui/` or `<components>/<module>/ui/`

Tables, filter sidebars, charts, ring metrics — larger composed data-display blocks.

- Extract when the same data-display pattern appears on 2+ pages
- Accept `data` + `columns` (or equivalent shape) props — never hardcode rows
- Must work with empty state (zero rows) and loading state (skeleton)

---

## Pre-Write Checklist

Before writing or merging any page/component file, run this checklist. If any item fails, fix before continuing.

- [ ] Any JSX block > ~15 lines that is self-contained → extract it
- [ ] Does any card/widget appear on another page? → global component in `<components>/ui/`
- [ ] Does any row/item pattern repeat 2+ times on one page? → modular component
- [ ] All extracted components fully data-driven (no hardcoded strings/colors/icons)? → required
- [ ] Every extracted component has a typed props interface (TypeScript / JSDoc / Vue defineProps) with descriptions? → required
- [ ] Client/interactive components only when they accept event handler props (`onClick`, `onChange`, `onSubmit`, etc.) or use hooks? → required — server components / static markup are the default
- [ ] Imports stay inside the module boundary (Layer 2 cannot import from another module's `ui/`)
- [ ] Spec-binding contract from project `CLAUDE.md` reviewed for the page (copy, attributes, semantics)

---

## Extraction Procedure

When you hit the checklist and decide to extract:

```tsx
// ❌ BEFORE — inline, page is 200+ lines, repeated 3x
<div className="card">
  <div className="card-header"><h3>{title}</h3><Badge>{status}</Badge></div>
  <div className="card-body">{children}</div>
  <div className="card-actions"><Button onClick={onEdit}>Edit</Button></div>
</div>

// ✅ AFTER — <components>/ui/widget-card.tsx
interface WidgetCardProps {
  /** Card title rendered in header */
  title: string;
  /** Status badge text */
  status: string;
  /** Click handler for the edit action */
  onEdit: () => void;
  /** Card body content */
  children: React.ReactNode;
}

/** Reusable card widget with title, status badge, and edit action. */
export function WidgetCard({ title, status, onEdit, children }: WidgetCardProps) {
  return (
    <div className="card">
      <div className="card-header"><h3>{title}</h3><Badge>{status}</Badge></div>
      <div className="card-body">{children}</div>
      <div className="card-actions"><Button onClick={onEdit}>Edit</Button></div>
    </div>
  );
}
```

---

## Interactive vs Static Components

Default to **static / server-rendered**. Add the framework's interactivity marker only when the component:

- Accepts event handler props (`onClick`, `onChange`, `onSubmit`, `onBlur`, etc.)
- Uses reactive primitives (`useState`, `useEffect`, `useReducer`, `ref`, `computed`, `$state`, etc.)
- Uses browser-only APIs (`window`, `document`, `localStorage`, `IntersectionObserver`, etc.)

A page can mix both: page is static, subtrees with interactivity are marked. Do **not** mark a whole page interactive just because one child needs it — extract that child as its own interactive component.

---

## Common Mistakes

| Mistake | Fix |
|---|---|
| Copy-pasting same JSX into 2+ files | Extract to a shared component per the placement matrix |
| Marking whole page interactive for one interactive child | Extract child as interactive component, keep page static |
| Hardcoded strings/colors/icons in extracted component | All content via props with typed interface |
| Missing prop descriptions | Every prop has a one-line description |
| Placing a single-page component in `<components>/ui/` | If used on 1 page only, inline in the page |
| Importing across module boundaries (`module-a/ui/` from `module-b/`) | Promote to `<components>/ui/` or stop using it |
| Component > 200 lines | Likely should be split — review for nested extraction |
| Anonymous default-exported components | Named export + explicit props interface |
| Inline style objects for tokens | Use design-system tokens / CSS variables |

---

## Quick Reference

```
Where does this go?
  2+ modules           → <components>/ui/
  2+ pages same module → <components>/<module>/ui/
  1 page only          → inline

Interactive or static?
  Static by default. Interactive only when: handlers | hooks | browser APIs.

Extraction gates
  JSX > 15 lines self-contained → extract
  Same JSX in 2+ files          → extract
  Hardcoded content in "reusable" → fix the props

Contracts (both fire on every UI write)
  Spec-binding:   project CLAUDE.md
  Architecture:   this skill
```


---

# Frontend structure: layouts, routes and auth

> Source: the former v1 layout and routing skill, removed in the v1 cleanup (git tag `v2-before-v1-removal` has the original). This file is now the only copy; edit the rules here.

## Layout Architecture (Generic)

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

Auth guard in `proxy.ts` handles role-based redirects — **never** in layout files.

---

## Auth Guard — `proxy.ts`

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


---

# Frontend structure: Next.js conventions

> Source: the former v1 Next.js conventions reference, removed in the v1 cleanup (git tag `v2-before-v1-removal` has the original). This file is now the only copy; edit the rules here.

## Bitcot Frontend Best Practices & Standards

This skill enforces coding standards, architectural conventions, and design practices for Bitcot's web applications built with **Next.js 16 (App Router)**, **React 19**, and **Node.js v22**.

---

## ⚙️ Technology Stack

| Category | Technology |
|---|---|
| Framework | Next.js 16 (App Router) |
| Language | TypeScript |
| Runtime | Node v22 |
| UI Libraries | Tailwind CSS, SCSS Modules |
| State Management | Redux Toolkit |
| Data Fetching | Axios, GraphQL |
| Validation | Simple React Validator |
| Icons | lucide.dev/icons |
| Testing | Jest + React Testing Library |
| Dev Tools | Prettier, Logger, SonarLint |

---

## 🧩 Project Structure

```
frontend/src/
├── app/
│   ├── (authenticated)/    # Authenticated pages + layout
│   └── (public)/     # Unauthenticated pages + layout
├── components/
│   ├── hoc/          # main-layout.tsx, header.tsx, footer.tsx
│   └── ui/           # Global reusable components
├── hooks/            # Custom hooks
├── store/            # Redux toolkit (store.ts, hooks.ts, actions/, reducers/, server-api-action/)
├── types/            # TypeScript type definitions (auth-type.ts, common-types.ts)
└── utils/
    ├── axios-config/ # Axios instance + interceptors
    ├── graphql/      # GraphQL client, queries, mutations, actions
    ├── common-service.ts
    ├── config.ts
    ├── constant.ts
    └── proxy-services.ts
src/proxy.ts          # Auth guard middleware (token check, role-based routing)
public/               # Static assets
```

---

## 🧠 General Principles

- Write clean, modular, reusable code
- Prefer composition over inheritance
- Type ALL functions and props using TypeScript
- No "magic values" — store constants in `/src/utils/constants.ts`
- Always use import alias `@/` instead of relative `../../` paths

---

## ✍️ Naming Conventions

| Type | Convention | Example |
|---|---|---|
| Functions | lowerCamelCase | `fetchUserData()` |
| Components | PascalCase | `UserProfileCard` |
| Files/Folders | kebab-case | `user-profile.tsx` |
| Constants | UPPERCASE | `const PAGE_LIMIT = 10` |

---

## 🔄 Component Types

### Global Reusable Component
- Pieces of UI **or shared code** (buttons, cards, stat cards, info cards, summary blocks, modals, utility functions) that can be used **anywhere** in the app
- Must be created in **`/src/components/ui`** (UI components) or **`/src/utils`** (shared functions)
- **Detection rule:** If the same UI pattern or code appears in **2 or more modules** → extract it as a global reusable component
- **DRY rule:** Wherever the same JSX structure appears more than once across pages — stat cards, info cards, summary blocks — it MUST become a single reusable component that accepts data as props. **Never copy-paste the same JSX structure across multiple files.**
- Place all reusable UI components inside `components/ui/` so they are easy to find and import

### Modular Reusable Component
- Pieces of UI or code reused across **different parts or pages within a specific module**
- Must be created inside **that module's directory** under `/src/components/<module-name>/`
- **Detection rule:** If the same UI pattern or code appears in **2 or more pages within the same module** → extract it as a modular reusable component
- **Scope rule:** Must NOT be used outside its own module — if needed elsewhere, promote it to a Global Reusable Component

---

## 📋 CRUD Listing Page Pattern

When any API needs to be called on page load, refresh, or render, follow this exact pattern:

### 1. Async Server Component (`app/.../page.tsx`)

The page file MUST always be an `async` server component. Its ONLY responsibilities:
- Define `defaultPagination`
- Call the API
- Return the client component with props

```tsx
// app/users/page.tsx
const defaultPagination = {
  page: 1,
  limit: 10,
  search: ""
  // Add more params based on API requirements: sort, sort_by, status, date, etc.
}

const UsersPage = async () => {
  const res = await fetchUsers(defaultPagination);

  return (
    <UsersList
      users={res.users}
      totalCount={res.totalCount}
      defaultPagination={defaultPagination}
    />
  );
};

export default UsersPage;
```

### 2. Client Component (`/components/.../list.tsx`)

Always created inside `/components` folder. Receives `list`, `totalCount`, and `defaultPagination` as props. Initializes exactly **3 `useState`s**:

- `pagination` → initialized with `defaultPagination` prop
- `[listName]` → name matches the data type (e.g. `users`, `properties`), initialized with list prop
- `count` → initialized with `totalCount`, used to handle pagination number

```tsx
// components/users/users-list.tsx
"use client"

const UsersList = ({ users, totalCount, defaultPagination }) => {
  const [pagination, setPagination] = useState(defaultPagination);
  const [users, setUsers] = useState(users);
  const [count, setCount] = useState(totalCount);
  // ...
};

export default UsersList;
```

### 3. `defaultPagination` Rules

Params are **driven by what the API accepts** — no more, no less.

```ts
// Base minimum
const defaultPagination = { page: 1, limit: 10, search: "" }

// Extended based on API
const defaultPagination = {
  page: 1, limit: 10, search: "",
  sort: "asc", sort_by: "created_at", status: "", date: ""
}
```

---

## 💻 Form Handling Pattern

### Step 1: Define `defaultForm`

Use API payload fields as the shape. Name the variable after the form.

```ts
const defaultForm: LoginPayloadT = { email: "", password: "" };
const [form, setForm] = useState(defaultForm);
```

### Step 2: `handleChange` Rules

- **Flat form** → one standard `handleChange`
- **Nested object in form** → create a **separate `handleChange` per nesting level** (NOT per key)

```ts
// Flat form - single handleChange
const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
  setForm({ ...form, [e.target.name]: e.target.value });
};
```

```ts
// Nested form - one handleChange per level
const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
  setForm({ ...form, [e.target.name]: e.target.value });
};

const handleAddressChange = (e: React.ChangeEvent<HTMLInputElement>) => {
  setForm({ ...form, address: { ...form.address, [e.target.name]: e.target.value } });
};
```

### Step 3: `handleSubmit`

- Validate using `SimpleReactValidator` before submitting
- Dispatch action or call API only after validation passes

```ts
const handleSubmit = (e: React.FormEvent) => {
  e.preventDefault();
  if (simpleValidator.current.allValid()) {
    dispatch(login(form));
  } else {
    simpleValidator.current.showMessages();
  }
};
```

---

## ✅ Validation — Simple React Validator ONLY

Always use `simple-react-validator`. No other validation library.

```ts
import SimpleReactValidator from "simple-react-validator";
const simpleValidator = useRef(new SimpleReactValidator());

// In JSX
{simpleValidator.current.message("email", form.email, "required|email")}
{simpleValidator.current.message("name", form.name, "required")}
```

---

## 🧭 GraphQL API Implementation

### Folder Structure

```
src/graphql/
└── auth/
    ├── query.ts    # GraphQL queries (loginQuery, registerQuery)
    └── action.ts   # API calling functions (loginUser, registerUser)
└── index.ts        # graphqlClient, fetchGraphQLQuery, fetchGraphQLMutation
```

### `graphql/index.ts`

```ts
'use server';
import { GraphQLClient } from 'graphql-request';
import { cookies } from 'next/headers';
import { config } from '@/utils/config';
import { DocumentNode } from '@apollo/client';

export const graphqlClient = async () => {
  const token = (await cookies()).get('access_token')?.value;
  return new GraphQLClient(config.API_URL || '', {
    headers: {
      'Content-Type': 'application/json',
      ...(token && { Authorization: `Bearer ${token}` }),
    },
  });
};

export const fetchGraphQLQuery = async <T, V extends Record<string, any>>(
  query: DocumentNode, variables?: V
): Promise<T | GQLError> => {
  try {
    return await (await graphqlClient()).request<T>(query, variables);
  } catch (err: any) {
    return err.response?.errors?.[0] ?? { message: err.message };
  }
};

export const fetchGraphQLMutation = async <T, V extends Record<string, any>>(
  mutation: DocumentNode, variables?: V
): Promise<T | GQLError> => {
  try {
    return await (await graphqlClient()).request<T>(mutation, variables);
  } catch (err: any) {
    return err.response?.errors?.[0] ?? { message: err.message };
  }
};
```

---

## 🧱 Redux Toolkit — State Management

### Folder Structure

```
src/store/
├── store.ts
├── actions/
│   ├── auth-action.ts
│   └── user-action.ts
└── reducers/
    ├── auth-reducer.ts
    └── user-reducer.ts
```

### Reducer (Slice) Pattern

- On successful login, immediately update cookies AND Redux state
- Read cookies at app entry point for session persistence

```ts
// auth-reducer.ts
export const authSlice = createSlice({
  name: 'auth',
  initialState,
  reducers: {
    login: (state, action: PayloadAction<LoginRes>) => {
      Cookies.set('access_token', action.payload.access_token);
      Cookies.set('refresh_token', action.payload.refresh_token);
      Cookies.set('user', JSON.stringify(action.payload.user));
      state.token = action.payload.access_token;
      state.user = action.payload.user;
      state.refresh_token = action.payload.refresh_token;
    },
  }
});
```

### Action Pattern

```ts
// auth-action.ts
export const login = (form: SignInInput) => async (dispatch: AppDispatch) => {
  try {
    const res = await signInAction({ variables: { input: form } });
    if (res?.signIn?.success) {
      const { accessToken, refreshToken, user, token } = res.signIn;
      dispatch(authReducer.login({ access_token: accessToken, refresh_token: refreshToken, token, user: { ...user, role: user?.role?.toLowerCase() } }));
    }
    return res;
  } catch (err) {
    return { message: err as string, success: false };
  }
};
```

### Store Integration in Layout

```tsx
import { Provider } from 'react-redux';
import { store } from '@/store/store';

const Layout = ({ children }) => (
  <Provider store={store}>
    {children}
  </Provider>
);
```

---

## 🧠 Memoization

### When to Use
- Function called repeatedly with same inputs
- Expensive calculations
- Results don't change often (deterministic)

### When NOT to Use
- Functions with side effects
- Constantly changing inputs
- When memory usage is a concern

### `useMemo` — memoize computed value
```ts
const memoizedValue = useMemo(() => expensiveComputation(value), [value]);
```

### `useCallback` — memoize function reference
```ts
const memoizedFn = useCallback(() => { doSomething(); }, [dependencies]);
```

---

## 🎨 Styling Rules

- Use **either** Tailwind CSS **or** Modular SCSS — **never both** in the same component
- Use **CSS Variables** defined at `:root {}` for all design tokens (colors, spacing, sizing)
- Tailwind → layout and utility styles
- SCSS Modules → component-specific and complex styles

---

## 🌐 Middleware (Proxy) Pattern

Used for auth checks, role-based routing, and redirects. Lives in `proxy.ts` at `src/` (Next.js 16 name).

```ts
export default async function middleware(request: NextRequest): Promise<NextResponse> {
  const token = request.cookies.get('access_token')?.value;
  if (token) {
    // check expiry, validate role, redirect accordingly
  } else if (!PUBLIC_ROUTES.includes(path) && isProtectedRoute(path)) {
    return NextResponse.redirect(new URL(PUBLIC_PATH.LOGIN, request.url));
  }
  return NextResponse.next();
}
```

---

## 🚧 Error Boundary

Create `error.tsx` inside any layout folder. Next.js will automatically render it when an error is thrown.

---

## 🔐 Environment Variables

```env
NEXT_PUBLIC_API_BASE_URL="https://your-api-url.com/"
```

---

## 🌳 Git & PR Standards

- **Branch naming:** `feature/<ticket_number>-description`
- **Commits:** Follow Conventional Commits guidelines
- **Pre-commit:** Prettier runs automatically via Husky + lint-staged
- **PRs:** Mandatory review before merging to master

---

## 🧹 Code Quality Checklist

- [ ] ESLint + Prettier configured
- [ ] SonarLint enabled in IDE
- [ ] No `console.log` — use Logger utility instead
- [ ] All components have at least one render test (Jest + RTL)
- [ ] Mocks stored in `/__mocks__/` directory
- [ ] Code builds and all tests pass before PR
