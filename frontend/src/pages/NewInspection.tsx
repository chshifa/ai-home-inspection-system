import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, Check, CloudUpload, FileImage, Loader2, RefreshCw, Sparkles , X } from 'lucide-react';
import { configApi, inspectionsApi, apiError } from '../api/client';
import { AREAS, type ConfigStatus } from '../types';
import { Alert, Card, btnPrimary, btnSecondary, inputCls, labelCls } from '../components/ui';

interface Staged { file: File; area: string; notes: string; preview: string; }
const STEPS = ['Property information', 'Photographs & areas', 'Review & submit', 'Analysis'];
const MAX_MB = 10;

export default function NewInspection() {
  const navigate = useNavigate();
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({ title: '', property_type: 'House', location: '', description: '', notes: '' });
  const [staged, setStaged] = useState<Staged[]>([]);
  const [cfg, setCfg] = useState<ConfigStatus | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [progressMsg, setProgressMsg] = useState('');
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => { configApi.status().then(setCfg).catch(() => setCfg(null)); }, []);

  const addFiles = useCallback((files: FileList | File[]) => {
    setError('');
    const next: Staged[] = [];
    for (const f of Array.from(files)) {
      if (!['image/jpeg', 'image/png', 'image/webp'].includes(f.type)) { setError(`"${f.name}" is not JPEG/PNG/WEBP and was skipped.`); continue; }
      if (f.size > MAX_MB * 1024 * 1024) { setError(`"${f.name}" exceeds ${MAX_MB} MB and was skipped.`); continue; }
      next.push({ file: f, area: 'General', notes: '', preview: URL.createObjectURL(f) });
    }
    setStaged(s => [...s, ...next]);
  }, []);

  function updateStaged(i: number, patch: Partial<Staged>) {
    setStaged(s => s.map((x, idx) => idx === i ? { ...x, ...patch } : x));
  }
  function removeStaged(i: number) {
    setStaged(s => s.filter((_, idx) => { if (idx === i) URL.revokeObjectURL(s[idx].preview); return idx !== i; }));
  }

  async function submit() {
    setError(''); setBusy(true); setStep(3);
    let inspectionId: number | null = null;
    try {
      setProgressMsg('Creating inspection record…');
      const created = await inspectionsApi.create(form);
      inspectionId = created.id;
      setProgressMsg(`Uploading ${staged.length} photograph(s)…`);
      await inspectionsApi.uploadImages(created.id, staged.map(s => s.file), staged.map(s => ({ area: s.area, notes: s.notes })));
      setProgressMsg('Photographs stored. Sending each photo to Gemini Vision for analysis — this can take a minute…');
      const res = await inspectionsApi.analyze(created.id);
      setProgressMsg('Retrieving BCP-2021 references and preparing results…');
      if (res.failed > 0 && res.analyzed === 0) {
        setError(`Analysis failed for all photographs: ${res.failures?.[0]?.error || 'unknown error'}. The inspection was saved — open it to retry.`);
        setBusy(false);
        navigate(`/inspections/${created.id}`);
        return;
      }
      navigate(`/inspections/${created.id}`);
    } catch (e) {
      const msg = apiError(e, 'Submission failed.');
      setError(msg);
      setBusy(false);
      setStep(2);
      if (inspectionId) setError(`${msg} (Inspection #${inspectionId} was saved — you can reopen it from History.)`);
    }
  }

  const canNext1 = form.title.trim().length >= 2;
  const canNext2 = staged.length > 0;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold text-navy">New Inspection</h1>
        <p className="mt-0.5 text-sm text-muted">Upload photographs of each area — Gemini will assess visible condition and BCP-2021 passages will be retrieved for relevant findings.</p>
      </div>

      {cfg && !cfg.gemini_configured && (
        <Alert tone="amber" title="Gemini is not configured on the server yet">
          You can still create the inspection and upload photographs, but analysis will fail until <code className="rounded bg-white/70 px-1 font-mono text-xs">GEMINI_API_KEY</code> is set in <code className="rounded bg-white/70 px-1 font-mono text-xs">backend/.env</code> and the backend restarted. See the Settings page.
        </Alert>
      )}
      {error && <Alert tone="red" title="Please review">{error}</Alert>}

      <ol className="flex flex-wrap gap-2">
        {STEPS.map((s, i) => (
          <li key={s} className={`flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm font-medium ${i === step ? 'border-brand bg-brand text-white' : i < step ? 'border-brand/30 bg-brand-light text-brand-dark' : 'border-line bg-white text-muted'}`}>
            <span className="flex h-5 w-5 items-center justify-center rounded-full bg-white/25 text-xs">{i < step ? <Check className="h-3.5 w-3.5" /> : i + 1}</span>{s}
          </li>
        ))}
      </ol>

      {step === 0 && (
        <Card className="p-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className={labelCls} htmlFor="title">Inspection title *</label>
              <input id="title" className={inputCls} placeholder="e.g. DHA Phase 5 — 10 Marla House" value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} />
            </div>
            <div>
              <label className={labelCls} htmlFor="ptype">Property type</label>
              <select id="ptype" className={inputCls} value={form.property_type} onChange={e => setForm({ ...form, property_type: e.target.value })}>
                {['House', 'Apartment', 'Townhouse', 'Commercial', 'Other residential'].map(t => <option key={t}>{t}</option>)}
              </select>
            </div>
            <div>
              <label className={labelCls} htmlFor="loc">Property location (optional)</label>
              <input id="loc" className={inputCls} placeholder="e.g. Lahore, Punjab" value={form.location} onChange={e => setForm({ ...form, location: e.target.value })} />
            </div>
            <div className="sm:col-span-2">
              <label className={labelCls} htmlFor="desc">Property description (optional)</label>
              <textarea id="desc" rows={3} className={inputCls} placeholder="Age, construction type, floors…" value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
            </div>
            <div className="sm:col-span-2">
              <label className={labelCls} htmlFor="notes">Inspection notes (optional)</label>
              <textarea id="notes" rows={2} className={inputCls} placeholder="Anything the assessor should pay attention to…" value={form.notes} onChange={e => setForm({ ...form, notes: e.target.value })} />
            </div>
          </div>
          <div className="mt-6 flex justify-end">
            <button className={btnPrimary} disabled={!canNext1} onClick={() => setStep(1)}>Continue <ArrowRight className="h-4 w-4" /></button>
          </div>
          {!canNext1 && <p className="mt-2 text-right text-xs text-muted">Enter a title (at least 2 characters) to continue.</p>}
        </Card>
      )}

      {step === 1 && (
        <div className="space-y-4">
          <Card className="p-6">
            <div
              onDragOver={e => { e.preventDefault(); setDragOver(true); }}
              onDragLeave={() => setDragOver(false)}
              onDrop={e => { e.preventDefault(); setDragOver(false); addFiles(e.dataTransfer.files); }}
              className={`rounded-lg border-2 border-dashed px-6 py-10 text-center transition ${dragOver ? 'border-brand bg-brand-light' : 'border-line bg-slate-50'}`}
            >
              <CloudUpload className="mx-auto h-10 w-10 text-brand" />
              <p className="mt-3 font-medium text-ink">Drag and drop photographs here</p>
              <p className="text-sm text-muted">JPEG, PNG or WEBP · max {MAX_MB} MB each · one or many areas</p>
              <button type="button" className={`${btnSecondary} mt-4`} onClick={() => fileRef.current?.click()}><FileImage className="h-4 w-4" /> Browse files</button>
              <input ref={fileRef} type="file" accept="image/jpeg,image/png,image/webp" multiple className="hidden"
                onChange={e => { if (e.target.files) addFiles(e.target.files); e.target.value = ''; }} />
            </div>

            {staged.length === 0 ? (
              <p className="py-6 text-center text-sm text-muted">No photographs selected yet. Add clear, well-lit photos of walls, ceilings, floors, roofs, doors/windows, bathrooms, kitchens or exterior areas.</p>
            ) : (
              <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                {staged.map((s, i) => (
                  <div key={i} className="overflow-hidden rounded-lg border border-line bg-white">
                    <div className="relative">
                      <img src={s.preview} alt={s.file.name} className="h-36 w-full object-cover" />
                      <button onClick={() => removeStaged(i)} className="absolute right-2 top-2 rounded-full bg-white/95 p-1.5 text-red-600 shadow hover:bg-red-50" aria-label={`Remove ${s.file.name}`}><X className="h-4 w-4" /></button>
                    </div>
                    <div className="space-y-2 p-3">
                      <p className="truncate text-xs font-medium" title={s.file.name}>{s.file.name} <span className="font-normal text-muted">({(s.file.size / 1024 / 1024).toFixed(1)} MB)</span></p>
                      <select className={inputCls} value={s.area} onChange={e => updateStaged(i, { area: e.target.value })} aria-label="Property area">
                        {AREAS.map(a => <option key={a}>{a}</option>)}
                      </select>
                      <input className={inputCls} placeholder="Optional note for this photo…" value={s.notes} onChange={e => updateStaged(i, { notes: e.target.value })} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
          <div className="flex justify-between">
            <button className={btnSecondary} onClick={() => setStep(0)}><ArrowLeft className="h-4 w-4" /> Back</button>
            <button className={btnPrimary} disabled={!canNext2} onClick={() => setStep(2)}>Continue to review <ArrowRight className="h-4 w-4" /></button>
          </div>
          {!canNext2 && <p className="text-right text-xs text-muted">Add at least one photograph to continue.</p>}
        </div>
      )}

      {step === 2 && (
        <div className="space-y-4">
          <Card className="p-6">
            <h2 className="font-semibold text-navy">Review before submitting</h2>
            <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-2">
              <div><dt className="text-muted">Title</dt><dd className="font-medium">{form.title}</dd></div>
              <div><dt className="text-muted">Property</dt><dd className="font-medium">{form.property_type}{form.location ? ` · ${form.location}` : ''}</dd></div>
              {form.description && <div className="sm:col-span-2"><dt className="text-muted">Description</dt><dd>{form.description}</dd></div>}
              {form.notes && <div className="sm:col-span-2"><dt className="text-muted">Notes</dt><dd>{form.notes}</dd></div>}
            </dl>
            <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {staged.map((s, i) => (
                <div key={i} className="flex items-center gap-3 rounded-lg border border-line p-2.5">
                  <img src={s.preview} alt="" className="h-14 w-16 rounded object-cover" />
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{s.file.name}</p>
                    <p className="text-xs text-brand-dark">{s.area}</p>
                    {s.notes && <p className="truncate text-xs text-muted">{s.notes}</p>}
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-4 rounded-md bg-slate-50 px-3 py-2 text-xs text-muted">
              Each photograph is analysed individually by Gemini Vision. Relevant Building Code of Pakistan 2021 passages are then retrieved per finding. Severity labels are indicative only — a photograph cannot certify structural safety or code compliance.
            </p>
          </Card>
          <div className="flex justify-between">
            <button className={btnSecondary} onClick={() => setStep(1)}><ArrowLeft className="h-4 w-4" /> Back to photographs</button>
            <button className={btnPrimary} disabled={busy} onClick={submit}><Sparkles className="h-4 w-4" /> Start AI analysis</button>
          </div>
        </div>
      )}

      {step === 3 && (
        <Card className="p-8 text-center">
          <Loader2 className="mx-auto h-10 w-10 animate-spin text-brand" />
          <h2 className="mt-4 font-semibold text-navy">Analysing your photographs</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-muted">{progressMsg || 'Working…'}</p>
          <ol className="mx-auto mt-6 max-w-sm space-y-2 text-left text-sm text-muted">
            {['Uploading images', 'Preparing images', 'Analysing photographs with Gemini Vision', 'Retrieving BCP-2021 technical references', 'Generating structured assessment'].map((s) => (
              <li key={s} className="flex items-center gap-2"><Check className="h-4 w-4 text-brand/50" />{s}</li>
            ))}
          </ol>
          <p className="mt-4 text-xs text-muted">Progress is shown by stage, not a fabricated percentage. Please keep this tab open.</p>
          {busy && <button className={`${btnSecondary} mt-4`} onClick={() => navigate('/history')}><RefreshCw className="h-4 w-4" /> Go to History (analysis continues server-side for this request)</button>}
        </Card>
      )}
    </div>
  );
}
