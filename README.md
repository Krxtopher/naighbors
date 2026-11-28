# NAIghbors

**A miniature world your agents inhabit.**

A cutaway apartment building where every Claude Code or Kiro session lives in
its own apartment. Residents walk in when you start a session, work while it
runs, wave when it needs you, and wind down when it's done.

<p align="center">
  <img src="docs/screenshot.jpeg" alt="The NAIghbors building with three apartments: two residents working at their desks and one DJ calling for your attention" width="560">
</p>

## One-time setup

You do this once per computer: get the code and connect your agents to it.

### With your AI agent

Copy this prompt into Claude Code, Kiro or any coding agent that can run
commands:

```text
Clone https://github.com/Krxtopher/naighbors and set it up for me by following the "Setting up NAIghbors" section of its AGENTS.md.
```

The agent checks for Node, clones the repo, connects your agents (after
showing you what it will change) and starts the server for the first time.

### By hand

You need Git and Node 18 or later. There is nothing else to install.

1. Clone the repo somewhere it can stay (your agents' hooks point at this copy):

   ```bash
   git clone https://github.com/Krxtopher/naighbors.git
   cd naighbors
   ```

2. Connect your agents, from the repo folder:

   ```bash
   node setup.js --write          # Claude Code: adds hooks to ~/.claude/settings.json
   node setup.js kiro --write     # Kiro IDE and Kiro CLI: writes ~/.kiro/hooks/naighbors.json
   node setup.js all --write      # both
   ```

   Run `node setup.js` (or `node setup.js kiro`) without `--write` first to
   preview the change. Existing settings are backed up before anything is
   written, and your own hooks are left alone. Kiro only runs hooks in trusted
   workspaces. Agent sessions that were open before this need a restart to
   pick up the hooks.

## Every day

1. Start the server from the repo folder and leave it running:

   ```bash
   npm start
   ```

2. Open <http://127.0.0.1:4747>.

3. Use your agents as usual. A session's apartment appears with its first
   prompt. Sessions that were already open before the server started show up
   as soon as you prompt them or they run a tool.

Stop the server with Ctrl+C. Your agents work as usual while it's off; their
apartments just aren't shown.

No agents handy? `npm run simulate` runs a few fake sessions so you can watch
the building come to life.

### Options

- **Port.** If 4747 is taken, set `NAIGHBORS_PORT` for both the server and your
  agent sessions (for example in your shell profile).
- **Uninstall.** `node setup.js all --remove` takes the hooks back out. Then
  delete the folder.

The server listens on `127.0.0.1` only, and the hook never slows down or
breaks your sessions, even when the server isn't running.

## More

- [How it works](docs/how-it-works.md): states, timings, debug pages and the
  building art.
- [Making apartments](docs/apartments.md): what's in an apartment and how to
  build your own.
- [Working on NAIghbors with a coding agent](AGENTS.md).

## License

[MIT](LICENSE)
