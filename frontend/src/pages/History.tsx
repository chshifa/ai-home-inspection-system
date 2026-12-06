import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Download, Eye, PlusCircle, Search, Trash2 } from 'lucide-react';
import { inspectionsApi, apiError } from '../api/client';
import type { InspectionSummary } from '../types';
import { Alert, Badge, Card, EmptyState, Spinner, btnDanger, btnPrimary, btnSecondary, inputCls, statusBadge } from '../components/ui';

export default function History() {
  const [items, setItems] = useState<InspectionSummary[] | null>(null);
  const [search, setSearch] = useState('');
  const [status, setStatus] = useState('');
  const [error, setError] = useState('');
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(() => {
    setItems(null);
    inspectionsApi.list(search, status).then(setItems).catch(e => setError(apiError(e, 'Could not load inspection history.')));
  }, [search, status]);

  useEffect(() => { load(); }, [load]);

  async function remove(it: InspectionSummary) {
    if (!confirm(`Delete inspection "${it.title}" and all its photographs and results? This cannot be undone.`)) return;
    setBusyId(it.id); setError('');
    try { await inspectionsApi.remove(it.id); load(); }
    catch (e) { setError(apiError(e, 'Delete failed.')); }
    finally { setBusyId(null); }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Inspection History</h1>
          <p className="mt-0.5 text-sm text-muted">All inspections stored in the application database.</p>
        </div>
        <Link to="/new" className={btnPrimary}><PlusCircle className="h-4 w-4" /> New Inspection</Link>
      </div>

      {error && <Alert tone="red" title="Something went wrong">{error}</Alert>}

      <Card className="p-4">
        <div className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input className={`${inputCls} pl-9`} placeholder="Search by title or location…" value={search} onChange={e => setSearch(e.target.value)} />
          </div>
          <select className={`${inputCls} sm:w-56`} value={status} onChange={e => setStatus(e.target.value)} aria-label="Filter by status">
            <option value="">All statuses</option>
            <option value="draft">Draft</option><option value="pending">Pending</option>
            <option value="completed">Completed</option><option value="partially_completed">Partially completed</option>
            <option value="failed">Failed</option>
          </select>
        </div>
      </Card>

      {items === null ? <Spinner label="Loading inspections…" /> : items.length === 0 ? (
        <Card><EmptyState title="No inspections found" action={<Link to="/new" className={btnPrimary}><PlusCircle className="h-4 w-4" /> New Inspection</Link>}>
          {search || status ? 'Try a different search or filter.' : 'No inspections have been created yet.'}
        </EmptyState></Card>
      ) : (
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead>
              <tr className="border-b border-line bg-slate-50 text-xs uppercase tracking-wide text-muted">
                <th className="px-5 py-3 font-semibold">Inspection</th><th className="px-4 py-3 font-semibold">Date</th>
                <th className="px-4 py-3 font-semibold">Photos</th><th className="px-4 py-3 font-semibold">Issues</th>
                <th className="px-4 py-3 font-semibold">Status</th><th className="px-5 py-3 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {items.map(it => (
                <tr key={it.id} className="hover:bg-slate-50">
                  <td className="px-5 py-3.5">
                    <Link to={`/inspections/${it.id}`} className="font-medium text-ink hover:text-brand">{it.title}</Link>
                    <p className="text-xs text-muted">{it.property_type}{it.location ? ` · ${it.location}` : ''}</p>
                  </td>
                  <td className="px-4 py-3.5 text-muted">{it.created_at ? new Date(it.created_at).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' }) : '—'}</td>
                  <td className="px-4 py-3.5">{it.analyzed_count}/{it.image_count} analysed</td>
                  <td className="px-4 py-3.5">{it.issue_count ? <Badge tone="amber">{it.issue_count} issues</Badge> : <span className="text-muted">—</span>}</td>
                  <td className="px-4 py-3.5">{statusBadge(it.status)}</td>
                  <td className="px-5 py-3.5">
                    <div className="flex items-center justify-end gap-2">
                      <Link to={`/inspections/${it.id}`} className={btnSecondary} title="View details"><Eye className="h-4 w-4" /> View</Link>
                      <a href={inspectionsApi.reportUrl(it.id)} className={btnSecondary} title="Download PDF report"><Download className="h-4 w-4" /> PDF</a>
                      <button className={btnDanger} disabled={busyId === it.id} onClick={() => remove(it)} title="Delete inspection"><Trash2 className="h-4 w-4" />{busyId === it.id ? '…' : 'Delete'}</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
