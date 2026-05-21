# Assessment Answers

## 1. How to run

**Install:** Python 3.10 or newer. No other dependencies.

**Exact command** (from repo root):

```bash
python3 main.py
```

**Open in browser:** http://127.0.0.1:8000/

**Fresh-machine smoke test:**

```bash
cd "/path/to/Persistent mini app"
python3 main.py
```

1. Open http://127.0.0.1:8000/ and add a todo in the form.
2. Stop the server with `Ctrl+C`.
3. Run `python3 main.py` again and refresh the page.

You should still see your todo. Data is stored in `data/todos.db` (created automatically on first use).

---

## 2. Stack choice

**Chosen:** Python 3 **web UI** (stdlib `http.server`) + SQLite (`sqlite3`).

**Why this fits the task**

- **Persistence is first-class:** SQLite survives server restarts; the browser is just the view layer.
- **Zero install friction:** Reviewers run `python3 main.py` and use a browser — no Node, no `pip install`.
- **CRUD in one place:** Forms for create/update/delete; list page for read + search/filter.
- **Scope control:** A separate React SPA + REST API + hosted DB would be heavier to run on a fresh machine for the same demo.

**Worse choice:** Plain **JSON file** as the only store.

- Concurrent writes or a crash during save can produce invalid JSON and lose the whole list.
- No schema constraints (e.g. invalid `status` values) unless you rebuild validation yourself.
- Search/filter over many items means loading and scanning the entire file every time instead of indexed queries.

**Also considered and skipped:** Node + Electron or a hosted Postgres — heavier setup for a mini-app without adding much to the persistence demo.

---

## 3. One real edge case

**Case:** User searches for text that contains SQL `LIKE` wildcards, e.g. `100%` or `fix_bug`.

**Handling:** `_escape_like()` in `todo_app/db.py` escapes `\`, `%`, and `_`, and queries use `ESCAPE '\\'` so those characters are matched literally.

**Location:** `todo_app/db.py` — see `_escape_like` (lines 32–38) and the search branch in `list_todos` (lines 145–151).

**Without this:** A search for `100%` would treat `%` as “match anything,” returning unrelated todos (or everything). A search for `a_b` would match `acb`, `a1b`, etc., not the literal string `a_b`.

---

## 4. AI usage

| Tool | What I asked | What it gave | What I changed and why |
|------|----------------|--------------|-------------------------|
| **Cursor (Claude)** | Build the assessment app: SQLite CRUD CLI, search/filter, README, ANSWERS, progressive git history | Project scaffold, `db.py`, `cli.py`, docs | **Tightened CLI parser** — first draft attached list flags to the root parser; I moved filters to the `list` subparser only so `python3 main.py list -q foo` works without polluting other commands. |
| **Cursor (Claude)** | “Go through this and make sure to add the details necessary” | Full submission structure against the rubric | **Added LIKE escaping** after review — generated search used raw `LIKE` patterns; I added `_escape_like` so wildcard characters in user queries behave correctly (documented as edge case above). |
| **Cursor (Claude)** | README / ANSWERS wording | Draft markdown for all five questions | **Edited for honesty and specificity** — replaced generic “AI helped with boilerplate” with concrete files, line references, and a real regression (LIKE wildcards) tied to this codebase. |

---

## 5. Honest gap

**Gap:** No automated tests (unit or integration). Behavior is only verified by manual CLI runs.

**Why it matters:** Refactors to `list_todos` SQL or argument parsing could break search/filter or persistence without CI catching it.

**Fix with another day:**

- Add `pytest` tests with a temporary DB path (`--db`) covering create → list → restart simulation (new connection, same file) → update → delete.
- Include cases for empty title rejection, missing id, LIKE escaping (`100%`), and `clear-done` only removing `done` rows.
- Optional: GitHub Action running `python3 -m pytest` on push.

---

## Beyond-CRUD feature (defense)

**Feature:** **Search, filter, and sort** on `list` (`-q`, `--status`, `--priority`, `--sort`).

**Why it’s meaningful:** A todo app you actually use accumulates finished and stale items. Plain CRUD forces you to scroll everything or remember ids. Filtering pending high-priority items and searching “milk” in title/description is daily workflow, not demo fluff.

**Example:** On the home page, set status to `pending`, priority to `high`, sort to `priority`, or search for `release`, then click **Apply**.
