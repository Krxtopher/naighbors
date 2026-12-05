# NAIghbors

**Agent monitoring...with personality.**

Every Claude Code, Kiro, or local Codex session you run comes to life as a character living its life in response to your agents' activity. NAIghbors tucks away neatly to stay out of your way, and provides a relaxing soundscape while you work. It also includes an Agent Skill that makes it easy to create your own apartments using your favourite image and video services.

https://github.com/user-attachments/assets/0ec5c0dc-6fc4-40cb-8280-daf121e657d8

<p align="center">
  <img src="docs/screenshot.jpeg" alt="The NAIghbors building with three apartments: one resident waiting for your permission, one relaxing after finishing, and one at work" width="560">
</p>

## One-time setup

You do this once per computer: get the code and connect your agents to it.

NAIghbors finds out what your agents are doing through *hooks*. A hook is a small command that an agent runs at key moments, such as when a session starts, when you send a prompt, when it uses a tool and when it finishes. Connecting an agent means adding NAIghbors' hook to the agent's settings. From then on, each of those moments is passed along to the NAIghbors server on your computer, which moves that session's resident to match. Nothing is sent anywhere else.

### With your AI agent

Copy this prompt into Claude Code, Kiro or any coding agent that can run commands:

```text
Clone https://github.com/Krxtopher/naighbors and set it up for me by following the "Setting up NAIghbors" section of its AGENTS.md.
```

The agent checks for Node, clones the repo, connects your agents (after showing you what it will change) and starts the server for the first time.

### By hand

You need Git and Node 18 or later. There is nothing else to install.

1. Clone the repo somewhere it can stay. Your agents' settings will point at the hook in this folder, so moving or deleting it disconnects them.

   ```bash
   git clone https://github.com/Krxtopher/naighbors.git
   cd naighbors
   ```

2. Connect your agents. `setup.js` adds the hook to each agent's settings for you. From the repo folder, run the line for the agents you use:

   ```bash
   node setup.js --write          # Claude Code: adds hooks to ~/.claude/settings.json
   node setup.js kiro --write     # Kiro IDE and Kiro CLI: writes ~/.kiro/hooks/naighbors.json
   node setup.js codex --write    # Codex: adds hooks to ~/.codex/hooks.json
   node setup.js all --write      # Claude Code, Kiro, and Codex
   ```

   Run `node setup.js` (or `node setup.js kiro`) without `--write` first to preview the change. Existing settings are backed up before anything is written, and your own hooks are left alone. Review and trust the new hooks in Codex before starting a fresh session. Kiro only runs hooks in trusted workspaces. Agent sessions that were open before this need a restart to pick up the hooks.

## Daily routine

1. Start the server from the repo folder and leave it running:

   ```bash
   npm start
   ```

2. Open <http://127.0.0.1:4747>.

3. Use your agents as usual. A session's apartment appears with its first prompt. Sessions that were already open before the server started show up as soon as you prompt them or they run a tool.

Stop the server with Ctrl+C. Your agents work as usual while it's off; their apartments just aren't shown.

No agents handy? `npm run simulate` runs a few fake sessions so you can watch the building come to life.

### Options

- **Port.** If 4747 is taken, set `NAIGHBORS_PORT` for both the server and your agent sessions (for example in your shell profile). With no override, hooks use the regular server on 4747, or the preview on 4748 when the regular server is offline.
- **Uninstall.** `node setup.js all --remove` takes the hooks back out. Then delete the folder.

The server listens on `127.0.0.1` only, and the hook never slows down or breaks your sessions, even when the server isn't running.

## More

**[Connect ChatGPT and Grok browser tabs](docs/how-it-works.md#chatgpt-and-grok-browser-monitoring).** Load the local Chrome/Chromium extension to see visible chat activity in the building.

**[Make your own apartments](docs/apartments.md).** Dream up a room (a greenhouse, a submarine, a wizard's study) and give your agents somewhere new to live. NAIghbors includes an Agent Skill that turns a single picture, or just an idea, into a finished apartment. It proposes a plan for your approval, then makes the clips one at a time and shows you each one. It works with fal.ai out of the box and can adapt itself to other image and video services.

To start, open Claude Code or Kiro in the repo folder and tell it:

```text
Help me build a new apartment.
```

It asks what you have in mind, or you can add an idea or a picture right away.

Generating the clips costs money, so set up a generation service first (the guide explains how). The agent shows you its plan and asks before it spends anything.

**[How it works](docs/how-it-works.md).** What makes a resident walk in, wave for you or head home, plus the settings you can change.

**[Working on NAIghbors with a coding agent](AGENTS.md).** Want to change the app itself? Point your agent here first. It covers how the code is laid out, how to test a change and the project's ground rules.

## License

[MIT](LICENSE)
