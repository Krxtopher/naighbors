const portInput = document.querySelector('#port');
const status = document.querySelector('output');

chrome.storage.local.get('port').then(({ port }) => {
  portInput.value = port ?? '';
});

document.querySelector('form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (portInput.value) await chrome.storage.local.set({ port: portInput.valueAsNumber });
  else await chrome.storage.local.remove('port');
  status.textContent = 'Saved.';
});
