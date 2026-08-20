# Human Plan — Chat-First NBA Trade Interface

**Author:** Yishai Rasowsky  
**Date:** 2026-08-20

---

## Goal

The interesting problem here isn't basketball — it's the translation layer. How do you take something vague a human says and turn it into precise structured API calls? That's what I'm building: a chat-first interface where natural language becomes trade state through a clean tool-calling harness, and the verdict from bball-GM's API comes back in plain English — not raw JSON.

---

## What felt clunky about the GUI (from real use)

Observed after building 3 trades on bball-GM:

- **Verdict reason is buried.** Valid/invalid is clear in big text, but the reason why is tiny print most users won't read. In chat, the reason must be prominent — not an afterthought.
- **CBA rule tags are invisible.** The legal citations are so small they go unnoticed. In chat, if a rule matters, say it in plain English — don't hide it behind a tag.
- **"Keep Trade" is unclear.** After a valid verdict, the next action isn't obvious. In chat, the bot should tell the user what they can do next.
- **Multi-player trades feel the same as single-player.** The screen doesn't help you understand which player combination is causing a problem. In chat, the bot should be able to say "the issue is White at $30.3M — Chicago can only absorb $X under current rules."
- **Scrolling to find players by salary is tedious.** You have to scroll through the whole roster to find someone in a certain salary range. In chat you should be able to say "give me someone from Boston around $10M."

---

## MVP Scope

### In scope
- 2-team trades, players only
- Real bball-GM API for validation (`POST /api/trades/validate`)
- Verdict shown in both chat and GUI panel
- GUI mirrors chat state live — chat is primary, GUI is the mirror
- Agentic tool-calling loop: `set_teams` → `add_player` → `request_verdict`

### Explicitly out of scope (deferred)
- Draft picks
- 3- and 4-team trades
- Sign-and-trade
- Salary overrides
- Trade exceptions (TPEs)
- User auth or session persistence

---

## Acceptance Criteria

1. User types a trade in natural language
2. Harness calls `set_teams`, `add_player` for each player, then `request_verdict`
3. GUI panel updates live showing both teams and their players
4. Verdict appears in chat as a readable sentence — not raw JSON
5. Invalid trades show the violation reason in chat, not silent failure
6. Tool-calling loop is visible in code — not hardcoded parsing, not a single JSON-returning prompt

---

## Harness & Tools Design

```
User message
  → LLM chooses tool(s) to call
  → Harness executes tool against trade state
  → Tool result returned to LLM
  → LLM continues (next tool or final response)
  → Repeat until turn resolves
```

| Tool | What it does |
|------|-------------|
| `set_teams(team_a, team_b)` | Initialize both sides of the trade |
| `add_player(player_name, from_team, to_team)` | Look up player ID, add to trade state |
| `request_verdict()` | POST current state to bball-GM `/api/trades/validate` |
| `get_trade_state()` | Return current trade state for the model to reason about |

The harness owns: system prompt, message history, trade state, and all model API calls.

---

## Layout

Chat panel on the right (or separate window). Trade state mirror visible alongside. Two layout options may be offered but the right-panel default is preferred.

---

## Explainability & Traceability

- Tool calls and results logged to console
- Verdict summary and per-team salary change shown in plain English
- Invalid trades surface the `violations` text, not just "invalid"
- User can ask "why is this illegal?" — model explains using `appliedRules` from last verdict

---

## Interaction Model Example

```
User: "Trade Amari Williams from Boston to Chicago for Kevin Huerter"
Bot:  [calls set_teams("BOS", "CHI")]
      [calls add_player("Amari Williams", "BOS", "CHI")]
      [calls add_player("Kevin Huerter", "CHI", "BOS")]
      [calls request_verdict()]
      "Trade is valid. Boston sends Amari Williams ($679K) and receives Kevin Huerter 
       via TPE ($18M). Boston moves to $202.2M (Luxury Tax). Chicago satisfies 
       matching under the Traded Player Exception."
GUI:  Updates live to show both teams with selected players
```

---

## Stack

- **Backend:** Python (FastAPI)
- **Frontend:** HTML/JS chat panel + trade state mirror
- **LLM:** Claude API (tool use)
- **Deploy:** Render (free tier)

---

## What I Chose Not to Build (and Why)

| Deferred | Reason |
|----------|--------|
| Draft picks | Adds pick-routing complexity that obscures the harness design |
| 3+ team trades | Doubles state complexity for no additional harness insight |
| Sign-and-trade | Edge case, not core to the interaction model |
| Full CBA explainer | Out of scope per task brief — bball-GM API handles legality |

---

## Why I Am the Right Person to Plan This

I'm not a basketball expert — and that's actually the point. The user this interface is built for isn't either. They want to describe a trade in plain English and get a clear answer back. My instinct as someone outside the domain is to ask: what does a non-expert need to see to trust the result? That framing shaped every scope decision here: plain English verdicts, visible trace of what changed, errors that explain themselves. An expert might have built a richer CBA UI. I built for legibility.

---

## UX Principles

- Chat is primary. The GUI never accepts input — it only reflects state.
- Errors are never silent. Invalid trades show why, not just that they failed.
- The user can always see what changed. Every turn produces a trace.

---

## What Actually Interests Me Here

What interests me is the architecture problem — designing a clean boundary between what the LLM reasons about and what my code executes. That separation feels important and reusable well beyond basketball.

---

## QA

A manual QA checklist covering the happy path and invalid-trade handling will be documented in `docs/qa-plan.md`.
