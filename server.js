#!/usr/bin/env node
// NAIghbors server: receives Claude Code and Kiro hook events, keeps a small state
// machine per session, and streams state to the browser over Server-Sent Events.
// No dependencies. Listens on 127.0.0.1 only.

const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');

const PORT = Number(process.env.NAIGHBORS_PORT || 4747);
const SUBAGENT_TOOLS = new Set(['Task', 'Agent', 'invoke_sub_agent', 'use_subagent', 'delegate']);
// Tools that put a question to the user (Claude Code, Kiro).
const QUESTION_TOOLS = new Set(['AskUserQuestion', 'get_user_input']);
// Tools an agent runs on its own after a turn ends (Kiro saves memories a minute or so after Stop).
// Once the turn is over they don't mean the agent is working again, so they leave the state alone.
const BACKGROUND_TOOLS = new Set(['memory']);
const MAX_LOG = 200;
// A session that finishes without asking you anything idles at its desk, then goes home after this long
// (seconds). A new prompt in the same Claude Code session brings it back.
const IDLE_SECS = Number(process.env.NAIGHBORS_IDLE_SECS || 120);
// Thinking/working with no events for this long is treated as finished (an interrupted turn fires no Stop).
const QUIET_SECS = Number(process.env.NAIGHBORS_QUIET_SECS || 300);
// The Claude desktop app draws its permission cards itself and fires no hook for them, so a tool that
// started but hasn't finished after this long (seconds) is probably waiting on you. A guess: a slow
// command looks the same, which is fine for a nudge when you're off doing something else.
const STALLED_TOOL_SECS = Number(process.env.NAIGHBORS_STALLED_TOOL_SECS || 60);
const STALLED_TOOL_DETAIL = "It’s too quiet. Check if I’m waiting for your permission to proceed.";
// Any session silent this long is dropped (a killed terminal never sends SessionEnd).
const STALE_SECS = Number(process.env.NAIGHBORS_STALE_SECS || 3600);

const sessions = new Map(); // session_id -> session state
const clients = new Set(); // open SSE responses
const log = []; // recent events, newest last
let seatCounter = 0;

const trunc = (s, n) => {
  s = String(s ?? '').replace(/\s+/g, ' ').trim();
  return s.length > n ? s.slice(0, n - 1) + '…' : s;
};
const base = (p) => (p ? path.basename(String(p)) : '');

// One short human line describing a tool call.
function describeTool(name, input = {}) {
  switch (name) {
    case 'Read': return `Reading ${base(input.file_path)}`;
    case 'Write': return `Writing ${base(input.file_path)}`;
    case 'Edit':
    case 'MultiEdit': return `Editing ${base(input.file_path)}`;
    case 'NotebookEdit': return `Editing ${base(input.notebook_path)}`;
    case 'Bash': return `$ ${trunc(input.command, 48)}`;
    case 'Grep': return `Searching “${trunc(input.pattern, 30)}”`;
    case 'Glob': return `Finding ${trunc(input.pattern, 36)}`;
    case 'WebFetch': return `Fetching ${trunc(input.url, 40)}`;
    case 'WebSearch': return `Searching web: ${trunc(input.query, 32)}`;
    case 'Task':
    case 'Agent': return `Delegating: ${trunc(input.description || input.prompt, 36)}`;
    case 'TodoWrite':
    case 'TaskCreate':
    case 'TaskUpdate': return 'Updating the plan';
    default:
      if (name?.startsWith('mcp__')) return `Using ${trunc(name.split('__').slice(1).join(' › '), 40)}`;
      return describeOtherTool(name, input);
  }
}

