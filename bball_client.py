import requests

BASE_URL = "https://bball-gm.com/api"

_teams: list[dict] = []
_players: list[dict] = []


def load_cache():
    global _teams, _players
    _teams = requests.get(f"{BASE_URL}/teams", timeout=10).json()
    _players = requests.get(f"{BASE_URL}/players", timeout=10).json()


def find_team(name: str) -> dict | None:
    name_lower = name.lower()
    for team in _teams:
        if (
            team.get("abbreviation", "").lower() == name_lower
            or name_lower in team.get("name", "").lower()
        ):
            return team
    return None


def find_player(name: str) -> list[dict]:
    name_lower = name.lower()
    return [p for p in _players if name_lower in p.get("name", "").lower()]


def validate_trade(payload: dict) -> dict:
    resp = requests.post(f"{BASE_URL}/trades/validate", json=payload, timeout=10)
    if resp.status_code == 400:
        return {"isValid": False, "summary": resp.json().get("error", "Invalid request"), "teams": [], "appliedRules": []}
    resp.raise_for_status()
    return resp.json()
