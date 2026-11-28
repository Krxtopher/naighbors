# Testing and debugging

Read this when you need to check a change in the running app.

- Servers come from `.claude/launch.json`. Test on `naighbors-preview` (port
  4748). `naighbors` (4747) is the user's everyday instance, which their real
  agent sessions report to.
- No real sessions? `NAIGHBORS_PORT=4748 node simulate.js` runs fake agents
  (`--once` for a single pass, `SIM_THINK_MS` for how long each one thinks).
- `#rooms=cozy-loft,neon-dj` uses only those scenes, handed out in that
  order (no shuffle). `#sound=on` starts unmuted whatever was saved (each
  port has its own saved setting, so a fresh port starts muted). `node tools/promo_cues.js shot1|shot2|shot3` stages the promo
  video's shots with fake sessions on a fixed timeline, against the
  `naighbors-promo` server (port 4749); see the top of that file.
- `GET /state` returns the server's sessions as JSON, for checking the state
  machine without the page.
- `/clip-preview?room=<name>` plays an apartment's clips by state;
  `/minimap-lab` is a sandbox for the minimap layout; `/bird-lab` flies
  each bird kind on a loop with its flight constants on sliders (see `birds.md`).
- Window shapes: the building scales to the window width (full size at
  1312 px plus margins), so check a narrow window as well as a wide one. The
  user often works in a very tall, narrow window (about 1:5): the building is
  small there and closed filler floors fill most of the height. Bugs that
  depend on page height or building scale only show up in that shape.
- Page options go in the URL hash, not a query string (see `server.md`).
