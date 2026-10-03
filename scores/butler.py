# Brewer & Lichtenstein (1982), structural-affect theory: one fabula told three ways.
# Suspense: the initiating event comes first. Curiosity: the outcome comes first and
# the cause is withheld. Surprise: the cause is withheld, the viewer is misled, then told.
from fabula import Story

s = Story("The butler's decanter")
lord = s.character("Lord", liking=0.4)
butler = s.character("Butler", liking=0.1)

die = s.question("die", "Will the lord die tonight?", prior=0.5, naive=0.02, truth="yes",
                 deadline_in=135, fortune={"yes": {lord: -1}})
cause = s.question("cause", "What killed the lord?", ("butler", "stranger", "heart"),
                   kind="mystery", prior={"butler": 0.25, "stranger": 0.25, "heart": 0.5},
                   truth="butler")

poison = s.event("poison", "The butler tips powder into the decanter", t=0, witnesses=[butler],
                 raises=[die], evidence={die: {"yes": 4}}, reveals={cause: "butler"},
                 acts={butler: -0.9})
drink = s.event("drink", "The lord pours a glass and drinks", t=90, witnesses=[lord, butler],
                evidence={die: {"yes": 3}, cause: {"butler": 2, "stranger": 2, "heart": 0.5}})
death = s.event("death", "The lord collapses by the fire, dead", t=150, witnesses=[lord, butler],
                raises=[die, cause], reveals={die: "yes"})

suspense = s.cut("suspense")
suspense.shot(15, poison.text, shows=poison)
suspense.shot(60, "The lord reads by the fire", present=[lord])
suspense.shot(15, drink.text, shows=drink)
suspense.shot(45, "He finishes the glass and talks about tomorrow's hunt", present=[lord, butler])
suspense.shot(15, death.text, shows=death)

curiosity = s.cut("curiosity")
curiosity.shot(15, death.text, shows=death)
curiosity.shot(60, "The inspector questions the household", mentions=[cause],
               evidence={cause: {"stranger": 1.5}})
curiosity.shot(15, "Flashback: " + drink.text, shows=drink)
curiosity.shot(45, "The inspector smells the glass", mentions=[cause])
curiosity.shot(15, "Flashback: " + poison.text, shows=poison)

surprise = s.cut("surprise")
surprise.shot(15, drink.text, shows=drink)
surprise.shot(60, "The lord in fine form, planning tomorrow's hunt", evidence={die: {"no": 5}},
              present=[lord])
surprise.shot(15, death.text, shows=death)
surprise.shot(45, "The doctor: his heart was always weak", mentions=[cause],
              evidence={cause: {"heart": 6}})
surprise.shot(15, "Flashback: " + poison.text, shows=poison)
