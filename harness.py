import os
import anthropic
from dotenv import load_dotenv
from trade_state import TradeState
from tools import TOOL_DEFINITIONS, execute_tool

load_dotenv()

SYSTEM_PROMPT = """You are an NBA trade assistant. Help users build and validate trades using the tools available.

Rules:
- You can call multiple tools in a single response to save time — e.g. call set_teams and all add_player calls together, then request_verdict in the next step.
- Always call set_teams before add_player.
- Call add_player once for each player being traded.
- After all players are added, automatically call request_verdict — do not wait for the user to ask.
- If a player name is not found, tell the user and ask them to try a different name.
- Never return raw JSON to the user. Always summarize results in plain, clear English.
- Include salary numbers and the reason for valid/invalid in your response.
- After the verdict, tell the user what they can do next (e.g. adjust the trade, ask why it's invalid, start a new trade).
- Keep responses informative but concise — not terse, not chatty."""


class TradeHarness:
    def __init__(self):
        self.history: list[dict] = []
        self.trade_state = TradeState()
        self.client = anthropic.Anthropic()

    def run_turn(self, user_message: str) -> dict:
        self.history.append({"role": "user", "content": user_message})
        tool_trace: list[str] = []

        while True:
            response = self.client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                system=SYSTEM_PROMPT,
                messages=self.history,
                tools=TOOL_DEFINITIONS,
            )

            if response.stop_reason == "end_turn":
                reply = _extract_text(response)
                self.history.append({"role": "assistant", "content": response.content})
                return {
                    "reply": reply,
                    "trace": tool_trace,
                    "trade_state": self.trade_state.to_dict(),
                }

            if response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        result = execute_tool(block.name, block.input, self.trade_state, tool_trace)
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": result,
                        })

                self.history.append({"role": "assistant", "content": response.content})
                self.history.append({"role": "user", "content": tool_results})


def _extract_text(response) -> str:
    for block in response.content:
        if hasattr(block, "text"):
            return block.text
    return ""
