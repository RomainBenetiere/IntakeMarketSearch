'use client';

import { useEffect, useState, useCallback, use } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import {
  Project, Source, Estimate, PhaseArtifact,
  PHASE_ORDER, PHASE_LABELS, GATE_PHASES,
  isGatePhase, getPhaseIndex, Phase,
} from '@/lib/types';
import Link from 'next/link';

/* ═══════════════════════════════════════════════════════════════════
   Project Workspace — The main workflow interface
   ═══════════════════════════════════════════════════════════════════ */

export default function ProjectPage({ params }: { params: Promise<{ id: string }> }) {
  const { id: projectId } = use(params);
  const [project, setProject] = useState<Project | null>(null);
  const [sources, setSources] = useState<Source[]>([]);
  const [artifacts, setArtifacts] = useState<PhaseArtifact[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState('');
  const [gateNotes, setGateNotes] = useState('');
  const router = useRouter();
  const [deleteModalOpen, setDeleteModalOpen] = useState(false);
  const [deleteValidation, setDeleteValidation] = useState('');

  // Scope Editing State
  const [editingScope, setEditingScope] = useState(false);
  const [scopeMarket, setScopeMarket] = useState('');
  const [scopeGeography, setScopeGeography] = useState('');
  const [scopeTime, setScopeTime] = useState('');
  const [scopeSegments, setScopeSegments] = useState('');

  // Document upload state
  const [files, setFiles] = useState<File[]>([]);
  const [uploadedDocs, setUploadedDocs] = useState<any[]>([]);

  // Report state
  const [reportMarkdown, setReportMarkdown] = useState('');

  const loadProject = useCallback(async () => {
    try {
      const p = await api.getProject(projectId) as Project;
      setProject(p);
      // Load sources if past quick research
      if (getPhaseIndex(p.current_phase) >= getPhaseIndex('GATE_SOURCES')) {
        const s = await api.listSources(projectId) as Source[];
        setSources(s);
      }
      // Load artifacts
      try {
        const a = await api.getArtifacts(projectId) as PhaseArtifact[];
        setArtifacts(a);
      } catch { }
      // Load report if at report stage
      if (getPhaseIndex(p.current_phase) >= getPhaseIndex('GATE_REPORT')) {
        try {
          const r = await api.getReport(projectId) as any;
          setReportMarkdown(r.markdown);
        } catch { }
      }
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  useEffect(() => { loadProject(); }, [loadProject]);

  // Polling when an AI phase is running
  useEffect(() => {
    if (!project || isGatePhase(project.current_phase) || project.current_phase === 'COMPLETED') return;
    const interval = setInterval(loadProject, 3000);
    return () => clearInterval(interval);
  }, [project, loadProject]);

  async function runAction(fn: () => Promise<any>) {
    setActionLoading(true);
    setError('');
    try {
      await fn();
      await loadProject();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setActionLoading(false);
    }
  }

  function getArtifact(phase: string, type?: string): PhaseArtifact | undefined {
    return [...artifacts].reverse().find(
      (a) => a.phase === phase && (!type || a.artifact_type === type)
    );
  }

  if (loading) return (
    <div className="loading-section" style={{ minHeight: '100vh' }}>
      <div className="spinner" />
      <p className="loading-text">Loading project...</p>
    </div>
  );

  if (!project) return (
    <div className="empty-state" style={{ minHeight: '100vh' }}>
      <p>Project not found</p>
      <Link href="/" className="btn btn-secondary">← Back</Link>
    </div>
  );

  const currentIdx = getPhaseIndex(project.current_phase);
  const progress = Math.round((currentIdx / (PHASE_ORDER.length - 1)) * 100);

  return (
    <div className="app-layout">
      {/* ── Sidebar ────────────────────────────────────────────── */}
      <aside className="app-sidebar">
        <div className="sidebar-header">
          <Link href="/" className="sidebar-logo">IntakeMarketSearch</Link>
          <div className="sidebar-subtitle">Market Research PoC</div>
        </div>

        <nav className="sidebar-nav">
          {PHASE_ORDER.map((phase, i) => {
            const isCurrent = phase === project.current_phase;
            const isCompleted = i < currentIdx;
            const isGate = GATE_PHASES.has(phase);

            let className = 'phase-item';
            if (isCurrent) className += ' active';
            if (isCompleted) className += ' completed';
            if (isGate) className += ' gate';

            let dotClass = 'phase-dot';
            if (isCurrent && isGate) dotClass += ' gate-pending';
            else if (isCurrent) dotClass += ' active';
            else if (isCompleted) dotClass += ' completed';

            return (
              <div key={phase} className={className}>
                <span className={dotClass} />
                <span>{PHASE_LABELS[phase]}</span>
              </div>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <Link href="/settings">⚙️ Settings</Link>
          <Link href="/">📁 All Projects</Link>
        </div>
      </aside>

      {/* ── Main Content ──────────────────────────────────────── */}
      <main className="app-main">
        {/* Page header */}
        <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
          <div>
            <h1 className="page-title">{project.name}</h1>
            <p className="page-subtitle">
              {project.market.substring(0, 120)} · {project.geography} · {project.time_horizon}
            </p>
            <div style={{ marginTop: 'var(--space-sm)', display: 'flex', alignItems: 'center', gap: 'var(--space-md)' }}>
              <div className="progress-bar" style={{ maxWidth: 300 }}>
                <div className="progress-fill" style={{ width: `${progress}%` }} />
              </div>
              <span style={{ fontSize: '0.8rem', color: 'var(--text-tertiary)' }}>{progress}%</span>
              <span className={`badge ${project.current_phase === 'COMPLETED' ? 'badge-success' : isGatePhase(project.current_phase) ? 'badge-warning' : 'badge-info'}`}>
                {PHASE_LABELS[project.current_phase as Phase]}
              </span>
            </div>
          </div>
          <button className="btn btn-danger btn-sm" onClick={() => setDeleteModalOpen(true)}>
            🗑️ Delete
          </button>
        </div>

        {/* Delete Modal Validation */}
        {deleteModalOpen && (
          <div className="card" style={{ borderColor: 'var(--status-error)', marginBottom: 'var(--space-lg)' }}>
            <h3 style={{ color: 'var(--status-error)', marginBottom: 'var(--space-sm)', fontSize: '1.05rem', fontWeight: 600 }}>⚠️ Danger Zone: Delete Project</h3>
            <p style={{ color: 'var(--text-secondary)', marginBottom: 'var(--space-md)', fontSize: '0.9rem' }}>
              This action is permanent and will delete all artifacts. To confirm, please type <strong>DELETE</strong> below:
            </p>
            <div style={{ display: 'flex', gap: 'var(--space-sm)' }}>
              <input
                type="text"
                className="form-input"
                style={{ width: 200 }}
                value={deleteValidation}
                onChange={(e) => setDeleteValidation(e.target.value)}
                placeholder="Type 'DELETE'..."
              />
              <button 
                className="btn btn-danger" 
                disabled={deleteValidation !== 'DELETE' || actionLoading}
                onClick={async () => {
                  setActionLoading(true);
                  try {
                    await api.deleteProject(projectId);
                    router.push('/');
                  } catch (err: any) {
                    setError(err.message);
                    setActionLoading(false);
                  }
                }}
              >
                {actionLoading ? '⏳ Deleting...' : 'Confirm Delete'}
              </button>
              <button className="btn btn-ghost" onClick={() => { setDeleteModalOpen(false); setDeleteValidation(''); }}>
                Cancel
              </button>
            </div>
          </div>
        )}

        {error && (
          <div className="card" style={{ borderColor: 'var(--status-error)', marginBottom: 'var(--space-lg)' }}>
            <p style={{ color: 'var(--status-error)', fontSize: '0.9rem' }}>⚠️ {error}</p>
          </div>
        )}

        {/* ── Phase: INTAKE ──────────────────────────────────── */}
        {project.current_phase === 'INTAKE' && (
          <div className="content-section">
            <h2 className="section-title">📋 Phase 0 — Intake</h2>
            <p className="card-description">
              Review your project details below. If everything looks correct, proceed to document upload.
            </p>
            <div className="grid-2" style={{ marginBottom: 'var(--space-lg)' }}>
              <div className="card">
                <div className="form-label">Market</div>
                <p style={{ fontSize: '0.95rem' }}>{project.market}</p>
              </div>
              <div className="card">
                <div className="form-label">Geography</div>
                <p style={{ fontSize: '0.95rem' }}>{project.geography}</p>
              </div>
              <div className="card">
                <div className="form-label">Time Horizon</div>
                <p style={{ fontSize: '0.95rem' }}>{project.time_horizon}</p>
              </div>
              <div className="card">
                <div className="form-label">Analysis Depth</div>
                <p style={{ fontSize: '0.95rem' }}>{project.depth}</p>
              </div>
            </div>
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.completeIntake(projectId))} disabled={actionLoading}>
              {actionLoading ? '⏳' : '→'} Proceed to Document Upload
            </button>
          </div>
        )}

        {/* ── Phase: DOCUMENTS ───────────────────────────────── */}
        {project.current_phase === 'DOCUMENTS' && (
          <div className="content-section">
            <h2 className="section-title">📄 Phase 1 — Document Ingestion</h2>
            <p className="card-description">
              Upload any existing documents (reports, data files, research) that should inform the analysis. This is optional — you can skip if you have no documents.
            </p>

            {/* Upload zone */}
            <div
              className="upload-zone"
              onClick={() => document.getElementById('file-input')?.click()}
              onDragOver={(e) => { e.preventDefault(); e.currentTarget.classList.add('drag-over'); }}
              onDragLeave={(e) => e.currentTarget.classList.remove('drag-over')}
              onDrop={(e) => {
                e.preventDefault();
                e.currentTarget.classList.remove('drag-over');
                const newFiles = Array.from(e.dataTransfer.files);
                setFiles((prev) => [...prev, ...newFiles]);
              }}
            >
              <div className="upload-icon">📎</div>
              <div className="upload-text">Drop files here or click to browse</div>
              <div className="upload-hint">PDF, DOCX, TXT, CSV — up to 10MB each, max 5 files</div>
            </div>
            <input id="file-input" type="file" multiple style={{ display: 'none' }} accept=".pdf,.docx,.doc,.txt,.csv,.md"
              onChange={(e) => setFiles((prev) => [...prev, ...Array.from(e.target.files || [])])} />

            {/* File list */}
            {files.length > 0 && (
              <div className="file-list">
                {files.map((f, i) => (
                  <div key={i} className="file-item">
                    <div className="file-info">
                      <span>📄</span>
                      <span>{f.name}</span>
                      <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>{(f.size / 1024).toFixed(1)} KB</span>
                    </div>
                    <button className="btn btn-ghost btn-sm" onClick={() => setFiles(files.filter((_, j) => j !== i))}>✕</button>
                  </div>
                ))}
              </div>
            )}

            {/* Uploaded docs */}
            {uploadedDocs.length > 0 && (
              <div style={{ marginTop: 'var(--space-lg)' }}>
                <h3 className="section-title">✅ Processed Documents</h3>
                {uploadedDocs.map((doc: any) => (
                  <div key={doc.id} className="card" style={{ marginBottom: 'var(--space-sm)' }}>
                    <strong>{doc.filename}</strong>
                    {doc.summary && <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: 4 }}>{doc.summary}</p>}
                  </div>
                ))}
              </div>
            )}

            <div style={{ display: 'flex', gap: 'var(--space-sm)', marginTop: 'var(--space-lg)' }}>
              {files.length > 0 && (
                <button className="btn btn-secondary" onClick={() => runAction(async () => {
                  const docs = await api.uploadDocuments(projectId, files);
                  setUploadedDocs(docs);
                  setFiles([]);
                })} disabled={actionLoading}>
                  {actionLoading ? '⏳ Processing...' : `📤 Upload ${files.length} file(s)`}
                </button>
              )}
              <button className="btn btn-primary" onClick={() => runAction(() => api.completeDocuments(projectId))} disabled={actionLoading}>
                {actionLoading ? '⏳' : '→'} Continue to Scope Refinement
              </button>
            </div>
          </div>
        )}

        {/* ── Phase: SCOPE_REFINEMENT ────────────────────────── */}
        {project.current_phase === 'SCOPE_REFINEMENT' && (
          <div className="content-section">
            <h2 className="section-title">🎯 Phase 2 — Scope Refinement</h2>
            <p className="card-description">
              AI will refine the market definition, boundaries, and segments based on your intake and uploaded documents.
            </p>
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.refineScope(projectId))} disabled={actionLoading}>
              {actionLoading ? '⏳ Refining scope...' : '🤖 Run Scope Refinement'}
            </button>
          </div>
        )}

        {project.current_phase === 'PROMPT_GENERATION' && (
          <div className="content-section">
            <h2 className="section-title">📝 Phase 3 — Research Prompt Generation</h2>
            {(() => {
              const scopeArtifact = getArtifact('SCOPE_REFINEMENT', 'refinement');
              if (!scopeArtifact) return null;
              
              const scope = scopeArtifact.content as any;

              return (
                <div className="card" style={{ marginBottom: 'var(--space-lg)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-sm)' }}>
                    <h3 className="card-title" style={{ fontSize: '0.95rem', marginBottom: 0 }}>Refined Scope</h3>
                    {!editingScope && (
                      <button 
                        className="btn btn-ghost btn-sm" 
                        onClick={() => {
                          setScopeMarket(scope.refined_market_definition || '');
                          setScopeGeography(scope.geographic_boundary || '');
                          setScopeTime(scope.temporal_boundary || '');
                          setScopeSegments(scope.segments?.join(', ') || '');
                          setEditingScope(true);
                        }}
                      >
                        ✏️ Review & Correct
                      </button>
                    )}
                  </div>

                  {editingScope ? (
                    <div className="form-group" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-md)' }}>
                      <div>
                        <label className="form-label">Refined Market Definition</label>
                        <textarea 
                          className="form-textarea" 
                          value={scopeMarket} 
                          onChange={(e) => setScopeMarket(e.target.value)}
                          style={{ minHeight: 100 }}
                        />
                      </div>
                      <div className="grid-2">
                        <div>
                          <label className="form-label" style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Geographic Boundary</label>
                          <input 
                            type="text" 
                            className="form-input" 
                            value={scopeGeography}
                            onChange={(e) => setScopeGeography(e.target.value)}
                          />
                        </div>
                        <div>
                          <label className="form-label" style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Temporal Boundary</label>
                          <input 
                            type="text" 
                            className="form-input" 
                            value={scopeTime}
                            onChange={(e) => setScopeTime(e.target.value)}
                          />
                        </div>
                      </div>
                      <div>
                        <label className="form-label" style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Segments (comma-separated)</label>
                        <input 
                          type="text" 
                          className="form-input" 
                          value={scopeSegments}
                          onChange={(e) => setScopeSegments(e.target.value)}
                        />
                      </div>
                      <div style={{ display: 'flex', gap: 'var(--space-sm)', marginTop: 'var(--space-sm)' }}>
                        <button className="btn btn-secondary" onClick={async () => {
                          setActionLoading(true);
                          try {
                            const updatedContent = {
                              ...scope,
                              refined_market_definition: scopeMarket,
                              geographic_boundary: scopeGeography,
                              temporal_boundary: scopeTime,
                              segments: scopeSegments.split(',').map(s => s.trim()).filter(s => s),
                            };
                            await api.updateArtifact(projectId, 'SCOPE_REFINEMENT', 'refinement', updatedContent);
                            await loadProject();
                            setEditingScope(false);
                          } catch (err: any) {
                            setError(err.message);
                          } finally {
                            setActionLoading(false);
                          }
                        }} disabled={actionLoading}>
                          {actionLoading ? '⏳ Saving...' : '💾 Save Corrections'}
                        </button>
                        <button className="btn btn-ghost" onClick={() => setEditingScope(false)}>Cancel</button>
                      </div>
                    </div>
                  ) : (
                    <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
                      <p><strong>Market:</strong> {scope.refined_market_definition}</p>
                      <p><strong>Geography:</strong> {scope.geographic_boundary}</p>
                      <p><strong>Time:</strong> {scope.temporal_boundary}</p>
                      {scope.segments?.length > 0 && (
                        <p><strong>Segments:</strong> {scope.segments.join(', ')}</p>
                      )}
                    </div>
                  )}
                </div>
              );
            })()}
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.generatePrompt(projectId))} disabled={actionLoading || editingScope}>
              {actionLoading ? '⏳ Generating directive...' : '📝 Generate Research Prompt'}
            </button>
          </div>
        )}

        {/* ── GATE: PROMPT ───────────────────────────────────── */}
        {project.current_phase === 'GATE_PROMPT' && (
          <div>
            <div className="gate-banner">
              <div className="gate-banner-title">🚧 Human Review Required — Approve Research Prompt</div>
              <div className="gate-banner-text">
                Review the generated research prompt below. You must approve, edit, or reject it before the system proceeds to research.
              </div>
            </div>
            {(() => {
              const prompt = getArtifact('PROMPT_GENERATION', 'prompt');
              return prompt ? (
                <div className="content-section">
                  <h3 className="section-title">Generated Research Prompt</h3>
                  <div className="prompt-display">{(prompt.content as any)?.research_prompt}</div>
                  {(prompt.content as any)?.search_queries?.length > 0 && (
                    <div style={{ marginTop: 'var(--space-md)' }}>
                      <h4 style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 'var(--space-xs)' }}>Search Queries</h4>
                      <ul style={{ paddingLeft: 'var(--space-lg)' }}>
                        {(prompt.content as any).search_queries.map((q: string, i: number) => (
                          <li key={i} style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{q}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ) : null;
            })()}
            <div className="form-group">
              <label className="form-label">Review Notes (optional)</label>
              <textarea className="form-textarea" value={gateNotes} onChange={(e) => setGateNotes(e.target.value)} placeholder="Add any notes about your decision..." style={{ minHeight: 60 }} />
            </div>
            <div className="gate-actions">
              <button className="btn btn-success btn-lg" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_PROMPT', 'approved', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ✅ Approve & Run Research
              </button>
              <button className="btn btn-danger" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_PROMPT', 'rejected', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ❌ Reject & Regenerate
              </button>
            </div>
          </div>
        )}

        {/* ── Phase: QUICK_RESEARCH ──────────────────────────── */}
        {project.current_phase === 'QUICK_RESEARCH' && (
          <div className="content-section">
            <h2 className="section-title">🔍 Phase 5 — Quick Research</h2>
            <p className="card-description">
              The system will perform a rapid web search using Perplexity AI to gather initial market insights, sources, and data points.
            </p>
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.runQuickResearch(projectId))} disabled={actionLoading}>
              {actionLoading ? '⏳ Researching... (this may take 30-60s)' : '🔎 Run Quick Research'}
            </button>
          </div>
        )}

        {/* ── GATE: SOURCES ──────────────────────────────────── */}
        {project.current_phase === 'GATE_SOURCES' && (
          <div>
            <div className="gate-banner">
              <div className="gate-banner-title">🚧 Human Review Required — Validate Sources</div>
              <div className="gate-banner-text">
                Review the discovered sources below. Validate trusted sources, exclude weak ones. Only validated sources will be used for deep research.
              </div>
            </div>

            {/* Quick research insights */}
            {(() => {
              const insights = getArtifact('QUICK_RESEARCH', 'insights');
              return insights ? (
                <div className="content-section">
                  <h3 className="section-title">📊 Quick Research Insights</h3>
                  <div className="insights-content">
                    {(insights.content as any)?.content?.substring(0, 3000)}
                    {((insights.content as any)?.content?.length || 0) > 3000 && '...'}
                  </div>
                </div>
              ) : null;
            })()}

            {/* Source cards */}
            <div className="content-section">
              <h3 className="section-title">📚 Discovered Sources ({sources.length})</h3>
              {sources.map((s) => (
                <div key={s.id} className={`source-card ${s.trust_status}`}>
                  <div className="source-header">
                    <span className="source-title">{s.title}</span>
                    <span className={`badge badge-${s.confidence === 'high' ? 'success' : s.confidence === 'medium' ? 'warning' : 'error'}`}>
                      {s.confidence}
                    </span>
                  </div>
                  <div className="source-url">
                    <a href={s.url} target="_blank" rel="noopener noreferrer">{s.url}</a>
                  </div>
                  {s.snippet && <div className="source-snippet">{s.snippet}</div>}
                  <div className="source-actions">
                    <button
                      className={`btn btn-sm ${s.trust_status === 'validated' ? 'btn-success' : 'btn-ghost'}`}
                      onClick={() => runAction(async () => {
                        await api.updateSource(projectId, s.id, { trust_status: 'validated' });
                        const updated = await api.listSources(projectId) as Source[];
                        setSources(updated);
                      })}
                    >
                      ✅ Validate
                    </button>
                    <button
                      className={`btn btn-sm ${s.trust_status === 'excluded' ? 'btn-danger' : 'btn-ghost'}`}
                      onClick={() => runAction(async () => {
                        await api.updateSource(projectId, s.id, { trust_status: 'excluded' });
                        const updated = await api.listSources(projectId) as Source[];
                        setSources(updated);
                      })}
                    >
                      ❌ Exclude
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="form-group">
              <label className="form-label">Review Notes (optional)</label>
              <textarea className="form-textarea" value={gateNotes} onChange={(e) => setGateNotes(e.target.value)} placeholder="Notes about source selection..." style={{ minHeight: 60 }} />
            </div>
            <div className="gate-actions">
              <button className="btn btn-success btn-lg" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_SOURCES', 'approved', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading || sources.filter(s => s.trust_status === 'validated').length === 0}>
                ✅ Approve Sources & Run Deep Research
              </button>
              <button className="btn btn-danger" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_SOURCES', 'rejected', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ❌ Reject & Re-run Quick Research
              </button>
            </div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginTop: 'var(--space-sm)' }}>
              {sources.filter(s => s.trust_status === 'validated').length} validated · {sources.filter(s => s.trust_status === 'excluded').length} excluded · {sources.filter(s => s.trust_status === 'pending').length} pending
            </p>
          </div>
        )}

        {/* ── Phase: DEEP_RESEARCH ───────────────────────────── */}
        {project.current_phase === 'DEEP_RESEARCH' && (
          <div className="content-section">
            <h2 className="section-title">🔬 Phase 7 — Deep Research</h2>
            <p className="card-description">
              The system will perform comprehensive deep research using only validated sources, with the Perplexity sonar-deep-research model.
            </p>
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.runDeepResearch(projectId))} disabled={actionLoading}>
              {actionLoading ? '⏳ Deep researching... (this may take 1-3 min)' : '🔬 Run Deep Research'}
            </button>
          </div>
        )}

        {/* ── Phase: TRIANGULATION ───────────────────────────── */}
        {project.current_phase === 'TRIANGULATION' && (
          <div className="content-section">
            <h2 className="section-title">📐 Phase 8 — Quantitative Triangulation</h2>
            <p className="card-description">
              Cross-check all market data, detect outliers, and compute 3-point estimates (P10/P50/P90) for each metric.
            </p>
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.runTriangulation(projectId))} disabled={actionLoading}>
              {actionLoading ? '⏳ Triangulating...' : '📐 Run Triangulation'}
            </button>
          </div>
        )}

        {/* ── GATE: CALCULATIONS ─────────────────────────────── */}
        {project.current_phase === 'GATE_CALCULATIONS' && (
          <div>
            <div className="gate-banner">
              <div className="gate-banner-title">🚧 Human Review Required — Approve Calculations</div>
              <div className="gate-banner-text">
                Review the triangulated estimates below. Check assumptions, derivations, and confidence levels before generating the final report.
              </div>
            </div>

            {(() => {
              const tri = getArtifact('TRIANGULATION', 'estimates');
              const estimates = (tri?.content as any)?.estimates || [];
              return (
                <>
                  <div className="estimate-grid">
                    {estimates.map((est: any, i: number) => (
                      <div key={i} className="estimate-card">
                        <div className="estimate-metric">{est.metric?.replace(/_/g, ' ')}</div>
                        <div className="estimate-value">
                          {typeof est.p50 === 'number' ? est.p50.toLocaleString(undefined, { maximumFractionDigits: 2 }) : 'N/A'} {est.unit}
                        </div>
                        <div className="estimate-range">
                          <span>P10: {typeof est.p10 === 'number' ? est.p10.toLocaleString(undefined, { maximumFractionDigits: 2 }) : 'N/A'}</span>
                          <span>P90: {typeof est.p90 === 'number' ? est.p90.toLocaleString(undefined, { maximumFractionDigits: 2 }) : 'N/A'}</span>
                        </div>
                        <div style={{ marginTop: 'var(--space-sm)', fontSize: '0.8rem', color: 'var(--text-tertiary)' }}>
                          {est.confidence_note} · {est.n_sources} source(s) · {est.method}
                        </div>
                        {est.assumptions?.length > 0 && (
                          <div style={{ marginTop: 'var(--space-sm)', fontSize: '0.8rem', color: 'var(--status-warning)' }}>
                            ⚠️ {est.assumptions.join(' | ')}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>

                  {/* Derivation details */}
                  {estimates.some((e: any) => e.derivation) && (
                    <div className="content-section" style={{ marginTop: 'var(--space-lg)' }}>
                      <h3 className="section-title">🧮 Derivation Details</h3>
                      {estimates.filter((e: any) => e.derivation).map((est: any, i: number) => (
                        <div key={i} style={{ marginBottom: 'var(--space-md)' }}>
                          <h4 style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 4 }}>
                            {est.metric?.replace(/_/g, ' ').toUpperCase()}
                          </h4>
                          <pre className="prompt-display" style={{ fontSize: '0.8rem', whiteSpace: 'pre-wrap' }}>
                            {est.derivation}
                          </pre>
                        </div>
                      ))}
                    </div>
                  )}
                </>
              );
            })()}

            <div className="form-group" style={{ marginTop: 'var(--space-lg)' }}>
              <label className="form-label">Review Notes (optional)</label>
              <textarea className="form-textarea" value={gateNotes} onChange={(e) => setGateNotes(e.target.value)} placeholder="Notes about calculations..." style={{ minHeight: 60 }} />
            </div>
            <div className="gate-actions">
              <button className="btn btn-success btn-lg" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_CALCULATIONS', 'approved', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ✅ Approve & Generate Report
              </button>
              <button className="btn btn-danger" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_CALCULATIONS', 'rejected', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ❌ Reject & Re-triangulate
              </button>
            </div>
          </div>
        )}

        {/* ── Phase: REPORT_GENERATION ───────────────────────── */}
        {project.current_phase === 'REPORT_GENERATION' && (
          <div className="content-section">
            <h2 className="section-title">📊 Phase 9 — Report Generation</h2>
            <p className="card-description">
              Compile the final market research report from all validated data, estimates, and sources.
            </p>
            <button className="btn btn-primary btn-lg" onClick={() => runAction(() => api.generateReport(projectId))} disabled={actionLoading}>
              {actionLoading ? '⏳ Generating report...' : '📊 Generate Final Report'}
            </button>
          </div>
        )}

        {/* ── GATE: REPORT ───────────────────────────────────── */}
        {project.current_phase === 'GATE_REPORT' && (
          <div>
            <div className="gate-banner">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <div className="gate-banner-title">🚧 Final Review — Approve Report</div>
                  <div className="gate-banner-text">
                    Review the complete market research report below. Approve to publish or reject to regenerate.
                  </div>
                </div>
                <a href={api.getReportPdfUrl(projectId)} target="_blank" rel="noopener noreferrer" className="btn btn-secondary" style={{ backgroundColor: 'white', color: 'black' }}>
                  📥 Download PDF
                </a>
              </div>
            </div>

            {reportMarkdown && (
              <div className="report-container" dangerouslySetInnerHTML={{
                __html: simpleMarkdownToHtml(reportMarkdown)
              }} />
            )}

            <div className="form-group" style={{ marginTop: 'var(--space-lg)' }}>
              <label className="form-label">Final Review Notes (optional)</label>
              <textarea className="form-textarea" value={gateNotes} onChange={(e) => setGateNotes(e.target.value)} placeholder="Final notes..." style={{ minHeight: 60 }} />
            </div>
            <div className="gate-actions">
              <button className="btn btn-success btn-lg" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_REPORT', 'approved', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ✅ Approve & Publish Report
              </button>
              <button className="btn btn-danger" onClick={() => runAction(async () => {
                await api.decideGate(projectId, 'GATE_REPORT', 'rejected', gateNotes);
                setGateNotes('');
              })} disabled={actionLoading}>
                ❌ Reject & Regenerate
              </button>
            </div>
          </div>
        )}

        {/* ── COMPLETED ──────────────────────────────────────── */}
        {project.current_phase === 'COMPLETED' && (
          <div>
            <div className="card" style={{
              textAlign: 'center',
              padding: 'var(--space-2xl)',
              borderColor: 'var(--status-success)',
              background: 'var(--status-success-bg)',
              marginBottom: 'var(--space-xl)',
            }}>
              <div style={{ fontSize: '3rem', marginBottom: 'var(--space-sm)' }}>✅</div>
              <h2 style={{ fontSize: '1.5rem', color: 'var(--status-success)', marginBottom: 'var(--space-xs)' }}>
                Report Published
              </h2>
              <p style={{ color: 'var(--text-secondary)' }}>
                The market research report has been approved and published.
              </p>
              <div style={{ marginTop: 'var(--space-md)' }}>
                <a href={api.getReportPdfUrl(projectId)} target="_blank" rel="noopener noreferrer" className="btn btn-primary">
                  📥 Download PDF Report
                </a>
              </div>
            </div>

            {reportMarkdown && (
              <div className="report-container" dangerouslySetInnerHTML={{
                __html: simpleMarkdownToHtml(reportMarkdown)
              }} />
            )}
          </div>
        )}

        {/* ── Loading overlay for AI phases ───────────────────── */}
        {actionLoading && (
          <div style={{
            position: 'fixed', bottom: 24, right: 24,
            background: 'var(--bg-card)', border: '1px solid var(--accent-primary)',
            borderRadius: 'var(--radius-lg)', padding: 'var(--space-md) var(--space-lg)',
            display: 'flex', alignItems: 'center', gap: 'var(--space-sm)',
            boxShadow: 'var(--shadow-glow)', zIndex: 100,
          }}>
            <div className="spinner" />
            <span className="loading-text">AI is working...</span>
          </div>
        )}
      </main>
    </div>
  );
}

/* ── Simple Markdown → HTML converter ──────────────────────────── */
function simpleMarkdownToHtml(md: string): string {
  let html = md
    // Escape HTML
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    // Headers
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm, '<h2>$1</h2>')
    .replace(/^# (.+)$/gm, '<h1>$1</h1>')
    // Bold
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    // Italic
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // Code blocks
    .replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
    // Inline code
    .replace(/`(.+?)`/g, '<code>$1</code>')
    // Links
    .replace(/\[(.+?)\]\((.+?)\)/g, '<a href="$2" target="_blank">$1</a>')
    // Lists
    .replace(/^- (.+)$/gm, '<li>$1</li>')
    // Horizontal rules
    .replace(/^---$/gm, '<hr />')
    // Tables (basic)
    .replace(/\|(.+)\|/g, (match) => {
      const cells = match.split('|').filter(c => c.trim());
      if (cells.every(c => c.trim().match(/^[-:]+$/))) return '';
      const tag = 'td';
      return '<tr>' + cells.map(c => `<${tag}>${c.trim()}</${tag}>`).join('') + '</tr>';
    })
    // Paragraphs
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br/>');

  // Wrap in paragraphs
  html = '<p>' + html + '</p>';
  // Clean up
  html = html.replace(/<p><h([1-3])>/g, '<h$1>').replace(/<\/h([1-3])><\/p>/g, '</h$1>');
  html = html.replace(/<p><hr \/><\/p>/g, '<hr />');
  html = html.replace(/<p><li>/g, '<ul><li>').replace(/<\/li><\/p>/g, '</li></ul>');
  html = html.replace(/<p><pre>/g, '<pre>').replace(/<\/pre><\/p>/g, '</pre>');
  html = html.replace(/<p><tr>/g, '<table><tr>').replace(/<\/tr><\/p>/g, '</tr></table>');

  return html;
}
