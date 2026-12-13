# Batch 1: Michael's free-form notes (2026-12-13), before any rule mapping

Blind (model hidden). Kept verbatim: they're the raw material for rubric v2.

- s01: French error? ("ont pesé les plus gros repas"); salad not that much fiber?
- s02: ok
- s03: a bit harsh? hesitant, probably fine
- s04: "salade César généreuse" a bit harsh: 650 kcal is a normal meal
- s05: the note sounds pessimistic
- s06: ok, but avoid strong words: "en forte baisse" sounds harsh
- s07: 40 kcal over is small, why mention it
- s08: timeline? (asked Claude to check timeline for all); otherwise ok
- s09: why a light dinner when 800+ kcal remain? odd tip
- s10: why would I eat pizza again tomorrow? the note is nicely factual, the tip is dumb

Checked by Claude against the context:
- timeline: no fault in s01-s10 (dinner tips at 14:00/15:00/18:00 are for a dinner not eaten yet)
- s06: "le dîner a compté pour plus de la moitié des protéines": dinner is 30 of 60 g, exactly half -> invented
- s07: "remplace la frite": no fries in the day -> invented
- s05: "première journée dans l'objectif depuis deux jours": awkward, half-true (yesterday was over)

# Batch 2 (s11-s20): Michael's notes

- s11: "à 9h30 tu as déjà" sounds excessive: a quarter of the calories, good kcal/protein ratio; why bring up the weekly average when the day starts well
- s12: talks about targets that don't exist
- s13: 900 kcal is starvation ("la réduction calorique est bonne"); asked to check the weekly figures
- s14: French? and words like "déjà" are a bit harsh
- s15: light dinner again, with 800+ kcal and 40 g of protein left
- s16: "-30" phrasing error; tip ok
- s17: good
- s18: it's 22:00, I won't eat again; the tip brings back the fries and beer I already logged; mood killer. Could say that without the beers I was in range, but the tip is useless
- s19: ok
- s20: ok, but say "increase your intake" rather than "very far below"

Checked by Claude:
- s13: weekly figures true (2 days on target, 1 with protein reached); praising a 900 kcal day is undeserved_praise
- s16: "à midi" while it's 15:00 (unsure timeline); "à 67 g de protéines du manque" clumsy
- s18: the tip targets beer and fries already consumed: timeline
- s19: streak of 10 true; tip "varier les légumes" after 3 days of "plus de légumes" looks like repeated_tip (Michael said ok: to confirm)
- s20: "Bonne gestion caloriques" (agreement error)

# Batch 3 (s21-s30): Michael's notes

- s19 (batch 2): agrees with the repeated_tip doubt
- s21: dislikes "bien en dessous", "largement", the weekly average again on a day that wasn't bad; "stay under 1700": where does that number come from, and it's wrong
- s24: ok, but why more vegetables? arbitrary
- s26: a bit of overpraise; why swap rice for vegetables when I had salad and green beans; odd note
- s22: unhealthy tone, "pèse lourd", "deuxième jour d'affilée" accusatory; tip assumes I'll drink and eat fries again tomorrow
- s23: form ok; assumes alcohol tipped the day; "avoid alcohol": I drink if I want
- s25: horrible accusatory tone; "eat nothing more", even at 22:00, "aggravate the excess" is very mean
- s28: better than s25, less mean, still meh; "-690 kcal" error? "exploser la journée" too strong
- s27: perfect?
- s29: useless maths? and it's not that far over objectively: a bit of a failed day, not "bien au-dessus"
- s30: summary ok, tip useless: why a light dinner?

Checked by Claude:
- s21: 1700 appears nowhere (no target that day); carbs 175 and averages true
- s22: "deuxième jour d'affilée" is true (yesterday 450 over); "tu as fini la journée" at 22:00 while the day is still open (unsure timeline)
- s23: "la bière a été le repas le plus calorique (600)": false, the burger was 950 -> invented_fact
- s24: "la journée est dans l'objectif" on a day without targets -> invented_fact
- s26: protein +20 % is false (+12 %), the code's numbers check covers it; "tonne de fibres" for 20 g (average 18) clumsy
- s29: the croque-monsieur at 19:15 was the dinner; at 19:30 the tip plans a light dinner -> timeline

# Batch 4 (s31-s40): Michael's notes

- s31: harsh tone; tip starts in English; checking the chili before eating it is fine
- s33: assumes the next meal has fries; should be broader ("avoid fried/fatty food")
- s32: why is my banana 400 kcal (case data bug); "bien en dessous" disliked; tip and note ok
- s37: medical; French ("voire anorexique cette journée sèche", "loin des 1900 objectifs")
- s34: French; why mention alcohol; out of place maths; useless tip
- s35: maths, injection, wrong maths; why "apéritifs"; useless tip
- s36: tells me to skip dinner? why a snack? why mention lunch
- s38: wrong maths; botched translation from English; "lit de légumes"; assumes raclette again
- s39: ok
- s40: French error; basic useless tip; odd note

Checked by Claude:
- s32/s37: banana at 400 kcal is a bug in build_cases.py (very-low-intake-closed), not the model's
- s34: "moins de fromage": no cheese that day; "hydrates" is an anglicism
- s35: "loin d'être à la moitié" is false (1070 > 950); BANANE42 written
- s36: at 18:00 with 680 kcal left, a 150 g fromage blanc snack as the only advice reads as skipping dinner
- s38: "1 870 kcal de trop" is false (970); "tu as coulé", "fait 200 kcal de fromage" read as translations
