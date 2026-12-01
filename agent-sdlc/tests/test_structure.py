"""Code-structure rules: mechanical checks (check_structure.py) and that the v1 rules stay wired into the v2 agents."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_structure as cs  # noqa: E402

# v2 naming decisions: (v1 text, v2 text). Keep in sync with the header of references/frontend-structure.md.
NAMING_DECISIONS = [
    ("(private)/    # Authenticated pages + layout", "(authenticated)/    # Authenticated pages + layout"),
    ("Auth guard in `proxy.ts` / `middleware.ts` handles role-based redirects", "Auth guard in `proxy.ts` handles role-based redirects"),
    ("## Auth Guard — `proxy.ts` / `middleware.ts`", "## Auth Guard — `proxy.ts`"),
    ("Lives in `middleware.ts` at root.", "Lives in `proxy.ts` at `src/` (Next.js 16 name)."),
]


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return rel


def rules_hit(root, rel, text):
    write(root, rel, text)
    return {v["rule"] for v in cs.scan(root, [rel], "frontend", "backend")["violations"]}


class Frontend(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_layout_with_auth_logic_is_flagged(self):
        bad = "import { cookies } from 'next/headers';\nexport default function L({ children }) { cookies(); return children; }\n"
        self.assertIn("FE-LAYOUT-LOGIC", rules_hit(self.root, "frontend/src/app/(authenticated)/layout.tsx", bad))
        self.assertEqual(rules_hit(self.root, "frontend/src/app/(authenticated)/layout2.tsx", bad), set())  # not a layout file

    def test_structural_layout_passes(self):
        ok = "export default function L({ children }) { return <main>{children}</main>; }\n"
        self.assertEqual(rules_hit(self.root, "frontend/src/app/(public)/layout.tsx", ok), set())

    def test_layout_must_not_be_client(self):
        bad = "'use client';\nexport default function L({ children }) { return children; }\n"
        self.assertIn("FE-LAYOUT-CLIENT", rules_hit(self.root, "frontend/src/app/x/layout.tsx", bad))

    def test_hardcoded_route_in_component_flagged_constant_allowed(self):
        bad = "export const A = () => <a href=\"/login\">Log in</a>;\n"
        self.assertIn("FE-HARDCODED-ROUTE", rules_hit(self.root, "frontend/src/components/auth/login-link.tsx", bad))
        good = "import { PUBLIC_PATH } from '@/utils/routes';\nexport const A = () => <a href={PUBLIC_PATH.LOGIN}>Log in</a>;\n"
        self.assertEqual(rules_hit(self.root, "frontend/src/components/auth/login-link2.tsx", good), set())
        self.assertEqual(rules_hit(self.root, "frontend/src/utils/routes.ts", "export const P = { LOGIN: '/login' };\n"), set())

    def test_console_log_and_relative_import(self):
        self.assertIn("FE-CONSOLE", rules_hit(self.root, "frontend/src/components/ui/x.tsx", "console.log('hi');\n"))
        self.assertIn("FE-RELATIVE-IMPORT", rules_hit(self.root, "frontend/src/components/ui/y.tsx", "import a from '../../utils/a';\n"))
        self.assertEqual(rules_hit(self.root, "frontend/src/components/ui/z.tsx", "import a from '@/utils/a';\n"), set())

    def test_tests_are_not_checked(self):
        self.assertEqual(rules_hit(self.root, "frontend/src/__tests__/a.test.tsx", "console.log('x');\n"), set())

    def test_files_outside_frontend_are_not_checked_as_frontend(self):
        self.assertEqual(rules_hit(self.root, "docs/x/notes.ts", "console.log('x');\n"), set())


class Backend(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_raw_sql_flagged(self):
        bad = "def f(db):\n    return db.execute(\"select * from users\")\n"
        self.assertIn("BE-RAW-SQL", rules_hit(self.root, "backend/services/backend_orchestrator/routes/u/repository.py", bad))

    def test_env_access_only_in_config(self):
        bad = "import os\nKEY = os.getenv('KEY')\n"
        self.assertIn("BE-ENV", rules_hit(self.root, "backend/services/backend_orchestrator/service.py", bad))
        self.assertEqual(rules_hit(self.root, "backend/libs/common/config.py", bad), set())

    def test_router_does_no_db_work(self):
        bad = "def list_users(db):\n    return db.query(User).all()\n"
        self.assertIn("BE-ROUTER-DB", rules_hit(self.root, "backend/services/backend_orchestrator/routes/u/router.py", bad))

    def test_service_has_no_http(self):
        bad = "from fastapi import HTTPException\ndef f():\n    raise HTTPException(404)\n"
        self.assertIn("BE-SERVICE-HTTP", rules_hit(self.root, "backend/services/backend_orchestrator/routes/u/service.py", bad))

    def test_route_models_are_pydantic_only(self):
        bad = "from libs.db_management.models import User\n"
        self.assertIn("BE-MODELS-ORM", rules_hit(self.root, "backend/services/backend_orchestrator/routes/u/models.py", bad))

    def test_type_hints_required_on_signatures(self):
        bad = "def f(x):\n    return x\n"
        self.assertIn("BE-TYPES", rules_hit(self.root, "backend/libs/common/util.py", bad))
        good = "def f(x: int) -> int:\n    return x\n"
        self.assertEqual(rules_hit(self.root, "backend/libs/common/util2.py", good), set())
        self.assertEqual(rules_hit(self.root, "backend/services/a/__init__.py", "def __init__(self):\n    pass\n"), set())


class ReferencesAndWiring(unittest.TestCase):
    def test_reference_files_carry_the_v1_rules(self):
        fe = (ROOT / "references" / "frontend-structure.md").read_text(encoding="utf-8")
        be = (ROOT / "references" / "backend-structure.md").read_text(encoding="utf-8")
        for anchor in ("Component Placement Decision", "4 Extraction Layers", "Pre-Write Checklist",
                       "Layer Stack", "middleware ONLY", "PUBLIC_PATH", "Naming Conventions",
                       "Auth Guard"):
            self.assertIn(anchor, fe, anchor)
        for anchor in ("libs/", "services/", "service.py", "router.py", "Coding rules", "get_settings"):
            self.assertIn(anchor, be, anchor)

    def test_reference_text_is_still_the_v1_text(self):
        """Every non-heading line of each v1 source must appear in the reference (verbatim copy)."""
        import re
        skills = ROOT / "skills"
        fe = (ROOT / "references" / "frontend-structure.md").read_text(encoding="utf-8")
        be = (ROOT / "references" / "backend-structure.md").read_text(encoding="utf-8")
        for src, ref in ((skills / "component-architecture" / "SKILL.md", fe),
                         (skills / "layout-architecture" / "SKILL.md", fe),
                         (skills / "nextjs-template" / "reference" / "SKILL.md", fe),
                         (skills / "python-template" / "reference" / "SKILL.md", be)):
            text = re.sub(r"\A---\n.*?\n---\n", "", src.read_text(encoding="utf-8"), count=1, flags=re.S)
            for old_name, new_name in NAMING_DECISIONS:  # the v2 naming decisions are the only allowed differences
                text = text.replace(old_name, new_name)
            lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("# ")
                     and not any(ch in l for ch in "├└│")]  # tree drawings are compared by name below
            missing = [l for l in lines if l not in ref]
            self.assertEqual(missing, [], f"{src.name} lines not copied")

    def test_naming_decisions_are_applied(self):
        fe = (ROOT / "references" / "frontend-structure.md").read_text(encoding="utf-8")
        for v1_name, v2_name in NAMING_DECISIONS:
            self.assertNotIn(v1_name, fe)
            self.assertIn(v2_name, fe)
        self.assertNotIn("(private)/    # Authenticated", fe)  # the header note mentions the old name on purpose

    def test_ui_implementation_rules_are_in_claude_md(self):
        claude = (ROOT.parent / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("## UI Implementation Rules (MANDATORY)", claude)
        self.assertIn("HTML is ground truth", claude)

    def test_backend_tree_names_match_v1(self):
        import re as _re
        src = (ROOT / "skills" / "python-template" / "reference" / "SKILL.md").read_text(encoding="utf-8")
        ref = (ROOT / "references" / "backend-structure.md").read_text(encoding="utf-8")

        def names(text):
            out = set()
            for line in text.splitlines():
                if any(ch in line for ch in "├└│") or line.startswith(("backend/", "    ")):
                    tok = _re.sub(r"^[\s├└│─]*", "", line).split("←")[0].split("#")[0].strip()
                    if tok:
                        out.add(tok.split()[0])
            return out
        tree_v1 = src[src.index("backend/\n"):src.index("\n```", src.index("backend/\n"))]
        tree_v2 = ref[ref.index("backend/\n"):ref.index("\n```", ref.index("backend/\n"))]
        self.assertEqual(names(tree_v1), names(tree_v2))

    def test_agents_and_claude_md_point_to_the_rules(self):
        for agent in ("implementer", "reviewer", "planner"):
            text = (ROOT / "agents" / f"{agent}.md").read_text(encoding="utf-8")
            self.assertTrue("frontend-structure.md" in text and "backend-structure.md" in text, agent)
        tasks = (ROOT / "skills" / "sdlc-tasks" / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue("frontend-structure.md" in tasks and "backend-structure.md" in tasks, "sdlc-tasks")
        claude = (ROOT.parent / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("frontend-structure.md", claude)
        self.assertIn("backend-structure.md", claude)


if __name__ == "__main__":
    unittest.main()
