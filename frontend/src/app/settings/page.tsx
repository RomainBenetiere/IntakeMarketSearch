'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import Link from 'next/link';

export default function SettingsPage() {
  const [openaiKey, setOpenaiKey] = useState('');
  const [perplexityKey, setPerplexityKey] = useState('');
  const [status, setStatus] = useState({ openai_api_key_set: false, perplexity_api_key_set: false });
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => {
    api.getSettings().then(setStatus).catch(() => {});
  }, []);

  async function handleSave() {
    setSaving(true);
    setMessage('');
    try {
      const data: any = {};
      if (openaiKey) data.openai_api_key = openaiKey;
      if (perplexityKey) data.perplexity_api_key = perplexityKey;
      const result = await api.updateSettings(data);
      setStatus(result as any);
      setOpenaiKey('');
      setPerplexityKey('');
      setMessage('Settings saved successfully!');
    } catch (err: any) {
      setMessage(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  }

  return (
    <div style={{ maxWidth: 700, margin: '0 auto', padding: '3rem 2rem' }}>
      <div className="page-header">
        <Link href="/" style={{ fontSize: '0.85rem', color: 'var(--text-tertiary)', marginBottom: 8, display: 'inline-block' }}>
          ← Back to Projects
        </Link>
        <h1 className="page-title">Settings</h1>
        <p className="page-subtitle">Configure API keys for AI services</p>
      </div>

      <div className="card settings-card">
        <h2 className="card-title" style={{ marginBottom: 'var(--space-lg)' }}>API Keys</h2>

        {/* OpenAI */}
        <div className="form-group">
          <label className="form-label">OpenAI API Key</label>
          <div className="settings-status">
            <span className={`status-dot ${status.openai_api_key_set ? 'configured' : 'missing'}`} />
            <span style={{ fontSize: '0.8rem', color: status.openai_api_key_set ? 'var(--status-success)' : 'var(--status-error)' }}>
              {status.openai_api_key_set ? 'Configured' : 'Not configured'}
            </span>
          </div>
          <input
            className="form-input"
            type="password"
            placeholder="sk-proj-..."
            value={openaiKey}
            onChange={(e) => setOpenaiKey(e.target.value)}
            style={{ marginTop: 'var(--space-sm)' }}
          />
        </div>

        {/* Perplexity */}
        <div className="form-group" style={{ marginTop: 'var(--space-lg)' }}>
          <label className="form-label">Perplexity (Sonar) API Key</label>
          <div className="settings-status">
            <span className={`status-dot ${status.perplexity_api_key_set ? 'configured' : 'missing'}`} />
            <span style={{ fontSize: '0.8rem', color: status.perplexity_api_key_set ? 'var(--status-success)' : 'var(--status-error)' }}>
              {status.perplexity_api_key_set ? 'Configured' : 'Not configured'}
            </span>
          </div>
          <input
            className="form-input"
            type="password"
            placeholder="pplx-..."
            value={perplexityKey}
            onChange={(e) => setPerplexityKey(e.target.value)}
            style={{ marginTop: 'var(--space-sm)' }}
          />
        </div>

          {message && (
            <p style={{
              fontSize: '0.85rem',
              padding: 'var(--space-sm) var(--space-md)',
              borderRadius: 'var(--radius-md)',
              marginBottom: 'var(--space-md)',
              ...(message.startsWith('Error')
                ? { background: 'var(--status-error-bg)', color: 'var(--status-error)' }
                : { background: 'var(--status-success-bg)', color: 'var(--status-success)' }),
            }}>
              {message}
            </p>
          )}

          <button className="btn btn-primary" onClick={handleSave} disabled={saving || !openaiKey}>
            {saving ? '⏳ Saving...' : '💾 Save Settings'}
          </button>
        </div>
      </div>
    );
  }
