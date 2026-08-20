# NBA Trade Chat — CLAUDE.md

## What this is
A chat-first NBA trade interface built over the bball-GM.com validation API.
Users describe trades in natural language; an LLM harness translates them into
structured tool calls that validate against real CBA salary rules.

## Stack
- Backend: Python + Flask
- LLM: Claude API (claude-sonnet-4-6) with tool use
- Frontend: Single HTML file with vanilla JS + marked.js
- API: bball-gm.com/api (trades/validate, teams, players)
- Deploy: Render (free tier)

## Key files
- harness.py — all LLM calls go through here, owns message history and tool loop
- tools.py — tool definitions and execution (set_teams, add_player, request_verdict)
- trade_state.py — TradeState dataclass
- bball_client.py — bball-GM API client, player/team cache loaded at startup
- main.py — Flask server, session management
- static/index.html — chat UI + trade state mirror panel

## Rules Claude must follow
- Never scatter raw SDK calls — all model calls go through TradeHarness in harness.py
- Never commit .env — it is in .gitignore
- Never return raw JSON to the user — always summarize in plain English
- Tool trace must appear in every bot response
- Session state lives in the server-side `sessions` dict keyed by session_id

## Do not touch
- .env (API key lives here, never committed)
- The tool-calling loop structure in harness.py — it is intentional

## Branch
feature/chat-trade-interface → PR into main (own repo only)

## Design docs
- docs/human-plan.md — scope, goal, UX principles
- docs/ai-plan.md — harness architecture, tool schema
- docs/end-of-session.md — session handoff
- docs/qa-plan.md — QA checklist
