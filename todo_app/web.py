"""Browser UI — stdlib HTTP server over the SQLite todo store."""

from __future__ import annotations

import html
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlparse

from todo_app.db import (
    create_todo,
    delete_all_done,
    delete_todo,
    init_db,
    list_todos,
    update_todo,
)

HOST = "127.0.0.1"
PORT = 8000

PRIORITY_OPTIONS = ("low", "medium", "high")
STATUS_OPTIONS = ("pending", "done")
SORT_OPTIONS = ("updated", "created", "priority", "title")


def _h(text: str) -> str:
    return html.escape(text or "", quote=True)


def _priority_badge(priority: str) -> str:
    return f'<span class="badge badge-{_h(priority)}">{_h(priority)}</span>'


def _page(body: str, *, message: str = "", error: str = "") -> bytes:
    banner = ""
    if message:
        banner += f'<p class="flash ok">{_h(message)}</p>'
    if error:
        banner += f'<p class="flash err">{_h(error)}</p>'

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Persistent Todos</title>
  <style>
    :root {{
      --bg: #0f1419;
      --card: #1a2332;
      --text: #e7ecf3;
      --muted: #8b9cb3;
      --accent: #3d8bfd;
      --ok: #3dd68c;
      --danger: #f87171;
      --border: #2a3a52;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      margin: 0;
      padding: 2rem 1rem 4rem;
      line-height: 1.5;
    }}
    .wrap {{ max-width: 720px; margin: 0 auto; }}
    h1 {{ font-size: 1.75rem; margin: 0 0 0.25rem; }}
    .sub {{ color: var(--muted); margin: 0 0 1.5rem; font-size: 0.95rem; }}
    section {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 1.25rem;
      margin-bottom: 1.25rem;
    }}
    h2 {{ font-size: 1rem; margin: 0 0 1rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }}
    label {{ display: block; font-size: 0.85rem; color: var(--muted); margin-bottom: 0.35rem; }}
    input[type="text"], textarea, select {{
      width: 100%;
      padding: 0.55rem 0.65rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      margin-bottom: 0.75rem;
      font: inherit;
    }}
    textarea {{ min-height: 4rem; resize: vertical; }}
    .row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; }}
    @media (max-width: 520px) {{ .row {{ grid-template-columns: 1fr; }} }}
    button, .btn {{
      font: inherit;
      cursor: pointer;
      border: none;
      border-radius: 8px;
      padding: 0.5rem 0.85rem;
    }}
    .btn-primary {{ background: var(--accent); color: #fff; }}
    .btn-ghost {{ background: transparent; color: var(--muted); border: 1px solid var(--border); }}
    .btn-danger {{ background: transparent; color: var(--danger); border: 1px solid var(--danger); }}
    .btn-ok {{ background: transparent; color: var(--ok); border: 1px solid var(--ok); }}
    .filters {{ display: grid; grid-template-columns: 2fr 1fr 1fr 1fr auto; gap: 0.5rem; align-items: end; }}
    @media (max-width: 640px) {{ .filters {{ grid-template-columns: 1fr 1fr; }} }}
    .todo {{
      border-top: 1px solid var(--border);
      padding: 1rem 0 0;
      margin-top: 1rem;
    }}
    .todo:first-of-type {{ border-top: none; margin-top: 0; padding-top: 0; }}
    .todo.done .title {{ text-decoration: line-through; color: var(--muted); }}
    .title {{ font-weight: 600; font-size: 1.05rem; margin: 0 0 0.25rem; }}
    .meta {{ font-size: 0.8rem; color: var(--muted); margin-bottom: 0.75rem; }}
    .badge {{
      display: inline-block;
      font-size: 0.7rem;
      text-transform: uppercase;
      padding: 0.15rem 0.45rem;
      border-radius: 4px;
      margin-right: 0.35rem;
    }}
    .badge-high {{ background: #4a2020; color: #fca5a5; }}
    .badge-medium {{ background: #3a3020; color: #fcd34d; }}
    .badge-low {{ background: #1e3a2f; color: #86efac; }}
    .actions {{ display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 0.5rem; }}
    .flash {{ padding: 0.65rem 0.85rem; border-radius: 8px; margin-bottom: 1rem; }}
    .flash.ok {{ background: #14352a; color: var(--ok); }}
    .flash.err {{ background: #3f1d1d; color: #fecaca; }}
    .empty {{ color: var(--muted); font-style: italic; }}
    .toolbar {{ display: flex; justify-content: flex-end; margin-bottom: 0.5rem; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Persistent Todos</h1>
    <p class="sub">SQLite-backed — close the browser and restart the server; your todos remain.</p>
    {banner}
    {body}
  </div>
</body>
</html>"""
    return doc.encode("utf-8")


def _index_html(
    *,
    todos,
    q: str = "",
    status: str = "",
    priority: str = "",
    sort: str = "updated",
    message: str = "",
    error: str = "",
) -> bytes:
    status_opts = "".join(
        f'<option value="{s}"{" selected" if status == s else ""}>{s}</option>'
        for s in ("", *STATUS_OPTIONS)
    )
    priority_opts = "".join(
        f'<option value="{p}"{" selected" if priority == p else ""}>{p or "any"}</option>'
        for p in ("", *PRIORITY_OPTIONS)
    )
    sort_opts = "".join(
        f'<option value="{s}"{" selected" if sort == s else ""}>{s}</option>'
        for s in SORT_OPTIONS
    )

    items = []
    for t in todos:
        done_cls = " done" if t.status == "done" else ""
        desc = f'<p class="meta">{_h(t.description)}</p>' if t.description else ""
        status_sel = "".join(
            f'<option value="{s}"{" selected" if t.status == s else ""}>{s}</option>'
            for s in STATUS_OPTIONS
        )
        pri_sel = "".join(
            f'<option value="{p}"{" selected" if t.priority == p else ""}>{p}</option>'
            for p in PRIORITY_OPTIONS
        )
        items.append(
            f"""
            <article class="todo{done_cls}">
              <p class="title">{_h(t.title)} {_priority_badge(t.priority)}</p>
              {desc}
              <p class="meta">#{t.id} · updated {_h(t.updated_at)}</p>
              <form method="post" action="/update/{t.id}">
                <label>Title</label>
                <input type="text" name="title" value="{_h(t.title)}" required>
                <label>Description</label>
                <textarea name="description">{_h(t.description)}</textarea>
                <div class="row">
                  <div>
                    <label>Status</label>
                    <select name="status">{status_sel}</select>
                  </div>
                  <div>
                    <label>Priority</label>
                    <select name="priority">{pri_sel}</select>
                  </div>
                </div>
                <input type="hidden" name="q" value="{_h(q)}">
                <input type="hidden" name="filter_status" value="{_h(status)}">
                <input type="hidden" name="filter_priority" value="{_h(priority)}">
                <input type="hidden" name="sort" value="{_h(sort)}">
                <div class="actions">
                  <button type="submit" class="btn btn-primary">Save</button>
                </div>
              </form>
              <div class="actions">
                <form method="post" action="/done/{t.id}" style="display:inline">
                  <input type="hidden" name="q" value="{_h(q)}">
                  <input type="hidden" name="filter_status" value="{_h(status)}">
                  <input type="hidden" name="filter_priority" value="{_h(priority)}">
                  <input type="hidden" name="sort" value="{_h(sort)}">
                  <button type="submit" class="btn btn-ok">Mark done</button>
                </form>
                <form method="post" action="/delete/{t.id}" style="display:inline"
                      onsubmit="return confirm('Delete this todo?');">
                  <input type="hidden" name="q" value="{_h(q)}">
                  <input type="hidden" name="filter_status" value="{_h(status)}">
                  <input type="hidden" name="filter_priority" value="{_h(priority)}">
                  <input type="hidden" name="sort" value="{_h(sort)}">
                  <button type="submit" class="btn btn-danger">Delete</button>
                </form>
              </div>
            </article>
            """
        )

    list_body = "\n".join(items) if items else '<p class="empty">No todos match your filters.</p>'

    body = f"""
    <section>
      <h2>New todo</h2>
      <form method="post" action="/add">
        <label>Title</label>
        <input type="text" name="title" placeholder="What needs doing?" required>
        <label>Description (optional)</label>
        <textarea name="description" placeholder="Details…"></textarea>
        <label>Priority</label>
        <select name="priority">
          <option value="low">low</option>
          <option value="medium" selected>medium</option>
          <option value="high">high</option>
        </select>
        <button type="submit" class="btn btn-primary">Add todo</button>
      </form>
    </section>

    <section>
      <h2>Search &amp; filter</h2>
      <form method="get" action="/" class="filters">
        <div>
          <label>Search</label>
          <input type="text" name="q" value="{_h(q)}" placeholder="Title or description">
        </div>
        <div>
          <label>Status</label>
          <select name="status">{status_opts}</select>
        </div>
        <div>
          <label>Priority</label>
          <select name="priority">{priority_opts}</select>
        </div>
        <div>
          <label>Sort</label>
          <select name="sort">{sort_opts}</select>
        </div>
        <div>
          <button type="submit" class="btn btn-ghost">Apply</button>
        </div>
      </form>
      <div class="toolbar">
        <form method="post" action="/clear-done"
              onsubmit="return confirm('Delete all completed todos?');">
          <button type="submit" class="btn btn-ghost">Clear completed</button>
        </form>
      </div>
      {list_body}
    </section>
    """
    return _page(body, message=message, error=error)


def _redirect(location: str = "/") -> tuple[int, dict[str, str], bytes]:
    return 303, {"Location": location}, b""


def _read_form(handler: BaseHTTPRequestHandler) -> dict[str, str]:
    length = int(handler.headers.get("Content-Length", 0))
    raw = handler.rfile.read(length).decode("utf-8", errors="replace")
    parsed = parse_qs(raw, keep_blank_values=True)
    return {k: (v[0] if v else "") for k, v in parsed.items()}


def _filter_query(form: dict[str, str]) -> str:
    params: dict[str, str] = {}
    for key, param in (
        ("q", "q"),
        ("filter_status", "status"),
        ("filter_priority", "priority"),
        ("sort", "sort"),
    ):
        val = form.get(key, "").strip()
        if val:
            params[param] = val
    return ("?" + urlencode(params)) if params else ""


_MSG = {
    "added": "Todo added.",
    "updated": "Todo updated.",
    "done": "Marked as done.",
    "deleted": "Todo deleted.",
}


class TodoHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        print(f"[{self.address_string()}] {format % args}")

    def _send(self, status: int, body: bytes, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        hdrs = {"Content-Type": "text/html; charset=utf-8", "Content-Length": str(len(body))}
        if headers:
            hdrs.update(headers)
        for k, v in hdrs.items():
            self.send_header(k, v)
        self.end_headers()
        if body:
            self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path not in ("/", "/index.html"):
            self._send(404, _page("<p>Not found.</p>", error="Page not found."), {})
            return

        qs = parse_qs(parsed.query)
        q = (qs.get("q") or [""])[0]
        status = (qs.get("status") or [""])[0]
        priority = (qs.get("priority") or [""])[0]
        sort = (qs.get("sort") or ["updated"])[0]
        msg_key = (qs.get("msg") or [""])[0]
        message = _MSG.get(msg_key, "")
        if msg_key.startswith("cleared_"):
            try:
                n = int(msg_key.split("_", 1)[1])
                message = f"Removed {n} completed todo(s)."
            except ValueError:
                message = "Completed todos cleared."

        try:
            todos = list_todos(
                status=status or None,
                priority=priority or None,
                search=q or None,
                sort=sort,
            )
        except ValueError as exc:
            self._send(400, _index_html(todos=[], error=str(exc)))
            return

        self._send(
            200,
            _index_html(
                todos=todos,
                q=q,
                status=status,
                priority=priority,
                sort=sort,
                message=message,
            ),
        )

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        form = _read_form(self)
        back = "/" + _filter_query(form)

        try:
            if parsed.path == "/add":
                create_todo(
                    form.get("title", ""),
                    form.get("description", ""),
                    form.get("priority", "medium"),
                )
                status, headers, body = _redirect(back or "/?msg=added")
                self._send(status, body, headers)
                return

            if parsed.path == "/clear-done":
                count = delete_all_done()
                status, headers, body = _redirect(f"/?msg=cleared_{count}")
                self._send(status, body, headers)
                return

            m = re.fullmatch(r"/update/(\d+)", parsed.path)
            if m:
                todo_id = int(m.group(1))
                update_todo(
                    todo_id,
                    title=form.get("title"),
                    description=form.get("description"),
                    status=form.get("status"),
                    priority=form.get("priority"),
                )
                status, headers, body = _redirect(back or "/?msg=updated")
                self._send(status, body, headers)
                return

            m = re.fullmatch(r"/done/(\d+)", parsed.path)
            if m:
                update_todo(int(m.group(1)), status="done")
                status, headers, body = _redirect(back or "/?msg=done")
                self._send(status, body, headers)
                return

            m = re.fullmatch(r"/delete/(\d+)", parsed.path)
            if m:
                if not delete_todo(int(m.group(1))):
                    raise LookupError("Todo not found.")
                status, headers, body = _redirect(back or "/?msg=deleted")
                self._send(status, body, headers)
                return

        except (ValueError, LookupError) as exc:
            self._send(400, _index_html(todos=[], error=str(exc)))
            return

        self._send(404, _page("<p>Not found.</p>", error="Unknown action."), {})


def run_server(host: str = HOST, port: int = PORT) -> None:
    init_db()
    server = HTTPServer((host, port), TodoHandler)
    url = f"http://{host}:{port}/"
    print(f"Todo app running at {url}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
        server.server_close()


if __name__ == "__main__":
    run_server()
