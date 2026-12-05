# Todo App (FastAPI + MCP + CLI)

> Note: folder ka naam "Expense tracker" hai, lekin andar ka code Todo app hai.

## Files

| File | Role | MCP? |
|---|---|---|
| `mcp_server.py` | MCP server. FastAPI app ko `FastMCP.from_fastapi` se MCP tools mein convert karta hai (name: `MY TODO'S`) | **Haan, MCP entry point** |
| `main.py` | FastAPI REST API: routes, validation, error handling, CORS | Nahi (MCP isko import karta hai) |
| `server.py` | SQLite database layer (`todostore.db`). Naam "server" hai par koi server run nahi karta | Nahi |
| `todo.py` | Standalone terminal CLI, apna alag DB (`mytodos.db`) | Nahi |

## Flow

    MCP client -> mcp_server.py -> main.py -> server.py -> todostore.db
    Terminal   -> todo.py -> mytodos.db

## Testing / manual run

Inme koi automated test file nahi hai. `todo.py` haath se chala ke try karne wala script hai,
lekin woh `main.py` / `server.py` ko test **nahi** karta.

## Setup

    pip install fastapi uvicorn pydantic fastmcp

## Run

Is folder ke andar se:

    python mcp_server.py   # MCP server (stdio)
    python main.py         # REST API: http://127.0.0.1:8000 (docs: /docs)
    python todo.py         # CLI

## API routes

| Method | Route | Kaam |
|---|---|---|
| GET | `/` | Health check |
| POST | `/add-task` | Task add |
| GET | `/tasks` | List, search, filter, sort, pagination |
| GET | `/tasks/today` | Aaj ke pending tasks |
| GET | `/tasks/overdue` | Overdue tasks |
| GET | `/tasks/completed` | Completed tasks |
| GET | `/tasks/{task_id}` | Ek task |
| PUT | `/tasks/{task_id}` | Edit |
| PATCH | `/tasks/{task_id}/complete` | Complete |
| PATCH | `/tasks/{task_id}/reopen` | Reopen |
| DELETE | `/tasks/{task_id}` | Delete |
| GET | `/categories` | Category-wise count |
| GET | `/summary/weekly` | Weekly summary |

## Known issues

- `DB_PATH` relative hai, to DB us directory mein banega jahan se script start hui.
  MCP client se chalane par yeh alag folder ho sakta hai.
- `init_db()` FastAPI lifespan mein hai. MCP mode mein lifespan chal raha hai ya nahi,
  fresh database ke saath verify karo.
- `todo.py` galat ID par bhi success message dikhata hai.