// Kiro's tools (read_file, write_file, execute_shell, grep_search, mcp_<server>_<tool>, ...) and anything
// else we don't know by name: guess the verb from the name and the target from common input fields.
function describeOtherTool(name = '', input = {}) {
  const n = String(name).toLowerCase();
  const file = base(input.path || input.file_path || input.filePath || input.target_file || input.targetFile);
  const cmd = input.command || input.cmd;
  const query = input.pattern || input.query || input.regex;
  if (n.startsWith('mcp_')) return `Using ${trunc(n.slice(4).replace(/_/g, ' '), 40)}`;
  if (cmd && /shell|bash|command|exec/.test(n)) return `$ ${trunc(cmd, 48)}`;
  if (/web|fetch|url/.test(n) && input.url) return `Fetching ${trunc(input.url, 40)}`;
  if (/grep|search/.test(n)) return query ? `Searching “${trunc(query, 30)}”` : 'Searching';
  if (/find|glob|list/.test(n)) return query ? `Finding ${trunc(query, 36)}` : 'Looking around';
  if (/read/.test(n)) return file ? `Reading ${file}` : 'Reading';
  if (/write|edit|replace|append|create|rename|relocate/.test(n)) return file ? `Editing ${file}` : 'Editing';
  if (/delete/.test(n)) return file ? `Deleting ${file}` : 'Deleting';
  if (/task|todo|progress/.test(n)) return 'Updating the plan';
  if (SUBAGENT_TOOLS.has(name)) return `Delegating: ${trunc(input.description || input.prompt || input.name, 36)}`;
  return `Using ${trunc(String(name).replace(/_/g, ' '), 40)}`;
}

// Kiro (IDE and CLI V3) sends nearly the same payload as Claude Code: session_id, hook_event_name, cwd,
// tool_name, tool_input, prompt. Differences, smoothed over here so the state machine sees one shape:
//  - event names may arrive camelCase (Kiro CLI's older spellings: userPromptSubmit, agentSpawn, stop)
//  - PermissionRequest ("about to ask for permission") is mapped to a Notification below, for both agents
//  - the CLI's Stop carries the reply as assistant_response; there is no transcript file to read
//  - session ids get a prefix so they can never collide with a Claude Code session's
const KIRO_EVENTS = {
  sessionstart: 'SessionStart', agentspawn: 'SessionStart', sessionend: 'SessionEnd',
  userpromptsubmit: 'UserPromptSubmit', promptsubmit: 'UserPromptSubmit',
  pretooluse: 'PreToolUse', posttooluse: 'PostToolUse', permissionrequest: 'PermissionRequest',
  stop: 'Stop', agentstop: 'Stop', subagentstop: 'SubagentStop',
};
// Claude Code's PermissionRequest fires for every permission prompt, including the ones the desktop app
// draws itself, where the CLI's own Notification never comes. The state machine treats it as one.
function asPermissionNotification(evt) {
  return { ...evt, hook_event_name: 'Notification', message: `Permission: ${describeTool(evt.tool_name, evt.tool_input || {})}` };
}
const LOCAL_AGENT_SOURCES = new Set(['codex', 'chatgpt', 'grok', 'agent']);
function normalize(evt) {
  if (LOCAL_AGENT_SOURCES.has(evt?.naighbors_source)) {
    if (typeof evt.session_id !== 'string' || !evt.session_id.trim()) return null;
    evt = { ...evt, session_id: `${evt.naighbors_source}:${evt.session_id}`, transcript_path: undefined };
    if (evt.naighbors_source === 'grok' && evt.hook_event_name === 'Notification' &&
        evt.notification_type && evt.notification_type !== 'permission_prompt') return null;
    if (evt.naighbors_source === 'codex' && evt.hook_event_name === 'Interrupt') {
      evt = { ...evt, hook_event_name: 'Stop', last_assistant_message: '' };
    }
  }
  if (evt && evt.naighbors_source !== 'kiro' && evt.hook_event_name === 'PermissionRequest') return asPermissionNotification(evt);
  if (!evt || evt.naighbors_source !== 'kiro') return evt;
  const type = KIRO_EVENTS[String(evt.hook_event_name || '').toLowerCase()];
  if (!type) return { ...evt, hook_event_name: null }; // file, task and compaction triggers: nothing to show
  const out = {
    ...evt,
    hook_event_name: type,
    session_id: `kiro:${evt.session_id || evt.cwd || 'unknown'}`,
    kiro_session_id: evt.session_id || null,
    transcript_path: undefined,
  };
  if (typeof evt.assistant_response === 'string' && evt.last_assistant_message == null) {
    out.last_assistant_message = evt.assistant_response;
  }
  return type === 'PermissionRequest' ? asPermissionNotification(out) : out;
}

