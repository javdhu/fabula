# An original film on the skeleton of The Monkey's Paw (Opus transcription), by fabula.recreate.
from pathlib import Path

from fabula.spec import load_spec

story = load_spec(Path(__file__).parent / "specs" / "paw_shape_1.json")
