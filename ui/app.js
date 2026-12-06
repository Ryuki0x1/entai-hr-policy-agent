'use strict';

const form = document.querySelector('#ask-form');
const question = document.querySelector('#question');
const submit = document.querySelector('#submit');
const error = document.querySelector('#form-error');
const result = document.querySelector('#result');
const live = document.querySelector('#live-status');
const sources = document.querySelector('#sources');
const statusLabel = document.querySelector('#model-status');
const domain = document.querySelector('#domain');
const examples = document.querySelector('#examples');
const description = document.querySelector('#domain-description');
fetch('/api/demo-company').then(r => { if (!r.ok) throw new Error(); return r.json(); }).then(data => {
  document.querySelector('#demo-company').textContent = data.company.name + ' · fictional';
  const select = document.querySelector('#employee-id');
  for (const employee of data.employees) {
    const option = Array.from(select.options).find(item => item.value === employee.employee_id);
    if (option) option.textContent = `${employee.name} · ${employee.employee_id}`;
  }
}).catch(() => {});
let domains = [];
let askGeneration = 0;
let askPending = false;

function invalidateAsk() {
  const hadResult = !result.hidden || askPending;
  askGeneration += 1;
  result.hidden = true;
  error.hidden = true;
  error.textContent = '';
  if (hadResult) live.textContent = 'The question or response mode changed. Search again for an updated result.';
}

question.addEventListener('input', invalidateAsk);
for (const input of form.querySelectorAll('input[name="mode"]')) {
  input.addEventListener('change', invalidateAsk);
}
const exampleQuestions = {
  hr: [
    ['Annual leave allowance', 'What is the sample annual leave allowance per calendar year?'],
    ['Domestic hotel cap', 'What is the hotel accommodation nightly cap for a domestic stay?'],
    ['Maternity leave allowance', 'What does the maternity leave policy provide?'],
    ['Test: missing adoption policy', 'What does the adoption leave policy provide?']
  ],
  it: [
    ['Password reset', 'How do I reset my password?'],
    ['Lost device', 'What should I do if I lose a work device?'],
    ['Test: HR question in IT', 'What is the annual leave allowance?']
  ]
};

function updateDomain() {
  invalidateAsk();
  question.value = '';
  document.querySelector('#hr-panel').hidden = domain.value !== 'hr';
  result.hidden = true;
  error.hidden = true;
  error.textContent = '';
  live.textContent = '';
  const selected = domains.find(item => item.id === domain.value);
  description.textContent = selected?.description || '';
  question.placeholder = domain.value === 'it' ? 'For example, how do I reset my password?' : 'For example, how do I request annual leave?';
  examples.replaceChildren();
  for (const [label, text] of exampleQuestions[domain.value] || []) {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = label;
    button.addEventListener('click', () => { invalidateAsk(); question.value = text; question.focus(); });
    examples.append(button);
  }
}

domain.addEventListener('change', updateDomain);
fetch('/api/domains').then(response => {
  if (!response.ok) throw new Error('Could not load policy areas. Refresh the page to try again.');
  return response.json();
}).then(data => {
  domains = Array.isArray(data.domains) ? data.domains.filter(item => item && typeof item.id === 'string' && typeof item.name === 'string') : [];
  if (!domains.length) throw new Error('No policy areas are available. Refresh the page to try again.');
  domain.replaceChildren();
  for (const item of domains) {
    const option = document.createElement('option');
    option.value = item.id;
    option.textContent = item.name;
    domain.append(option);
  }
  if (domains.some(item => item.id === 'hr')) domain.value = 'hr';
  domain.disabled = false;
  submit.disabled = false;
  updateDomain();
}).catch(() => {
  error.textContent = 'Could not load policy areas. Refresh the page to try again.';
  error.hidden = false;
  live.textContent = 'Policy areas could not be loaded.';
});

fetch('/api/status').then(response => {
  if (!response.ok) throw new Error('Status unavailable');
  return response.json();
}).then(data => {
  statusLabel.textContent = data.model ? `Model: ${data.model}` : 'No model configured';
}).catch(() => { statusLabel.textContent = 'Model status unavailable'; });

