import type { ElementType, ReactNode } from 'react';
import { createContext, useContext, useState } from 'react';
import { AlertCircle, LoaderCircle, RefreshCw, X } from 'lucide-react';
import { formatApiError } from '../lib/api';

type Toast = { id: number; message: string; tone: 'info' | 'success' | 'warning' | 'error' };
const ToastContext = createContext<{ pushToast: (message: string, tone?: Toast['tone']) => void } | null>(null);
export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const pushToast = (message: string, tone: Toast['tone'] = 'info') => {
    const id = Date.now() + Math.random();
    setToasts((items) => [...items, { id, message, tone }]);
    window.setTimeout(() => setToasts((items) => items.filter((item) => item.id !== id)), 6000);
  };
  return <ToastContext.Provider value={{ pushToast }}>{children}<div className="toast-stack" aria-live="polite">{toasts.map((toast) => <div className={`toast ${toast.tone}`} key={toast.id}>{toast.message}<button aria-label="Dismiss notification" onClick={() => setToasts((items) => items.filter((item) => item.id !== toast.id))}><X size={15} /></button></div>)}</div></ToastContext.Provider>;
}
export function useToast() { const value = useContext(ToastContext); if (!value) throw new Error('useToast must be used within ToastProvider'); return value; }

export function PageHeader({ title, subtitle, action }: { title: string; subtitle: string; action?: ReactNode }) {
  return <div className="page-heading"><div><p className="eyebrow">FederatedHealthcarePrivacy</p><h1>{title}</h1><p className="muted">{subtitle}</p></div>{action}</div>;
}

export function Panel({ title, subtitle, action, children, className = '' }: { title: string; subtitle?: string; action?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`panel ${className}`}><div className="panel-heading"><div><h2>{title}</h2>{subtitle && <p className="muted small">{subtitle}</p>}</div>{action}</div>{children}</section>;
}

export function StatCard({ label, value, supporting, icon: Icon, tone = 'blue' }: { label: string; value: string | number; supporting?: string; icon: ElementType; tone?: 'blue' | 'teal' | 'violet' | 'amber' }) {
  return <article className="stat-card"><div className={`stat-icon ${tone}`}><Icon size={21} /></div><div className="stat-copy"><span className="muted small">{label}</span><strong>{value}</strong><span className="muted tiny">{supporting}</span></div></article>;
}

export function StatusBadge({ active }: { active: boolean }) {
  return <span className={`status-badge ${active ? 'success' : 'neutral'}`}><i />{active ? 'Active' : 'Inactive'}</span>;
}

export function LoadingState({ label = 'Loading data' }: { label?: string }) {
  return <div className="state-card" role="status"><LoaderCircle className="spin" size={22} />{label}…</div>;
}

export function EmptyState({ title, detail }: { title: string; detail: string }) {
  return <div className="state-card empty-state"><span className="empty-mark">—</span><strong>{title}</strong><span className="muted small">{detail}</span></div>;
}

export function ErrorState({ error, retry }: { error: unknown; retry?: () => void }) {
  const status = typeof error === 'object' && error && 'status' in error ? Number((error as { status: unknown }).status) : 0;
  if (status === 403) return <div className="state-card denied"><AlertCircle size={20} /><strong>Access denied</strong><span>{formatApiError(error)}</span></div>;
  return <div className="state-card error-state"><AlertCircle size={20} /><span>{formatApiError(error)}</span>{retry && <button className="button secondary compact" onClick={retry}><RefreshCw size={15} /> Retry</button>}</div>;
}

export function TableState({ loading, error, empty, retry, children }: { loading: boolean; error: unknown; empty: boolean; retry: () => void; children: ReactNode }) {
  if (loading) return <LoadingState />;
  if (error) return <ErrorState error={error} retry={retry} />;
  if (empty) return <EmptyState title="No records found" detail="When records are available from the API, they will appear here." />;
  return <>{children}</>;
}

export function Pagination({ page, pageSize, total, onChange }: { page: number; pageSize: number; total: number; onChange: (page: number) => void }) {
  const pages = Math.max(1, Math.ceil(total / pageSize));
  return <div className="pagination"><span className="muted small">{total ? `Showing ${(page - 1) * pageSize + 1}–${Math.min(page * pageSize, total)} of ${total}` : 'No records'}</span><div><button className="button secondary compact" disabled={page <= 1} onClick={() => onChange(page - 1)}>Previous</button><span className="page-count">Page {page} of {pages}</span><button className="button secondary compact" disabled={page >= pages} onClick={() => onChange(page + 1)}>Next</button></div></div>;
}

export function Alert({ children, tone = 'info' }: { children: ReactNode; tone?: 'info' | 'success' | 'warning' | 'error' }) {
  return <div className={`alert ${tone}`}>{children}</div>;
}

export function ConfirmDialog({ title, detail, onConfirm, onCancel, busy = false, error }: { title: string; detail: string; onConfirm: () => void; onCancel: () => void; busy?: boolean; error?: string }) {
  return <div className="modal-backdrop" role="presentation"><section className="dialog" role="dialog" aria-modal="true" aria-labelledby="dialog-title"><h2 id="dialog-title">{title}</h2><p>{detail}</p>{error && <Alert tone="error">{error}</Alert>}<div className="dialog-actions"><button className="button secondary" onClick={onCancel}>Cancel</button><button className="button danger" onClick={onConfirm} disabled={busy}>{busy ? 'Saving…' : 'Confirm'}</button></div></section></div>;
}

export function FormDialog({ title, children, onClose }: { title: string; children: ReactNode; onClose: () => void }) {
  return <div className="modal-backdrop" role="presentation"><section className="dialog form-dialog" role="dialog" aria-modal="true" aria-labelledby="form-title"><div className="dialog-title-row"><h2 id="form-title">{title}</h2><button className="icon-button" aria-label="Close dialog" onClick={onClose}>×</button></div>{children}</section></div>;
}
