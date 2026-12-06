import { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpen, Loader2, Search, Trash2, Upload } from 'lucide-react';
import { referencesApi, apiError } from '../api/client';
import type { ReferenceDoc, RefSection } from '../types';
import { Alert, Badge, Card, EmptyState, Spinner, btnDanger, btnPrimary, btnSecondary, inputCls } from '../components/ui';

export default function References() {
  const [docs, setDocs] = useState<ReferenceDoc[] | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<RefSection[] | null>(null);
  const [searching, setSearching] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(() => {
    referencesApi.list().then(setDocs).catch(e => setError(apiError(e, 'Could not load reference documents.')));
  }, []);
  useEffect(() => { load(); }, [load]);

  async function upload(file: File) {
    setBusy(true); setError('');
    try { await referencesApi.upload(file); load(); }
    catch (e) { setError(apiError(e, 'Upload/processing failed.')); }
    finally { setBusy(false); }
  }

  async function remove(d: ReferenceDoc) {
    if (!confirm(`Remove "${d.name}" and its indexed passages?`)) return;
    try { await referencesApi.remove(d.id); load(); }
    catch (e) { setError(apiError(e, 'Remove failed.')); }
  }

  async function search(e: React.FormEvent) {
    e.preventDefault(); setSearching(true); setError(''); setResults(null);
    try { const r = await referencesApi.search(query); setResults(r.results); }
    catch (err) { setError(apiError(err, 'Search failed.')); }
    finally { setSearching(false); }
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy">Reference Documents</h1>
        <p className="mt-0.5 text-sm text-muted">The Building Code of Pakistan 2021 (BCP-2021) is the primary technical reference. Text is extracted per page and indexed for retrieval during assessment.</p>
      </div>
      {error && <Alert tone="red" title="Something went wrong">{error}</Alert>}

      <Card className="p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-semibold text-navy">Upload a reference PDF</h2>
            <p className="text-sm text-muted">Official BCP-2021 PDF (max 60 MB). Processing extracts text with page numbers and detected chapter/section headings.</p>
          </div>
          <button className={btnPrimary} disabled={busy} onClick={() => fileRef.current?.click()}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Upload className="h-4 w-4" />} {busy ? 'Processing PDF…' : 'Upload PDF'}
          </button>
          <input ref={fileRef} type="file" accept="application/pdf" className="hidden" onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = ''; }} />
        </div>
      </Card>

      {docs === null ? <Spinner label="Loading documents…" /> : docs.length === 0 ? (
        <Card><EmptyState title="No reference documents yet">Upload the official BCP-2021 PDF above. Until then, reports will explicitly state that no relevant provision was retrieved — references are never invented.</EmptyState></Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {docs.map(d => (
            <Card key={d.id} className="p-5">
              <div className="flex items-start gap-3">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-brand-light text-brand"><BookOpen className="h-5 w-5" /></div>
                <div className="min-w-0 flex-1">
                  <p className="truncate font-medium" title={d.name}>{d.name}</p>
                  <p className="text-xs text-muted">{(d.file_size / 1024 / 1024).toFixed(1)} MB · {d.chunk_count.toLocaleString()} passages · {d.created_at ? new Date(d.created_at).toLocaleDateString() : ''}</p>
                  <div className="mt-2"><Badge tone={d.status === 'ready' ? 'green' : d.status === 'failed' ? 'red' : 'amber'}>{d.status === 'ready' ? 'Ready for retrieval' : d.status}</Badge></div>
                  {d.error_message && <p className="mt-2 text-xs text-red-700">{d.error_message}</p>}
                </div>
                <button className={btnDanger} onClick={() => remove(d)} title="Remove document"><Trash2 className="h-4 w-4" /></button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Card className="p-5">
        <h2 className="font-semibold text-navy">Test retrieval</h2>
        <p className="text-sm text-muted">See which BCP-2021 passages match a technical query — the same retrieval used after Gemini findings.</p>
        <form onSubmit={search} className="mt-3 flex gap-2">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input className={`${inputCls} pl-9`} placeholder="e.g. concrete spalling corrosion reinforcement cover" value={query} onChange={e => setQuery(e.target.value)} required />
          </div>
          <button className={btnSecondary} disabled={searching || !query.trim()} type="submit">{searching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />} Search</button>
        </form>
        {results !== null && (
          results.length === 0
            ? <p className="mt-4 text-sm text-muted">No relevant passage found. In reports this is stated explicitly rather than inventing a reference.</p>
            : <div className="mt-4 space-y-3">
                {results.map((r, i) => (
                  <div key={i} className="rounded-md border border-line p-3 text-sm">
                    <p className="font-medium">{r.chapter || 'Chapter not detected'}{r.section ? `, ${r.section}` : ''}{r.page_number ? `, page ${r.page_number}` : ''}</p>
                    <p className="mt-1 text-muted">{(r.excerpt || '').slice(0, 500)}…</p>
                  </div>
                ))}
              </div>
        )}
      </Card>
    </div>
  );
}