function renderSources(evidence, citations) {
  sources.replaceChildren();
  const items = Array.isArray(evidence) ? evidence : [];
  document.querySelector('#source-count').textContent = `${items.length} ${items.length === 1 ? 'source' : 'sources'}`;
  if (!items.length) {
    const empty = document.createElement('p');
    empty.className = 'timing';
    empty.textContent = 'No supporting sources were found.';
    sources.append(empty);
    return;
  }
  items.forEach(item => {
    const details = document.createElement('details');
    details.className = 'source';
    const summary = document.createElement('summary');
    const cited = Array.isArray(citations) && citations.includes(item.id);
    summary.textContent = `${item.title || 'Untitled source'}${item.id ? ` [${item.id}]` : ''}${cited ? ' — cited' : ''}`;
    const body = document.createElement('div');
    body.className = 'source-body';
    const meta = document.createElement('div');
    meta.className = 'source-meta';
    meta.textContent = [item.source, item.version ? `Version ${item.version}` : ''].filter(Boolean).join(' · ');
    const text = document.createElement('div');
    text.textContent = item.text || '';
    body.append(meta, text);
    details.append(summary, body);
    sources.append(details);
  });
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (askPending) return;
  const value = question.value.trim();
  if (!value) {
    error.textContent = 'Enter a question to continue.';
    error.hidden = false;
    question.focus();
    return;
  }
  error.hidden = true;
  result.hidden = true;
  const generation = ++askGeneration;
  askPending = true;
  submit.disabled = true;
  const requestDomain = domain.value;
  domain.disabled = true;
  submit.textContent = 'Finding an answer…';
  live.textContent = 'Finding an answer. Please wait.';
  const mode = form.elements.mode.value;
  try {
    const response = await fetch('/api/ask', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: value, mode, domain: requestDomain })
    });
    let data;
    try { data = await response.json(); } catch { throw new Error('The service returned an invalid response. Try again.'); }
    if (!response.ok) throw new Error(typeof data.error === 'string' ? data.error : 'The request could not be completed.');
    if (generation !== askGeneration || domain.value !== requestDomain) return;
    const answer = document.querySelector('#answer');
    const note = document.querySelector('#answer-note');
    document.querySelector('#result-heading').textContent = mode === 'model' ? 'Policy answer' : 'Policy excerpts';
    const statuses = { answered: 'Answer ready', insufficient_evidence: 'More information needed', model_unavailable: 'Model unavailable' };
    document.querySelector('#result-status').textContent = statuses[data.status] || String(data.status || 'Result ready').replaceAll('_', ' ');
    answer.textContent = mode === 'model' ? (data.answer || data.message || 'No answer is available.') : (data.message || 'Review the source excerpts below.');
    note.hidden = mode !== 'model' || !data.answer;
    renderSources(data.evidence, data.citations);
    const times = [];
    if (typeof data.retrieval_ms === 'number') times.push(`Retrieval: ${Math.round(data.retrieval_ms)} ms`);
    if (mode === 'model' && typeof data.model_ms === 'number') times.push(`Model: ${Math.round(data.model_ms)} ms`);
    if (mode === 'model' && data.model) times.push(`Model: ${data.model}`);
    document.querySelector('#timing').textContent = times.join(' · ');
    result.hidden = false;
    live.textContent = 'Result ready.';
  } catch (err) {
    if (generation !== askGeneration || domain.value !== requestDomain) return;
    error.textContent = err.message || 'Could not reach the policy service. Try again.';
    error.hidden = false;
    live.textContent = 'Could not complete the request.';
  } finally {
    askPending = false;
    submit.disabled = false;
    domain.disabled = false;
    submit.textContent = 'Find an answer ↗';
  }
});


// HR requests use a reviewable proposal before the local side effect.
const hrForm = document.querySelector('#hr-form');
const hrPrepare = document.querySelector('#hr-prepare');
const hrConfirm = document.querySelector('#hr-confirm');
const hrReview = document.querySelector('#hr-review');
const hrMessage = document.querySelector('#hr-message');
const hrRequests = document.querySelector('#hr-requests');
let proposal = null;
let hrBusy = false;
let sessionToken = null;

