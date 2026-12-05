// Inspect controls only. Prompt text, responses, URLs and credentials stay in the browser.
const runningControls = [
  'button[data-testid="stop-button"]',
  'button[data-testid="stop-generating-button"]',
  'button[aria-label="Stop generating" i]',
  'button[aria-label="Stop response" i]',
  'button[aria-label="Stop task" i]',
  'button[aria-label="Stop generation" i]',
  'button[aria-label="Stop" i]',
].join(',');
const attentionControls = [
  'button[data-testid="take-over-button"]',
  'button[aria-label="Take over browser" i]',
  'button[aria-label="Resume task" i]',
].join(',');

function visibleControl(selector) {
  return Array.from(document.querySelectorAll(selector)).some((control) => {
    return !control.disabled && control.getClientRects().length > 0 &&
      !control.closest('[hidden], [aria-hidden="true"], [inert]') &&
      getComputedStyle(control).visibility === 'visible';
  });
}

let active = false;
let lastSent = '';
let sentAt = 0;
let quietSince = null;
let sending = false;

async function scan() {
  if (sending) return;
  const state = visibleControl(attentionControls) ? 'needs-you' :
    visibleControl(runningControls) ? 'working' : 'done';
  const now = Date.now();
  if (state === 'done') {
    if (!active) return;
    quietSince ??= now;
    // A control can disappear briefly while the site rerenders or changes modes.
    if (now - quietSince < 1000) return;
  } else {
    active = true;
    quietSince = null;
  }
  if (state === lastSent && now - sentAt < 15000) return;
  sending = true;
  try {
    if (await chrome.runtime.sendMessage({ type: 'activity', state })) {
      lastSent = state;
      sentAt = now;
      if (state === 'done') active = false;
    }
  } catch {
    // Reload the tab after reinstalling the extension. Server downtime is retried.
  } finally {
    sending = false;
  }
}

let pending;
new MutationObserver(() => {
  pending ??= setTimeout(() => {
    pending = undefined;
    scan();
  }, 150);
}).observe(document.documentElement, {
  childList: true, subtree: true, attributes: true,
  attributeFilter: ['aria-label', 'aria-hidden', 'disabled', 'hidden', 'data-testid', 'class', 'style', 'inert'],
});
setInterval(scan, 2000);
scan();
