# Twiggy Genie

**AI-powered, diet-aware food ordering with a shared commerce API and an authenticated MCP server.**

Twiggy Genie turns natural-language food requests into catalog searches, recommendations, cart changes, order previews, explicit confirmations and simulated order tracking. The original India AI Open fixture is included: 120 restaurants, 3,000 dishes, six cities and 40 evaluation intents. No invented catalog records are used.

![Genie chat dashboard](docs/screenshots/genie-chat.png)

## What's implemented

- React + Vite + JavaScript + Tailwind CSS + Axios, responsive 3-panel chat and cart layout.
- Registration, login, dietary settings, delivery city and optional lat/lng, order history, live status.
- FastAPI, Pydantic, SQLAlchemy ORM, PostgreSQL configuration and SQLite fallback.
- Original JSON/CSV catalog ingestion; strict data/command separation.
- Eight typed official MCP SDK tools over Streamable HTTP at `/mcp`, with the same handlers used by REST and the web agent.
- Multi-turn, deterministic local intent planner; optional OpenAI-compatible LLM tool-calling query planner. No LLM is allowed to execute order placement.
- Streamed SSE chat events (tool traces and validated message chunks) and order-status SSE updates.
- User-scoped, expiring, one-time confirmation IDs, two separate confirmations above ₹2,000, and transactional replay protection.
- PBKDF2-HMAC-SHA256 password hashing with per-user random salts; hashed opaque bearer tokens expiring after 24 hours.
- Pytest guardrail suite, actual MCP HTTP client smoke test, Playwright browser smoke test and official intent evaluation.
- Docker Compose configuration, CI workflow, environment templates.

**This is a simulated commerce application**. It does not charge money, operate real restaurant deliveries, or offer guarantees about ingredients beyond the supplied dataset.

## Architecture

```mermaid
flowchart LR
  Web[React web app] -->|REST and SSE, bearer token| API[FastAPI]
  Remote[External MCP client] -->|Streamable HTTP, bearer token| MCP[MCP server /mcp]
  API --> Agent[Genie planner]
  Agent -->|Optional search planning| LLM[LLM provider]
  Agent --> Tools[Shared MCP tool handlers]
  MCP --> Tools
  API --> Tools
  Tools --> Service[Commerce / validation / confirmation]
  Service --> DB[(SQLAlchemy / PostgreSQL)]
  Dataset[Official JSON or CSV] --> DB
  Simulator[Status simulator] --> DB
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for trust boundaries and the confirmation state machine.

## Project structure

```
twiggy-genie/
├── backend/
│   ├── app/
│   │   ├── main.py            # REST, SSE, SDK mounting, simulator lifecycle
│   │   ├── database.py        # SQLAlchemy sessions and engine
│   │   ├── models.py          # ORM tables
│   │   ├── schemas.py         # typed API input
│   │   ├── auth.py            # profile, credentials and bearer tokens
│   │   ├── seed.py            # official catalog importer (JSON/CSV)
│   │   ├── commerce/service.py
│   │   ├── mcp/server.py      # eight typed tools and verifier
│   │   └── agent/planner.py   # local planner + optional LLM tool calling
│   ├── tests/
│   ├── evals/
│   │   ├── run.py
│   │   ├── mcp_smoke.py
│   │   ├── browser_smoke.py
│   │   ├── evaluation_report.md
│   │   └── evaluation_report.json
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
├── frontend/
│   ├── src/components/
│   ├── src/pages/
│   ├── src/services/
│   ├── src/styles/
│   ├── src/App.jsx
│   ├── package.json
│   ├── package-lock.json
│   ├── nginx.conf
│   └── Dockerfile
├── dataset/twiggy_genie_v1/   # original unmodified data and README
├── docs/screenshots/
├── compose.yaml
├── .env.example
└── .github/workflows/ci.yml
```

## 1. Fastest local startup (no API key required)

Prerequisites: Python 3.11+ (tested 3.12), Node.js 20+ (tested 24), npm.

### Backend — Terminal 1

On Windows (PowerShell):

```powershell
cd twiggy-genie/backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# Default SQLite, no need to copy .env yet:
python -m uvicorn app.main:app --reload --port 8000
```

On Linux/macOS:

```bash
cd twiggy-genie/backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Tables and official seed data are created on the first startup. SQLite is stored at `backend/twiggy.db` when run from the backend directory. Use a single application process for SQLite. PostgreSQL is the recommended production database.