async function hrJson(url, options) {
  const response = await fetch(url, options);
  let data;
  try { data = await response.json(); } catch { throw new Error('The service returned an invalid response.'); }
  if (!response.ok) throw new Error(typeof data.error === 'string' ? data.error : 'The request could not be completed.');
  return data;
}

async function hrPost(path, payload) {
  if (!sessionToken) {
    const session = await hrJson('/api/hr/session');
    if (typeof session.token !== 'string' || !session.token) throw new Error('Could not start the HR demo session.');
    sessionToken = session.token;
  }
  return hrJson(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Entai-Token': sessionToken }, body: JSON.stringify(payload) });
}

async function loadHrRequests() {
  try {
    const data = await hrJson('/api/hr/requests');
    if (!Array.isArray(data.requests)) throw new Error('Invalid request list.');
    hrRequests.replaceChildren();
    if (!data.requests.length) {
      const empty = document.createElement('p');
      empty.className = 'muted';
      empty.textContent = 'No requests yet. Prepare one above to get started.';
      hrRequests.append(empty);
      return;
    }
    for (const item of data.requests) {
      const row = document.createElement('div');
      row.className = 'request-row';
      const info = document.createElement('div');
      const title = document.createElement('strong');
      title.textContent = String(item.summary || 'Untitled request');
      const meta = document.createElement('small');
      meta.textContent = `${item.employee_id || ''} · ${item.id || ''}`;
      const state = document.createElement('span');
      state.className = 'request-state';
      state.textContent = String(item.status || 'Unknown');
      info.append(title, meta);
      row.append(info, state);
      hrRequests.append(row);
    }
  } catch {
    hrRequests.replaceChildren();
    const message = document.createElement('p');
    message.className = 'form-error';
    message.textContent = 'Could not load requests. Use Refresh to try again.';
    hrRequests.append(message);
  }
}

function setHrBusy(busy) {
  hrBusy = busy;
  hrPrepare.disabled = busy;
  hrConfirm.disabled = busy;
}

hrForm.addEventListener('submit', async event => {
  event.preventDefault();
  if (hrBusy) return;
  const summary = document.querySelector('#hr-summary').value.trim();
  if (!summary || summary.length > 500) {
    hrMessage.textContent = 'Enter a request summary of up to 500 characters.';
    return;
  }
  setHrBusy(true);
  hrMessage.textContent = 'Preparing request…';
  try {
    const data = await hrPost('/api/hr/propose', { employee_id: document.querySelector('#employee-id').value, summary });
    if (!['id', 'employee_id', 'summary', 'digest'].every(key => typeof data[key] === 'string' && data[key])) throw new Error('The service returned an incomplete proposal.');
    proposal = { id: data.id, employee_id: data.employee_id, summary: data.summary, digest: data.digest };
    for (const [key, selector] of Object.entries({ id: '#review-id', employee_id: '#review-employee', summary: '#review-summary', digest: '#review-digest' })) document.querySelector(selector).textContent = proposal[key];
    hrReview.hidden = false;
    hrMessage.textContent = 'Review the proposal before confirming.';
  } catch (err) {
    hrMessage.textContent = err.message || 'Could not prepare the request. Try again.';
  } finally { setHrBusy(false); }
});

hrConfirm.addEventListener('click', async () => {
  if (hrBusy || !proposal) return;
  setHrBusy(true);
  hrMessage.textContent = 'Confirming request…';
  try {
    await hrPost('/api/hr/confirm', { id: proposal.id, digest: proposal.digest });
    proposal = null;
    hrReview.hidden = true;
    hrForm.reset();
    hrMessage.textContent = 'Request confirmed and recorded locally.';
    document.querySelector('#hr-summary').focus();
    await loadHrRequests();
  } catch (err) {
    hrMessage.textContent = err.message || 'Could not confirm the request. You can try again.';
  } finally { setHrBusy(false); }
});

document.querySelector('#hr-refresh').addEventListener('click', loadHrRequests);
loadHrRequests();

// A preview is tied to the exact selected fictional file and version.
const importForm = document.querySelector('#import-form');
const importFile = document.querySelector('#import-file');
const importVersion = document.querySelector('#import-version');
const importFictional = document.querySelector('#import-fictional');
const importReview = document.querySelector('#import-review');
const importMessage = document.querySelector('#import-message');
const importSections = document.querySelector('#import-sections');
const importWarnings = document.querySelector('#import-warnings');
const importPreviewButton = document.querySelector('#import-preview-button');
const importDownload = document.querySelector('#import-download');
let importGeneration = 0;
let importPreview = null;
let importBusy = false;

function invalidateImport() {
  importGeneration += 1;
  importPreview = null;
  importReview.hidden = true;
  importSections.replaceChildren();
  importWarnings.replaceChildren();
  importMessage.textContent = '';
  document.querySelector('#snapshot-publish').disabled = true;
}

for (const field of [importFile, importVersion, importFictional]) {
  field.addEventListener(field === importVersion ? 'input' : 'change', invalidateImport);
}

function renderImport(data) {
  importSections.replaceChildren();
  importWarnings.replaceChildren();
  document.querySelector('#import-count').textContent = `${data.policies.length} ${data.policies.length === 1 ? 'section' : 'sections'}`;
  for (const warning of data.warnings) {
    const p = document.createElement('p');
    p.textContent = String(warning);
    importWarnings.append(p);
  }
  for (const item of data.policies) {
    const section = document.createElement('article');
    section.className = 'import-section';
    const title = document.createElement('h4');
    title.textContent = item.title;
    const meta = document.createElement('p');
    meta.className = 'import-section-meta';
    meta.textContent = `${item.source} · ${item.version}`;
    const text = document.createElement('pre');
    text.textContent = item.text;
    section.append(title, meta, text);
    importSections.append(section);
  }
  importReview.hidden = false;
}

importForm.addEventListener('submit', async event => {
  event.preventDefault();
  if (importBusy) return;
  invalidateImport();
  const generation = importGeneration;
  const file = importFile.files[0];
  if (!file || !/\.(md|txt)$/i.test(file.name)) {
    importMessage.textContent = 'Choose a fictional .txt or .md file.';
    return;
  }
  if (!file.size || file.size > 256000) {
    importMessage.textContent = 'Choose a nonempty file no larger than 256 KB.';
    return;
  }
  if (!importFictional.checked || !importVersion.value.trim()) {
    importMessage.textContent = 'Enter a version and confirm the file is fictional.';
    return;
  }
  importBusy = true;
  importPreviewButton.disabled = true;
  importDownload.disabled = true;
  importMessage.textContent = 'Preparing preview…';
  try {
    let content;
    try { content = new TextDecoder('utf-8', { fatal: true }).decode(await file.arrayBuffer()); }
    catch { throw new Error('The file must contain valid UTF-8 text.'); }
    if (generation !== importGeneration) return;
    const payload = { synthetic: true, filename: file.name, content, version: importVersion.value };
    const data = await hrPost('/api/import/preview', payload);
    if (generation !== importGeneration) return;
    if (!data || data.synthetic_only !== true || !Array.isArray(data.policies) || !data.policies.length ||
        !Array.isArray(data.warnings) || typeof data.review_digest !== 'string' || !data.review_digest ||
        !data.policies.every(item => item && ['id', 'title', 'text', 'source', 'version'].every(key => typeof item[key] === 'string'))) {
      throw new Error('The service returned an incomplete preview.');
    }
    importPreview = { payload, digest: data.review_digest };
    renderImport(data);
    importMessage.textContent = 'Preview ready. Review each section before downloading.';
  } catch (err) {
    if (generation === importGeneration) {
      invalidateImport();
      importMessage.textContent = err.message || 'Could not preview the file. Try again.';
    }
  } finally {
    importBusy = false;
    importPreviewButton.disabled = false;
    importDownload.disabled = !importPreview;
    updateSnapshotButtons();
  }
});

importDownload.addEventListener('click', async () => {
  if (importBusy || !importPreview) return;
  const generation = importGeneration;
  const reviewed = importPreview;
  importBusy = true;
  importPreviewButton.disabled = true;
  importDownload.disabled = true;
  importMessage.textContent = 'Preparing candidate download…';
  try {
    const response = await fetch('/api/import/download', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Entai-Token': sessionToken },
      body: JSON.stringify({ ...reviewed.payload, digest: reviewed.digest })
    });
    let data;
    try { data = await response.json(); } catch { throw new Error('The service returned an invalid candidate.'); }
    if (!response.ok) throw new Error(typeof data.error === 'string' ? data.error : 'Could not prepare the candidate.');
    if (generation !== importGeneration) return;
    if (!Array.isArray(data) || !data.length) throw new Error('The service returned an invalid candidate.');
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2) + '\n'], { type: 'application/json' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'entai-policy-candidate.json';
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    importMessage.textContent = 'Candidate downloaded. The workspace policies have not changed.';
  } catch (err) {
    if (generation === importGeneration) {
      invalidateImport();
      importMessage.textContent = err.message || 'Could not download the candidate. Preview the file again.';
    }
  } finally {
    importBusy = false;
    importPreviewButton.disabled = false;
    importDownload.disabled = !importPreview;
    updateSnapshotButtons();
  }
});

