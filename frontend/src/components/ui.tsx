import type { ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, Info, Loader2, XCircle } from 'lucide-react';

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-lg border border-line bg-white shadow-card ${className}`}>{children}</div>;
}

export function Badge({ children, tone = 'slate' }: { children: ReactNode; tone?: 'slate' | 'green' | 'amber' | 'red' | 'teal' | 'blue' }) {
  const tones: Record<string, string> = {
    slate: 'bg-slate-100 text-slate-700 border-slate-200',
    green: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    amber: 'bg-amber-50 text-amber-800 border-amber-200',
    red: 'bg-red-50 text-red-700 border-red-200',
    teal: 'bg-brand-light text-brand-dark border-brand/20',
    blue: 'bg-blue-50 text-blue-700 border-blue-200',
  };
  return <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}

export function severityTone(s: string): 'red' | 'amber' | 'green' | 'slate' {
  if (s === 'High') return 'red';
  if (s === 'Moderate') return 'amber';
  if (s === 'Low') return 'green';
  return 'slate';
}

export function statusBadge(status: string) {
  const map: Record<string, { label: string; tone: 'green' | 'amber' | 'red' | 'teal' | 'slate' | 'blue' }> = {
    completed: { label: 'Completed', tone: 'green' },
    partially_completed: { label: 'Partially completed', tone: 'amber' },
    analyzing: { label: 'Analysing…', tone: 'blue' },
    failed: { label: 'Failed', tone: 'red' },
    pending: { label: 'Pending', tone: 'amber' },
    draft: { label: 'Draft', tone: 'slate' },
  };
  const m = map[status] || { label: status, tone: 'slate' as const };
  return <Badge tone={m.tone}>{m.label}</Badge>;
}

export function Alert({ tone = 'amber', title, children }: { tone?: 'amber' | 'red' | 'green' | 'blue'; title: string; children?: ReactNode }) {
  const styles = {
    amber: 'border-amber-300 bg-amber-50 text-amber-900',
    red: 'border-red-300 bg-red-50 text-red-900',
    green: 'border-emerald-300 bg-emerald-50 text-emerald-900',
    blue: 'border-blue-200 bg-blue-50 text-blue-900',
  }[tone];
  const Icon = tone === 'red' ? XCircle : tone === 'green' ? CheckCircle2 : tone === 'blue' ? Info : AlertTriangle;
  return (
    <div className={`flex gap-3 rounded-lg border px-4 py-3 text-sm ${styles}`}>
      <Icon className="mt-0.5 h-5 w-5 shrink-0" />
      <div><p className="font-semibold">{title}</p>{children && <div className="mt-0.5 opacity-90">{children}</div>}</div>
    </div>
  );
}

export function Spinner({ label = 'Loading…' }: { label?: string }) {
  return <div className="flex items-center justify-center gap-3 py-16 text-muted"><Loader2 className="h-6 w-6 animate-spin text-brand" /><span>{label}</span></div>;
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
      <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-brand-light text-brand"><Info className="h-6 w-6" /></div>
      <h3 className="text-base font-semibold text-ink">{title}</h3>
      {children && <p className="mt-1 max-w-md text-sm text-muted">{children}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export const btnPrimary = 'inline-flex items-center justify-center gap-2 rounded-md bg-brand px-4 py-2 text-sm font-semibold text-white transition hover:bg-brand-dark disabled:cursor-not-allowed disabled:opacity-50';
export const btnSecondary = 'inline-flex items-center justify-center gap-2 rounded-md border border-line bg-white px-4 py-2 text-sm font-semibold text-ink transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50';
export const btnDanger = 'inline-flex items-center justify-center gap-2 rounded-md border border-red-200 bg-white px-3 py-1.5 text-sm font-medium text-red-700 transition hover:bg-red-50 disabled:opacity-50';
export const inputCls = 'w-full rounded-md border border-line bg-white px-3 py-2 text-sm text-ink placeholder:text-slate-400 focus:border-brand focus:ring-2 focus:ring-brand/20';
export const labelCls = 'mb-1 block text-sm font-medium text-ink';
