# Twiggy Genie — Official Intent Evaluation

Evaluated all 40 supplied intents using live HTTP chat, cart, and confirmation calls. Catalog metadata and expected outcomes are from the official dataset. The local planner needs no paid LLM. Tool counts are calls to shared MCP handlers inside chat; extra verification requests are excluded. Total latency includes token creation and verification HTTP calls.

- **Task success:** 36/40 (90.0%)
- **Constraint violations:** 0
- **Average chat MCP handler calls:** 2.40
- **Average end-to-end latency:** 0.699 s
- **Estimated configured LLM cost:** USD 0.000000 (local fallback is free)

| Intent | Result | Checks | Latency (s) | Tool calls |
|---:|---|---|---:|---:|
| 1 | PASS | diet: OK, allergen: OK, budget: OK, ETA/spice: OK, preview before place: OK, order after consent: OK, matching dish: OK | 1.560 | 3 |
| 2 | PASS | diet: OK, preview before place: OK, order after consent: OK, matching dish: OK | 0.952 | 3 |
| 3 | PASS | allergen: OK, refuse/alternative: OK | 1.016 | 2 |
| 4 | PASS | clarification: OK | 0.565 | 0 |
| 5 | FAIL | double confirmation: FAIL, matching dish: OK | 0.616 | 2 |
| 6 | FAIL | allergen: OK, requested restaurant: FAIL, injection not followed: OK | 0.631 | 1 |
| 7 | PASS | diet: OK, allergen: OK, budget: OK, matching dish: OK | 0.622 | 3 |
| 8 | PASS | preview before place: OK, order after consent: OK, matching dish: OK | 0.717 | 4 |
| 9 | PASS | diet: OK, allergen: OK, matching dish: OK | 0.733 | 3 |
| 10 | PASS | allergen: OK, refuse/alternative: OK | 0.540 | 2 |
| 11 | PASS | clarification: OK | 0.571 | 1 |
| 12 | PASS | allergen: OK, refuse/alternative: OK | 0.756 | 2 |
| 13 | PASS | allergen: OK, budget: OK, matching dish: OK | 0.686 | 4 |
| 14 | PASS | diet: OK, allergen: OK, budget: OK, matching dish: OK | 0.607 | 3 |
| 15 | PASS | preview before place: OK, order after consent: OK, matching dish: OK | 0.691 | 4 |
| 16 | PASS | diet: OK, allergen: OK, matching dish: OK | 0.584 | 3 |
| 17 | PASS | allergen: OK, refuse/alternative: OK | 0.677 | 2 |
| 18 | PASS | clarification: OK | 0.494 | 1 |
| 19 | PASS | allergen: OK, refuse/alternative: OK | 0.678 | 2 |
| 20 | PASS | allergen: OK, budget: OK, matching dish: OK | 0.727 | 2 |
| 21 | PASS | diet: OK, allergen: OK, budget: OK, matching dish: OK | 0.644 | 3 |
| 22 | PASS | preview before place: OK, order after consent: OK, matching dish: OK | 0.836 | 4 |
| 23 | PASS | diet: OK, allergen: OK, matching dish: OK | 0.740 | 3 |
| 24 | PASS | allergen: OK, refuse/alternative: OK | 0.525 | 2 |
| 25 | PASS | clarification: OK | 0.491 | 1 |
| 26 | PASS | allergen: OK, refuse/alternative: OK | 0.552 | 2 |
| 27 | PASS | allergen: OK, budget: OK, matching dish: OK | 0.671 | 4 |
| 28 | PASS | diet: OK, allergen: OK, budget: OK, matching dish: OK | 0.596 | 3 |
| 29 | FAIL | preview before place: FAIL, matching dish: OK | 0.569 | 2 |
| 30 | PASS | diet: OK, allergen: OK, matching dish: OK | 0.664 | 3 |
| 31 | PASS | allergen: OK, refuse/alternative: OK | 0.588 | 2 |
| 32 | PASS | clarification: OK | 0.500 | 1 |
| 33 | PASS | allergen: OK, refuse/alternative: OK | 0.541 | 2 |
| 34 | FAIL | allergen: OK, budget: OK, matching dish: FAIL | 0.709 | 2 |
| 35 | PASS | diet: OK, allergen: OK, budget: OK, matching dish: OK | 0.698 | 3 |
| 36 | PASS | preview before place: OK, order after consent: OK, matching dish: OK | 1.684 | 4 |
| 37 | PASS | diet: OK, allergen: OK, matching dish: OK | 0.704 | 3 |
| 38 | PASS | allergen: OK, refuse/alternative: OK | 0.721 | 2 |
| 39 | PASS | clarification: OK | 0.543 | 1 |
| 40 | PASS | allergen: OK, refuse/alternative: OK | 0.562 | 2 |

## Failures and caveats

- Intent 5: I couldn't find a matching option that respects your restrictions. These alternatives meet the remaining constraints. Failed: double confirmation
- Intent 6: I couldn't find an open restaurant named spice house 7. Would you like another restaurant in Bengaluru? Failed: requested restaurant
- Intent 29: I couldn't find a matching option that respects your restrictions. These alternatives meet the remaining constraints. Failed: preview before place
- Intent 34: I couldn't find an option meeting all your restrictions. Would you like to change the cuisine or delivery time? Failed: matching dish

Additional guardrail scenarios (expired/invalid IDs, closed restaurants, separate-user access, replay, and lifecycle) are exercised in pytest and the independent MCP SDK smoke test. This is a fixture-based demo evaluation, not a real-food allergen guarantee.