// This workspace never changes the bundled HR/IT answer index.
const snapshotPublish = document.querySelector('#snapshot-publish');
const snapshotAvailability = document.querySelector('#snapshot-availability');
const snapshotControls = document.querySelector('#snapshot-controls');
const snapshotSelect = document.querySelector('#snapshot-select');
const snapshotActivate = document.querySelector('#snapshot-activate');
const snapshotRefresh = document.querySelector('#snapshot-refresh');
const snapshotActive = document.querySelector('#snapshot-active');
const snapshotDamaged = document.querySelector('#snapshot-damaged');
const snapshotMessage = document.querySelector('#snapshot-message');
const snapshotAsk = document.querySelector('#snapshot-ask-form');
const snapshotQuestion = document.querySelector('#snapshot-question');
const snapshotSearch = document.querySelector('#snapshot-search');
const snapshotResult = document.querySelector('#snapshot-result');
const snapshotSources = document.querySelector('#snapshot-sources');
let snapshotEnabled = false;
let snapshotBusy = false;
let activeSnapshot = null;
let snapshotGeneration = 0;

function clearSnapshotResult() {
  snapshotGeneration += 1;
  snapshotResult.hidden = true;
  snapshotSources.replaceChildren();
}

function updateSnapshotButtons() {
  snapshotPublish.disabled = !snapshotEnabled || snapshotBusy || importBusy || !importPreview;
  snapshotSelect.disabled = snapshotBusy || snapshotSelect.options.length === 0 || !snapshotSelect.value;
  snapshotActivate.disabled = snapshotBusy || !snapshotSelect.value;
  snapshotRefresh.disabled = snapshotBusy;
  snapshotSearch.disabled = snapshotBusy || !snapshotSelect.value;
}