function getSession(evt, create = true) {
  const id = evt.session_id || 'unknown';
  const label = LOCAL_AGENT_SOURCES.has(evt.naighbors_source) && typeof evt.name === 'string' ? trunc(evt.name, 60) : '';
  let s = sessions.get(id);
  if (!s && !create) return null;
  if (!s) {
    s = {
      id,
      name: base(evt.cwd) || 'session',
      cwd: evt.cwd || '',
      seat: seatCounter++,
      state: 'thinking', // thinking | working | needs-you | done  (a session appears with its first prompt)
      detail: 'Clocking in',
      tool: null,
      subagents: 0,
      tools: 0,
      startedAt: Date.now(),
      updatedAt: Date.now(),
      thinkingSince: Date.now(), // when the current think began (the banner's timer counts from it)
    };
    sessions.set(id, s);
  }
  if (evt.cwd) {
    s.cwd = evt.cwd;
    if (!s.label) s.name = base(evt.cwd);
  }
  if (label) s.name = s.label = label;
  // The macOS bundle id of the app the agent runs in (from hook.js), for /focus-app. Kept to bundle-id characters.
  if (typeof evt.naighbors_app === 'string' && /^[A-Za-z0-9.-]{1,200}$/.test(evt.naighbors_app)) s.app = evt.naighbors_app;
  refreshTitle(s, evt);
  return s;
}

// The title the Claude desktop app shows for this session lives in the transcript as the latest
// "custom-title" (set by the user or by Claude) or "ai-title" entry. Re-read at most every 3s.
function refreshTitle(s, evt) {
  if (evt.kiro_session_id) return refreshKiroTitle(s, evt.kiro_session_id);
  if (!evt.transcript_path || Date.now() - (s.titleAt || 0) < 3000) return;
  s.titleAt = Date.now();
  try {
    const fd = fs.openSync(evt.transcript_path, 'r');
    try {
      const size = fs.fstatSync(fd).size;
      const len = Math.min(size, 512 * 1024);
      const buf = Buffer.alloc(len);
      fs.readSync(fd, buf, 0, len, size - len);
      const lines = buf.toString('utf8').split('\n');
      for (let i = lines.length - 1; i >= 0; i--) {
        if (!lines[i].includes('-title"')) continue;
        let m;
        try { m = JSON.parse(lines[i]); } catch { continue; }
        const t = m.customTitle || m.aiTitle || m.title;
        if ((m.type === 'custom-title' || m.type === 'ai-title') && t) { s.title = trunc(String(t), 60); return; }
      }
    } finally { fs.closeSync(fd); }
  } catch {}
}

// Kiro (IDE and CLI) keeps each session's title, as shown in its session list, in
// ~/.kiro/sessions/<workspace hash>/sess_<id>/session.json. The hook payload has the id but not the
// folder, so look the folder up once, then re-read the title at most every 3s (Kiro renames a session
// after its first prompt, and you can rename it yourself).
const KIRO_SESSIONS = path.join(process.env.KIRO_HOME || path.join(os.homedir(), '.kiro'), 'sessions');
function findKiroSessionFile(id) {
  const name = String(id).startsWith('sess_') ? String(id) : `sess_${id}`;
  if (name.includes('/') || name.includes('\\') || name.includes('..')) return null;
  for (const dir of fs.readdirSync(KIRO_SESSIONS)) {
    const file = path.join(KIRO_SESSIONS, dir, name, 'session.json');
    if (fs.existsSync(file)) return file;
  }
  return null;
}
function refreshKiroTitle(s, id) {
  if (Date.now() - (s.titleAt || 0) < 3000) return;
  s.titleAt = Date.now();
  try {
    s.kiroFile = s.kiroFile || findKiroSessionFile(id);
    if (!s.kiroFile) return; // not written yet: try again on a later event
    const t = JSON.parse(fs.readFileSync(s.kiroFile, 'utf8')).title;
    if (typeof t === 'string' && t.trim()) s.title = trunc(t, 60);
  } catch { s.kiroFile = null; }
}

