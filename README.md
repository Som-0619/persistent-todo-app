# 🚀 Persistent Todo Mini-App (Web & CLI)

A premium, production-ready, **zero-dependency** task manager built with **Python 3.10+ standard libraries only** and **SQLite persistence**. Experience seamless, lightweight CRUD operations across both a gorgeous, responsive **Web UI** and a highly functional **Command Line Interface (CLI)**.

---

## ✨ Features & Architecture

### 🎨 Premium Web Interface
- **Pure HTML5 & Vanilla CSS**: A custom dark-mode interface crafted with a curated, modern HSL color palette, modern system typography, subtle hover transitions, and glassmorphic card elements.
- **Dynamic Banners & Feedback**: Real-time confirmation flash alerts (e.g., "Todo added", "Marked as done") and clear error states.
- **Self-Contained routing**: Custom multi-route handler implemented on top of Python's standard `http.server.BaseHTTPRequestHandler` with clean redirections.
- **Bulk Operations**: Bulk-clear completed tasks instantly.

### 💻 Robust CLI Companion
- Fully featured command-line interface under `todo_app.cli` with sub-commands: `add`, `list`, `show`, `update`, `done`, `delete`, and `clear-done`.
- Clean argument parsing with custom validation using `argparse`.

### 💾 Bulletproof SQLite Persistence
- **Zero Configuration**: Self-healing SQLite database (`data/todos.db`) that initializes itself automatically on the first run.
- **High Data Integrity**: Employs real SQLite transactions (`sqlite3`), `CHECK` constraints, column indexes for fast lookups, and `PRAGMA foreign_keys = ON` to safeguard your data against corruption.
- **Advanced Querying**: Dynamic WHERE clause construction supporting full Search, Status/Priority Filtering, and Multi-Criteria Sorting (Updated, Created, Priority, Title).
- **Edge-Case Safety**: Robust SQL injection protection via parameterized queries, combined with explicit escaping of SQL `LIKE` wildcard patterns (`%`, `_`, `\`) to ensure searches containing mathematical symbols or special characters match literally and safely.

---

## 🛠 Tech Stack

| Component | Technology | Description |
|---|---|---|
| **Core Runtime** | Python 3.10+ | Strict standard library only (no `pip install`, zero external packages) |
| **Web Server** | `http.server.HTTPServer` | Standard library HTTP server running on port `8000` |
| **Database** | SQLite 3 (`sqlite3`) | Embedded SQL database with pre-compiled queries and schema indices |
| **CLI Parser** | `argparse` | Interactive command-line subparser |
| **Styling** | Vanilla CSS3 | Modern CSS with custom HSL variables, responsive grid layout, and animations |

---

## 🚀 Quick Start

### 📋 Prerequisites
Make sure you have **Python 3.10** or newer installed:
```bash
python3 --version
```

### 🏃‍♂️ Running the Web Application
Start the server with a single command from the project root:
```bash
python3 main.py
```

Then, open your favorite modern web browser and navigate to:
👉 **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

> 💡 **Tip:** Press `Ctrl + C` in your terminal to stop the web server.

---

## 💻 CLI Companion Usage

You can manage your tasks directly from the terminal. All CLI commands automatically synchronize with the SQLite database, meaning changes are immediately reflected in the Web UI!

### CLI Commands

```bash
# ➕ Create a new todo with optional description and priority
python3 -m todo_app.cli add "Buy organic milk" -d "Prefer 2% fat, check expiration date" -p high

# 📋 List todos with advanced search, status/priority filtering, and sorting
python3 -m todo_app.cli list --status pending --priority high --sort priority
python3 -m todo_app.cli list -q "milk"

# 🔍 View details of a single task
python3 -m todo_app.cli show 1

# ✏️ Update title, description, status, or priority of a todo
python3 -m todo_app.cli update 1 -t "Buy oat milk" -p medium

# ✓ Mark a todo as completed
python3 -m todo_app.cli done 1

# 🗑️ Delete a single todo
python3 -m todo_app.cli delete 2

# 🧹 Bulk clear all completed (done) tasks
python3 -m todo_app.cli clear-done
```

---

## 🧪 Verification Plan & Smoke Test
To verify the bulletproof persistence layer:

1. Launch the server:
   ```bash
   python3 main.py
   ```
2. Open **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)** and add a high-priority task.
3. Terminate the server using `Ctrl + C`.
4. Relaunch the server:
   ```bash
   python3 main.py
   ```
5. Refresh your browser page. Your newly added todo is loaded exactly as it was, safely retrieved from `data/todos.db`!

---

## 📁 Repository Structure

```text
Persistent mini app/
│
├── main.py                 # Application launcher (starts Web Server)
├── README.md               # Extensive project documentation (this file)
├── ANSWERS.md              # Architectural assessment answers
│
├── todo_app/               # Main application package
│   ├── __init__.py         # Package initialization (defines metadata version)
│   ├── db.py               # SQLite schema, indices, queries, and escape helpers
│   ├── cli.py              # CLI argument subparsers and terminal action handler
│   └── web.py              # Custom BaseHTTPRequestHandler, routing, and CSS/HTML
│
└── data/                   # Git-ignored directory (created dynamically on first run)
    └── todos.db            # Active SQLite database file
```

---

## 🔒 Edge Case Defense: SQL LIKE Escaping
Standard search inputs often fail when users enter literal wildcard characters like `%` or `_`. In this project, a dedicated helper `_escape_like()` in `todo_app/db.py` escapes all special wildcards:

```python
def _escape_like(term: str) -> str:
    """Escape SQL LIKE wildcards so literal % and _ in user input match correctly."""
    return (
        term.replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
```
Combined with parameterized queries using `ESCAPE '\\'`, searches for string inputs like `"100% done"` or `"fix_bug"` function **perfectly and safely**, with zero SQL injection risk and zero pattern-matching bugs.