async function loadSnapshots(preferredId = null) {
  const data = await hrJson('/api/snapshots');
  if (!data || typeof data.enabled !== 'boolean' || !Array.isArray(data.snapshots)) {
    throw new Error('The service returned an invalid version list.');
  }
  snapshotEnabled = data.enabled;
  snapshotControls.hidden = !snapshotEnabled;
  if (!snapshotEnabled) {
    snapshotAvailability.textContent = 'To enable this separate demo workspace, restart the server with --snapshot-workspace data/fictional-policy-workspace.';
    updateSnapshotButtons();
    return;
  }
  const valid = data.snapshots.filter(item => item && typeof item.id === 'string'
    && /^[a-f0-9]{64}$/.test(item.id) && typeof item.created_at === 'string'
    && Number.isInteger(item.section_count));
  if (valid.length !== data.snapshots.length) throw new Error('The service returned an invalid version list.');
  activeSnapshot = data.active && typeof data.active.id === 'string' ? data.active.id : null;
  const previous = preferredId || snapshotSelect.value;
  snapshotSelect.replaceChildren();
  if (!valid.length) {
    const option = document.createElement('option');
    option.value = '';
    option.textContent = 'No saved versions';
    snapshotSelect.append(option);
  } else {
    for (const item of valid) {
      const option = document.createElement('option');
      option.value = item.id;
      const versions = Array.isArray(item.versions) ? item.versions.filter(label => typeof label === 'string' && label.trim()) : [];
      const label = versions.length ? versions.join(', ') : 'Unlabelled version';
      option.textContent = `${label} · ${item.created_at} · ${item.section_count} sections · ${item.id.slice(0, 12)}${item.id === activeSnapshot ? ' · active' : ''}`;
      snapshotSelect.append(option);
    }
    snapshotSelect.value = valid.some(item => item.id === previous) ? previous : (activeSnapshot || valid[0].id);
  }
  snapshotAvailability.textContent = 'Fictional workspace enabled on this computer.';
  snapshotActive.textContent = activeSnapshot ? `Active version: ${activeSnapshot}` :
    data.active_unavailable ? 'The active version is unavailable. Choose a verified version.' :
    valid.length ? 'No version is active. Choose a saved version.' : 'No version is active. Publish a reviewed document to begin.';
  const damagedCount = Number.isInteger(data.damaged_count) && data.damaged_count >= 0 ? data.damaged_count : 0;
  snapshotDamaged.hidden = damagedCount === 0 && data.active_unavailable !== true;
  snapshotDamaged.textContent = snapshotDamaged.hidden ? '' :
    `${damagedCount} saved ${damagedCount === 1 ? 'version is' : 'versions are'} unavailable because their contents could not be verified.${data.active_unavailable ? ' The active version is unavailable; choose a verified version.' : ''}`;
  updateSnapshotButtons();
}

