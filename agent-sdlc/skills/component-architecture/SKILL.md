---
name: component-architecture
description: Use when writing, extracting, refactoring, or reviewing frontend components and pages. Triggered by writing files under any framework's `**/page.*`, `**/layout.*`, or `**/components/**/*.{tsx,jsx,vue,svelte}`, or by requests like "extract this component", "where should this live", "is this the right layer", "split into reusable components", "DRY this up", "review component placement", or any task that creates a JSX block > ~15 lines in a page. Enforces component-placement decision matrix, 4 extraction layers, and the pre-write checklist. Generic across frameworks (Next.js App Router, Remix, React Router, Vue, SvelteKit) and project domains.
---

# Component Architecture (Generic)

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
# Before placing a new component, search for existing usages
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