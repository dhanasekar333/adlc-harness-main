Generate a new React component following Bitcot Frontend Standards.

"$ARGUMENTS"

---

## Step 1 — Derive names from the description

From the description above, decide:

- **`<ComponentName>`** — PascalCase component name (e.g. `UserProfileCard`, `ProductList`)
- **`<module-name>`** — kebab-case module directory (e.g. `user-profile`, `products`)
- **`<component-type>`** — `ui` (global reusable) or `<module-name>` (modular)
- **`<file-name>`** — kebab-case file name matching component purpose

**Component placement rules:**
- Used in 2+ modules → create in `src/components/ui/`
- Used within 1 module only → create in `src/components/<module-name>/`

---

## Step 2 — Determine component type

**Server Component** (default, no directive needed):
- Does not use hooks, event handlers, or browser APIs
- Fetches data directly

**Client Component** (add `"use client"` at top):
- Uses `useState`, `useEffect`, `useCallback`, `useMemo`
- Has event handlers (onClick, onChange, onSubmit)
- Uses browser APIs

---

## Step 3 — Generate the component file

### For a UI/display component:

```tsx
// src/components/<component-type>/<file-name>.tsx

interface <ComponentName>Props {
  // Define props based on description
}

const <ComponentName> = ({ ...props }: <ComponentName>Props) => {
  return (
    <div>
      {/* Component JSX */}
    </div>
  );
};

export default <ComponentName>;
```

### For a CRUD list component (client):

```tsx
// src/components/<module-name>/<module-name>-list.tsx
"use client"

import { useState } from 'react';
import type { PaginationParams } from '@/types/common-types';

interface <ComponentName>ListProps {
  <items>: <ItemType>[];
  totalCount: number;
  defaultPagination: PaginationParams;
}

const <ComponentName>List = ({ <items>, totalCount, defaultPagination }: <ComponentName>ListProps) => {
  const [pagination, setPagination] = useState(defaultPagination);
  const [<items>, set<Items>] = useState(<items>);
  const [count, setCount] = useState(totalCount);

  return (
    <div>
      {/* List JSX */}
    </div>
  );
};

export default <ComponentName>List;
```

### For a form component (client):

```tsx
// src/components/<module-name>/<module-name>-form.tsx
"use client"

import { useState, useRef } from 'react';
import SimpleReactValidator from 'simple-react-validator';

interface <ComponentName>FormProps {
  onSuccess?: () => void;
}

const defaultForm = {
  // Fields from API payload
};

const <ComponentName>Form = ({ onSuccess }: <ComponentName>FormProps) => {
  const [form, setForm] = useState(defaultForm);
  const simpleValidator = useRef(new SimpleReactValidator());

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (simpleValidator.current.allValid()) {
      // dispatch or call API
    } else {
      simpleValidator.current.showMessages();
    }
  };

  return (
    <form onSubmit={handleSubmit}>
      {/* Form fields */}
    </form>
  );
};

export default <ComponentName>Form;
```

---

## Step 4 — Generate the page file if needed

If the component is a full page feature, also create the server component page:

```tsx
// src/app/<module-name>/page.tsx

const defaultPagination = { page: 1, limit: 10, search: "" };

const <ComponentName>Page = async () => {
  // const res = await fetch<Items>(defaultPagination);

  return (
    <ComponentName>List
      <items>={[]}
      totalCount={0}
      defaultPagination={defaultPagination}
    />
  );
};

export default <ComponentName>Page;
```

---

## After creating files

- Confirm component type (server/client) and placement are correct per standards
- Remind to add TypeScript types to `/src/types/index.ts` if new interfaces were created


# Component Architecture Rules

## Component Placement Decision

| Pattern appears in… | Where to put it |
|---------------------|-----------------|
| 2+ different modules (customer + admin) | `src/components/ui/` — Global Reusable |
| 2+ pages within the same module | `src/components/<module>/ui/` — Modular Reusable |
| 1 page only | Inline in the page component |

**DRY rule**: If the same JSX structure exists in 2+ files → extract into a single component. Never copy-paste.

---

## 4 Extraction Layers

### Layer 1 — Primitives → `src/components/ui/`
Atomic building blocks: badge, avatar, icon wrapper, breadcrumb, pagination, page footer.
- No hardcoded text, colors, or icons — all data via props
- Examples already created: `status-badge`, `avatar-initials`, `breadcrumb`, `pagination`, `page-footer`

### Layer 2 — Compound Elements → `src/components/<module>/ui/`
Self-contained rows, cards, or items used 2+ times within one module.
- Examples: `policy-card`, `payment-item`, `document-row`, `coverage-item` (customer)
- Examples: `alert-item`, `task-item`, `activity-row` (admin)

### Layer 3 — Section Widgets → `src/components/ui/` or `src/components/<module>/ui/`
Named UI sections that appear across modules (global) or across pages of one module.
- Global: `widget-card`, `dark-stat-card`, `stat-display`, `section-header`, `info-box`, `contact-card`, `page-header`
- Customer-only: `dark-policy-hero`
- Admin-only: `bar-chart`, `ring-metric`, `table-toolbar`

### Layer 4 — Data Structures → `src/components/ui/` or `src/components/<module>/ui/`
Tables, filter sidebars, charts, ring metrics — larger composed data-display blocks.
- Extract when the same data-display pattern appears on 2+ pages

---

## Checklist Before Writing a Page Component

- [ ] Any JSX block > ~15 lines that is self-contained? → Extract it
- [ ] Does any card/widget appear on another page? → Global component in `ui/`
- [ ] Does any row/item pattern repeat 2+ times on one page? → Modular component
- [ ] All extracted components fully data-driven (no hardcoded strings/colors)? → Required
- [ ] Every extracted component has a TypeScript props interface with JSDoc? → Required
- [ ] Client components (`'use client'`) only when they accept event handler props (onClick, onChange, etc.)
