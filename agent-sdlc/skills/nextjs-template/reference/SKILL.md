# Bitcot Frontend Best Practices & Standards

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
│   ├── (private)/    # Authenticated pages + layout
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

Used for auth checks, role-based routing, and redirects. Lives in `middleware.ts` at root.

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
