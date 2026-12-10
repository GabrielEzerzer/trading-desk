# Comment-ban lint

`python3 setup/lint/ratchet --base origin/main` checks the lines the current branch added since its merge base with the base ref, in Python, JavaScript, TypeScript and Rust files (and scripts with no extension whose shebang names one of their interpreters). It prints `file:line: reason` and exits 1 for a comment or docstring outside a header of up to 3 comment lines at the top of the file (after any shebang), for an inline lint suppression or tool directive such as `noqa`, `type: ignore`, `eslint-disable`, `@ts-ignore`, `fmt: off` or `#[allow(...)]`, and for a header that explains a patch (workaround, for now, TODO). Lines that already existed pass, also when moved within their file; a UTF-8 encoding line, a `// SAFETY:` comment directly above `unsafe` code and `next-env.d.ts` pass too. It exits 2 when git fails, and deepens a shallow clone once when it cannot find the merge base. It needs only Python 3.8+ and git; the tests run with `python3 -m unittest discover -s setup/lint/tests`.

A repo can add its own [ast-grep](https://ast-grep.github.io) rules, such as import boundaries, as `rules/*.yml` next to an `sgconfig.yml` with `ruleDirs: [rules]` in this folder. The ratchet then scans the changed files with them and fails, in the same format, on a match that covers a line the branch added, so existing violations need no baseline. Lines moved within a file and files moved or renamed count as added here, since a move can carry code across a boundary. A match created only by an edit outside its own lines, such as a new enclosing function, still passes. A `utils` folder the config names may be absent. With rules present it needs ast-grep on PATH (`pip install ast-grep-cli==0.51.1`) and exits 2 without it. A rule's tests can load the ratchet as `tests/test_ratchet.py` does and call `rule_findings(shutil.which("ast-grep"), {path: (text, added_line_numbers)})`, which returns `(path, line, "rule-id: message")` tuples.

```yaml
      - name: Comment-ban lint
        env:
          BASE: ${{ github.event.repository.default_branch }}
        run: |
          git fetch --no-tags --depth=1 origin "+refs/heads/$BASE:refs/remotes/origin/$BASE"
          python3 setup/lint/ratchet --base "origin/$BASE"
```

A repo that used the earlier ast-grep version of this folder deletes, when it takes this copy, the comment-ban rules (`rules/no-*.yml`), the comment-ban utils (`utils/cookie-*.yml`, `header-*.yml`, `prologue-*.yml`, `safety-*.yml`, `shebang-*.yml`), `tests/test_rules.py` with its `tests/fixtures/`, and `.lint-baseline.json`; kept, those rules would report every comment a second time. Its own rules, the utils they use and their tests stay; tests that imported helpers from `test_rules.py` call `rule_findings` instead.
