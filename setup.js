#!/usr/bin/env node
// Wires NAIghbors' hook relay into Claude Code and/or Kiro.
//
//   node setup.js [target]            print the hooks config (changes nothing)
//   node setup.js [target] --write    install the hooks (backs up first)
//   node setup.js [target] --remove   take NAIghbors' hooks back out (backs up first)
//
// target is claude (the default), kiro, or all.
//
// Claude Code: merges entries into ~/.claude/settings.json. Only entries whose command points at
// this folder's hook.js are touched; any hooks you already have are left alone.
// Kiro: writes its own file, ~/.kiro/hooks/naighbors.json, which both Kiro IDE and Kiro CLI (V3)
// load for every workspace. No other Kiro file is touched.

const fs = require('fs');
const os = require('os');
const path = require('path');

// Forward slashes work in Git Bash, cmd and PowerShell alike.
const HOOK = path.join(__dirname, 'hook.js').split(path.sep).join('/');

const backup = (file) => {
  if (!fs.existsSync(file)) return;
  const copy = `${file}.bak-${new Date().toISOString().replace(/[:.]/g, '-')}`;
  fs.copyFileSync(file, copy);
  console.log(`Backed up ${file} to ${copy}`);
};

// ---- Claude Code ---------------------------------------------------------------------------------

const claude = (() => {
  const COMMAND = `node "${HOOK}"`;
  const SETTINGS = path.join(os.homedir(), '.claude', 'settings.json');
  // Tool events take a matcher; lifecycle events don't.
  const TOOL_EVENTS = ['PreToolUse', 'PostToolUse', 'PermissionRequest'];
  const OTHER_EVENTS = ['SessionStart', 'SessionEnd', 'UserPromptSubmit', 'Notification', 'Stop', 'SubagentStop'];

  const ours = (h) => typeof h?.command === 'string' && h.command.includes(HOOK) && !h.command.includes('--kiro');
  const entry = (withMatcher) => ({
    ...(withMatcher ? { matcher: '*' } : {}),
    hooks: [{ type: 'command', command: COMMAND, timeout: 5 }],
  });

  function hooksBlock() {
    const hooks = {};
    for (const e of TOOL_EVENTS) hooks[e] = [entry(true)];
    for (const e of OTHER_EVENTS) hooks[e] = [entry(false)];
    return hooks;
  }

  function stripOurs(hooks = {}) {
    for (const [event, groups] of Object.entries(hooks)) {
      if (!Array.isArray(groups)) continue;
      const kept = groups
        .map((g) => ({ ...g, hooks: (g.hooks || []).filter((h) => !ours(h)) }))
        .filter((g) => g.hooks.length);
      if (kept.length) hooks[event] = kept; else delete hooks[event];
    }
    return hooks;
  }

  function load() {
    if (!fs.existsSync(SETTINGS)) return {};
    return JSON.parse(fs.readFileSync(SETTINGS, 'utf8'));
  }

  return {
    name: 'Claude Code',
    preview() {
      console.log(`Claude Code: add this under "hooks" in ${SETTINGS} (or run: node setup.js claude --write)\n`);
      console.log(JSON.stringify({ hooks: hooksBlock() }, null, 2));
    },
    apply(write) {
      let settings;
      try { settings = load(); }
      catch (e) { console.error(`Couldn't parse ${SETTINGS}: ${e.message}\nFix it by hand, then re-run.`); return false; }
      settings.hooks = stripOurs(settings.hooks || {});
      if (write) {
        for (const [event, groups] of Object.entries(hooksBlock())) {
          settings.hooks[event] = [...(settings.hooks[event] || []), ...groups];
        }
      }
      if (!Object.keys(settings.hooks).length) delete settings.hooks;
      fs.mkdirSync(path.dirname(SETTINGS), { recursive: true });
      backup(SETTINGS);
      fs.writeFileSync(SETTINGS, JSON.stringify(settings, null, 2) + '\n');
      console.log(write
        ? `NAIghbors hooks added to ${SETTINGS}. New Claude Code sessions will report in.`
        : `NAIghbors hooks removed from ${SETTINGS}.`);
      return true;
    },
  };
})();

// ---- Kiro ----------------------------------------------------------------------------------------

const kiro = (() => {
  const COMMAND = `node "${HOOK}" --kiro`;
  const FILE = path.join(os.homedir(), '.kiro', 'hooks', 'naighbors.json');
  // PermissionRequest needs Kiro IDE 1.4.236+ or Kiro CLI 3.4.0+.
  const TRIGGERS = ['SessionStart', 'UserPromptSubmit', 'PreToolUse', 'PostToolUse', 'PermissionRequest', 'Stop', 'SessionEnd'];

  const config = () => ({
    version: 'v1',
    hooks: TRIGGERS.map((trigger) => ({
      name: `naighbors-${trigger}`,
      description: 'Reports this session to the NAIghbors building (local only). Prints nothing and never blocks.',
      trigger,
      timeout: 5,
      action: { type: 'command', command: COMMAND },
    })),
  });

  return {
    name: 'Kiro',
    preview() {
      console.log(`Kiro: save this as ${FILE} (or run: node setup.js kiro --write)\n`);
      console.log(JSON.stringify(config(), null, 2));
    },
    apply(write) {
      if (!write) {
        if (!fs.existsSync(FILE)) { console.log(`No NAIghbors hooks file at ${FILE}; nothing to remove.`); return true; }
        backup(FILE);
        fs.unlinkSync(FILE);
        console.log(`NAIghbors hooks removed (${FILE}).`);
        return true;
      }
      fs.mkdirSync(path.dirname(FILE), { recursive: true });
      backup(FILE);
      fs.writeFileSync(FILE, JSON.stringify(config(), null, 2) + '\n');
      console.log(`NAIghbors hooks written to ${FILE}. New Kiro IDE and Kiro CLI sessions will report in.`);
      return true;
    },
  };
})();

// ---- CLI -----------------------------------------------------------------------------------------

const args = process.argv.slice(2);
const mode = args.find((a) => a.startsWith('--'));
const target = args.find((a) => !a.startsWith('--')) || 'claude';
const targets = { claude: [claude], kiro: [kiro], all: [claude, kiro] }[target];

if (!targets || (mode && mode !== '--write' && mode !== '--remove')) {
  console.error('Usage: node setup.js [claude|kiro|all] [--write|--remove]');
  process.exit(1);
}

let ok = true;
for (const t of targets) {
  if (mode) ok = t.apply(mode === '--write') && ok;
  else t.preview();
  console.log('');
}
if (mode === '--write' && ok) console.log('Start the server with: node server.js');
process.exit(ok ? 0 : 1);
