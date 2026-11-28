# AGENTS.md

Notes for coding agents. `README.md` is for people and covers getting the app running; `docs/` explains how it works and how to make apartments. This file covers what you need on every task. Topic notes live in `agent-docs/`: read the one that matches your task before you start.

If the user asked you to set NAIghbors up for them, follow the next section and skip the rest.

## Setting up NAIghbors

The user wants the app installed and their agents connected. Keep them informed at each step and stop if anything fails.

1. **Check Node.** `node --version` must be 18 or later. If it's missing or older, tell the user how to install a current LTS (nodejs.org, or their package manager) and stop. Git is needed too.
2. **Clone.** Ask where it should live (suggest `~/naighbors`); the hooks point at this copy, so it must stay put. Then `git clone https://github.com/Krxtopher/naighbors.git <folder>`. If the folder already holds a clone, `git pull` instead.
3. **Pick the agents.** Ask which ones they use: Claude Code (`claude`), Kiro IDE / Kiro CLI (`kiro`) or both (`all`).
4. **Connect them.** From the repo folder, run `node setup.js <target>` to preview the change, show the user what it adds and where, and only after they agree run `node setup.js <target> --write`. It backs up the settings file first and leaves their other hooks alone. Never edit those files by hand.
5. **Start the server.** Run `npm start` from the repo folder in the background (it must keep running), wait for `NAIghbors running at http://127.0.0.1:4747`, then open that address (or ask the user to). If port 4747 is taken, stop and ask: they'd set `NAIGHBORS_PORT` for the server and in their shell profile for the agents.
6. **Show it working.** Offer `npm run simulate:once` for a quick look with fake sessions. Real sessions appear once the user starts a **new** agent session.
7. **Hand over.** Tell them: start it next time with `npm start` in that folder; `node setup.js all --remove` disconnects the agents. Don't set up auto-start or anything else they didn't ask for.

Setup never needs API keys or paid services. Only building new apartments does (`docs/apartments.md`).

## Skills

Two Agent Skills live in `skills/`. If your agent doesn't load them on its own, read the `SKILL.md` and follow it when the request matches:

| Skill | Use it when the user |
|-------|----------------------|
| `skills/build-apartment/SKILL.md` | Asks for a new apartment, floor or room, from an image or just an idea |
| `skills/add-media-provider/SKILL.md` | Wants to generate images or clips with a service that has no adapter in `tools/providers/`, or to switch or compare providers |

## Layout

- `server.js`: the whole backend (HTTP, per-session state machine, SSE). No dependencies.
- `index.html`: the whole frontend. One file, no framework, no build.
- `hook.js`: the relay agents run on every hook event. `setup.js` installs it.
- `apartment-assets/<room>/`: each apartment's clips and `manifest.json`. `assets/`: art, sounds, fonts.
- `tools/`, `docs/`: apartment-making helpers and notes.
- `skills/`: the `build-apartment` and `add-media-provider` Agent Skills. `.claude/skills` and `.kiro/skills` are symlinks to it so Claude Code and Kiro find them; edit them in `skills/`.
- `.claude/`: guard hook registration (`settings.json`), `launch.json`.
- `tools/providers/`: one adapter per paid generation service (fal, Image Studio); contract in its README.

`package.json` only holds scripts (`npm start`, `npm run simulate`, `npm run simulate:once`); there are no dependencies, install step or test suite. Node 18+.

## Every task

- Test on the `naighbors-preview` server (port 4748, in `.claude/launch.json`). Leave `naighbors` (4747) alone: it's the user's everyday instance.
- A page reload picks up `index.html` edits; `server.js` edits need a restart.
- Check narrow and very tall windows, not only 1440×900. The user often works in a window about 1:5, and the layout scales with width.

## Hard rules

- The server binds to `127.0.0.1` only and has no auth. Keep it that way.
- `hook.js` must always exit 0 and print nothing, even when the server is down.
- `node setup.js --write` / `--remove` edit the user's global agent config. Only run them when the user asks (a setup request counts, once they've seen the preview).
- Video clips and seed images cost money. Use only `tools/make_clip.py` and `tools/make_image.py` (a hook blocks direct API calls; don't work around it), never start the video service yourself, and get the user's approval through the `build-apartment` skill. New services go through the `add-media-provider` skill. API keys stay in environment variables: never ask for, print or log one.

## Conventions

- Conventional Commits, one logical change each. Stage files by name: the user often has unrelated work in progress in the tree.
- Experiments go in a branch.
- `README.md` covers only getting the app running. Other user-facing detail goes in `docs/`, agent-only detail in `agent-docs/`; only add to this file what nearly every task needs.
- Call the app NAIghbors in prose and `naighbors` in identifiers (`NAIGHBORS_*` env vars).
- Never hard-wrap Markdown: write each paragraph or list item on one line and let the editor wrap it.

## Topic notes (`agent-docs/`)

| File | Read it when |
|------|--------------|
| `testing.md` | Checking a change in the running app: fake sessions, `/state`, test pages, window shapes |
| `server.md` | Changing routes, served asset types or event handling (incl. Kiro) |
| `frontend.md` | Changing layout, the building or anything drawn over it |
| `birds.md` | Touching the birds: the performance rule, seeding, URL tuning options |
| `smoke.md` | Touching the chimney smoke shader or its tuning options |
