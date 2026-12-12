// All calls to the FastAPI backend. In dev, Vite proxies /api and /files to port 8000.
const BASE = '/api';

async function check(r, what) {
  if (r.ok) return r.json();
  let msg = `${what} failed (${r.status})`;
  try {
    const j = await r.json();
    if (j.detail) msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail);
  } catch { /* not JSON */ }
  throw new Error(msg);
}
const post = (path, body) =>
  fetch(`${BASE}${path}`, {
    method: 'POST',
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });

// ---------- status & models ----------
export const getStatus = async () => check(await fetch(`${BASE}/status`), 'Status');
export const getModels = async () => check(await fetch(`${BASE}/models`), 'Models');
export const saveSettings = async (patch) => check(await post('/models/settings', patch), 'Save');
export const testModel = async () => check(await post('/models/test'), 'Test');
export const loadWhisper = async () => check(await post('/models/whisper/load'), 'Load Whisper');

// Streams Ollama download progress: onProgress({status, completed, total})
export async function pullModel(model, onProgress) {
  const r = await post('/models/ollama/pull', { model });
  const reader = r.body.getReader();
  const decoder = new TextDecoder();
  let buf = '';
  let last = null;
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const lines = buf.split('\n');
    buf = lines.pop();
    for (const line of lines) {
      if (!line.trim()) continue;
      try { last = JSON.parse(line); onProgress?.(last); } catch { /* partial */ }
    }
  }
  if (last?.status === 'error') throw new Error(last.error);
  return last;
}

// ---------- memories ----------
export async function uploadMemory({ photoFile, year, place, people, dialect }) {
  const fd = new FormData();
  fd.append('photo', photoFile);
  fd.append('year', year || '');
  fd.append('place', place || '');
  fd.append('people', people || '');
  fd.append('dialect', dialect || 'mandarin');
  return check(await fetch(`${BASE}/upload`, { method: 'POST', body: fd }), 'Upload');
}
export const getTile = async (id) => check(await fetch(`${BASE}/tile/${id}`), 'Load memory');
export const listTiles = async () => check(await fetch(`${BASE}/tiles`), 'Listing');
export const deleteTile = async (id) => check(await fetch(`${BASE}/tile/${id}`, { method: 'DELETE' }), 'Delete');

// ---------- interactive session ----------
export const askQuestion = async (id) => check(await post(`/memory/${id}/question`), 'Question');

export async function sendAnswer(id, { audioBlob, text }) {
  const fd = new FormData();
  if (audioBlob) fd.append('audio', audioBlob, 'answer.webm');
  if (text) fd.append('text', text);
  return check(await fetch(`${BASE}/memory/${id}/answer`, { method: 'POST', body: fd }), 'Answer');
}
export const weaveStory = async (id) => check(await post(`/memory/${id}/weave`), 'Story');
export const makeFilm = async (id, music) => check(await post(`/memory/${id}/film`, music ? { music } : null), 'Film');
export const getMusic = async () => check(await fetch(`${BASE}/music`), 'Music');
export const ttsUrl = async (text) => check(await post('/tts', { text }), 'Voice');
