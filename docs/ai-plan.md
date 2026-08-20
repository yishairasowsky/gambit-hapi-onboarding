# AI Plan — Chat-First NBA Trade Interface

**Proposed by:** Claude (Sonnet 4.6)  
**Date:** 2026-08-20  
**Status:** Approved by Yishai Rasowsky — 2026-08-20

---

## Stack

| Layer | Choice | Reason |
|-------|--------|--------|
| Backend | Python + FastAPI | Simple async server, easy to deploy on Render |
| LLM | Claude API (`claude-sonnet-4-6`) with tool use | Native tool-calling loop, no extra framework needed |
| Frontend | Single HTML file + vanilla JS | No build step, easy to iterate, serves from FastAPI |
| Deploy | Render (free tier) | Free, supports Python, always-on URL |

---

## File Layout

```
/
├── main.py              # FastAPI app — serves HTML + /chat endpoint
├── harness.py           # LLM harness — owns model calls, message history, tool loop
├── tools.py             # Tool definitions + execution (set_teams, add_player, etc.)
├── trade_state.py       # Trade state object (teams, players, current verdict)
├── bball_client.py      # HTTP client for bball-gm.com API
├── static/
│   └── index.html       # Chat UI + trade state mirror panel
├── requirements.txt
└── render.yaml          # Render deployment config
```

---

## Harness Architecture

`harness.py` is the single place all model calls go through:

```python
class TradeHarness:
    def __init__(self):
        self.history = []
        self.trade_state = TradeState()
        self.tool_trace = []        # tracks every tool call this turn
        self.client = anthropic.Anthropic()

    def run_turn(self, user_message):
        self.history.append({"role": "user", "content": user_message})
        self.tool_trace = []        # reset trace for this turn

        while True:
            response = self.client.messages.create(
                model="claude-sonnet-4-6",
                system=SYSTEM_PROMPT,
                messages=self.history,
                tools=TOOL_DEFINITIONS,
            )

            if response.stop_reason == "end_turn":
                return {
                    "reply": extract_text(response),
                    "trace": self.tool_trace,
                    "trade_state": self.trade_state.to_dict()
                }

            if response.stop_reason == "tool_use":
                tool_results = execute_tools(response, self.trade_state, self.tool_trace)
                self.history.append({"role": "assistant", "content": response.content})
                self.history.append({"role": "user", "content": tool_results})
```

---

## Session State

`POST /chat` is stateless HTTP but the harness is stateful. Solution: server holds a session dict keyed by `session_id`.

```python
sessions: dict[str, TradeHarness] = {}

@app.post("/chat")
def chat(body: ChatRequest):
    sid = body.session_id or str(uuid.uuid4())
    if sid not in sessions:
        sessions[sid] = TradeHarness()
    harness = sessions[sid]
    result = harness.run_turn(body.message)
    return {"session_id": sid, **result}
```

Frontend stores `session_id` on first response and sends it back with every subsequent message. This keeps history and trade state alive across turns.

---

## System Prompt

```
You are an NBA trade assistant. Your job is to help users build trades
using tools — never parse player names or team names yourself.

Rules:
- Always call set_teams first before adding players.
- Call add_player once per player being traded.
- Call request_verdict after the trade is fully assembled, or when the
  user asks for a verdict.
- If a player name is ambiguous or not found, ask the user to clarify
  before calling add_player again.
- Never return raw JSON to the user. Always summarize results in plain
  English, including salary numbers and violation reasons.
```

---

## Tool Definitions

