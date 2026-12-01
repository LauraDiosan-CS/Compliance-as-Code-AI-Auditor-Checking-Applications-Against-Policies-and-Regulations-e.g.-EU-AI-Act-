"""Points-based scorecard (release 3.1)."""
from dataclasses import dataclass
from pathlib import Path
import tomllib


@dataclass
class Result:
    points: int
    top_reasons: list[str]


class Scorecard:
    def __init__(self, release: str, cutoff: int, bins: dict):
        self.release, self.cutoff, self.bins = release, cutoff, bins

    @classmethod
    def load(cls, path: str = "settings/production.toml") -> "Scorecard":
        config = tomllib.loads(Path(path).read_text())
        return cls(config["scorecard"]["release"], config["scorecard"]["cutoff_points"], config["scorecard"]["bins"])

    def evaluate(self, application: dict) -> Result:
        contributions = {name: self.bins[name](application[name]) for name in self.bins}
        reasons = sorted(contributions, key=contributions.get)[:3]
        return Result(points=sum(contributions.values()), top_reasons=reasons)
