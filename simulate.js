#!/usr/bin/env node
// Fakes a few Claude Code and Kiro sessions by sending realistic hook payloads to the
// NAIghbors server, so you can see the building without running real agents.
//   node simulate.js          loop forever
//   node simulate.js --once   one pass, then end the sessions

const fs = require('fs');
const os = require('os');
const path = require('path');

const PORT = process.env.NAIGHBORS_PORT || 4747;
const URL = `http://127.0.0.1:${PORT}/hook`;
const once = process.argv.includes('--once');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const jitter = (ms) => ms * (0.6 + Math.random() * 0.8);
// How long an agent "thinks" before each tool call, so the banner's thinking animation gets a proper run.
const THINK_MS = Number(process.env.SIM_THINK_MS || 7000);

async function send(evt) {
  try {
    await fetch(URL, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(evt) });
  } catch {
    console.error(`Can't reach ${URL}. Is server.js running?`);
    process.exit(1);
  }
}

const tool = (name, input) => ({ name, input });

const SCRIPTS = [
  {
    cwd: '/Users/you/code/weather-app',
    prompt: 'Add a 7-day forecast panel',
    steps: [
      tool('Glob', { pattern: 'src/**/*.tsx' }),
      tool('Read', { file_path: '/Users/you/code/weather-app/src/Forecast.tsx' }),
      tool('Grep', { pattern: 'fetchForecast' }),
      tool('Write', { file_path: '/Users/you/code/weather-app/src/ForecastPanel.tsx' }),
      tool('Edit', { file_path: '/Users/you/code/weather-app/src/App.tsx' }),
      tool('Bash', { command: 'npm test -- ForecastPanel' }),
    ],
    ask: 'Claude needs your permission to use Bash',
  },
  {
    cwd: '/Users/you/code/api-server',
    prompt: 'Add rate limiting to the public endpoints',
    steps: [
      tool('Read', { file_path: '/Users/you/code/api-server/middleware.ts' }),
      tool('Task', { description: 'Survey existing middleware' }),
      tool('Edit', { file_path: '/Users/you/code/api-server/middleware.ts' }),
      tool('Bash', { command: 'npm run test:integration' }),
    ],
  },
  {
    cwd: '/Users/you/code/docs-site',
    question: true,
    prompt: 'Write the getting-started tutorial',
    steps: [
      tool('WebSearch', { query: 'static site generator i18n' }),
      tool('WebFetch', { url: 'https://example.com/guide' }),
      tool('Task', { description: 'Check code samples compile' }),
      tool('Task', { description: 'Proofread tutorial' }),
      tool('Write', { file_path: '/Users/you/code/docs-site/tutorials/getting-started.md' }),
    ],
  },
  {
    // A Kiro session: tagged the way `hook.js --kiro` tags it, with Kiro CLI's camelCase event names.
    kiro: true,
    cwd: '/Users/you/code/storefront',
    prompt: 'Refactor the cart totals',
    steps: [
      tool('Read', { file_path: '/Users/you/code/storefront/src/cart.ts' }),
      tool('Grep', { pattern: 'calculateTotal' }),
      tool('Edit', { file_path: '/Users/you/code/storefront/src/cart.ts' }),
      tool('Bash', { command: 'npm test -- cart' }),
    ],
    ask: true,
  },
];

// The same idle time the server uses before it sends a finished session home.
const IDLE_SECS = Number(process.env.NAIGHBORS_IDLE_SECS || 120);

// Each simulated agent lives a short life: its first prompt moves it in, it does a task, and when it
// finishes (without a question) it sits idle until the server sends it home. Then it waits a good while
// before a fresh session starts in the same project. One script ends its first task with a question,
// which asks for your attention until it gets an answer. Start times are staggered.
async function runSession(script, i) {
  await sleep(i * jitter(9000));
  do {
    const session_id = `sim-${i}-${Math.random().toString(36).slice(2, 8)}`;
    // Claude Code keeps a session's title in its transcript as an "ai-title" entry; write one so the
    // banner shows a title rather than the session id.
    const transcript = path.join(os.tmpdir(), `naighbors-${session_id}.jsonl`);
    if (!script.kiro) fs.writeFileSync(transcript, JSON.stringify({ type: 'ai-title', aiTitle: script.prompt }) + '\n');
    const common = script.kiro ? { session_id, cwd: script.cwd, naighbors_source: 'kiro' }
      : { session_id, cwd: script.cwd, transcript_path: transcript };
    // Kiro CLI spells event names in camelCase; the server accepts either.
    const ev = (name) => (script.kiro ? name[0].toLowerCase() + name.slice(1) : name);
    await send({ ...common, hook_event_name: ev('SessionStart'), source: 'startup' });

    const rounds = script.question ? 2 : 1;
    for (let r = 0; r < rounds; r++) {
      await sleep(jitter(2500));
      const asks = script.question && r === 0;
      await send({ ...common, hook_event_name: ev('UserPromptSubmit'), prompt: r === 0 ? script.prompt : 'Yes, go ahead' });
      for (const step of script.steps) {
        await sleep(jitter(THINK_MS));
        if (script.ask && step.name === 'Bash') {
          await send(script.kiro
            ? { ...common, hook_event_name: ev('PermissionRequest'), tool_name: step.name, tool_input: step.input }
            : { ...common, hook_event_name: 'Notification', message: script.ask });
          await sleep(jitter(7000)); // pretend you took a moment to approve
        }
        await send({ ...common, hook_event_name: ev('PreToolUse'), tool_name: step.name, tool_input: step.input });
        const isTask = step.name === 'Task';
        await sleep(jitter(isTask ? 4500 : 3000));
        if (isTask) await send({ ...common, hook_event_name: ev('SubagentStop') });
        await send({ ...common, hook_event_name: ev('PostToolUse'), tool_name: step.name, tool_input: step.input });
      }
      await sleep(jitter(1200));
      const reply = asks ? 'I found two ways to do this. Want me to go with the second one?' : 'All done. The change is in and the tests pass.';
      await send({ ...common, hook_event_name: ev('Stop'), [script.kiro ? 'assistant_response' : 'last_assistant_message']: reply });
      if (asks) await sleep(jitter(20000)); // you take a while to read and answer
    }

    // Finished with no question: the resident idles until the server sends them home.
    await sleep(IDLE_SECS * 1000 + 12000);
    fs.rmSync(transcript, { force: true });
    if (once) { await send({ ...common, hook_event_name: ev('SessionEnd'), reason: 'exit' }); break; }
    await sleep(jitter(25000)); // nobody home for a while before the next session
  } while (!once);
}

console.log(`Simulating ${SCRIPTS.length} sessions → ${URL}`);
Promise.all(SCRIPTS.map(runSession)).then(() => console.log('Simulation finished.'));
