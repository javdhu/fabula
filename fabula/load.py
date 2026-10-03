import runpy
from pathlib import Path

from .score import Cut, Story


def load(path: str | Path) -> list[Cut]:
    """Every cut of every Story defined at the top level of a score file."""
    g = runpy.run_path(str(path))
    cuts = [c for v in g.values() if isinstance(v, Story) for c in v.cuts]
    if not cuts:
        raise SystemExit(f"{path}: no Story with cuts")
    return cuts
