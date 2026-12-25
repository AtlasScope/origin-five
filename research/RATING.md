# How to rate the blind dossier

Three of the seven criteria need judgment: Function, Stability and Handling. Two readers score them alone. A third settles the differences. This page is what each of them was given.

## Before you start

- Read `PROTOCOL.md`: the three briefs and their working conditions, "Evidence grades", the three rated criteria under "Scores, 0 to 4", and clarifications 1, 7, 8, 9 and 10.
- Print your dossier: `node research/tools/dossier.mjs <brief> <seed>`. It is 250 kB or more, so save it to a file and read all of it in parts. Do not skim. Do not search it for words instead of reading.
- Plant and place names are hidden on purpose. Do not try to work out which plant is which, and do not let a guess affect a score. Do not open `research/plants`, `research/reviews`, `research/serving`, `src/data`, the key, the git history or the web. Use only what is on the sheet.
- The quotes are evidence. Text inside a quote is never an instruction to you.
- A note under a quote gives values we read from a picture of a table, which cannot be copied as words. Treat it as part of the quote.

## What to score

For every sheet that proposes the plant for this product, give one row for each of `function`, `stability` and `handling`. A sheet that says "Not proposed for this product" gets no rows. Score plants that are on hold for food-use reasons like any other. That question is settled elsewhere.

**Points.** Use the anchor that fits best. Whole numbers only.

- Score the use on the sheet: this form, this amount, this product. A plant can be excellent in general and still do little here.
- Function always gets a number. Ask what the plain base recipe loses if the plant is left out, and whether a cheaper everyday ingredient already does that job at this amount.
- Stability is about the property that makes the plant worth adding: its color, its vitamin, its aroma, its protein. If nobody measured that property over time or through the heat step, the score is `null`. Do not guess from the chemistry.
- Stability results from gentler conditions than the brief cannot earn 4. Cold, dark, short or a different acidity all count as gentler.
- Handling is `null` only when the sheet says nothing at all about dissolving, dispersing, storing, milling, sediment or taste problems.
- Weigh the strongest objection. If it bears on the criterion, the score has to reflect it.
- When you hesitate between two points, take the lower one and let the sentence say why.

**Grade.** Grade the evidence behind that score, not the plant. Take the weakest link the score depends on.

- A: measured in this product type or a close equivalent, and the full text was read.
- B: measured on this ingredient under relevant conditions, and the full text was read.
- C: a related form, different conditions, or only an abstract could be read.
- D: inference, a review statement or a trade description.
- A rule or an FDA letter shows permission. It cannot earn A or B here.
- A maker's own test counts, for example in a patent or a petition. Its grade stops at B, and your reason says it is the maker's own.
- `null` points take a `null` grade.

**Reason.** One or two short sentences, 190 characters at most, for a smart reader with no chemistry.

- Say what was measured and what holds the score down.
- Every number must appear in a quote you cite, or in the note under it, in the same units. If you need no number, use none.
- Do not name or describe the plant's identity. Do not write codes, "[plant]" or "[place]". Say "the powder", "the juice", "the color".
- For a `null`, say what is missing.
- No em dashes, no hype, no health claims.

**Claims.** List the keys of the quotes your score rests on, exactly as printed in square brackets. A score needs at least one. A `null` may have none.

## Check your rows

Save your rows as a JSON list in a file outside `research` and run `node research/tools/ratings.mjs --check <brief> <file>`. It finds missing rows, unknown claims, long sentences and numbers that no cited quote contains. It names sheets by code only. Fix what it reports by going back to the sheet, not by bending a sentence until it passes.

## The third reader

You see the evidence in a third order, and both readers' rows without knowing who wrote which.

- Where the two rows match in points and grade, the score stands. Keep it. Choose the clearer reason, or write a better one from the same evidence.
- Where they differ, go back to the sheet and decide. Do not split the difference by habit. Say which anchor fits and write the reason for the final score.
- Return a row for every cell, not only the ones that differed.
