/* ── Types ──────────────────────────────────────────────────────── */

export interface Project {
  id: string;
  name: string;
  market: string;
  geography: string;
  time_horizon: string;
  depth: string;
  current_phase: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface Document {
  id: string;
  project_id: string;
  filename: string;
  file_type: string;
  summary: string | null;
  extracted_facts: string[] | null;
  uploaded_at: string;
}

export interface Source {
  id: string;
  project_id: string;
  url: string;
  title: string;
  snippet: string;
  confidence: 'high' | 'medium' | 'low';
  trust_status: 'pending' | 'validated' | 'excluded';
  discovered_in: string;
  human_notes: string | null;
  created_at: string;
}

export interface Estimate {
  metric: string;
  method: string;
  p10: number;
  p50: number;
  p90: number;
  unit: string;
  assumptions: string[];
  derivation: string;
  source_ids: string[];
  confidence_note: string;
  n_sources: number;
  outliers_removed: number[];
}

export interface GateDecision {
  id: string;
  project_id: string;
  gate: string;
  decision: string;
  notes: string | null;
  payload_before: Record<string, unknown> | null;
  payload_after: Record<string, unknown> | null;
  decided_at: string;
}

export interface PhaseArtifact {
  id: string;
  phase: string;
  artifact_type: string;
  content: Record<string, unknown>;
  created_at: string;
}

export interface SettingsState {
  openai_api_key_set: boolean;
  perplexity_api_key_set: boolean;
}

/* ── Phase definitions ─────────────────────────────────────────── */

export const PHASE_ORDER = [
  'INTAKE',
  'DOCUMENTS',
  'SCOPE_REFINEMENT',
  'PROMPT_GENERATION',
  'GATE_PROMPT',
  'QUICK_RESEARCH',
  'GATE_SOURCES',
  'DEEP_RESEARCH',
  'TRIANGULATION',
  'GATE_CALCULATIONS',
  'REPORT_GENERATION',
  'GATE_REPORT',
  'COMPLETED',
] as const;

export type Phase = typeof PHASE_ORDER[number];

export const PHASE_LABELS: Record<Phase, string> = {
  INTAKE: 'Intake',
  DOCUMENTS: 'Document Ingestion',
  SCOPE_REFINEMENT: 'Scope Refinement',
  PROMPT_GENERATION: 'Prompt Generation',
  GATE_PROMPT: '🚧 Approve Prompt',
  QUICK_RESEARCH: 'Quick Research',
  GATE_SOURCES: '🚧 Validate Sources',
  DEEP_RESEARCH: 'Deep Research',
  TRIANGULATION: 'Triangulation',
  GATE_CALCULATIONS: '🚧 Approve Calculations',
  REPORT_GENERATION: 'Report Generation',
  GATE_REPORT: '🚧 Approve Report',
  COMPLETED: '✅ Completed',
};

export const GATE_PHASES = new Set([
  'GATE_PROMPT',
  'GATE_SOURCES',
  'GATE_CALCULATIONS',
  'GATE_REPORT',
]);

export function isGatePhase(phase: string): boolean {
  return GATE_PHASES.has(phase);
}

export function getPhaseIndex(phase: string): number {
  return PHASE_ORDER.indexOf(phase as Phase);
}