// Kiro logs each session's conversation next to session.json, in messages.jsonl. Two things we need
// are only there: the reply text (Kiro IDE's Stop event doesn't carry it, but the reply is written
// before Stop fires) and open prompts waiting on you (a tool approval is a "pending_interaction" until
// its "interaction_resolved"). Read the tail, oldest to newest.
function readKiroMessages(s) {
  try {
    const file = path.join(path.dirname(s.kiroFile), 'messages.jsonl');
    const fd = fs.openSync(file, 'r');
    try {
      const size = fs.fstatSync(fd).size;
      const len = Math.min(size, 256 * 1024);
      const buf = Buffer.alloc(len);
      fs.readSync(fd, buf, 0, len, size - len);
      const pending = new Map();
      let lastAssistant = '';
      for (const line of buf.toString('utf8').split('\n')) {
        if (!/"(assistant|pending_interaction|interaction_resolved|turn_start|turn_end)"/.test(line)) continue;
        let p;
        try { p = JSON.parse(line).payload; } catch { continue; } // the first line may be cut off
        if (!p) continue;
        const key = p._meta?.kiro?.askId || p.toolCallId;
        if (p.type === 'assistant') {
          const c = p.content;
          const text = typeof c === 'string' ? c
            : Array.isArray(c) ? c.map((x) => (typeof x === 'string' ? x : x?.text || '')).join('\n') : '';
          if (text.trim()) lastAssistant = text;
        } else if (p.type === 'pending_interaction') pending.set(key, { ...p, key });
        else if (p.type === 'interaction_resolved') pending.delete(key);
        else if (p.type === 'turn_start' || p.type === 'turn_end') pending.clear(); // nothing from an earlier turn is still waiting
      }
      return { lastAssistant, pending: [...pending.values()].pop() || null };
    } finally { fs.closeSync(fd); }
  } catch { return null; }
}

// Watch open Kiro sessions for approval prompts. The PermissionRequest hook fires just before Kiro
// shows one, but it doesn't say when you answered, and it isn't reliable on every Kiro version.
function pollKiro(s) {
  let mtime;
  try { mtime = fs.statSync(path.join(path.dirname(s.kiroFile), 'messages.jsonl')).mtimeMs; } catch { return null; }
  if (mtime === s.kiroMtime) return null;
  s.kiroMtime = mtime;
  const m = readKiroMessages(s);
  if (!m) return null;
  if (m.pending && (s.kiroAsk !== m.pending.key || s.state !== 'needs-you')) {
    s.kiroAsk = m.pending.key;
    s.state = 'needs-you';
    s.doneAt = null;
    s.tool = null;
    s.detail = m.pending.interactionType === 'tool_approval'
      ? trunc(`Approve: ${m.pending.question || 'a tool call'}`, 60)
      : trunc(m.pending.question || 'Needs your answer', 60);
    s.kiroAskDetail = s.detail;
    return s.detail;
  }
  if (!m.pending && s.kiroAsk) {
    s.kiroAsk = null;
    // Only undo our own flag: a Stop that ended on a question since then keeps its needs-you.
    if (s.state === 'needs-you' && s.kiroAskDetail === s.detail) { s.state = 'thinking'; s.detail = 'Thinking…'; s.thinkingSince = Date.now(); }
    return 'Answered';
  }
  return null;
}


