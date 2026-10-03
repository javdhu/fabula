# The vault's fabula cut by the optimizer instead of by hand: the same events and cues,
# searched toward four goals. The hand cuts are in vault.py.
from pathlib import Path

from fabula.env import FREYTAG, REAGAN
from fabula.load import stories
from fabula.search import Goal, Space, search

s = stories(Path(__file__).with_name("vault.py"))[0]
s.cuts.clear()
g = s.get

space = Space(s)
text = space.event(g("text"), (6, 14), optional=True, movable=True)
sky = space.event(g("skylight"), (10, 30))
turn = space.event(g("caught_threat"), (4, 12), optional=True, movable=True)
tries = space.events(*(g(f"vault_try{k}") for k in range(1, 5)), dur=(10, 25))
lights = space.event(g("lights"), (4, 12))
escape = space.event(g("escape"), (6, 14))
mislead = space.cue("mislead", lambda c: c.mislead(g("tipoff"), "chance", 4,
                    text="Mara: 'Bad luck he came back early'"), (4, 10))
glance = space.cue("glance", lambda c: c.hint(g("betray"), "yes", 2,
                   text="Teo glances at his phone and pockets it fast"), (3, 6))
ask = space.cue("ask", lambda c: c.shot(4, "Mara, alone in the alley: 'Who called him?'",
                                         raises=(g("tipoff"),), present=[g("Mara")]), (3, 6))
betrayal = space.event(g("betrayal"), (8, 20), last=True)
space.before(escape, mislead).before(escape, ask).before(sky, glance).before(sky, turn)
WITHIN = (120, 180)

thriller = search(space, Goal().more("suspense_total", 1, 0.8).more("dread_mean", 0.5, 1)
                  .more("irony_mean", 0.5, 1).within(*WITHIN), name="thriller", seed=1)
mystery = search(space, Goal().more("curiosity_mean", 1, 0.15).less("irony_mean", 0.5, 1)
                 .within(*WITHIN), name="mystery", seed=2)
twist = search(space, Goal().more("surprise_peak", 1, 1.5).less("irony_mean", 0.5, 1)
               .within(*WITHIN), name="twist", seed=3)
oedipus = search(space, Goal().fit("fortune", REAGAN["oedipus"]).fit("suspense_rate", FREYTAG)
                 .within(*WITHIN), name="oedipus", seed=4)
