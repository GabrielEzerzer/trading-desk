# Tests for the ratchet: comments per language, a repo's own ast-grep rules, and runs on real git history.
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path
from unittest import mock

RATCHET = Path(__file__).resolve().parent.parent / "ratchet"
loader = SourceFileLoader("ratchet", str(RATCHET))
ratchet = importlib.util.module_from_spec(importlib.util.spec_from_loader("ratchet", loader))
loader.exec_module(ratchet)
IDENTITY = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def flagged(name, text):
    lines, lang = set(range(1, text.count("\n") + 2)), ratchet.language(name, text)
    return lang and {line: reason.split(";")[0] for line, reason in ratchet.check(text, lang, lines).items()}


C, S, D = "comment outside the 3-line file header", "inline lint suppression or tool directive", "docstring"


class Detection(unittest.TestCase):
    def test_python(self):
        text = ('#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\n# Parses orders.\n# Third line.\n"""Module doc."""\n'
                'URL = "https://x/#a"  # trailing\nSQL = """\n# not a comment\n"""\n\n\ndef f(*args):\n'
                '    """Doc."""\n    msg = (\n        "part"\n    )\n    return 1  # noqa: E501\n# late\n')
        self.assertEqual(flagged("a.py", text), {5: D, 6: C, 13: D, 17: S, 18: C})

    def test_python_strings_after_code(self):
        text = ('class A:\n    x: int = 1\n    """Doc for x."""\n\n\ndef f():  # old\n    """Added doc."""\n    x = 1\n'
                '    """explain"""\n    return x\n_ = "a comment"\n_x = "named"\n')
        self.assertEqual(ratchet.check(text, "py", set(range(1, 13)) - {6}), dict.fromkeys([3, 7, 9, 11], ratchet.DOCSTRING))
        self.assertEqual(flagged("a.py", 'def f(:\n    """Doc."""\n'), {2: D})

    def test_header_limits(self):
        self.assertEqual(flagged("a.py", "# One.\n# Two.\n# Three.\n# Four.\nx = 1\n"), {4: C})
        self.assertEqual(flagged("a.py", "x = 1\n# Not a header.\n"), {2: C})
        self.assertEqual(flagged("a.ts", "/* One.\n   Two.\n   Three.\n   Four. */\nexport {};\n"), {1: C})
        self.assertEqual(flagged("a.py", "# Spec: orders.\nx = 1\n"), {1: S})
        self.assertEqual(flagged("a.py", "# Order parser: reads the feed.\nx = 1\n"), {})
        self.assertEqual(ratchet.check("# Z.\n# A.\n# B.\n# C.\nx = 1\n", "py", {1}), {4: ratchet.COMMENT})
        self.assertEqual(flagged("a.py", "# " + "x" * 118 + "\nx = 1\n"), {})
        self.assertEqual(flagged("a.py", "# " + "x" * 119 + "\nx = 1\n"), {1: "header line over 120 characters"})
        self.assertIn("header explains a patch", ratchet.check("# Parser, a workaround for now.\n", "py", {1})[1])

    def test_javascript_and_typescript(self):
        text = ('// Sample module.\nconst url = "https://a//b";\nconst t = `\n// still a template ${url}\n`;\n'
                'const r = \'/* no */\';\n/** jsdoc */\nexport const x = 1; // trailing\n// @ts-ignore\n'
                '// eslint-disable-next-line no-console\nconst j = <div>{/* jsx */}</div>;\n')
        self.assertEqual(flagged("a.tsx", text), {7: C, 8: C, 9: S, 10: S, 11: C})
        self.assertEqual(flagged("a.tsx", 'export const p = <p>See https://example.com</p>;\nconst r = /https?:\\/\\//;\n'), {})
        self.assertEqual(flagged("next-env.d.ts", '/// <reference types="next" />\n'), None)
        self.assertEqual(flagged("tool", "#!/usr/bin/env node\n// One.\nf(); // two\n"), {3: C})

    def test_rust(self):
        text = ('//! Sample module.\nfn f<\'a>(s: &\'a str) -> &\'a str { s } // trailing\nconst R: &str = r#"a "// b"#;\n'
                'const Q: char = \'"\';\n#[allow(dead_code)]\nfn g() {\n    // SAFETY: h has no preconditions.\n'
                '    unsafe { h() };\n    // SAFETY: not before unsafe code.\n    let y = 1;\n}\n#[cfg_attr(test, derive(Clone))]\n'
                '#![cfg_attr(test, allow(unused))]\n/// item doc\nstruct S;\n')
        self.assertEqual(flagged("a.rs", text), {2: C, 5: S, 9: C, 13: S, 14: C})
        text = '#[doc = "outer"]\nfn f() {}\n#[cfg_attr(\n    test,\n    allow(dead_code)\n)]\nfn g() {}\n#![doc = include_str!("a.md")]\n'
        self.assertEqual(flagged("a.rs", text), {1: C, 3: S})


