# W. W. Jacobs, "The Monkey's Paw" (1902, public domain; Project Gutenberg #12122), transcribed
# to a score by fabula.transcribe. Text in data/gutenberg/monkeys_paw.txt.
from pathlib import Path

from fabula.spec import load_spec

story = load_spec(Path(__file__).parent / "specs" / "monkeys_paw.json")