// Did the agent's last message end by asking the user something? Best effort: take the final
// assistant text from the transcript (or the hook payload, where Claude Code provides it) and look
// for a question mark in its last paragraph or last few characters.
function lastAssistantText(evt, s) {
  if (typeof evt.last_assistant_message === 'string') return evt.last_assistant_message;
  if (s?.kiroFile) return readKiroMessages(s)?.lastAssistant || '';
  try {
    const fd = fs.openSync(evt.transcript_path, 'r');
    try {
      const size = fs.fstatSync(fd).size;
      const len = Math.min(size, 256 * 1024);
      const buf = Buffer.alloc(len);
      fs.readSync(fd, buf, 0, len, size - len);
      const lines = buf.toString('utf8').split('\n').filter(Boolean);
      for (let i = lines.length - 1; i >= 0; i--) {
        let m;
        try { m = JSON.parse(lines[i]); } catch { continue; }
        const msg = m.message;
        if (m.type !== 'assistant' || !msg || !Array.isArray(msg.content)) continue;
        const texts = msg.content.filter((c) => c.type === 'text' && c.text && c.text.trim());
        if (texts.length) return texts[texts.length - 1].text;
      }
    } finally { fs.closeSync(fd); }
  } catch {}
  return '';
}
// Tolerant: a question mark anywhere in the last paragraph, or in the last QUESTION_TAIL_CHARS
// characters, counts. (The question needn't be the final sentence: "Which one? I'd pick A." still asks.)
const QUESTION_TAIL_CHARS = 200;
function endsWithQuestion(text) {
  const t = String(text).trim();
  if (!t) return false;
  const lastPara = t.split(/\n\s*\n/).pop();
  return lastPara.includes('?') || t.slice(-QUESTION_TAIL_CHARS).includes('?');
}

function finish(s) { s.state = 'done'; s.doneAt = Date.now(); s.tool = null; }

// The state machine: hook event -> character state.
function applyBrowserActivity(evt) {
  const details = { working: 'Generating a response', 'needs-you': 'Waiting for you', done: 'Your turn' };
  if (!['chatgpt', 'grok'].includes(evt.naighbors_source) ||
      typeof evt.state !== 'string' || !Object.hasOwn(details, evt.state)) return null;
  const s = getSession({ ...evt, name: evt.naighbors_source === 'chatgpt' ? 'ChatGPT browser tab' : 'Grok browser tab' },
    evt.state !== 'done');
  if (!s) return null;
  s.updatedAt = Date.now();
  s.browserActivity = true;
  if (s.state === evt.state) return null;
  if (evt.state === 'done') finish(s);
  else s.doneAt = null;
  s.state = evt.state;
  s.toolSince = null;
  s.detail = details[evt.state];
  return { type: 'BrowserActivity', session: s.name, sessionId: s.id, text: s.detail };
}