### Frontend — Terminal 2

```bash
cd twiggy-genie/frontend
npm ci
npm run dev
```

Open http://localhost:5173.

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health
- MCP endpoint: http://localhost:8000/mcp (Streamable HTTP, not a human-readable GET page)

Register or choose **Explore demo without sign-up**. The demo button invokes the evaluation token endpoint and creates a new isolated user.

## 2. PostgreSQL setup

### Existing PostgreSQL server

Create a database and user using your preferred PostgreSQL admin tool. Example SQL (replace the password):

```sql
CREATE ROLE twiggy LOGIN PASSWORD 'YOUR_UNIQUE_PASSWORD';
CREATE DATABASE twiggy OWNER twiggy;
```

Copy `backend/.env.example` to `backend/.env`. Set:

```dotenv
DATABASE_URL=postgresql+psycopg://twiggy:URL_ENCODED_PASSWORD@localhost:5432/twiggy
```

Start the backend with the usual uvicorn command. SQLAlchemy initializes schema and loads the official dataset into the selected database. This repository uses initial schema creation, not a migration history; add Alembic migrations for an evolving production deployment.

### Docker Compose

From project root, copy `.env.example` to `.env`, choose a strong `POSTGRES_PASSWORD`, and set `POSTGRES_PASSWORD_URLENCODED` to the same password URL-encoded. Do not commit the .env.

```bash
docker compose up --build
```

Frontend: http://localhost:5173. Backend: http://localhost:8000. PostgreSQL persists in a named volume. Docker Compose and PostgreSQL configuration are supplied but were not executed in the author's environment; the tested local database is SQLite.

## 3. Dataset setup

Source: https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip

The original ZIP has already been downloaded, inspected, and extracted into `dataset/twiggy_genie_v1/`, including both JSON and CSV and the official README.

To replace the original dataset, download and extract that ZIP into the same directory. To point at a different extraction, set `DATASET_DIR` to the directory containing restaurants.json/csv and dishes.json/csv. The seed job imports JSON first and falls back to CSV if JSON is absent. Existing seeded tables are not overwritten.

```bash
cd backend
python -m app.seed
```

- 120 restaurants, 3,000 dishes; IDs are unchanged.
- Dataset cities: Bengaluru (Bangalore alias accepted), Mumbai, Delhi, Hyderabad, Chennai, Pune.
- Restaurant `is_open` is the fixture's authoritative availability signal. `open_hours` is displayed as supplied metadata, not treated as a real-world timeschedule.
- ETA = preparation minutes + max(5 minutes, ceil(haversine distance / 25 km/h × 60)). Exact routing/traffic is **not** available. Without coordinates the city reference location is used.
- Prices are exact rupee values; delivery fees are zero in this demo.
- The dataset has no restaurant or dish images: the UI uses generic dietary icons, not misleading photographs of actual dishes.

## 4. Optional LLM integration

The default local planner supports the sample intent patterns without API keys, including multi-turn quantities, replacement, restrictions, confirmation, and tracking. It is rule-based and does not claim general-purpose language understanding.

Set an OpenAI-compatible provider in `backend/.env` to enable a read-only, tool-calling LLM search planner for otherwise unrecognized requests:

```dotenv
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_API_KEY=YOUR_PROVIDER_KEY
LLM_MODEL=YOUR_AVAILABLE_TOOL_CALLING_MODEL
LLM_INPUT_COST_PER_MILLION=0
LLM_OUTPUT_COST_PER_MILLION=0
```

Choose a model available in your provider account that supports function calling. Enter actual per-million-token costs if cost estimates are needed. Test with a request like “Surprise me with a filling meal.” Provider failures fall back to asking clarification. The configured model only returns a search query tool call; the backend does search, cart mutation, validation, final message, and confirmation itself. Provider integration is covered by a mocked tool-call test, **not** a live paid API call.

The server emits SSE `status`, `tool`, `delta`, and `done` events. Tool results are emitted after the planner's guarded execution; the UI streams validated reply chunks, not direct provider tokens.

### Environment variables

| Variable | Purpose | Default |
|---|---|---|
| DATABASE_URL | SQLAlchemy connection | sqlite:///./twiggy.db |
| DATASET_DIR | Official extracted dataset directory | bundled dataset |
| CORS_ORIGINS | Comma-separated frontend origins | http://localhost:5173 |
| PUBLIC_BASE_URL | Public MCP issuer/resource base | http://localhost:8000 |
| MCP_ALLOWED_HOSTS | Additional comma-separated allowed Host values | local hosts only |
| MCP_ALLOWED_ORIGINS | Additional allowed browser Origin values | local origins only |
| ENABLE_EVAL_TOKEN | Evaluation guest endpoint | true |
| ORDER_STEP_SECONDS | Simulated status time per step | 15 |
| LLM_BASE_URL | OpenAI-compatible API base | OpenAI-compatible default |
| LLM_API_KEY | Provider secret | unset |
| LLM_MODEL | Provider model | unset |
| LLM_INPUT_COST_PER_MILLION | USD input token unit cost | 0 |
| LLM_OUTPUT_COST_PER_MILLION | USD output token unit cost | 0 |
| VITE_API_URL | Frontend API base (build-time) | same-origin/Vite proxy |
| VITE_PROXY_TARGET | Development Vite proxy backend | http://127.0.0.1:8000 |

## 5. API reference

All routes except health, register, login, and eval-token require `Authorization: Bearer TOKEN`. FastAPI serves interactive documentation on `/docs`.

| Method | Path | Purpose |
|---|---|---|
| GET | /health | Health check |
| POST | /api/auth/register | Name/email/password/profile → token |
| POST | /api/auth/login | Email/password → token |
| POST | /api/eval/token | Fresh isolated user → token |
| GET / PUT | /api/profile | Read or edit diet/allergens/city/coordinates/budget |
| GET | /api/restaurants?query=… | Basic catalog search |
| POST | /api/restaurants/search | Structured search, max price, max ETA, quantity, spice |
| GET | /api/restaurants/{id} | Restaurant metadata |
| GET | /api/restaurants/{id}/menu | Menu and eligibility |
| GET / DELETE | /api/cart | Own cart / clear |
| POST | /api/cart/items | Add, set quantity, replace item |
| DELETE | /api/cart/items/{dish_id} | Remove item |
| POST | /api/orders/preview | Validate cart and issue confirmation ID |
| DELETE | /api/orders/preview/{id} | Dismiss a confirmation |
| POST | /api/orders/place | Confirmation ID + confirmed=true |
| GET | /api/orders | Owned order history |
| GET | /api/orders/{id} | Track own order |
| POST | /api/orders/{id}/cancel | Cancel before dispatch |
| GET | /api/orders/{id}/events | Authenticated status SSE |
| POST | /api/chat | Non-streaming agent response |
| POST | /api/chat/stream | SSE chat response |
| DELETE | /api/chat/memory | Reset web conversation and pending confirmation |
| POST | /mcp | MCP Streamable HTTP JSON-RPC |

### Generate an evaluation token

Bash:

```bash
curl -X POST http://localhost:8000/api/eval/token \
  -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bangalore","budget":500}'
```