def git(repo, *args):
    proc = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, env=dict(os.environ, **IDENTITY))
    if proc.returncode:
        raise AssertionError(proc.stderr)
    return proc.stdout


def commit(repo, files, message):
    for name, text in files.items():
        Path(repo, name).write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", *files)
    git(repo, "-c", "core.hooksPath=.no-hooks", "commit", "-q", "--no-gpg-sign", "-m", message)


def run(repo, *args):
    return subprocess.run([sys.executable, str(RATCHET), *args], cwd=repo, capture_output=True, text=True, encoding="utf-8")


EXPECTED = ["a b.py:1: " + ratchet.COMMENT, "b.ts:3: " + ratchet.COMMENT]


class Command(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.origin = self.root / "origin"
        self.origin.mkdir()
        git(self.origin, "init", "-q", "-b", "main")
        git(self.origin, "config", "diff.noprefix", "true")
        commit(self.origin, {"a.py": "x = 1  # old\n"}, "base")
        git(self.origin, "checkout", "-q", "-b", "work")
        commit(self.origin, {"a.py": "y = 2\nx = 1  # old\n", "a b.py": "x = 1  # spaced\n", "b.ts": "// Header.\n++ i;\nexport const z = 1; // new\n"}, "work")
        git(self.origin, "checkout", "-q", "main")
        commit(self.origin, {"c.py": "w = 1\n"}, "main moves on")
        git(self.origin, "checkout", "-q", "work")

    def test_reports_only_added_lines(self):
        proc = run(self.origin, "--base", "main")
        self.assertEqual((proc.returncode, proc.stdout.splitlines()), (1, EXPECTED))
        self.assertEqual(run(self.origin, "--base", "work").returncode, 0)
        self.assertEqual(run(self.origin, "--base", "missing").returncode, 2)

    def test_shallow_ci_checkout_deepens_to_find_the_merge_base(self):
        clone = self.root / "clone"
        url = self.origin.as_uri()
        git(self.root, "clone", "-q", "--depth=1", "--branch", "work", url, str(clone))
        git(clone, "fetch", "-q", "--no-tags", "--depth=1", "origin", "+refs/heads/main:refs/remotes/origin/main")
        proc = run(clone, "--base", "origin/main")
        self.assertEqual((proc.returncode, proc.stdout.splitlines()), (1, EXPECTED), proc.stderr)


LAYERS = """id: core-imports-no-tools
language: Python
severity: error
message: core must not import tools
files:
  - "core/**"
rule:
  kind: import_from_statement
  regex: '^from\\s+tools\\b'
---
id: limit-outside-limit-function
language: Python
severity: error
message: limit= belongs inside a function that takes limit
rule:
  kind: keyword_argument
  regex: '^limit\\s*='
  not:
    inside:
      kind: function_definition
      stopBy: end
      has:
        field: parameters
        regex: '\\blimit\\b'
"""
ADDED_IMPORT = "core/c.py:2: core-imports-no-tools: core must not import tools"


def load(path):
    source = SourceFileLoader("ratchet_copy", str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader("ratchet_copy", source))
    source.exec_module(module)
    return module


class RepoRules(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.lint = self.repo / "setup" / "lint"
        for folder in (self.lint / "rules", self.repo / "core", self.repo / "tools", self.repo / "pkg"):
            folder.mkdir(parents=True)
        shutil.copy(RATCHET, self.lint / "ratchet")
        (self.lint / "sgconfig.yml").write_text("ruleDirs:\n  - rules\nutilDirs:\n  - utils\n", encoding="utf-8")
        (self.lint / "rules" / "layers.yml").write_text(LAYERS, encoding="utf-8")
        git(self.repo, "init", "-q", "-b", "main")
        commit(self.repo, {"setup/lint/ratchet": (self.lint / "ratchet").read_text(encoding="utf-8"),
                           "core/a.py": "from tools import old\n", "tools/h.py": "from tools import helper\n",
                           "pkg/a.py": "def f(limit=HELD_BACK):\n    return fetch(limit=limit)\n\n\nX = 1\n"}, "base")
        git(self.repo, "checkout", "-q", "-b", "work")
        commit(self.repo, {"core/a.py": "from tools import old\nimport os\n", "tools/b.py": "from tools import fine\n",
                           "core/c.py": "import os\nfrom tools import (\n    new,\n)\n"}, "work")

    def findings(self):
        proc = subprocess.run([sys.executable, str(self.lint / "ratchet"), "--base", "main"], cwd=self.repo,
                              capture_output=True, text=True, encoding="utf-8")
        self.assertIn(proc.returncode, (0, 1), proc.stderr)
        return proc.returncode, proc.stdout.splitlines()

    @unittest.skipUnless(shutil.which("ast-grep"), "ast-grep is not on PATH")
    def test_fails_only_on_violations_the_branch_adds(self):
        self.assertEqual(self.findings(), (1, [ADDED_IMPORT]))
        commit(self.repo, {"core/c.py": "import os\n"}, "fix")
        self.assertEqual(self.findings(), (0, []))

    @unittest.skipUnless(shutil.which("ast-grep"), "ast-grep is not on PATH")
    def test_a_line_moved_out_of_its_context_is_checked(self):
        moved = "def f(limit=HELD_BACK):\n    return 1\n\n\nX = 1\n\n\ndef g():\n    return fetch(limit=limit)\n"
        commit(self.repo, {"pkg/a.py": moved}, "move")
        self.assertEqual(self.findings(), (1, [ADDED_IMPORT, "pkg/a.py:9: limit-outside-limit-function: "
                                                             "limit= belongs inside a function that takes limit"]))

    @unittest.skipUnless(shutil.which("ast-grep"), "ast-grep is not on PATH")
    def test_a_file_moved_across_a_boundary_is_checked(self):
        git(self.repo, "mv", "tools/h.py", "core/h.py")
        git(self.repo, "-c", "core.hooksPath=.no-hooks", "commit", "-q", "--no-gpg-sign", "-m", "move")
        self.assertEqual(self.findings(), (1, [ADDED_IMPORT, "core/h.py:1: core-imports-no-tools: core must not import tools"]))

    def test_rules_without_ast_grep_exit_2(self):
        copy, stderr = load(self.lint / "ratchet"), io.StringIO()
        with mock.patch.object(copy.shutil, "which", return_value=None), \
                mock.patch.object(sys, "argv", ["ratchet", "--base", "main"]), contextlib.redirect_stderr(stderr):
            self.assertEqual(copy.main(), 2)
        self.assertIn("ast-grep-cli", stderr.getvalue())

if __name__ == "__main__":
    unittest.main()
