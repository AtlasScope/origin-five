# Progress

Last updated 2026-12-25, 05:30 UTC. Branch `claude/practical-faraday-lm1cjh`, draft PR #1.

**Status: in progress. All 24 plant records are written and each has been challenged by a second, independent agent. Nothing has been scored yet, so do not use this checkpoint to choose an ingredient.**

## Done
- Protocol, scoring rules and food-use gates, written and committed before the first plant record (`research/PROTOCOL.md`). Later clarifications are numbered and dated. All ten came before any scoring.
- 24 records. Each statement is tied to a word-for-word quote and its source. Two of the plants are ordinary fruits scored as benchmarks.
- 24 of 24 reviews (`research/reviews`). They changed facts, not only wording.
- The acidity exhibit was wrong and has been rebuilt. We had taken the hue from a color meter's reading of a nearly black liquid. The same authors' photo shows pink, then violet, then blue (`research/color.json`).
- One comparison chart: 13 red colors in the same drink, from a Japanese patent (`research/side.json`).
- Research tools: read papers, rules and FDA notices, check every quote, trace every number in the prose, build the blind dossier, compile the records (`research/README.md`).
- Ranking engine: unit conversion, missing data, evidence floor, 10,000-draw robustness test, challenge links (`src/engine`).
- App: globe, 24 engraved specimens that open to a section, molecule shapes, acidity experiment, formulation bench, ranking, blind draft, one-page pilot brief, CSV, sharing, method page.

## Running now
Eight agents are trying to prove our "nobody has tested this" statements wrong, using patents, theses, agency files and sources in the plant's own language. Two such statements about purple sweet potato have already turned out false. Their edits are not in this checkpoint.

## Checks run on this checkpoint
| Command | Result |
|---|---|
| `npm test` | 91 of 91 pass |
| `npx tsc --noEmit` | clean |
| `node research/tools/validate.mjs` | all 24 records valid |
| `node research/tools/compile.mjs --check` | data matches the records: 24 exhibits, 4,889 cited statements, 1,275 sources |
| `node research/tools/prose.mjs` | every number in our sentences has an origin: 4,921 quoted, 416 converted, 109 arithmetic, 14 complements |
| `python3 research/tools/library.py` | every source has a citation. Two retracted papers are marked as retracted on the page |
| `npx playwright test` | Not yet run on real scores. Against made-up scores, in a throwaway copy, the acidity, sharing and blind draft tests pass on phone, landscape and desktop |

## Next
1. Read every change the eight agents made, then rerun the checks above plus `audit.py --all` and `links.py`.
2. Two raters per product score the blind dossier and a third settles differences (`research/RATING.md`). Then `ratings.mjs --resolve`, `ratings.mjs`, `compile.mjs`, `baseline.mjs`.
3. A separate team attacks the leading candidates. Objections go in `research/redteam.json` and show on the page.
4. Add the data-integrity tests, run the browser suite on real data, take the final screenshots, run `findings.mjs` and write the findings.

## Known limits
- The reading, scoring and checking are done by AI agents. No botanist, food scientist or lawyer has reviewed the result.
- All device checks so far use browser emulation. Nothing has been tested on a physical phone.
- No Vercel sign-in is available in the build environment, so a preview depends on the repository's own Vercel link.
- Search logs: of the logged literature searches we re-ran, 35 gave the same count, 2 were close and 19 were far off, mostly because the log held a paraphrase of the query. All five "no human study found" searches repeat exactly.