```python
TOOL_DEFINITIONS = [
    {
        "name": "set_teams",
        "description": "Initialize the two teams in the trade. Call this first.",
        "input_schema": {
            "type": "object",
            "properties": {
                "team_a": {"type": "string", "description": "Team abbreviation, e.g. BOS"},
                "team_b": {"type": "string", "description": "Team abbreviation, e.g. CHI"}
            },
            "required": ["team_a", "team_b"]
        }
    },
    {
        "name": "add_player",
        "description": "Add a player to the trade by name. Fuzzy-matches against the roster.",
        "input_schema": {
            "type": "object",
            "properties": {
                "player_name": {"type": "string"},
                "from_team":   {"type": "string", "description": "Team sending this player"},
                "to_team":     {"type": "string", "description": "Team receiving this player"}
            },
            "required": ["player_name", "from_team", "to_team"]
        }
    },
    {
        "name": "request_verdict",
        "description": "Submit the current trade to bball-GM for CBA validation.",
        "input_schema": {"type": "object", "properties": {}}
    },
    {
        "name": "get_trade_state",
        "description": "Return the current trade state so the model can reason about it.",
        "input_schema": {"type": "object", "properties": {}}
    }
]
```

---

## Player Name Resolution

`add_player` fuzzy-matches against `GET /api/players`:
- Fetch all players once at startup, cache in memory
- Match by lowercase string containment (e.g. "huerter" → Kevin Huerter)
- Multiple matches → return list to model → model asks user to clarify
- No match → return error → model asks user to re-state the name

---

## Output Presentation (the harder design problem)

The task requires verdict, salary math, CBA citations, and violations to appear in chat naturally — not as JSON. Concrete format:

**Valid trade:**
```
Trade is valid.

Boston sends Amari Williams ($679K) → Chicago
Chicago sends Kevin Huerter via TPE ($18M) → Boston

Salary impact:
  BOS: $199.1M → $202.2M (Luxury Tax)
  CHI: $166.8M → $163.7M

Matching rule applied: Traded Player Exception (100% of outgoing)
```

**Invalid trade:**
```
Trade is invalid.

Boston does not satisfy salary matching requirements.
  Sending: $32M | Allowed to receive: up to $18M (first apron, 100% rule)
  Violation: receiving salary exceeds first-apron cap

Ask me to adjust the trade or explain the rule in more detail.
```

CBA citations (`appliedRules`) are shown as a one-line summary, not the full legal text. Full text available if user asks "show me the rule."

---

## User-Facing Traceability

Each chat response includes an inline trace below the verdict:

```
↳ set_teams(BOS, CHI)
↳ add_player(Amari Williams, BOS → CHI)
↳ add_player(Kevin Huerter, CHI → BOS)
↳ request_verdict() → VALID
```

This gives the user a visible trail of what changed each turn — satisfying the "trust and audit" requirement without exposing raw JSON.

---

## GUI Sync

After every `/chat` response, the frontend reads `trade_state` from the JSON and re-renders the right panel:
- Two team columns with player cards
- Salary totals per team
- Verdict badge (green VALID / red INVALID)
- Violation text if present

State always flows chat → state → GUI. GUI never writes to state.

---

## Risks

| Risk | Mitigation |
|------|-----------|
| bball-GM API blocks requests (CORS / rate limit) | Proxy all calls through FastAPI backend |
| Player name not found | Tool returns error → model asks user to clarify |
| Model calls `add_player` before `set_teams` | Tool checks state and returns "call set_teams first" |
| Render free tier sleeps after inactivity | Note in README; acceptable for demo |
| Session dict grows unbounded in production | Out of scope for MVP; noted as known gap |

---

## Deployment

1. Push to GitHub
2. Create Render web service pointing to repo
3. Set env var: `ANTHROPIC_API_KEY`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`

---

## Deferred Tools (per Human Plan)

The task brief lists `add_pick` and `route_pick` as example tools. Deliberately deferred — pick routing adds ownership/swap/Stepien rule complexity that would obscure the harness design in this MVP. They slot in alongside `add_player` with the same pattern in v2.

---

## Bonus Stretch Goal

One Playwright test on the happy path: open the deployed URL, type a valid trade, assert the verdict badge shows VALID and the trace shows all 4 tool calls. Attempted after core MVP is deployed.

---

## What I'm NOT deciding (human decides)

- Whether to add picks in v2
- Exact wording of chat responses (human steers during AI Execute)
- Whether to show CBA rule full text inline or on-demand