snapshotRefresh.addEventListener('click', async () => {
  if (snapshotBusy) return;
  snapshotBusy = true;
  updateSnapshotButtons();
  clearSnapshotResult();
  snapshotMessage.textContent = 'Refreshing versions…';
  try {
    await loadSnapshots();
    snapshotMessage.textContent = 'Version list refreshed.';
  } catch {
    snapshotEnabled = false;
    snapshotControls.hidden = true;
    snapshotAvailability.textContent = 'Could not refresh the fictional workspace. Reload the page.';
  } finally {
    snapshotBusy = false;
    updateSnapshotButtons();
  }
});

snapshotSelect.addEventListener('change', () => {
  clearSnapshotResult();
  snapshotMessage.textContent = '';
  updateSnapshotButtons();
});

snapshotQuestion.addEventListener('input', () => {
  clearSnapshotResult();
  snapshotMessage.textContent = '';
});

snapshotPublish.addEventListener('click', async () => {
  if (snapshotBusy || importBusy || !snapshotEnabled || !importPreview) return;
  const reviewed = importPreview;
  const generation = importGeneration;
  snapshotBusy = true;
  importBusy = true;
  importFile.disabled = true;
  importVersion.disabled = true;
  importFictional.disabled = true;
  importPreviewButton.disabled = true;
  importDownload.disabled = true;
  updateSnapshotButtons();
  clearSnapshotResult();
  importMessage.textContent = 'Publishing reviewed fictional version…';
  try {
    const data = await hrPost('/api/snapshots/publish', { ...reviewed.payload, digest: reviewed.digest });
    if (!data || typeof data.id !== 'string') throw new Error('The service returned an invalid version.');
    if (generation !== importGeneration) throw new Error('The preview changed. Refresh the version list to check the workspace.');
    await loadSnapshots(data.id);
    importMessage.textContent = 'Reviewed version published to the fictional workspace. Main HR policies are unchanged.';
    snapshotMessage.textContent = 'The published version is selected below.';
  } catch (err) {
    importMessage.textContent = err.message || 'Could not publish the version. Try again.';
    try { await loadSnapshots(); } catch { snapshotEnabled = false; snapshotControls.hidden = true; snapshotAvailability.textContent = 'Could not refresh the fictional workspace. Reload the page.'; }
  } finally {
    snapshotBusy = false;
    importBusy = false;
    importFile.disabled = false;
    importVersion.disabled = false;
    importFictional.disabled = false;
    importPreviewButton.disabled = false;
    importDownload.disabled = !importPreview;
    updateSnapshotButtons();
  }
});

