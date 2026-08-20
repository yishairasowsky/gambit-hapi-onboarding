from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Player:
    id: int
    name: str
    salary: int
    from_team: str
    to_team: str


@dataclass
class TradeState:
    team_a: Optional[str] = None
    team_b: Optional[str] = None
    team_a_id: Optional[int] = None
    team_b_id: Optional[int] = None
    players: list[Player] = field(default_factory=list)
    verdict: Optional[dict] = None

    def reset(self):
        self.team_a = None
        self.team_b = None
        self.team_a_id = None
        self.team_b_id = None
        self.players = []
        self.verdict = None

    def teams_set(self) -> bool:
        return self.team_a is not None and self.team_b is not None

    def to_dict(self) -> dict:
        return {
            "team_a": self.team_a,
            "team_b": self.team_b,
            "players": [
                {
                    "name": p.name,
                    "salary": p.salary,
                    "from_team": p.from_team,
                    "to_team": p.to_team,
                }
                for p in self.players
            ],
            "verdict": self.verdict,
        }
