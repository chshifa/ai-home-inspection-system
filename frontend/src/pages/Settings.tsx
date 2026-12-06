import { useEffect, useState } from 'react';
import { BookOpen, CheckCircle2, KeyRound, Loader2, Server, XCircle } from 'lucide-react';
import { configApi, apiError } from '../api/client';
import type { ConfigStatus } from '../types';
import { Alert, Card, Spinner } from '../components/ui';

export default function Settings() {
  const [cfg, setCfg] = useState<ConfigStatus | null>(null);
  const [healthy, setHealthy] = useState<boolean | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    configApi.status().then(setCfg).catch(e => setError(apiError(e, 'Could not reach the backend. Start it with: cd backend && uvicorn app.main:app --reload --port 8000')));
    configApi.health().then(() => setHealthy(true)).catch(() => setHealthy(false));
  }, []);

  if (error && !cfg) return <Alert tone="red" title="Backend unreachable">{error}</Alert>;
  if (!cfg) return <Spinner label="Loading configuration status…" />;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy">Settings</h1>
        <p className="mt-0.5 text-sm text-muted">Live server configuration status. Secrets are never shown here — keys stay in <code className="font-mono text-xs">backend/.env</code> on the server only.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="p-5">
          <h2 className="flex items-center gap-2 font-semibold text-navy"><Server className="h-5 w-5 text-brand" /> Backend</h2>
          <div className="mt-3 space-y-2 text-sm">
            <p className="flex items-center justify-between">API health <span className="inline-flex items-center gap-1.5 font-medium">{healthy === null ? <Loader2 className="h-4 w-4 animate-spin" /> : healthy ? <><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Connected</> : <><XCircle className="h-4 w-4 text-red-600" /> Unreachable</>}</span></p>
            <p className="flex items-center justify-between">Max upload size <b>{cfg.max_upload_mb} MB</b></p>
            <p className="flex items-center justify-between">Database <b>SQLite (local prototype)</b></p>
          </div>
        </Card>

        <Card className="p-5">
          <h2 className="flex items-center gap-2 font-semibold text-navy"><KeyRound className="h-5 w-5 text-brand" /> Gemini AI</h2>
          <div className="mt-3 space-y-2 text-sm">
            <p className="flex items-center justify-between">API key <span className="inline-flex items-center gap-1.5 font-medium">{cfg.gemini_configured ? <><CheckCircle2 className="h-4 w-4 text-emerald-600" /> Configured</> : <><XCircle className="h-4 w-4 text-amber-600" /> Not configured</>}</span></p>
            <p className="flex items-center justify-between">Model <b className="font-mono text-xs">{cfg.gemini_model}</b></p>
          </div>
          {!cfg.gemini_configured && (
            <div className="mt-4 rounded-md bg-amber-50 p-3 text-sm text-amber-900">
              <p className="font-semibold">To enable real AI analysis:</p>
              <ol className="mt-1 list-decimal space-y-1 pl-5">
                <li>Get a key at <span className="font-mono text-xs">aistudio.google.com/apikey</span></li>
                <li>Copy <span className="font-mono text-xs">backend/.env.example</span> to <span className="font-mono text-xs">backend/.env</span> and set <span className="font-mono text-xs">GEMINI_API_KEY=…</span></li>
                <li>Restart the backend: <span className="font-mono text-xs">cd backend &amp;&amp; uvicorn app.main:app --reload --port 8000</span></li>
              </ol>
              <p className="mt-2 text-xs">Until then, analysis returns a clear “not configured” error — results are never simulated.</p>
            </div>
          )}
        </Card>

        <Card className="p-5 md:col-span-2">
          <h2 className="flex items-center gap-2 font-semibold text-navy"><BookOpen className="h-5 w-5 text-brand" /> Building Code of Pakistan 2021</h2>
          <div className="mt-3 grid gap-2 text-sm sm:grid-cols-3">
            <p>Documents registered<br /><b className="text-lg text-navy">{cfg.reference_documents}</b></p>
            <p>Ready for retrieval<br /><b className="text-lg text-navy">{cfg.references_ready}</b></p>
            <p>Passages indexed<br /><b className="text-lg text-navy">{cfg.reference_chunks.toLocaleString()}</b></p>
          </div>
          <p className="mt-2 text-xs text-muted">Manage documents on the Reference Documents page. A PDF placed in <span className="font-mono">backend/reference_documents/</span> is auto-processed on backend startup.</p>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="font-semibold text-navy">About this prototype</h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
          <li>Single-user local mode (no login) — appropriate for a local prototype; not a multi-user production deployment.</li>
          <li>Image-based inspection only. Video and custom YOLO models are planned future extensions, intentionally not included.</li>
          <li>Findings are visual observations with indicative severity. They do not certify structural safety or code compliance.</li>
        </ul>
      </Card>
    </div>
  );
}
