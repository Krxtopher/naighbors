const sources = new Map([
  ['https://chatgpt.com', 'chatgpt'],
  ['https://grok.com', 'grok'],
]);
const states = new Set(['working', 'needs-you', 'done']);

chrome.runtime.onMessage.addListener((message, sender, respond) => {
  const source = sources.get(sender.origin);
  if (message?.type !== 'activity' || !source || sender.frameId !== 0 ||
      sender.tab?.id == null || !sender.documentId || !states.has(message.state)) return;

  (async () => {
    const { port } = await chrome.storage.local.get('port');
    if (port != null && (!Number.isInteger(port) || port < 1 || port > 65535)) return false;
    const signal = AbortSignal.timeout(3000);
    const send = (target) => fetch(`http://127.0.0.1:${target}/hook`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        hook_event_name: 'BrowserActivity',
        naighbors_source: source,
        session_id: `browser-${sender.tab.id}-${sender.documentId}`,
        state: message.state,
      }),
      redirect: 'error',
      signal,
    });
    if (port != null) return (await send(port)).ok;

    // Check the listeners before sending activity so a failed request cannot
    // report the same tab to both servers.
    for (const target of [4747, 4748]) {
      const health = await fetch(`http://127.0.0.1:${target}/health`, {
        redirect: 'error', signal,
      }).catch(() => null);
      if (health?.headers.get('x-naighbors') === 'ready') return (await send(target)).ok;
    }
    return false;
  })().then(respond, () => respond(false));
  return true;
});