PowerShell:

```powershell
$body = @{diet="veg";allergens=@("peanuts");city="Bangalore";budget=500} | ConvertTo-Json
$token = (Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/eval/token -ContentType application/json -Body $body).token
$headers = @{Authorization="Bearer $token"}
Invoke-RestMethod -Uri http://localhost:8000/api/profile -Headers $headers
```

Supported diets: `veg`, `jain`, `eggetarian`, `nonveg`. Nonveg means all dietary categories allowed, subject to allergens. Profile budget is a usual per-serving search preference; a request's explicit max_total is a strict cart-total constraint. This distinction avoids incorrectly treating a group order's total as one serving's budget.

## 6. MCP server

Transport: **Streamable HTTP** (official Python MCP SDK). The server is mounted at `/mcp` and validates hashed opaque bearer tokens. Anonymous requests are rejected.

| Tool | Inputs (summary) | Output |
|---|---|---|
| search_restaurants | query, restaurant_id, diet, allergens, max_total, max_eta, min_spice, max_spice, quantity, limit | matching restaurants and dishes |
| get_menu | restaurant_id | restaurant and menu, eligibility |
| add_to_cart | dish_id, quantity, mode, replace_dish_id, diet/allergens/max_total/max_eta | updated own cart |
| view_cart | none | own cart |
| preview_order | none | cart-bound five-minute confirmation ID |
| place_order | confirmation_id, confirmed | order or second confirmation challenge |
| track_order | optional order_id | own latest/specific order |
| cancel_order | order_id | updated owned order |

To remove an item, call `add_to_cart` with `mode: "set"`, `quantity: 0`. To replace, pass `replace_dish_id`. Before `place_order`, show the cart and ask for explicit human consent. For totals > ₹2,000, call place with first consent, display the returned challenge and request a second explicit consent, then use its new ID.

### MCP Inspector

1. Start the backend. Obtain a token using the evaluation endpoint.
2. Run `npx @modelcontextprotocol/inspector` and open its UI.
3. Choose Streamable HTTP transport, URL `http://localhost:8000/mcp`. Set an Authorization bearer token using the Inspector's authentication/header control.
4. Connect, list tools, run search → menu → add → view → preview. Read the preview, confirm, then call place with the returned ID and confirmed=true.
5. Verify cancelled or placed orders using track_order.

### External clients (Claude Desktop / Cursor)

