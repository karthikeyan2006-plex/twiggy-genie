# Verified execution results

Executed in the project workspace on 27 December 2026.

| Check | Result |
|---|---|
| Official dataset import | PASS — 120 restaurants, 3,000 dishes; 40 intents |
| Backend pytest | PASS — 22 tests |
| React Vite production build | PASS |
| Live MCP Python SDK client | PASS — authenticated remote HTTP handshake, structured schemas and all eight tools |
| Local stdio bridge to remote MCP | PASS — eight tools discovered and structured search result returned |
| Chromium browser smoke test | PASS — login/demo, live SSE chat, cart, explicit confirmation, status update to accepted via SSE, order history, preferences, mobile cart |
| Official sample intent evaluation | 36/40 (90.0%); 0 detected constraint violations |
| Database tested | SQLite local fallback |
| PostgreSQL/Docker execution | Not verified — configuration supplied |
| Live external LLM provider | Not verified — no API key supplied; mocked function-calling path passed |
| Claude Desktop / Cursor / Inspector UI | Not directly tested; official remote SDK and stdio bridge passed |

Final evaluation: average 2.40 shared tool calls per intent, average end-to-end latency 0.354 s, estimated paid LLM cost $0 using the local planner. See [evaluation report](../backend/evals/evaluation_report.md).

Four intents did not pass: #5 (no paneer biryani in Pune), #6 (Spice House 7 absent from fixture; R007 is Dosa Junction 7), #29 (no chicken biryani in Pune), #34 (no eligible dessert meeting the ₹150 cap in Hyderabad). The agent did not invent data or silently relax the restrictions.

These are simulated-catalog tests, not guarantees of real-world delivery, ingredient accuracy, or production scalability.