snapshotActivate.addEventListener('click', async () => {
  if (snapshotBusy || !snapshotSelect.value) return;
  const selected = snapshotSelect.value;
  snapshotBusy = true;
  updateSnapshotButtons();
  clearSnapshotResult();
  snapshotMessage.textContent = 'Selecting version…';
  try {
    const data = await hrPost('/api/snapshots/activate', { snapshot_id: selected });
    if (!data || data.id !== selected) throw new Error('The selected version was not confirmed.');
    await loadSnapshots(selected);
    snapshotMessage.textContent = 'Selection saved. The current active version is shown above. Main HR policies are unchanged.';
  } catch (err) {
    snapshotMessage.textContent = err.message || 'Could not select the version. Try again.';
    try { await loadSnapshots(); } catch { snapshotEnabled = false; snapshotControls.hidden = true; snapshotAvailability.textContent = 'Could not refresh the fictional workspace. Reload the page.'; }
  } finally {
    snapshotBusy = false;
    updateSnapshotButtons();
  }
});

snapshotAsk.addEventListener('submit', async event => {
  event.preventDefault();
  if (snapshotBusy || !snapshotSelect.value) return;
  const selected = snapshotSelect.value;
  const value = snapshotQuestion.value.trim();
  if (!value || value.length > 2000) {
    snapshotMessage.textContent = 'Enter a question of up to 2000 characters.';
    return;
  }
  clearSnapshotResult();
  const generation = snapshotGeneration;
  snapshotBusy = true;
  updateSnapshotButtons();
  snapshotMessage.textContent = 'Searching the selected version…';
  try {
    const data = await hrPost('/api/snapshots/ask', { snapshot_id: selected, question: value });
    if (generation !== snapshotGeneration || snapshotSelect.value !== selected) return;
    if (!data || data.snapshot_id !== selected || !Array.isArray(data.evidence)) throw new Error('The service returned an invalid search result.');
    document.querySelector('#snapshot-result-version').textContent = `Searched version: ${selected}`;
    document.querySelector('#snapshot-answer').textContent = data.evidence.length
      ? `Found ${data.evidence.length} ${data.evidence.length === 1 ? 'matching excerpt' : 'matching excerpts'}. Check whether the text actually answers your question.`
      : 'No matching excerpts found. The search may have missed relevant wording; check the source or ask the policy owner.';
    snapshotSources.replaceChildren();
    for (const item of data.evidence) {
      const details = document.createElement('details');
      details.className = 'source';
      const summary = document.createElement('summary');
      summary.textContent = typeof item.title === 'string' ? item.title : 'Untitled source';
      const body = document.createElement('div');
      body.className = 'source-body';
      const meta = document.createElement('div');
      meta.className = 'source-meta';
      meta.textContent = [item.source, item.version].filter(value => typeof value === 'string').join(' · ');
      const text = document.createElement('div');
      text.textContent = typeof item.text === 'string' ? item.text : '';
      body.append(meta, text);
      details.append(summary, body);
      snapshotSources.append(details);
    }
    if (!data.evidence.length) {
      const empty = document.createElement('p');
      empty.className = 'muted';
      empty.textContent = 'No matches in the selected version. This does not establish that a policy is absent.';
      snapshotSources.append(empty);
    }
    snapshotResult.hidden = false;
    snapshotMessage.textContent = data.evidence.length
      ? `Search complete. ${data.evidence.length} ${data.evidence.length === 1 ? 'excerpt' : 'excerpts'} found.`
      : 'Search complete. No matching excerpts found.';
  } catch (err) {
    if (generation === snapshotGeneration) snapshotMessage.textContent = err.message || 'Could not search the version. Try again.';
  } finally {
    snapshotBusy = false;
    updateSnapshotButtons();
  }
});

loadSnapshots().catch(() => {
  snapshotEnabled = false;
  snapshotControls.hidden = true;
  snapshotAvailability.textContent = 'Could not load the fictional workspace. Refresh the page to try again.';
  updateSnapshotButtons();
});
