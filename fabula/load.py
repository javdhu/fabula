import runpy
from pathlib import Path

from .score import Cut, Story


def stories(path: str | Path) -> list[Story]:
    """Every Story defined at the top level of a score file, freshly built."""
    return [v for v in runpy.run_path(str(path)).values() if isinstance(v, Story)]


def load(path: str | Path) -> list[Cut]:
    """Every cut of every Story defined at the top level of a score file."""
    cuts = [c for s in stories(path) for c in s.cuts]
    if not cuts:
        raise SystemExit(f"{path}: no Story with cuts")
    return cuts
