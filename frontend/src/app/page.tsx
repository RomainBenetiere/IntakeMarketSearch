'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { Project } from '@/lib/types';
import { PHASE_LABELS, getPhaseIndex, PHASE_ORDER } from '@/lib/types';
import Link from 'next/link';

export default function HomePage() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({ name: '', market: '', geography: '', time_horizon: '', depth: 'standard' });
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    loadProjects();
  }, []);

  async function loadProjects() {
    try {
      const data = await api.listProjects();
      setProjects(data.projects);
    } catch {
      setError('Cannot connect to backend. Is the server running?');
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e: React.FormEvent) {
    e.preventDefault();
    if (!form.name || !form.market || !form.geography || !form.time_horizon) {
      setError('All fields are required');
      return;
    }
    setCreating(true);
    try {
      const project: any = await api.createProject(form);
      window.location.href = `/projects/${project.id}`;
    } catch (err: any) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  function getProgress(phase: string): number {
    const idx = getPhaseIndex(phase);
    return Math.round(((idx) / (PHASE_ORDER.length - 1)) * 100);
  }

  return (
    <div style={{ maxWidth: 1200, margin: '0 auto', padding: '3rem 2rem' }}>
      {/* Header */}
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h1 className="page-title">IntakeMarketSearch</h1>
          <p className="page-subtitle">Human-orchestrated market research & sizing</p>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-sm)' }}>
          <Link href="/settings" className="btn btn-ghost">⚙️ Settings</Link>
          <button className="btn btn-primary" onClick={() => setShowCreate(true)}>
            + New Project
          </button>
        </div>
      </div>

      {error && (
        <div className="card" style={{ borderColor: 'var(--status-error)', marginBottom: 'var(--space-lg)' }}>
          <p style={{ color: 'var(--status-error)', fontSize: '0.9rem' }}>⚠️ {error}</p>
        </div>
      )}

      {/* Create dialog */}
      {showCreate && (
        <div className="card" style={{ marginBottom: 'var(--space-xl)' }}>
          <div className="card-header">
            <h2 className="card-title">New Market Research Project</h2>
            <button className="btn btn-ghost btn-sm" onClick={() => setShowCreate(false)}>✕</button>
          </div>
          <form onSubmit={handleCreate}>
            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Project Name</label>
                <input className="form-input" placeholder="e.g., European EV Charging Market" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">Depth</label>
                <select className="form-select" value={form.depth} onChange={(e) => setForm({ ...form, depth: e.target.value })}>
                  <option value="quick">Quick</option>
                  <option value="standard">Standard</option>
                  <option value="deep">Deep</option>
                </select>
              </div>
            </div>
            <div className="form-group">
              <label className="form-label">Market to Analyze</label>
              <textarea className="form-textarea" style={{ minHeight: 80 }} placeholder="Describe the market you want to analyze..." value={form.market} onChange={(e) => setForm({ ...form, market: e.target.value })} />
            </div>
            <div className="grid-2">
              <div className="form-group">
                <label className="form-label">Geography</label>
                <input className="form-input" placeholder="e.g., Western Europe" value={form.geography} onChange={(e) => setForm({ ...form, geography: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">Time Horizon</label>
                <input className="form-input" placeholder="e.g., 2025-2030" value={form.time_horizon} onChange={(e) => setForm({ ...form, time_horizon: e.target.value })} />
              </div>
            </div>
            <div style={{ display: 'flex', gap: 'var(--space-sm)', justifyContent: 'flex-end' }}>
              <button type="button" className="btn btn-secondary" onClick={() => setShowCreate(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary" disabled={creating}>
                {creating ? '⏳ Creating...' : '🚀 Create Project'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Project list */}
      {loading ? (
        <div className="loading-section">
          <div className="spinner" />
          <p className="loading-text">Loading projects...</p>
        </div>
      ) : projects.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">📊</div>
          <h2 className="empty-state-title">No projects yet</h2>
          <p className="empty-state-text">
            Create your first market research project to begin the analysis workflow.
          </p>
          <button className="btn btn-primary btn-lg" onClick={() => setShowCreate(true)}>
            + Create First Project
          </button>
        </div>
      ) : (
        <div className="project-grid">
          {projects.map((p) => (
            <Link key={p.id} href={`/projects/${p.id}`} className="project-card">
              <h3 className="project-card-name">{p.name}</h3>
              <div className="project-card-meta">
                <span>📍 {p.geography}</span>
                <span>📅 {p.time_horizon}</span>
                <span>🎯 {p.market.substring(0, 80)}{p.market.length > 80 ? '...' : ''}</span>
              </div>
              <div className="project-card-phase">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                  <span className={`badge ${p.status === 'completed' ? 'badge-success' : 'badge-info'}`}>
                    {PHASE_LABELS[p.current_phase as keyof typeof PHASE_LABELS] || p.current_phase}
                  </span>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>{getProgress(p.current_phase)}%</span>
                </div>
                <div className="progress-bar">
                  <div className="progress-fill" style={{ width: `${getProgress(p.current_phase)}%` }} />
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
