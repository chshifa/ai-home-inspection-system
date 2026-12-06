import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertTriangle, BookOpen, Camera, ClipboardList, FileCheck2, PlusCircle, TriangleAlert } from 'lucide-react';
import { configApi, inspectionsApi, apiError } from '../api/client';
import type { ConfigStatus, DashboardStats } from '../types';
import { Alert, Card, EmptyState, Spinner, btnPrimary, statusBadge } from '../components/ui';

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [cfg, setCfg] = useState<ConfigStatus | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    inspectionsApi.stats().then(setStats).catch(e => setError(apiError(e, 'Could not load dashboard. Is the backend running on port 8000?')));
    configApi.status().then(setCfg).catch(() => setCfg(null));
  }, []);

  if (error) return <Alert tone="red" title="Dashboard unavailable">{error}</Alert>;
  if (!stats) return <Spinner label="Loading dashboard from the database…" />;

  const max = Math.max(1, ...stats.activity.map(a => a.count));
  const tiles = [
    { label: 'Total inspections', value: stats.total_inspections, icon: ClipboardList },
    { label: 'Completed assessments', value: stats.completed, icon: FileCheck2 },
    { label: 'Photographs analysed', value: stats.total_photographs, icon: Camera },
    { label: 'Issues recorded', value: stats.total_issues, icon: TriangleAlert, sub: stats.high_severity_issues ? `${stats.high_severity_issues} indicative High` : undefined },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Dashboard</h1>
          <p className="mt-0.5 text-sm text-muted">Photo-based property assessments, powered by Gemini Vision and BCP-2021 references.</p>
        </div>
        <Link to="/new" className={btnPrimary}><PlusCircle className="h-4 w-4" /> New Inspection</Link>
      </div>

      {cfg && !cfg.gemini_configured && (
        <Alert tone="amber" title="Gemini API key not configured — analysis is unavailable">
          Add <code className="rounded bg-white/70 px-1 font-mono text-xs">GEMINI_API_KEY</code> to <code className="rounded bg-white/70 px-1 font-mono text-xs">backend/.env</code> (see <code className="rounded bg-white/70 px-1 font-mono text-xs">.env.example</code>), restart the backend, then run an inspection. Get a key at aistudio.google.com/apikey. Nothing is simulated in the meantime.
        </Alert>
      )}
      {cfg && cfg.references_ready === 0 && (
        <Alert tone="blue" title="No processed reference document yet">
          Upload the official BCP-2021 PDF on the <Link className="underline" to="/references">Reference Documents</Link> page so retrieved code passages can support the report. Reports will state explicitly when no relevant provision was found.
        </Alert>
      )}

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        {tiles.map(t => (
          <Card key={t.label} className="p-4">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted">{t.label}</p>
              <t.icon className="h-5 w-5 text-brand" />
            </div>
            <p className="mt-1 text-3xl font-bold text-navy">{t.value}</p>
            {t.sub && <p className="mt-1 flex items-center gap-1 text-xs font-medium text-red-600"><AlertTriangle className="h-3.5 w-3.5" />{t.sub}</p>}
          </Card>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-5">
        <Card className="p-5 lg:col-span-2">
          <h2 className="font-semibold text-navy">Inspection activity</h2>
          <p className="text-xs text-muted">Inspections created per day — last 14 days</p>
          <div className="mt-5 flex h-32 items-end gap-1.5">
            {stats.activity.map(a => (
              <div key={a.date} className="flex flex-1 flex-col items-center gap-1" title={`${a.date}: ${a.count}`}>
                <div className="flex w-full items-end justify-center" style={{ height: 96 }}>
                  <div className="w-full max-w-6 rounded-t bg-brand transition-all" style={{ height: `${Math.max(a.count ? 6 : 2, (a.count / max) * 96)}px`, opacity: a.count ? 1 : 0.25 }} />
                </div>
                <span className="text-[10px] text-muted">{a.date.slice(8)}</span>
              </div>
            ))}
          </div>
          <div className="mt-4 flex items-center gap-2 border-t border-line pt-3 text-sm text-muted">
            <BookOpen className="h-4 w-4 text-brand" />
            {stats.reference_chunks > 0
              ? <>{stats.references_ready} reference document(s) ready · {stats.reference_chunks.toLocaleString()} passages indexed from BCP-2021.</>
              : <>No BCP-2021 passages indexed yet.</>}
          </div>
        </Card>

        <Card className="lg:col-span-3">
          <div className="flex items-center justify-between border-b border-line px-5 py-4">
            <h2 className="font-semibold text-navy">Recent inspections</h2>
            <Link to="/history" className="text-sm font-medium text-brand hover:underline">View all</Link>
          </div>
          {stats.recent.length === 0 ? (
            <EmptyState title="No inspections yet" action={<Link to="/new" className={btnPrimary}><PlusCircle className="h-4 w-4" /> Start your first inspection</Link>}>
              Create an inspection, upload photographs of walls, ceilings, roofs and other areas, and receive an evidence-based assessment report.
            </EmptyState>
          ) : (
            <ul className="divide-y divide-line">
              {stats.recent.map(r => (
                <li key={r.id}>
                  <Link to={`/inspections/${r.id}`} className="flex flex-wrap items-center justify-between gap-2 px-5 py-3.5 transition hover:bg-slate-50">
                    <div>
                      <p className="font-medium text-ink">{r.title}</p>
                      <p className="text-xs text-muted">{r.property_type}{r.location ? ` · ${r.location}` : ''} · {r.created_at ? new Date(r.created_at).toLocaleString() : ''}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs text-muted">{r.analyzed_count}/{r.image_count} photos · {r.issue_count} issues</span>
                      {statusBadge(r.status)}
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
