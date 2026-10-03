# Love Field (Raitthe 2008), as described in Bente, Kryston, Jahn & Schmälzle (2022),
# "Building blocks of suspense", Humanities & Social Sciences Communications. Human
# continuous suspense ratings for this film are in data/osf-suspense (calibrate.py).
# Plot and phases from the paper's text; shot times read off the event marks in its Fig. 2
# (film second 0 = 2.05 min into the recording), so they are approximate to a few seconds.
# Music is modelled as a viewer cue: tense strings raise "is something bad going on?".
from fabula import Story

s = Story("Love Field")
woman = s.character("Woman", liking=0.4)
farmer = s.character("Farmer")

threat = s.question("threat", "Is something bad going on here?", prior=0.5, naive=0.1, truth="no",
                    stakes=0.6)
what = s.question("what", "What happened to the woman in the field?", ("attack", "accident", "birth"),
                  kind="mystery", prior={"attack": 0.5, "accident": 0.35, "birth": 0.15}, truth="birth",
                  labels={"attack": "someone attacked her", "accident": "she had an accident",
                          "birth": "she was giving birth"})
harm = s.question("harm", "Will the woman die?", prior=0.4, naive=0.05, truth="no",
                  fortune={"yes": {woman: -1.0}})

phone = s.event("phone", "A mobile phone beeps on the ground in the wheat", t=10,
                raises=[what, threat], evidence={what: {"attack": 1.5}, threat: {"yes": 1.5}})
wallet = s.event("wallet", "An open wallet, bills scattered", t=11, evidence={what: {"attack": 2}, threat: {"yes": 1.5}})
cloth = s.event("cloth", "A bloody handkerchief", t=12, raises=[harm],
                evidence={what: {"attack": 2}, harm: {"yes": 2}, threat: {"yes": 2}})
voice = s.event("voice", "A woman whimpering, off screen", t=13, witnesses=[farmer],
                evidence={what: {"attack": 1.5, "birth": 1.2}, harm: {"yes": 1.5}})
foot = s.event("foot", "Her bare foot, convulsing", t=14, witnesses=[farmer],
               evidence={harm: {"yes": 2}, what: {"attack": 1.5, "birth": 1.3}})
knife = s.event("knife", "A man's hand drives a knife into the ground", t=15, witnesses=[farmer],
                evidence={what: {"attack": 3}, harm: {"yes": 1.5}, threat: {"yes": 2}})
runs = s.event("runs", "A farmer runs to his car", t=16, witnesses=[farmer], evidence={what: {"attack": 1.2}})
blanket = s.event("blanket", "He digs in the car for a blanket, as if to cover something up", t=17,
                  witnesses=[farmer], evidence={what: {"attack": 1.5}, harm: {"yes": 1.3}})
birth = s.event("birth", "He kneels by the woman with the blanket: she has just given birth",
                t=18, witnesses=[farmer, woman], raises=[what, harm],
                reveals={what: "birth", harm: "no", threat: "no"})
faces = s.event("faces", "The woman's face, the baby", t=19, witnesses=[farmer, woman], fortune={woman: 0.8})
laugh = s.event("laugh", "The farmer laughs", t=20, witnesses=[farmer, woman])
police = s.event("police", "Police arrive", t=21, witnesses=[farmer, woman])

cut = s.cut("film")
cut.hold(12, "Titles")
cut.shot(6, "Tracking shot across a wheat field; low, tense strings", raises=(threat,))
cut.hold(76, "The tracking shot goes on through the wheat; a crow lifts off", mentions=(threat,))
cut.hold(6, "Beeping somewhere in the wheat", mentions=(threat,))
cut.show(phone, dur=9).show(wallet, dur=7).show(cloth, dur=8).show(voice, dur=14).show(foot, dur=9)
cut.show(knife, dur=5).show(runs, dur=48).show(blanket, dur=47)
cut.show(birth, dur=7).show(faces, dur=13).show(laugh, dur=18).show(police, dur=11)
cut.hold(34, "Closing shots and credits, cheerful music")
