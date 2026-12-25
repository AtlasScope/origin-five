# Origin Five

Which unusual plant should a small US food company sample first? Origin Five compares 24 of them for three products: a caffeine-free sparkling citrus drink, a refrigerated smoothie and a dry snack. Every number on the site links to the sentence it came from.

Walk it like a small natural history museum. Turn the globe, open an engraved specimen, watch butterfly pea change color with acidity, slide a dose, then change what matters to you and see what wins. A blind draft hides the names and lets a friend take the same challenge. Each winner gets a one-page brief for the lab.

## The five

The share in the last column is how often the plant made the top five when we drew 10,000 random sets of priorities. The full report, with the case against each one, is [research/FINDINGS.md](research/FINDINGS.md).

<!-- picks -->

<!-- /picks -->

AI agents did the reading, the scoring and the checking, under [rules fixed before the first plant record was written](research/PROTOCOL.md). No botanist, food scientist or food lawyer has reviewed the result. We have not made or tasted these products.

## Run it

You need Node 24.

```sh
npm ci
npm run check     # unit and data tests, type check, production build
npm run dev       # http://localhost:5173
```

The browser tests drive the production build as a phone, a phone on its side and a desktop:

```sh
npx playwright install chromium   # once
npm run build && npm run e2e
```

It is a static site. There are no keys, accounts, databases or outside requests at run time. On Vercel, import the repository and keep the defaults. `vercel.json` sets the security headers.

## Find your way

| Folder | What is in it |
| --- | --- |
| `research` | The evidence: one record per plant, the skeptics' reports, blind ratings, rules and tools. Start with [its guide](research/README.md). |
| `src/engine` | Ranking, robustness, unit conversion, share links and CSV. Plain functions with no screen code. |
| `src/data` | What the site loads. `research/tools/compile.mjs` writes it, so do not edit it by hand. |
| `src/globe`, `src/press` | The engraved globe and the live stipple printing of specimens, molecules and drinks, in WebGL with a plain fallback. |
| `src/pages`, `src/ui` | The rooms and the shared parts. |
| `atelier` | The 24 botanical models and the scripts that turn them into plates. All original, drawn in code. |
| `tests`, `e2e` | Unit and data tests, and browser tests. |

[PROGRESS.md](PROGRESS.md) has the commands we ran, their results, the known limits and the next step. The original assignment is in [BUILD-PROMPT.md](BUILD-PROMPT.md) and [SPEC.md](SPEC.md). The engravings are original. The one photograph, 14 butterfly pea drinks, is by [Lakshan and others, 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6545798/#fig7), cropped, under CC BY 4.0. Map data, molecules, label counts and typefaces are credited at the end of the site's Method page.
