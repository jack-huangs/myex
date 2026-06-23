/**
 * API 服务 — 与后端通信
 */
const BASE = '/api';

async function request(url, options = {}) {
  const resp = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || `HTTP ${resp.status}`);
  }
  return resp.json();
}

// ── Persona API ──────────────────────────────────────────────

export async function listPersonas() {
  return request('/personas');
}

export async function getPersona(id) {
  return request(`/personas/${id}`);
}

export async function createPersona(data) {
  return request('/personas', {
    method: 'POST',
    body: JSON.stringify(data),
  });
}

export async function updatePersona(id, data) {
  return request(`/personas/${id}`, {
    method: 'PUT',
    body: JSON.stringify(data),
  });
}

export async function deletePersona(id) {
  return request(`/personas/${id}`, { method: 'DELETE' });
}

export async function letGoPersona(id) {
  return request(`/personas/${id}/let-go`, { method: 'POST' });
}

// ── 增量合并 ─────────────────────────────────────────────────

export async function mergeRecords(id, records) {
  return request(`/personas/${id}/merge`, {
    method: 'POST',
    body: JSON.stringify({ records }),
  });
}

// ── 版本管理 ─────────────────────────────────────────────────

export async function listVersions(id) {
  return request(`/personas/${id}/versions`);
}

export async function getVersion(id, version) {
  return request(`/personas/${id}/versions/${version}`);
}

export async function rollbackVersion(id, version) {
  return request(`/personas/${id}/rollback/${version}`, { method: 'POST' });
}

// ── 对话式录入 ──────────────────────────────────────────────

export async function startIntake() {
  return request('/intake/start', { method: 'POST' });
}

export async function continueIntake(message, collected) {
  return request('/intake/continue', {
    method: 'POST',
    body: JSON.stringify({ message, collected }),
  });
}

// ── Chat API ─────────────────────────────────────────────────

export async function getChatHistory(personaId) {
  return request(`/chat/${personaId}`);
}

export async function sendMessage(personaId, message, mode = 'full') {
  return request(`/chat/${personaId}`, {
    method: 'POST',
    body: JSON.stringify({ message, mode }),
  });
}

export async function correctLastReply(personaId, feedback) {
  return request(`/chat/${personaId}/correct`, {
    method: 'POST',
    body: JSON.stringify({ message: feedback }),
  });
}

export async function clearChatHistory(personaId) {
  return request(`/chat/${personaId}`, { method: 'DELETE' });
}

// ── 文件解析 API ─────────────────────────────────────────────

export async function uploadAndParseChat(file, meName = '') {
  const formData = new FormData();
  formData.append('file', file);
  if (meName) formData.append('me_name', meName);
  const resp = await fetch(`${BASE}/parse/chat`, {
    method: 'POST',
    body: formData,
  });
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || `HTTP ${resp.status}`);
  }
  return resp.json();
}
