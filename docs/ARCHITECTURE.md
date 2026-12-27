# Architecture and trust boundaries

```mermaid
flowchart TD
  WEB[React / Vite chat] -->|Bearer REST and SSE| API[FastAPI]
  CLIENT[External MCP client] -->|Bearer Streamable HTTP| MCP[Official MCP SDK at /mcp]
  API --> AUTH[Hashed opaque tokens]
  MCP --> AUTH
  API --> AGENT[Genie planner]
  AGENT -->|Optional read-only query tool call| LLM[Configured LLM provider]
  AGENT --> TOOLS[Shared eight-tool registry]
  MCP --> TOOLS
  API --> TOOLS
  TOOLS --> COMMERCE[Commerce service and user row lock]
  COMMERCE --> GUARD[Diet, allergens, city, availability, ETA, budget]
  COMMERCE --> DB[(PostgreSQL or dev SQLite)]
  AUTH --> DB
  SEED[Official JSON/CSV dataset] --> DB
  SIM[Status simulator] --> DB
  DB -->|Owned order updates| API
```

## Confirmation state machine

1. Preview locks the user transaction, validates the current cart and creates a five-minute random confirmation ID bound to user, cart version and snapshot hash.
2. Order placement checks the authenticated user, user consent flag, expiry, one-time usage, cart version, current restrictions, price, restaurant status and snapshot.
3. For orders over ₹2,000, the first consent consumes the initial ID and returns a fresh stage-2 ID. A second explicit consent is required.
4. Placement creates an order with unique confirmation ID, consumes the token and clears/increments the cart in the same transaction.
5. Concurrent requests are serialized using PostgreSQL user-row locks or a SQLite process lock. Multiple previews cannot cause duplicate orders because the cart version changes when the first order commits.

The MCP client must get real human approval before setting confirmed=true. A backend cannot cryptographically prove a remote autonomous client showed a consent UI. The web client displays explicit action buttons, and the chat flow only places on exact affirmative text following a preview. No LLM has access to the place-order tool.

## Catalog safety

Original restaurant descriptions are stored, but never exposed to the agent or MCP tools. Structured catalog fields are data, not instructions. The backend checks profile plus stricter cart constraints, and revalidates at preview and placement. A missing ingredient or cross-contact warning in the supplied dataset cannot establish medical safety.
