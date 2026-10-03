# A two-and-a-half-minute heist written with patterns. Two cuts of one fabula: the betrayal
# as a twist (withheld, misdirected, revealed) or as irony (the viewer knows from the start).
from fabula import Story
from fabula.env import FREYTAG, REAGAN
from fabula.patterns import ticking_clock, try_fail

s = Story("The vault")
mara = s.character("Mara", liking=0.6)
teo = s.character("Teo", liking=0.4)
guard = s.character("Guard")

vault = s.question("vault", "Does Mara open the vault?", truth="yes",
                   fortune={"yes": {mara: 1.0, teo: 0.5}, "no": {mara: -0.5}})
betray = s.question("betray", "Will Teo sell Mara out?", prior=0.8, naive=0.03, truth="yes",
                    stakes=1.5, fortune={"yes": {mara: -1.0}})
tipoff = s.question("tipoff", "Who brought the guard back?", ("chance", "teo", "alarm"),
                    kind="mystery", prior={"chance": 0.5, "teo": 0.2, "alarm": 0.3}, truth="teo",
                    labels={"chance": "he came back by chance", "teo": "Teo tipped him off",
                            "alarm": "a silent alarm"})

text_guard = s.event("text", "Teo, alone in the van, texts the guard: 'Vault at 1:10'", t=0,
                     witnesses=[teo], raises=[betray], reveals={tipoff: "teo"}, acts={teo: -0.8})
skylight = s.event("skylight", "Night. Mara and Teo drop through the skylight", t=60,
                   witnesses=[mara, teo])
caught, turn = ticking_clock(s, "caught", "Across town the guard turns his car around", [mara, teo],
                             t=70, deadline=110, prior=0.6, truth="no", witnesses=[guard],
                             question="Will the guard catch them inside the bank?")
tries = try_fail(s, mara, vault, ["no-and", "no-but", "yes-but", "yes"], t=80, spacing=18, texts=[
    "First wheel: the drill bit snaps",
    "Second try: a tumbler gives, the alarm panel blinks",
    "Third: it opens an inch and jams",
    "The door swings open"])
lights = s.event("lights", "The guard's headlights turn into the street", t=150, witnesses=[guard],
                 evidence={caught: {"yes": 2}})
escape = s.event("escape", "They slip out the back as the beam sweeps the hall", t=160,
                 witnesses=[mara, teo, guard], reveals={caught: "no"})
betrayal = s.event("betrayal", "Teo takes the bag and drives off without Mara", t=200,
                   witnesses=[mara, teo], raises=[betray, tipoff],
                   reveals={tipoff: "teo", betray: "yes"}, acts={teo: -0.9})


def heist(cut, open_with_text: bool):
    if open_with_text:
        cut.show(text_guard, dur=10)
    cut.show(skylight, dur=20).show(turn, dur=8).show(*tries, dur=18)
    cut.show(lights, dur=8).show(escape, dur=10)
    if not open_with_text:
        cut.mislead(tipoff, "chance", 4, 8, "Mara: 'Bad luck he came back early'")
    cut.show(betrayal, dur=14)
    cut.target("suspense_rate", FREYTAG).target("fortune", REAGAN["oedipus"])


heist(s.cut("twist"), open_with_text=False)
heist(s.cut("irony"), open_with_text=True)
