# The Monkey's Paw as transcribed by Opus, kept to compare with the Sonnet transcription.
from pathlib import Path

from fabula.spec import load_spec

story = load_spec(Path(__file__).parent / "specs" / "monkeys_paw.opus.json")
