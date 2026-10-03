# Hitchcock's bomb under the table (Truffaut, Hitchcock/Truffaut, 1966).
# One fabula, two cuts: the viewer sees the bomb planted, or doesn't.
from fabula import Story

s = Story("Bomb under the table")
alice = s.character("Alice", liking=0.5)
bob = s.character("Bob", liking=0.5)
bomber = s.character("Bomber")

boom = s.question("boom", "Will the bomb go off with them at the table?",
                  prior=0.85, naive=0.002, truth="yes", deadline_in=236,
                  fortune={"yes": {alice: -1, bob: -1}})

plant = s.event("plant", "A man tapes a bomb under the café table, timer set for one o'clock",
                t=0, witnesses=[bomber], raises=[boom], acts={bomber: -0.8})
talk = [s.event(f"talk{i}", line, t=60 + 55 * i, witnesses=[alice, bob])
        for i, line in enumerate(["Alice and Bob sit; small talk about baseball",
                                  "Bob orders coffee; Alice laughs at his story",
                                  "They argue about a pitcher's contract",
                                  "Bob checks his watch: almost one"])]
blast = s.event("blast", "The bomb goes off", t=300, witnesses=[alice, bob],
                raises=[boom], reveals={boom: "yes"})

informed = s.cut("informed")
informed.shot(12, "Under the table: hands tape a bomb, timer at 12:56", shows=plant)
informed.shot(4, "Insert: the timer ticking", mentions=[boom])
for e in talk:
    informed.shot(55, e.text, shows=e)
informed.shot(5, "Explosion", shows=blast)

blind = s.cut("blind")
blind.shot(16, "The café at lunchtime")
for e in talk:
    blind.shot(55, e.text, shows=e)
blind.shot(5, "Explosion", shows=blast)
