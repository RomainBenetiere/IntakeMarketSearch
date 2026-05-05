/* ── API Client ─────────────────────────────────────────────────── */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `HTTP ${res.status}`);
  }

  if (res.status === 204) {
    return null as any;
  }

  return res.json();
}

/* ── Projects ──────────────────────────────────────────────────── */

export const api = {
  // Projects
  createProject: (data: { name: string; market: string; geography: string; time_horizon: string; depth: string }) =>
    request('/api/projects', { method: 'POST', body: JSON.stringify(data) }),

  listProjects: () =>
    request<{ projects: any[]; total: number }>('/api/projects'),

  getProject: (id: string) =>
    request(`/api/projects/${id}`),

  deleteProject: (id: string) =>
    request(`/api/projects/${id}`, { method: 'DELETE' }),

  // Phases
  completeIntake: (id: string) =>
    request(`/api/projects/${id}/phases/intake`, { method: 'POST' }),

  uploadDocuments: async (id: string, files: File[]) => {
    const formData = new FormData();
    files.forEach((f) => formData.append('files', f));
    const res = await fetch(`${API_BASE}/api/projects/${id}/phases/documents`, {
      method: 'POST',
      body: formData,
    });
    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(error.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },

  completeDocuments: (id: string) =>
    request(`/api/projects/${id}/phases/documents/complete`, { method: 'POST' }),

  refineScope: (id: string) =>
    request(`/api/projects/${id}/phases/refine-scope`, { method: 'POST' }),

  generatePrompt: (id: string) =>
    request(`/api/projects/${id}/phases/generate-prompt`, { method: 'POST' }),

  runQuickResearch: (id: string) =>
    request(`/api/projects/${id}/phases/quick-research`, { method: 'POST' }),

  runDeepResearch: (id: string) =>
    request(`/api/projects/${id}/phases/deep-research`, { method: 'POST' }),

  runTriangulation: (id: string) =>
    request(`/api/projects/${id}/phases/triangulate`, { method: 'POST' }),

  generateReport: (id: string) =>
    request(`/api/projects/${id}/phases/generate-report`, { method: 'POST' }),

  updateArtifact: (projectId: string, phaseName: string, artifactType: string, content: any) =>
    request(`/api/projects/${projectId}/phases/artifacts/${phaseName}/${artifactType}`, {
      method: 'PATCH',
      body: JSON.stringify(content),
    }),
 
  // Gates
  decideGate: (projectId: string, gateId: string, decision: string, notes?: string, editedContent?: Record<string, unknown>) =>
    request(`/api/projects/${projectId}/gates/${gateId}/decide`, {
      method: 'POST',
      body: JSON.stringify({ decision, notes, edited_content: editedContent }),
    }),

  listGateDecisions: (projectId: string) =>
    request(`/api/projects/${projectId}/gates`),

  // Sources
  listSources: (projectId: string) =>
    request<any[]>(`/api/projects/${projectId}/sources`),

  updateSource: (projectId: string, sourceId: string, data: { confidence?: string; trust_status?: string; human_notes?: string }) =>
    request(`/api/projects/${projectId}/sources/${sourceId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  bulkValidateSources: (projectId: string, validated: string[], excluded: string[]) =>
    request(`/api/projects/${projectId}/sources/bulk-validate`, {
      method: 'POST',
      body: JSON.stringify({ validated, excluded }),
    }),

  // Reports
  getReport: (projectId: string) =>
    request(`/api/projects/${projectId}/report`),

  getReportPdfUrl: (projectId: string) =>
    `${API_BASE}/api/projects/${projectId}/report/pdf`,

  getArtifacts: (projectId: string) =>
    request<any[]>(`/api/projects/${projectId}/report/artifacts`),

  // Settings
  getSettings: () =>
    request<{ openai_api_key_set: boolean; perplexity_api_key_set: boolean }>('/api/settings'),

  updateSettings: (data: { openai_api_key?: string; perplexity_api_key?: string }) =>
    request('/api/settings', { method: 'POST', body: JSON.stringify(data) }),

  // Health
  healthCheck: () =>
    request<{ status: string }>('/api/health'),
};
