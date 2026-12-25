# Progress

Last updated 2026-12-25, 01:55 UTC. Branch `claude/practical-faraday-lm1cjh`.

**Status: in progress. The plant records have not all been through independent review, and nothing has been scored yet. Do not use this checkpoint to choose an ingredient.**

## Done
- Protocol, scoring rules and food-use gates written and committed before the first plant record (`research/PROTOCOL.md`).
- 24 plants chosen, two of them ordinary fruits scored as benchmarks. Eight records written so far, each statement tied to a verbatim quote and its source.
- Tools that read papers, rules and FDA notices, check every quote against its source, and compile records for the app (`research/tools`).
- Ranking engine with unit conversion, missing-data rules, evidence floor, robustness test, and challenge links (`src/engine`).
- The app: atlas with a globe, exhibits with original engraved specimens and molecules, the acidity experiment, the formulation bench, ranking, blind draft, one-page pilot brief, and method page.

## Checks run at this checkpoint
| Command | Result |
|---|---|
| `npm test` | 45 of 45 pass |
| `npx tsc --noEmit` | clean |
| `npx vite build` | succeeds, main script 93 kB compressed, each exhibit loads on demand |

## Next
1. Finish the remaining records and the independent review of every record.
2. Two raters score each plant without seeing its name; a third settles differences.
3. Compile, rank, freeze the baseline, and have a separate team attack the ranking.
4. Final specimen renders, browser tests on phone, landscape and desktop, print and share checks.

## Known limits
- All device checks so far use browser emulation. Nothing has been tested on a physical phone.
- No Vercel sign-in is available in the build environment, so a preview depends on the repository's own Vercel link.
