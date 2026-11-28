#!/usr/bin/env node
// Agent hook relay for Claude Code and Kiro (IDE and CLI).
// The agent runs this on each configured hook event and passes the event
// as JSON on stdin. We forward it to the NAIghbors server and exit 0.
// It must never block or break the agent: no stdout, short timeout,
// and it always exits 0, even if the server isn't running. (Kiro adds a
// hook's stdout to the agent's context, and some non-zero exits block the
// prompt or tool call, so both rules matter there too.)
//
//   node hook.js            Claude Code
//   node hook.js --kiro     Kiro: tags the event so the server can translate it
//
// On macOS every event also carries the bundle id of the app the agent runs in (Claude, Kiro IDE,
// or the terminal running a CLI), inherited as __CFBundleIdentifier, so a banner click can bring it forward.

const PORT = process.env.NAIGHBORS_PORT || 4747;
const URL = `http://127.0.0.1:${PORT}/hook`;
const KIRO = process.argv.includes('--kiro');

const bail = () => process.exit(0);
setTimeout(bail, 1500).unref(); // hard stop no matter what

// Kiro marks the payload with its source, and Kiro CLI passes the prompt text in
// USER_PROMPT rather than in the JSON.
const APP = process.env.__CFBundleIdentifier;
function tag(body) {
  if (!KIRO && !APP) return body;
  try {
    const evt = JSON.parse(body);
    if (APP) evt.naighbors_app = APP;
    if (KIRO) evt.naighbors_source = 'kiro';
    if (KIRO && evt.prompt == null && process.env.USER_PROMPT) evt.prompt = process.env.USER_PROMPT;
    return JSON.stringify(evt);
  } catch {
    return body;
  }
}

let body = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', (chunk) => (body += chunk));
process.stdin.on('end', () => {
  if (!body.trim()) return bail();
  fetch(URL, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: tag(body),
    signal: AbortSignal.timeout(800),
  })
    .catch(() => {})
    .finally(bail);
});
process.stdin.on('error', bail);
