# Origin Five

An interactive shortlist for three product briefs. The six candidate profiles use explicitly illustrative scores to exercise the ranking engine. No ingredient recommendation is implied. Replacing sample scores with sourced data and adding the blind draft are build goals.

## Run locally

Use Node 24 from the root of this repository.

```sh
npm ci
npm run check
npm run dev
```

The check runs the unit tests, strict TypeScript checks and Vite production build. For Vercel use this repository root, Node 24 and the supplied vercel.json. No API keys, database or account required.

## Continue in Claude Code

Open [the autonomous brief](BUILD-PROMPT.md) and execute its three passes on a fresh branch. See [acceptance criteria and references](SPEC.md). Avoid publishing to production during the build.
