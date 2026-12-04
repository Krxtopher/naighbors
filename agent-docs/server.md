# Server notes (`server.js`)

Read this before changing routes, assets or event handling.

- The page is only served at exactly `/` (or `/index.html`). A query string returns 404, so page options go in the URL hash.
- `/assets/` only serves `.png`, `.woff2`, `.wav` and `.mp4` (the content-type map next to that route). A new asset type needs an entry there. `/apartment-assets/` serves `.mp4`, `.png`, `.webp` and `.json` (`CLIP_TYPES`).
- The ambience is a `.wav` on purpose: it loops seamlessly as a Web Audio buffer, and MP3 encoder padding would put a gap at the wrap.
- Routes: `POST /hook` (events from `hook.js`), `POST /dismiss` (clear a "needs you" callout), `POST /focus-app` (`{id}`: on macOS activates the app that session runs in, from the `naighbors_app` bundle id `hook.js` adds; otherwise opens the Claude desktop app), `GET /events` (SSE to the page), `GET /state` (JSON snapshot), plus the page, `/assets/`, `/apartment-assets/`, `/clip-preview`, `/minimap-lab` and `/bird-lab`.
- Kiro events are translated into Claude Code's shape in `normalize()` before the state machine (`apply()`) sees them. Put new agent quirks in `normalize()`.
- Tool calls a Claude Code mod makes itself (`$.tool.call`, `tool_use_id` starting `toolu_plugin_`) fire PreToolUse/PostToolUse outside any turn and are never followed by a Stop. `normalize()` drops them so they can't wake a finished session or leave it thinking.
- Timings come from environment variables (`NAIGHBORS_IDLE_SECS`, `NAIGHBORS_QUIET_SECS`, `NAIGHBORS_STALE_SECS`); `docs/how-it-works.md` describes what each one does. `NAIGHBORS_STALLED_TOOL_SECS` (default 60) flags a tool that started but hasn't finished as "needs you", since the Claude desktop app's own permission cards fire no hook. Claude Code's `PermissionRequest` is treated as a `Notification` for the same reason.
