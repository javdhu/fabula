# "Last Year's Tide": an original film on the abstract skeleton of The Monkey's Paw
# (Opus transcription), by fabula.recreate. Judge: not a retelling.
from pathlib import Path

from fabula.spec import load_spec

story = load_spec(Path(__file__).parent / "specs" / "paw_shape_2.json")
