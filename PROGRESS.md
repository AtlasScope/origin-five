# Progress

Last updated 2026-12-25, 03:35 UTC. Branch `claude/practical-faraday-lm1cjh`, draft PR #1.

**Status: in progress. All 24 plant records are written. Reviews by a second, independent agent are landing one by one. Nothing has been scored yet, so do not use this checkpoint to choose an ingredient.**

## Done
- Protocol, scoring rules and food-use gates written and committed before the first plant record (`research/PROTOCOL.md`).
- 24 records, each statement tied to a word-for-word quote and its source. Two of the plants are ordinary fruits scored as benchmarks.
- Reviews in for 5 of 24: butterfly pea, finger lime, Kakadu plum, Geraldton wax and lucuma. They changed facts, not only wording (`research/reviews`).
- Research tools: read papers, rules and FDA notices, check every quote, trace every number in the prose, build the blind dossier, compile the records (`research/README.md`).
- Ranking engine: unit conversion, missing data, evidence floor, 10,000-draw robustness test, challenge links (`src/engine`).
- App: globe, 24 engraved specimens that open to a section, 58 molecule shapes, acidity experiment, formulation bench, ranking, blind draft, one-page pilot brief, CSV, sharing, method page.

## Checks run
| Command | Result |
|---|---|
| `npm test` | 68 tests, all passing at the last full run plus the 8 rating tests added since |
| `npx tsc --noEmit` | clean |
| `npx vite build` | succeeds, main script 99 kB compressed, each exhibit loads on demand |
| `node research/tools/validate.mjs` | all 24 records valid |
| `node research/tools/compile.mjs` | 24 exhibits, 3,982 cited statements, 1,085 sources |
| `npx playwright test` | the suite exists for phone, landscape and desktop; it needs scored data to run in full |

## Next
1. As each review lands: validate, trace numbers, audit quotes, link sources, compile (commands in `research/README.md`). Every plant needs `reviews/<id>.json` and `serving/<id>.json`.
2. When all 24 reviews are in: two raters per product score the blind dossier and a third settles differences (`research/RATING.md`), then `ratings.mjs`, `compile.mjs`, `baseline.mjs`.
3. A separate team attacks the five leading candidates. Objections go in `research/redteam.json` and show on the page.
4. Move the data-integrity test into `tests/`, run the browser suite on real data, take the final screenshots, write the findings.

## Known limits
- The reading, scoring and checking are done by AI agents. No botanist, food scientist or lawyer has reviewed the result.
- All device checks so far use browser emulation. Nothing has been tested on a physical phone.
- No Vercel sign-in is available in the build environment, so a preview depends on the repository's own Vercel link.
- Search logs: of the logged literature searches we re-ran, 35 gave the same count, 2 were close and 19 were far off, mostly because the log held a paraphrase of the query. All five "no human study found" searches repeat exactly.