function apply(evt) {
  const type = evt?.hook_event_name;
  if (!type) return null;
  if (type === 'BrowserActivity') return applyBrowserActivity(evt);

  if (type === 'SessionEnd') {
    const s = sessions.get(evt.session_id);
    sessions.delete(evt.session_id);
    return { type, session: s?.name || evt.session_id, text: 'Clocked out' };
  }

  // An apartment appears with the session's first prompt, not when it merely opens. Events from sessions
  // we don't know (a late idle Notification, a Stop after we sent the resident home) never create one;
  // work events do, so a server restarted mid-session picks the session back up.
  if (type === 'SessionStart') return null;
  const creates = type === 'UserPromptSubmit' || type === 'PreToolUse' || type === 'PostToolUse';
  const s = getSession(evt, creates);
  if (!s) return null;
  let text = '';

  // A background tool never undoes "needs you" or "your turn": the agent is still waiting on you.
  if ((type === 'PreToolUse' || type === 'PostToolUse') && BACKGROUND_TOOLS.has(evt.tool_name)
    && (s.state === 'done' || s.state === 'needs-you')) return null;

  switch (type) {
    case 'UserPromptSubmit':
      s.state = 'thinking';
      s.thinkingSince = Date.now();
      s.doneAt = null;
      s.detail = 'Thinking…';
      text = `New task: ${trunc(evt.prompt, 60)}`;
      break;
    case 'PreToolUse':
      s.doneAt = null;
      s.tool = evt.tool_name;
      s.tools++;
      if (QUESTION_TOOLS.has(evt.tool_name)) {
        s.state = 'needs-you';
        s.detail = 'Asking you a question';
      } else if (s.kiroAsk) {
        // Kiro runs tools in parallel: another tool starting doesn't answer the approval still open.
        if (SUBAGENT_TOOLS.has(evt.tool_name)) s.subagents++;
        text = describeTool(evt.tool_name, evt.tool_input || {});
        break;
      } else {
        s.state = 'working';
        s.detail = describeTool(evt.tool_name, evt.tool_input || {});
        if (SUBAGENT_TOOLS.has(evt.tool_name)) s.subagents++;
        // Subagents legitimately run long; Kiro reports its approvals through the session poller.
        s.toolSince = SUBAGENT_TOOLS.has(evt.tool_name) || evt.kiro_session_id ? null : Date.now();
      }
      text = s.detail;
      break;
    case 'PostToolUse':
      if (SUBAGENT_TOOLS.has(evt.tool_name)) s.subagents = Math.max(0, s.subagents - 1);
      // Still mid-turn: drop back to thinking until the next tool or Stop. Not while a Kiro approval is
      // still open: a parallel tool finishing doesn't answer it (the poller clears it once you do).
      if (s.kiroAsk) break;
      if (s.state === 'working' || s.state === 'needs-you') { s.state = 'thinking'; s.thinkingSince = Date.now(); }
      s.tool = null;
      s.toolSince = null;
      break;
    case 'Notification':
      // "Waiting for your input" after a finished turn (or after a question we already flagged) adds nothing.
      if ((s.state === 'done' || s.state === 'needs-you') && /waiting for your input/i.test(evt.message || '')) {
        text = 'Waiting for your next prompt';
        break;
      }
      s.state = 'needs-you';
      s.detail = trunc(evt.message || 'Needs your attention', 60);
      text = s.detail;
      break;
    case 'Stop':
      if (endsWithQuestion(lastAssistantText(evt, s))) {
        // Finished, but with a question for you: that's a request for attention, not a finished task.
        s.state = 'needs-you';
        s.tool = null;
        s.detail = 'Asked you a question';
      } else {
        finish(s);
        s.detail = 'Your turn';
      }
      text = s.detail;
      break;
    case 'SubagentStop':
      text = 'A helper finished';
      break;
    default:
      text = type;
  }

  s.updatedAt = Date.now();
  return text ? { type, session: s.name, sessionId: s.id, text } : null;
}

function snapshot() {
  return { sessions: [...sessions.values()], log: log.slice(-50) };
}

function broadcast() {
  const msg = `data: ${JSON.stringify(snapshot())}\n\n`;
  for (const res of clients) res.write(msg);
}

function handleHook(req, res) {
  let body = '';
  req.on('data', (c) => {
    body += c;
    if (body.length > 1e6) req.destroy(); // ignore absurd payloads
  });
  req.on('end', () => {
    res.writeHead(204).end();
    let evt;
    try { evt = normalize(JSON.parse(body)); } catch { return; }
    const entry = apply(evt);
    if (entry) {
      log.push({ ...entry, at: Date.now() });
      if (log.length > MAX_LOG) log.shift();
    }
    broadcast();
  });
}

// The user dismisses a "needs you" callout to say they're done with that session. It counts as
// finished: the resident settles at the desk, then goes home after IDLE_SECS. A new prompt resumes it.
function handleDismiss(req, res) {
  let body = '';
  req.on('data', (c) => { body += c; if (body.length > 1e4) req.destroy(); });
  req.on('end', () => {
    let id;
    try { id = JSON.parse(body).id; } catch { return res.writeHead(400).end('bad request'); }
    const s = sessions.get(id);
    if (!s) return res.writeHead(404).end('no such session');
    if (s.state === 'needs-you') {
      finish(s);
      s.detail = 'Dismissed';
      s.updatedAt = Date.now();
      log.push({ type: 'Dismiss', session: s.name, sessionId: s.id, text: 'Dismissed', at: Date.now() });
      if (log.length > MAX_LOG) log.shift();
      broadcast();
    } else if (s.state === 'done') {
      // Already finished: skip the idle wait and send the resident home now. A new prompt moves them back in.
      sessions.delete(id);
      log.push({ type: 'Reaper', session: s.name, sessionId: id, text: 'Sent home', at: Date.now() });
      if (log.length > MAX_LOG) log.shift();
      broadcast();
    }
    res.writeHead(204).end();
  });
}

