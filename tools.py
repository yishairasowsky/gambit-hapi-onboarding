import asyncio
from trade_state import TradeState, Player
import bball_client

TOOL_DEFINITIONS = [
    {
        "name": "set_teams",
        "description": "Initialize the two teams in the trade. Always call this first.",
        "input_schema": {
            "type": "object",
            "properties": {
                "team_a": {"type": "string", "description": "Team abbreviation or name, e.g. BOS or 'Boston Celtics'"},
                "team_b": {"type": "string", "description": "Team abbreviation or name, e.g. CHI or 'Chicago Bulls'"},
            },
            "required": ["team_a", "team_b"],
        },
    },
    {
        "name": "add_player",
        "description": "Add a player to the trade by name. Fuzzy-matches against the roster.",
        "input_schema": {
            "type": "object",
            "properties": {
                "player_name": {"type": "string", "description": "Player's full or partial name"},
                "from_team": {"type": "string", "description": "Team abbreviation sending this player"},
                "to_team": {"type": "string", "description": "Team abbreviation receiving this player"},
            },
            "required": ["player_name", "from_team", "to_team"],
        },
    },
    {
        "name": "request_verdict",
        "description": "Submit the current trade to bball-GM for CBA validation. Call this after all players are added.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_trade_state",
        "description": "Return the current trade state so you can reason about what has been set so far.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


def execute_tool(name: str, inputs: dict, state: TradeState, trace: list) -> str:
    """Execute a single tool call and return a result string for the model."""
    if name == "set_teams":
        return _set_teams(inputs, state, trace)
    if name == "add_player":
        return _add_player(inputs, state, trace)
    if name == "request_verdict":
        return asyncio.get_event_loop().run_until_complete(_request_verdict(state, trace))
    if name == "get_trade_state":
        trace.append("get_trade_state()")
        return str(state.to_dict())
    return f"Unknown tool: {name}"


def _set_teams(inputs: dict, state: TradeState, trace: list) -> str:
    team_a_str = inputs["team_a"]
    team_b_str = inputs["team_b"]

    team_a = bball_client.find_team(team_a_str)
    team_b = bball_client.find_team(team_b_str)

    if not team_a:
        return f"Team not found: '{team_a_str}'. Please use a valid team name or abbreviation."
    if not team_b:
        return f"Team not found: '{team_b_str}'. Please use a valid team name or abbreviation."

    state.team_a = team_a["abbreviation"]
    state.team_b = team_b["abbreviation"]
    state.team_a_id = team_a["id"]
    state.team_b_id = team_b["id"]
    state.players = []
    state.verdict = None

    trace.append(f"set_teams({state.team_a}, {state.team_b})")
    return f"Teams set: {team_a['name']} ({state.team_a}) vs {team_b['name']} ({state.team_b})."


def _add_player(inputs: dict, state: TradeState, trace: list) -> str:
    if not state.teams_set():
        return "set_teams must be called before adding players."

    name = inputs["player_name"]
    from_team = inputs["from_team"].upper()
    to_team = inputs["to_team"].upper()

    matches = bball_client.find_player(name)
    if not matches:
        return f"Player not found: '{name}'. Would you like to try a different name?"
    if len(matches) > 1:
        names = ", ".join(p["name"] for p in matches[:5])
        return f"Multiple players match '{name}': {names}. Please be more specific."

    player = matches[0]
    salary = player.get("salary", 0)

    state.players.append(Player(
        id=player["id"],
        name=player["name"],
        salary=salary,
        from_team=from_team,
        to_team=to_team,
    ))

    trace.append(f"add_player({player['name']}, {from_team} → {to_team})")
    return f"Added {player['name']} (${salary:,}) from {from_team} to {to_team}."


async def _request_verdict(state: TradeState, trace: list) -> str:
    if not state.teams_set():
        return "set_teams must be called before requesting a verdict."
    if not state.players:
        return "No players have been added to the trade yet."

    team_map: dict[str, dict] = {}
    for p in state.players:
        if p.from_team not in team_map:
            team_id = state.team_a_id if p.from_team == state.team_a else state.team_b_id
            team_map[p.from_team] = {
                "teamId": team_id,
                "sendingPlayerIds": [],
                "receivingPlayerIds": [],
                "sendingPickIds": [],
                "receivingPickIds": [],
            }
        if p.to_team not in team_map:
            team_id = state.team_a_id if p.to_team == state.team_a else state.team_b_id
            team_map[p.to_team] = {
                "teamId": team_id,
                "sendingPlayerIds": [],
                "receivingPlayerIds": [],
                "sendingPickIds": [],
                "receivingPickIds": [],
            }
        team_map[p.from_team]["sendingPlayerIds"].append(p.id)
        team_map[p.to_team]["receivingPlayerIds"].append(p.id)

    payload = {"teams": list(team_map.values())}
    result = await bball_client.validate_trade(payload)
    state.verdict = result

    status = "VALID" if result.get("isValid") else "INVALID"
    trace.append(f"request_verdict() → {status}")
    return str(result)