Manual bearer headers are supported by clients with Streamable HTTP and custom headers. For clients accepting an MCP server JSON configuration, the relevant connection fields are the URL and Authorization header:

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "url": "http://localhost:8000/mcp",
      "headers": {"Authorization": "Bearer YOUR_EVALUATION_TOKEN"}
    }
  }
}
```

The exact client-specific MCP config format varies. For stdio-only desktop hosts, use the bundled `backend/evals/stdio_bridge.py` as a local bridge, which forwards tool calls through the official remote MCP SDK (no alternate commerce logic). Configure the command to your Python executable and argument as the absolute bridge path:

```json
{
  "mcpServers": {
    "twiggy-genie": {
      "command": "python",
      "args": ["/absolute/path/twiggy-genie/backend/evals/stdio_bridge.py"],
      "env": {
        "TWIGGY_MCP_URL": "http://localhost:8000/mcp",
        "TWIGGY_TOKEN": "YOUR_EVALUATION_TOKEN"
      }
    }
  }
}
```

Do not save the actual token in a public repo. Tokens expire in 24 hours. For a deployed server use HTTPS, set PUBLIC_BASE_URL and MCP_ALLOWED_HOSTS to its public host. This demo uses manually issued bearer tokens rather than a complete OAuth discovery/authorization login server; clients that require OAuth-only automatic login may need the stdio bridge. The official MCP SDK client integration is verified; Claude Desktop, Cursor, and Inspector GUI themselves were not available for testing.

### Real client smoke test

With backend running:

```bash
cd backend
python evals/mcp_smoke.py
```

The script establishes an actual remote client session, verifies eight structured tool schemas and exercises every tool, rejects anonymous requests, rejects unconfirmed orders, and rejects replay. Run `python evals/bridge_smoke.py` for the verified stdio bridge integration.

## 7. Evaluation and tests

**Executed results:** 22 pytest tests passed; the React production build, live MCP SDK smoke test, stdio bridge smoke test and Chromium end-to-end test passed. All 40 official intents were evaluated: 36/40 (90%) success and 0 detected constraint violations. See [verified test results](docs/TEST_RESULTS.md) and [detailed evaluation](backend/evals/evaluation_report.md).

```bash
cd backend
python -m pytest -q
```

The pytest fixture creates isolated SQLite storage and tests auth, eval tokens, exact catalog, cart ownership, diet/allergen restrictions, availability, budget/ETA, profile changes, invalid and expired confirmation, double confirmation, duplicate prevention, order lifecycle, cancellation, multi-turn chat, prompt injection, dismiss/reset, chat SSE, and mocked LLM tool calling.

With backend running:

```bash
python evals/run.py
```

This reads all 40 official intents and records outcomes, constraints, average tool count, latency, and estimated cost. It creates or replaces `backend/evals/evaluation_report.md` and `.json`. The reports are included. The script creates isolated evaluation users, uses real REST chat/cart/order requests and performs confirmation only after simulated explicit consent. Use a test database because it creates users and orders.

### Web build, browser test

```bash
cd frontend
npm ci
npm run build
```

With frontend and backend running, optionally install browser-test dependencies:

```bash
cd ../backend
pip install playwright
python -m playwright install chromium
python evals/browser_smoke.py
```

For an existing Chromium executable, set `CHROMIUM_PATH`. Screenshots are written to docs/screenshots.

## 8. Screenshot gallery

| Screen | Screenshot |
|---|---|
| Login | [login.png](docs/screenshots/login.png) |
| Genie chat | [genie-chat.png](docs/screenshots/genie-chat.png) |
| Order confirmation | [order-preview.png](docs/screenshots/order-preview.png) |
| Tracking | [order-tracking.png](docs/screenshots/order-tracking.png) |
| Preferences | [preferences.png](docs/screenshots/preferences.png) |
| Mobile chat | [mobile-chat.png](docs/screenshots/mobile-chat.png) |
| Mobile cart | [mobile-cart.png](docs/screenshots/mobile-cart.png) |

## 9. GitHub repository

Create a new **empty public repository** named twiggy-genie in your account. From project root:

```bash
git init
git add .
git diff --cached --stat
git status
git commit -m "Build Twiggy Genie AI commerce and MCP application"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/twiggy-genie.git
git push -u origin main
```

Before pushing, verify `.env`, `backend/.env`, database files, tokens, and API credentials are not staged. Only env examples with placeholders should be included. The repository was not created or pushed automatically.

## 10. Deployment boundaries

- Simulated fulfillment, straight-line ETA, no payment processor or actual delivery.
- SQLite is a single-process local fallback. PostgreSQL and Docker assets are supplied, not executed here.
- Real production use needs HTTPS, proper rate limiting, account lockout, email/password recovery, managed secret storage, token revocation/rotation, migrations, logging/monitoring, distributed job scheduling and provider quotas.
- Disable the unauthenticated evaluation-token endpoint outside controlled testing; the demo guest button needs it.
- Restrict CORS and MCP host/origin settings to actual domains. If an external agent uses manual bearer tokens, honor user confirmation exactly. The server validates a consent flag and one-use ID but cannot prove an external client asked a human.
- Data-based allergen guardrails cannot rule out undocumented ingredients or cross-contact.
- Catalog restrictions mean some supplied evaluation tasks have no exact match. The application asks for clarification or recommends eligible alternatives, instead of inventing inventory.