// Bring the clicked session's app forward. On macOS hook.js reports the app the agent runs in (Claude,
// Kiro IDE, or the terminal running Claude Code or Kiro CLI) and `open -b` activates it. Otherwise this
// falls back to the Claude desktop app (claude://code opens its Code tab). No documented link opens one
// specific session, so this only focuses the app. Done server-side so the browser doesn't prompt about the protocol.
function handleFocusApp(req, res) {
  let body = '';
  req.on('data', (c) => { body += c; if (body.length > 1e4) req.destroy(); });
  req.on('end', () => {
    let id;
    try { id = body ? JSON.parse(body).id : null; } catch {}
    const app = id != null && sessions.get(id)?.app;
    if (typeof id === 'string' && LOCAL_AGENT_SOURCES.has(id.split(':')[0]) &&
      (process.platform !== 'darwin' || !app)) {
      res.writeHead(204).end();
      return;
    }
    const url = 'claude://code';
    const [cmd, args] = process.platform === 'darwin' ? ['open', app ? ['-b', app] : [url]]
      : process.platform === 'win32' ? ['cmd', ['/c', 'start', '', url]] : ['xdg-open', [url]];
    const child = require('child_process').spawn(cmd, args, { stdio: 'ignore', detached: true, windowsHide: true });
    child.on('error', () => {});
    child.unref();
    res.writeHead(204).end();
  });
}

const INDEX = path.join(__dirname, 'index.html');
const CLIPS = path.join(__dirname, 'apartment-assets');
const CLIP_TYPES = { '.mp4': 'video/mp4', '.png': 'image/png', '.webp': 'image/webp', '.json': 'application/json' };

// Static files for the video apartments, limited to the apartment-assets folder.
function serveClip(req, res) {
  let rel;
  try { rel = decodeURIComponent(req.url.split('?')[0].slice('/apartment-assets/'.length)); }
  catch { return res.writeHead(400).end('bad request'); }
  const file = path.resolve(CLIPS, rel);
  const type = CLIP_TYPES[path.extname(file).toLowerCase()];
  if (!file.startsWith(CLIPS + path.sep) || !type) return res.writeHead(404).end('not found');
  fs.stat(file, (err, st) => {
    if (err || !st.isFile()) return res.writeHead(404).end('not found');
    res.writeHead(200, { 'content-type': type, 'content-length': st.size, 'cache-control': 'no-cache' });
    fs.createReadStream(file).pipe(res);
  });
}

