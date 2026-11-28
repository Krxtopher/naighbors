# How NAIghbors works

    Claude Code / Kiro ──hook event (JSON on stdin)──▶ hook.js ──POST /hook──▶ server.js ──SSE /events──▶ browser

- `hook.js` is the relay the agent runs on each hook event. It forwards the
  payload to the local server and always exits 0 with no output, so it can't
  slow down or break your sessions, even when the server isn't running. (This
  matters more in Kiro, which adds a hook's output to the agent's context and
  treats some failures as a block.) Kiro runs it as `hook.js --kiro`.
- `server.js` translates Kiro's events into Claude Code's shape before its
  state machine sees them. The payloads are nearly the same; the differences:
  Kiro's `PermissionRequest` counts as a `Notification`, `get_user_input` counts
  as a question like `AskUserQuestion`, and Kiro's own session log stands in for
  the transcript (see "Details and limits").
- `server.js` keeps a small state machine per session and streams it to the
  browser. It listens on 127.0.0.1 only and has no dependencies. It also serves
  the page, its assets and the video clips.
- `index.html` is the whole frontend: one file, no framework, no build step.

## The four states

Each session's apartment is in one of four states, or closed when there is no
session. This is deliberately a small set; ideas for more are in `TODO.md`.

| # | State | What the apartment shows | Detected from |
|---|-------|--------------------------|---------------|
| 1 | **Enters** | The resident walks in. | The first `UserPromptSubmit` for a session (not `SessionStart`, since a session can sit open for hours before any prompt). |
| 2 | **Working** | The resident does their main activity (typing, DJing and so on). Thinking and running tools look the same. | `UserPromptSubmit`, `PreToolUse`, `PostToolUse` |
| 3 | **Needs you** | The resident gets your attention (waves, bows, taps a communicator). This covers a permission request, a structured question and a plain-text question. | A `Notification`; `PreToolUse` for `AskUserQuestion`; or a `Stop` whose last assistant message has a `?` in its last paragraph or last 200 characters (a best-effort guess) |
| 4 | **Finished** | The resident idles, doing something that suits the room. After `NAIGHBORS_IDLE_SECS` (default 120) with no new prompt, they leave and the apartment closes. A new prompt in the same session cancels the countdown. | `Stop` with no question |

**Closed** (no session): the window is a blank wall and the pipes above it are
covered. The floor stays, walled over, until the next session reuses it; closed
floors at the bottom are trimmed, with one always shown. The same closed floors
repeat below the last apartment to extend the building to the bottom of the
window. `SessionEnd` closes an apartment at once.

Clicking an apartment's banner brings the app that session runs in to the
front (macOS), or opens the Claude desktop app.

## Settings

All are environment variables, read when the server starts.

| Variable | Default | What it does |
|----------|---------|--------------|
| `NAIGHBORS_PORT` | 4747 | The server's port. Set it for your agent sessions too, so `hook.js` finds the server. |
| `NAIGHBORS_IDLE_SECS` | 120 | How long a finished resident idles before leaving. |
| `NAIGHBORS_QUIET_SECS` | 300 | A turn that goes quiet this long counts as finished. This catches an interrupt (Esc), which fires no `Stop`. |
| `NAIGHBORS_STALE_SECS` | 3600 | A session silent this long is dropped. |
| `NAIGHBORS_STALLED_TOOL_SECS` | 60 | A tool running this long without finishing is treated as waiting for you. |
| `KIRO_HOME` | `~/.kiro` | Where Kiro keeps its sessions, if not the default. |

## Details and limits

- Kiro's hook events leave out two things, so the server also reads the
  session's log, `messages.jsonl` (next to its `session.json`): the reply text,
  to spot a question when Kiro IDE stops, and open approval prompts, which it
  checks every second so the apartment calls you while one waits and settles
  once you answer.
- A Kiro session's title is read from `~/.kiro/sessions/*/sess_<id>/session.json`.
  Until Kiro writes it, the apartment shows the end of the session id.
- A question in plain text can't be detected reliably. A turn that merely
  finishes can't be told apart from "you'll never need to reply"; the idle
  countdown stands in for that.
- Each room has its own idle animation, chosen to suit the setting and the
  character: the cozy loft naps in the bean bag, the plant flat waters a plant,
  the neon DJ does the robot dance. A room without an `idle` state sends the
  resident out to wait out the idle time in an empty room.

## Pages

| URL | What it is |
|-----|------------|
| `/` | The building: rooftop, one apartment per live session, parallax city backdrop |
| `/clip-preview?room=<name>` | Play an apartment's clips by triggering the states by hand |
| `/state` | The server's sessions as JSON |
| `/minimap-lab` | A sandbox for the minimap layout |
| `/bird-lab` | Each bird kind on a loop, with its flight constants on sliders |

Page options go in the URL hash, for example `/#rooms=cozy-loft,neon-dj`
(use only those apartments, in that order) or `/#sound=on` (start unmuted).

## The building art

The building is modular, in `assets/`:

- `building_rooftop.png` is the top of the building.
- `building_unit.png` is one apartment frame. Its video plays behind the
  transparent window at x:83, y:0, width 1154.
- `closed_top_N.png` (N = 1-3, 1311x540) covers the window and the ledge under
  it when an apartment is closed. Floor n uses variant n % 3.
- `cap_N.png` (1311x121) is a solid version of the pipe band at the bottom of a
  floor. It is laid over the pipes above a closed apartment, and for floors
  below the last apartment it is also used as the floor's own band. The pipes
  stay above an occupied apartment, where its info callout sits.
- `rooftop_closed.png` is the rooftop with a solid band, shown while the first
  apartment is closed.
- `city-backdrop-1b.png` is the city skyline, fixed to the window width and
  scrolled slower than the building for a parallax effect.
