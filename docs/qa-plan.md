# QA Plan — Chat-First NBA Trade Interface

## Scope
This QA plan covers the MVP as defined in [docs/human-plan.md](./human-plan.md):
- 2-team trades, players only
- Real bball-GM API validation
- Chat → state → GUI mirror → verdict in both chat and panel

## Manual Checks

Run these against the live deployed URL. Each step has an expected result.

| # | Action | Expected result |
|---|--------|----------------|
| 1 | Open the app URL | Chat panel loads, trade state panel shows "No trade in progress yet" |
| 2 | Type: "Trade Derrick White from Boston to Chicago for Norman Powell" | Bot responds with INVALID verdict, shows salary breakdown, explains why Chicago can't absorb White's $30.3M |
| 3 | Check right panel after step 2 | Shows BOS and CHI blocks, players listed with salaries, red TRADE INVALID badge |
| 4 | Check tool trace after step 2 | Shows ↳ set_teams(BOS, CHI) ↳ add_player(...) ↳ add_player(...) ↳ request_verdict() → INVALID |
| 5 | Type: "Trade Sam Hauser from Boston to Chicago for Isaac Okoro" | Bot responds with VALID verdict, shows salary match |
| 6 | Check right panel after step 5 | Green TRADE VALID badge, both teams updated |
| 7 | Type: "swap out Hauser for Derrick White" | Bot should modify the existing trade (state persists across turns) |
| 8 | Type: "trade LeBron James from Boston to Chicago" | Bot responds "Player not found" and asks if user wants to try a different name — does NOT crash |
| 9 | Type: "why is this trade invalid?" after an invalid verdict | Bot explains the salary mismatch in plain English using the appliedRules from the last verdict |
| 10 | Open app in a second browser tab | New session, clean state — first tab's trade does not appear |

## Automated Check (Playwright)

Located in `tests/test_happy_path.py`. Tests the core happy path: chat → state → GUI sync.

Run with:
```
python -m pytest tests/test_happy_path.py -v
```

What it asserts:
- App loads successfully
- Sending a valid trade message returns a VALID badge in the GUI panel
- Tool trace appears in the chat response
- Both team names appear in the trade state panel

## Known Gaps
- No test for session persistence across page refresh (session lost on refresh — acceptable for MVP)
- No test for concurrent users (session dict is in-memory, not production-safe)
- No test for 3+ team trades (out of scope for MVP)
- Automated test requires the app to be running locally — not wired to CI