const server = http.createServer((req, res) => {
  if (req.method === 'GET' && req.url === '/health') {
    res.writeHead(204, { 'x-naighbors': 'ready', 'cache-control': 'no-store' }).end();
    return;
  }
  if (req.method === 'POST' && req.url === '/hook') return handleHook(req, res);
  if (req.method === 'POST' && req.url === '/dismiss') return handleDismiss(req, res);
  if (req.method === 'POST' && req.url === '/focus-app') return handleFocusApp(req, res);

  if (req.method === 'GET' && req.url.startsWith('/apartment-assets/')) return serveClip(req, res);

  if (req.method === 'GET' && (req.url === '/clip-preview' || req.url.startsWith('/clip-preview?'))) {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    return fs.createReadStream(path.join(__dirname, 'tools', 'clip-preview.html')).pipe(res);
  }

  if (req.method === 'GET' && req.url === '/minimap-lab') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    return fs.createReadStream(path.join(__dirname, 'tools', 'minimap-lab.html')).pipe(res);
  }

  if (req.method === 'GET' && req.url === '/bird-lab') {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    return fs.createReadStream(path.join(__dirname, 'tools', 'bird-lab.html')).pipe(res);
  }

  if (req.method === 'GET' && req.url.startsWith('/assets/')) {
    const dir = path.join(__dirname, 'assets');
    const file = path.resolve(dir, decodeURIComponent(req.url.split('?')[0].slice('/assets/'.length)));
    const type = { '.png': 'image/png', '.woff2': 'font/woff2', '.wav': 'audio/wav', '.mp4': 'video/mp4' }[path.extname(file).toLowerCase()];
    if (!file.startsWith(dir + path.sep) || !type) return res.writeHead(404).end('not found');
    return fs.stat(file, (err, st) => {
      if (err || !st.isFile()) return res.writeHead(404).end('not found');
      res.writeHead(200, { 'content-type': type, 'content-length': st.size, 'cache-control': 'no-cache' });
      fs.createReadStream(file).pipe(res);
    });
  }

  if (req.method === 'GET' && req.url === '/events') {
    res.writeHead(200, {
      'content-type': 'text/event-stream',
      'cache-control': 'no-cache',
      connection: 'keep-alive',
    });
    res.write(`data: ${JSON.stringify(snapshot())}\n\n`);
    clients.add(res);
    req.on('close', () => clients.delete(res));
    return;
  }

  if (req.method === 'GET' && req.url === '/state') {
    res.writeHead(200, { 'content-type': 'application/json' });
    return res.end(JSON.stringify(snapshot(), null, 2));
  }

  if (req.method === 'GET' && (req.url === '/' || req.url === '/index.html')) {
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    return fs.createReadStream(INDEX).pipe(res);
  }

  res.writeHead(404).end('not found');
});

// Housekeeping: send finished sessions home after IDLE_SECS, treat a long-silent turn as finished
// (an interrupted turn fires no Stop), and drop sessions that went silent for good.
setInterval(() => {
  const now = Date.now();
  let changed = false;
  for (const [id, s] of sessions) {
    const quiet = (now - s.updatedAt) / 1000;
    // Browser tabs send periodic activity updates. Give throttled background tabs time to recover.
    const stale = s.browserActivity && s.state !== 'done' ? Math.min(STALE_SECS, 150) : STALE_SECS;
    if (s.state === 'done' && now - s.doneAt >= IDLE_SECS * 1000 || quiet >= stale) {
      sessions.delete(id);
      log.push({ type: 'Reaper', session: s.name, sessionId: id, text: 'Went home', at: now });
      changed = true;
    } else if ((s.state === 'thinking' || s.state === 'working') && quiet >= QUIET_SECS) {
      finish(s);
      s.detail = 'Gone quiet';
      changed = true;
    } else if (s.state === 'working' && s.toolSince && now - s.toolSince >= STALLED_TOOL_SECS * 1000) {
      s.toolSince = null; // once per tool call
      s.state = 'needs-you';
      s.detail = STALLED_TOOL_DETAIL;
      log.push({ type: 'StalledTool', session: s.name, sessionId: id, text: s.detail, at: now });
      if (log.length > MAX_LOG) log.shift();
      changed = true;
    }
  }
  if (changed) broadcast();
}, 2000).unref();

setInterval(() => {
  let changed = false;
  for (const s of sessions.values()) {
    if (!s.kiroFile) continue;
    const text = pollKiro(s);
    if (!text) continue;
    s.updatedAt = Date.now();
    log.push({ type: 'KiroPrompt', session: s.name, sessionId: s.id, text, at: Date.now() });
    if (log.length > MAX_LOG) log.shift();
    changed = true;
  }
  if (changed) broadcast();
}, 1000).unref();

// Keep SSE connections alive through proxies/sleep.
setInterval(() => { for (const r of clients) r.write(': ping\n\n'); }, 15000).unref();

server.listen(PORT, '127.0.0.1', () => {
  console.log(`NAIghbors running at http://127.0.0.1:${PORT}`);
});
