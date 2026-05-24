/* ── State ────────────────────────────────────────────────────────────────── */
let selectedFunction = 'convert'; // 'convert' | 'resize'
let selectedFile     = null;

/* ── Function Selector ────────────────────────────────────────────────────── */
function selectFunction(fn) {
  selectedFunction = fn;

  // Update card styles & aria
  document.querySelectorAll('.function-card').forEach(card => {
    const isActive = card.dataset.function === fn;
    card.classList.toggle('active', isActive);
    card.setAttribute('aria-pressed', String(isActive));
    card.querySelector('.card-badge').textContent = isActive ? 'Selected' : 'Select Function';
  });

  // Show/hide resize inputs
  const resizeInputs = document.getElementById('resize-inputs');
  if (fn === 'resize') {
    resizeInputs.classList.remove('hidden');
    resizeInputs.setAttribute('aria-hidden', 'false');
  } else {
    resizeInputs.classList.add('hidden');
    resizeInputs.setAttribute('aria-hidden', 'true');
  }

  // Re-validate the run button
  updateRunButton();

  // Hide previous result
  document.getElementById('result-section').classList.add('hidden');
}

/* ── File Handling ────────────────────────────────────────────────────────── */
function handleFileSelect(event) {
  const file = event.target.files[0];
  if (file) processFile(file);
}

function handleDragOver(event) {
  event.preventDefault();
  document.getElementById('drop-zone').classList.add('drag-over');
}

function handleDragLeave(event) {
  document.getElementById('drop-zone').classList.remove('drag-over');
}

function handleDrop(event) {
  event.preventDefault();
  document.getElementById('drop-zone').classList.remove('drag-over');
  const file = event.dataTransfer.files[0];
  if (file) processFile(file);
}

function processFile(file) {
  // Validate type
  const allowed = ['image/png', 'image/jpeg'];
  const ext     = file.name.split('.').pop().toLowerCase();
  if (!allowed.includes(file.type) && !['png', 'jpg', 'jpeg'].includes(ext)) {
    showAlert('Unsupported file type. Please upload a PNG or JPG image.', 'error');
    return;
  }

  // Validate size (10 MB)
  if (file.size > 10 * 1024 * 1024) {
    showAlert('File is too large. Maximum allowed size is 10 MB.', 'error');
    return;
  }

  // For convert function, only PNG is accepted
  if (selectedFunction === 'convert' && ext !== 'png') {
    showAlert('PNG → JPG Converter only accepts PNG files.', 'warning');
    return;
  }

  selectedFile = file;

  // Show preview
  const reader = new FileReader();
  reader.onload = e => {
    document.getElementById('preview-img').src = e.target.result;
    document.getElementById('file-name').textContent = file.name;
    document.getElementById('file-size').textContent = formatBytes(file.size);
    document.getElementById('drop-zone-content').classList.add('hidden');
    document.getElementById('file-preview').classList.remove('hidden');
  };
  reader.readAsDataURL(file);

  updateRunButton();
  showAlert('', ''); // clear any previous alert
}

/* ── Run Button State ─────────────────────────────────────────────────────── */
function updateRunButton() {
  const btn = document.getElementById('run-btn');
  let ready = !!selectedFile;

  if (selectedFunction === 'resize' && ready) {
    const w = parseInt(document.getElementById('input-width').value, 10);
    const h = parseInt(document.getElementById('input-height').value, 10);
    ready = w > 0 && h > 0 && w <= 10000 && h <= 10000;
  }

  btn.disabled = !ready;
  btn.setAttribute('aria-disabled', String(!ready));
}

// Live validation for resize inputs
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('input-width').addEventListener('input', updateRunButton);
  document.getElementById('input-height').addEventListener('input', updateRunButton);
  loadHistory();
});

/* ── Execute Function ─────────────────────────────────────────────────────── */
async function runFunction() {
  if (!selectedFile) return;

  const btn        = document.getElementById('run-btn');
  const btnText    = document.getElementById('run-btn-text');
  const btnSpinner = document.getElementById('run-btn-spinner');

  // Loading state
  btn.disabled = true;
  btn.setAttribute('aria-disabled', 'true');
  btnText.textContent = 'Processing…';
  btnSpinner.classList.remove('hidden');
  document.getElementById('result-section').classList.add('hidden');

  try {
    const formData = new FormData();
    formData.append('file', selectedFile);

    let endpoint;
    if (selectedFunction === 'convert') {
      endpoint = '/functions/convert-png-jpg';
    } else {
      endpoint = '/functions/resize-image';
      const w = parseInt(document.getElementById('input-width').value, 10);
      const h = parseInt(document.getElementById('input-height').value, 10);
      formData.append('width',  w);
      formData.append('height', h);
    }

    const response = await fetch(endpoint, { method: 'POST', body: formData });
    const data     = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.detail || data.message || 'Processing failed.');
    }

    showResult(data.download_url);
    showAlert('Image processed successfully!', 'success');
    loadHistory();

  } catch (err) {
    showAlert(err.message || 'An unexpected error occurred.', 'error');
  } finally {
    btn.disabled = false;
    btn.setAttribute('aria-disabled', 'false');
    btnText.textContent = 'Run Function';
    btnSpinner.classList.add('hidden');
  }
}

/* ── Result Display ───────────────────────────────────────────────────────── */
function showResult(downloadUrl) {
  const section     = document.getElementById('result-section');
  const resultImg   = document.getElementById('result-img');
  const downloadBtn = document.getElementById('download-btn');

  resultImg.src       = downloadUrl;
  downloadBtn.href    = downloadUrl;
  downloadBtn.download = downloadUrl.split('/').pop();

  section.classList.remove('hidden');
  section.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ── Download History ─────────────────────────────────────────────────────── */
async function loadHistory() {
  const container = document.getElementById('history-list');
  try {
    const res  = await fetch('/functions/history');
    const data = await res.json();

    if (!data.success || !data.files.length) {
      container.innerHTML = '<p class="history-empty">No processed files yet.</p>';
      return;
    }

    container.innerHTML = data.files.map(f => `
      <div class="history-item">
        <div class="history-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14"/>
            <path d="M14 8h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"/>
          </svg>
        </div>
        <div class="history-info">
          <div class="history-filename" title="${escapeHtml(f.filename)}">${escapeHtml(f.filename)}</div>
          <div class="history-meta">${formatBytes(f.size_bytes)} &nbsp;·&nbsp; ${formatDate(f.created_at)}</div>
        </div>
        <a href="${escapeHtml(f.download_url)}" download="${escapeHtml(f.filename)}" class="history-download">Download</a>
      </div>
    `).join('');
  } catch {
    container.innerHTML = '<p class="history-empty">Could not load history.</p>';
  }
}

/* ── Alert ────────────────────────────────────────────────────────────────── */
function showAlert(message, type) {
  const banner = document.getElementById('alert-banner');
  if (!message) {
    banner.classList.add('hidden');
    return;
  }
  banner.className = `alert alert--${type}`;
  banner.textContent = message;
  banner.classList.remove('hidden');

  // Auto-dismiss after 5 s
  clearTimeout(banner._timer);
  banner._timer = setTimeout(() => banner.classList.add('hidden'), 5000);
}

/* ── Helpers ──────────────────────────────────────────────────────────────── */
function formatBytes(bytes) {
  if (bytes < 1024)        return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
}

function formatDate(iso) {
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: 'short', day: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });
  } catch { return iso; }
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
