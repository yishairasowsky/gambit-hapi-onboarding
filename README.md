# NBA Trade Chat

A chat-first interface over the [bball-GM.com](https://bball-gm.com) NBA trade machine. Describe a trade in natural language — the app validates it against real CBA rules and shows the verdict in both chat and a live GUI mirror.

**Live demo:** https://gambit-hapi-onboarding-t6sp.onrender.com

---

## What it does

Instead of clicking through a GUI to build a trade, you just type:

> "Trade Derrick White from Boston to Chicago for Norman Powell"

The app:
1. Parses your intent through an **LLM tool-calling harness**
2. Calls `set_teams`, `add_player`, and `request_verdict` as structured tools
3. Hits the real bball-GM validation API
4. Returns the verdict in plain English with salary math and violation reasons
5. Updates the trade state panel live

---

## Architecture

```
User message
  → TradeHarness (harness.py)
      → Claude API with tool definitions
      → model calls set_teams / add_player / request_verdict
      → tools.py executes each call against TradeState
      → bball_client.py hits bball-gm.com/api/trades/validate
  → structured reply + tool trace returned to frontend
  → static/index.html updates chat + right panel
```

**Key files:**

| File | Purpose |
|------|---------|
| `harness.py` | LLM harness — owns all model calls, message history, tool loop |
| `tools.py` | Tool definitions + execution logic |
| `trade_state.py` | Trade state dataclass |
| `bball_client.py` | bball-GM API client (teams, players, validation) |
| `main.py` | Flask server, session management |
| `static/index.html` | Chat UI + trade state mirror panel |

---

## How to run locally

```bash
# 1. Clone the repo
git clone https://github.com/yishairasowsky/gambit-hapi-onboarding.git
cd gambit-hapi-onboarding

# 2. Install dependencies (Python 3.11+)
pip install flask anthropic requests python-dotenv

# 3. Add your Anthropic API key
echo "ANTHROPIC_API_KEY=your-key-here" > .env

# 4. Run
python -m flask run --port 5000

# 5. Open http://127.0.0.1:5000
```

---

## How it was deployed

Deployed on [Render](https://render.com) (free tier):
1. Push repo to GitHub
2. New Web Service → connect repo
3. Build command: `pip install -r requirements.txt`
4. Start command: `python -m flask run --host 0.0.0.0 --port $PORT`
5. Add env var: `ANTHROPIC_API_KEY`

Note: free tier sleeps after 15 min inactivity — first request after sleep takes ~30s.

---

## Running the automated test

Requires the app running locally on port 5000:

```bash
python -m pytest tests/test_happy_path.py -v
```

---

## Design docs

| Doc | Purpose |
|-----|---------|
| [docs/human-plan.md](docs/human-plan.md) | Goal, scope, UX principles, "why me" |
| [docs/ai-plan.md](docs/ai-plan.md) | Harness architecture, tool schema, output format |
| [docs/end-of-session.md](docs/end-of-session.md) | Session handoff |
| [docs/qa-plan.md](docs/qa-plan.md) | Manual + automated QA checklist |
