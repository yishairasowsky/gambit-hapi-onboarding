import httpx

BASE_URL = "https://bball-gm.com/api"

# Cached at startup
_teams: list[dict] = []
_players: list[dict] = []


async def load_cache():
    async with httpx.AsyncClient() as client:
        teams_resp = await client.get(f"{BASE_URL}/teams", timeout=10)
        teams_resp.raise_for_status()
        global _teams
        _teams = teams_resp.json()

        players_resp = await client.get(f"{BASE_URL}/players", timeout=10)
        players_resp.raise_for_status()
        global _players
        _players = players_resp.json()


def find_team(name: str) -> dict | None:
    """Match team by abbreviation or partial name (case-insensitive)."""
    name_lower = name.lower()
    for team in _teams:
        if (
            team.get("abbreviation", "").lower() == name_lower
            or name_lower in team.get("name", "").lower()
        ):
            return team
    return None


def find_player(name: str) -> list[dict]:
    """Return all players whose name contains the search string."""
    name_lower = name.lower()
    return [p for p in _players if name_lower in p.get("name", "").lower()]


async def validate_trade(payload: dict) -> dict:
    """POST to bball-GM validation endpoint and return the response JSON."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{BASE_URL}/trades/validate",
            json=payload,
            timeout=10,
        )
        if resp.status_code == 400:
            return {"isValid": False, "summary": resp.json().get("error", "Invalid request"), "teams": [], "appliedRules": []}
        resp.raise_for_status()
        return resp.json()
