import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Activity, Boxes, CheckCircle2, Clock3, Database, Search, ShieldAlert, ShieldCheck } from 'lucide-react';
import { api } from '../../lib/api';
import { Alert, EmptyState, ErrorState, PageHeader, Panel, StatCard } from '../../components/Ui';

type MetricEvidence = { model: string; roc_auc?: number; pr_auc?: number; precision_at_050?: number; recall_at_050?: number; f1_at_050?: number; best_threshold?: number };
type ResearchEvidence = { target: string; prediction_horizon: string; evaluation_population: string; sample_count: number | null; sample_count_note: string; evaluation_protocol: string; models: MetricEvidence[]; source_artifact: string; artifact_linked_to_experiment: boolean; clinical_validation: boolean; available_horizons: string[] };
const unavailable = 'Unavailable';
const colors = { roc_auc: '#2877d6', pr_auc: '#17a88f', precision: '#8a63d2', recall: '#e3a23a', f1: '#d46380' };

export function ModelRegistryPage() {
  const [search, setSearch] = useState('');
  const evidence = useQuery({ queryKey: ['research-model-evidence'], queryFn: () => api.get<ResearchEvidence>('/analytics/research') });
  const data = evidence.data;
  const metrics = useMemo(() => (evidence.data?.models ?? []).map((model) => ({
    model: model.model,
    'ROC-AUC': model.roc_auc,
    'PR-AUC': model.pr_auc,
    Precision: model.precision_at_050,
    Recall: model.recall_at_050,
    'F1-score': model.f1_at_050,
  })).filter((model) => model.model.toLowerCase().includes(search.toLowerCase())), [evidence.data, search]);
  return <div className="page-stack">
    <PageHeader title="Model Registry" subtitle="Inspect research model versions, provenance and review evidence." action={<button className="button primary" disabled title="Model registration API is unavailable"><Boxes size={17}/> Register model · unavailable</button>}/>
    <section className="welcome-banner"><div className="welcome-copy"><span className="welcome-kicker"><span className="live-dot"/> Research model records</span><h2>30-day hospital readmission prediction</h2><p>UCI Diabetes 130-US Hospitals · target <code>readmit_30d</code></p><div className="welcome-meta"><span><ShieldCheck size={15}/> Research use only</span><span>Model registration and review APIs are not connected</span></div></div><div className="network-illustration" aria-hidden="true"><div className="network-line"/><div className="hospital-node"><Boxes/></div><div className="shield-node"><ShieldCheck/></div><div className="hospital-node second"><Database/></div><div className="network-dot one"/><div className="network-dot two"/></div></section>
    <Alert tone="warning"><ShieldAlert size={16}/> Research use only — not clinically validated.</Alert>
    <div className="stats-grid">
      <StatCard label="Registered models" value={unavailable} supporting="No model registry endpoint" icon={Boxes}/>
      <StatCard label="Pending reviews" value={unavailable} supporting="No review workflow API" icon={Clock3} tone="amber"/>
      <StatCard label="Approved models" value={unavailable} supporting="No approval decisions available" icon={CheckCircle2} tone="teal"/>
      <StatCard label="Suspended / retired" value={unavailable} supporting="No model lifecycle API" icon={Activity} tone="violet"/>
    </div>
    <div className="two-column">
      <Panel title="Evaluation metric comparison" subtitle="Aggregate research evidence returned by GET /analytics/research; not registered model versions" action={evidence.data?.models?.length ? <label className="search-box"><Search size={16}/><input aria-label="Filter evidence models" placeholder="Filter model names" value={search} onChange={(event) => setSearch(event.target.value)}/></label> : undefined}>
        {evidence.isLoading ? <div className="state-inline">Loading evaluation evidence…</div> : evidence.isError ? <ErrorState error={evidence.error} retry={() => void evidence.refetch()}/> : metrics.length && data ? <><div style={{ width: '100%', height: 290 }}><ResponsiveContainer><BarChart data={metrics} margin={{ top: 12, right: 12, bottom: 10, left: 0 }}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="model" tick={{ fontSize: 10 }}/><YAxis domain={[0, 1]} tick={{ fontSize: 10 }}/><Tooltip formatter={(value) => typeof value === 'number' ? value.toFixed(3) : value}/><Legend wrapperStyle={{ fontSize: 10 }}/><Bar dataKey="ROC-AUC" fill={colors.roc_auc} radius={[4,4,0,0]}/><Bar dataKey="PR-AUC" fill={colors.pr_auc} radius={[4,4,0,0]}/><Bar dataKey="Precision" fill={colors.precision} radius={[4,4,0,0]}/><Bar dataKey="Recall" fill={colors.recall} radius={[4,4,0,0]}/><Bar dataKey="F1-score" fill={colors.f1} radius={[4,4,0,0]}/></BarChart></ResponsiveContainer></div><div className="detail-list"><div><span>Target and horizon</span><strong>{data.target} · {data.prediction_horizon}</strong></div><div><span>Evaluation protocol</span><strong>{data.evaluation_protocol}</strong></div><div><span>Population</span><strong>{data.evaluation_population}</strong></div><div><span>Evaluation count</span><strong>{data.sample_count ?? data.sample_count_note}</strong></div><div><span>Experiment linkage</span><strong>{data.artifact_linked_to_experiment ? 'Linked' : 'Not linked'}</strong></div></div><p className="muted tiny top-gap">Values show ROC-AUC, PR-AUC, precision, recall and F1 at the source artifact’s 0.50 threshold when returned. Source: {data.source_artifact}. This evidence does not establish registered model provenance or clinical validity.</p></> : <EmptyState title="No evaluation evidence" detail="The API returned no aggregate model metrics."/>}
      </Panel>
      <Panel title="Model approval status" subtitle="Registry workflow data only"><EmptyState title="Approval distribution unavailable" detail="No model registry or review endpoint exists. No approval states are inferred from experiment or evaluation records."/><div className="detail-list top-gap"><div><span>Calibration evidence</span><strong>Unavailable</strong></div><div><span>Version performance trend</span><strong>Unavailable — no version-linked metrics</strong></div></div></Panel>
    </div>
    <div className="two-column">
      <Panel title="Model records" subtitle="Search and review immutable model versions"><div className="filters top-gap"><label className="search-box"><Search size={16}/><input aria-label="Search model registry" placeholder="Search model name, experiment or dataset" value={search} onChange={(event) => setSearch(event.target.value)}/></label><select aria-label="Model status" disabled><option>All model states · unavailable</option></select><select aria-label="Model algorithm" disabled><option>All algorithms · unavailable</option></select></div><EmptyState title="Model registry unavailable" detail="The backend has no model/version registration API. Existing experiment drafts and local artifacts are not treated as registered models."/></Panel>
      <Panel title="Selected model details" subtitle="Version-linked provenance is required"><div className="detail-list">{['Model name and version','Experiment reference','Dataset version and checksum','Features and target','Algorithm','SHA-256 artifact checksum','Evaluation report','Calibration method and evidence'].map((item) => <div key={item}><span>{item}</span><strong>{unavailable}</strong></div>)}</div></Panel>
    </div>
    <div className="two-column">
      <Panel title="Review workflow and audit history" subtitle="No reviewer identity or decision is assumed"><EmptyState title="Review history unavailable" detail="There is no model submission, reviewer assignment, decision, comment, or model-specific audit history API."/></Panel>
      <Panel title="Version history" subtitle="Immutable versions are not yet registered"><EmptyState title="No model versions available" detail="Model version records and artifact checksums are not exposed by the current backend."/></Panel>
    </div>
    <Panel title="Intended use and limitations" subtitle="Research evidence only"><div className="two-column"><div><h3>Intended use</h3><p className="muted small">Research evaluation and analysis of diabetes 30-day readmission prediction. The available grouped out-of-fold evidence is not linked to a registered model release.</p></div><div><h3>Known limitations and prohibited use</h3><p className="muted small">Calibration evidence is unavailable. The model is not clinically validated and must not be used for diagnosis, treatment, triage, or individual patient care.</p></div></div><Alert tone="warning">Research use only — not clinically validated.</Alert></Panel>
  </div>;
}
