import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, BookOpen, Camera, CheckCircle2, Download, FileWarning, Loader2, MapPin, RefreshCw, ShieldAlert, Sparkles, Trash2 } from 'lucide-react';
import { inspectionsApi, apiError } from '../api/client';
import type { Inspection } from '../types';
import { Alert, Badge, Card, EmptyState, Spinner, btnDanger, btnPrimary, btnSecondary, severityTone, statusBadge } from '../components/ui';

export default function InspectionDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState<Inspection | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState('');
  const [openImg, setOpenImg] = useState<number | null>(null);

  const load = useCallback(() => {
    inspectionsApi.get(Number(id)).then((d: Inspection) => {
      setData(d);
      if (d.images[0]) setOpenImg(d.images[0].id);
    }).catch(e => setError(apiError(e, 'Could not load this inspection.')));
  }, [id]);

  useEffect(() => { load(); }, [load]);

  async function reanalyze(force: boolean) {
    if (!confirm(force ? 'Re-analyse all photographs? Existing results will be replaced.' : 'Analyse photographs that have not completed yet?')) return;
    setBusy('analyze'); setError('');
    try { await inspectionsApi.analyze(Number(id), force); load(); }
    catch (e) { setError(apiError(e, 'Analysis failed.')); }
    finally { setBusy(''); }
  }

  async function remove() {
    if (!confirm('Delete this inspection, its photographs and results? This cannot be undone.')) return;
    setBusy('delete');
    try { await inspectionsApi.remove(Number(id)); navigate('/history'); }
    catch (e) { setError(apiError(e, 'Delete failed.')); setBusy(''); }
  }

  if (error && !data) return <div className="space-y-4"><Link to="/history" className="text-sm font-medium text-brand hover:underline">← History</Link><Alert tone="red" title="Could not load inspection">{error}</Alert></div>;
  if (!data) return <Spinner label="Loading inspection…" />;

  const allIssues = data.images.flatMap(img => (img.analysis?.issues || []).map(i => ({ img, issue: i })));
  const positives = data.images.flatMap(img => (img.analysis?.positive_observations || []).map(p => ({ img, text: p })));
  const analyzed = data.images.filter(i => i.analysis?.status === 'completed').length;
  const failed = data.images.filter(i => i.analysis?.status === 'failed');
  const highCount = allIssues.filter(x => x.issue.severity === 'High').length;

  return (
    <div className="space-y-5">
      <Link to="/history" className="inline-flex items-center gap-1 text-sm font-medium text-brand hover:underline"><ArrowLeft className="h-4 w-4" /> Inspection History</Link>

      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-2xl font-bold text-navy">{data.title}</h1>{statusBadge(data.status)}
          </div>
          <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-muted">
            <span>{data.property_type}</span>
            {data.location && <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5" />{data.location}</span>}
            <span>{data.created_at ? new Date(data.created_at).toLocaleString() : ''}</span>
            <span className="inline-flex items-center gap-1"><Camera className="h-3.5 w-3.5" />{analyzed}/{data.images.length} analysed</span>
          </p>
          {data.description && <p className="mt-2 max-w-2xl text-sm">{data.description}</p>}
          {data.notes && <p className="mt-1 max-w-2xl text-sm text-muted"><b>Notes:</b> {data.notes}</p>}
        </div>
        <div className="flex flex-wrap gap-2">
          <a className={btnPrimary} href={inspectionsApi.reportUrl(data.id, true)}><Download className="h-4 w-4" /> Download PDF report</a>
          {failed.length > 0 && <button className={btnSecondary} disabled={busy === 'analyze'} onClick={() => reanalyze(false)}>{busy === 'analyze' ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />} Retry failed ({failed.length})</button>}
          {data.images.length > 0 && <button className={btnSecondary} disabled={busy === 'analyze'} onClick={() => reanalyze(true)}><Sparkles className="h-4 w-4" /> Re-analyse all</button>}
          <button className={btnDanger} disabled={busy === 'delete'} onClick={remove}><Trash2 className="h-4 w-4" /> Delete</button>
        </div>
      </div>

      {error && <Alert tone="red" title="Action failed">{error}</Alert>}
      {busy === 'analyze' && <Alert tone="blue" title="Analysis running…">Each photograph is sent to Gemini individually, then BCP-2021 passages are retrieved per finding. This page will refresh when done.</Alert>}
      {highCount > 0 && (
        <Alert tone="red" title={`${highCount} finding(s) with indicative High severity`}>
          Severity is indicative, based only on visible photographic evidence — not a certified structural-risk classification. Prompt professional assessment is recommended for these items.
        </Alert>
      )}
      {failed.length > 0 && (
        <Alert tone="amber" title={`${failed.length} photograph(s) need attention`}>
          {failed.map(f => <p key={f.id} className="mt-0.5"><b>{f.original_filename}</b> ({f.area}): {f.analysis?.error_message || 'Analysis failed.'}</p>)}
        </Alert>
      )}

      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4 text-center"><p className="text-2xl font-bold text-navy">{data.images.length}</p><p className="text-xs text-muted">Photographs</p></Card>
        <Card className="p-4 text-center"><p className="text-2xl font-bold text-navy">{allIssues.length}</p><p className="text-xs text-muted">Potential issues</p></Card>
        <Card className="p-4 text-center"><p className="text-2xl font-bold text-navy">{positives.length}</p><p className="text-xs text-muted">Positive observations</p></Card>
      </div>

      {data.images.length === 0 ? (
        <Card><EmptyState title="No photographs in this inspection">This inspection has no images yet. Open it from History after uploading, or start a new inspection.</EmptyState></Card>
      ) : (
        <div className="space-y-4">
          {data.images.map(img => {
            const a = img.analysis; const open = openImg === img.id;
            return (
              <Card key={img.id} className="overflow-hidden">
                <button className="flex w-full items-center gap-4 px-4 py-3 text-left hover:bg-slate-50" onClick={() => setOpenImg(open ? null : img.id)}>
                  <img src={img.file_url} alt={img.original_filename} className="h-16 w-20 rounded object-cover" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{img.original_filename} <Badge tone="teal">{img.area}</Badge></p>
                    <p className="truncate text-xs text-muted">{img.notes || 'No photo note'} · {img.width}×{img.height} · {a?.model_used || ''}</p>
                    {a?.status === 'completed' && <p className="mt-0.5 line-clamp-2 text-sm text-muted">{a.overall_description}</p>}
                    {a?.status === 'failed' && <p className="mt-0.5 text-sm text-red-600">Analysis failed — see error above.</p>}
                    {!a && <p className="mt-0.5 text-sm text-amber-700">Not analysed yet.</p>}
                  </div>
                  <span className="text-muted">{open ? '▲' : '▼'}</span>
                </button>
                {open && a?.status === 'completed' && (
                  <div className="space-y-4 border-t border-line px-5 py-4">
                    <div className="flex flex-wrap gap-2">
                      <Badge tone="slate">Identified area: {a.area_identified || img.area}</Badge>
                      <Badge tone="slate">Image quality: {a.image_quality || '—'}</Badge>
                      <Badge tone={a.issues.length ? 'amber' : 'green'}>{a.issues.length} issue(s)</Badge>
                    </div>
                    {a.limitations?.length > 0 && <div><h4 className="flex items-center gap-1.5 text-sm font-semibold"><FileWarning className="h-4 w-4 text-amber-600" /> Limitations</h4><ul className="mt-1 list-disc pl-5 text-sm text-muted">{a.limitations.map((l, i) => <li key={i}>{l}</li>)}</ul></div>}

                    {a.issues.length === 0
                      ? <p className="rounded-md bg-emerald-50 px-3 py-2 text-sm text-emerald-800">No potential defects identified in this photograph. This covers only the photographed portion — it is not proof the whole area is defect-free.</p>
                      : a.issues.map(iss => (
                        <div key={iss.id} className="rounded-lg border border-line p-4">
                          <div className="flex flex-wrap items-center gap-2">
                            <h4 className="font-semibold">{iss.issue_name}</h4>
                            <Badge tone={severityTone(iss.severity)}>Indicative severity: {iss.severity}</Badge>
                            <Badge tone="slate">Confidence: {iss.confidence}</Badge>
                            <Badge tone="blue">{iss.category}</Badge>
                          </div>
                          <p className="mt-2 text-sm">{iss.description}</p>
                          <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-2">
                            <div><dt className="font-medium text-muted">Approximate location in photo</dt><dd>{iss.approximate_location || '—'}</dd></div>
                            <div><dt className="font-medium text-muted">Visual evidence</dt><dd>{iss.visual_evidence || '—'}</dd></div>
                            <div><dt className="font-medium text-muted">Severity basis</dt><dd>{iss.severity_basis || '—'}</dd></div>
                            <div><dt className="font-medium text-muted">Recommended action</dt><dd>{iss.recommended_action || '—'}</dd></div>
                          </dl>
                          {iss.reference_sections?.length > 0 ? (
                            <div className="mt-3 rounded-md bg-slate-50 p-3">
                              <p className="flex items-center gap-1.5 text-sm font-semibold text-navy"><BookOpen className="h-4 w-4 text-brand" /> BCP-2021 references (retrieved passages)</p>
                              {iss.reference_sections.map((r, i) => (
                                <div key={i} className="mt-2 border-t border-line pt-2 text-sm first:border-t-0 first:pt-0">
                                  <p className="font-medium">{r.document || 'Building Code of Pakistan 2021'}{r.chapter ? ` — ${r.chapter}` : ''}{r.section ? `, ${r.section}` : ''}{r.page_number ? `, page ${r.page_number}` : ''}</p>
                                  <p className="mt-0.5 text-muted">{r.relevance}</p>
                                  {r.excerpt && <p className="mt-1 text-xs italic text-muted">“{r.excerpt.slice(0, 400)}…”</p>}
                                </div>
                              ))}
                              <p className="mt-2 text-xs text-muted">A retrieved passage shows technical relevance only — a photograph alone cannot confirm a code violation.</p>
                            </div>
                          ) : (
                            <p className="mt-3 text-xs text-muted">BCP-2021: No directly relevant provision was identified in the available reference material for this observation.</p>
                          )}
                        </div>
                      ))}

                    {a.positive_observations?.length > 0 && (
                      <div><h4 className="flex items-center gap-1.5 text-sm font-semibold text-emerald-800"><CheckCircle2 className="h-4 w-4" /> Positive observations</h4>
                        <ul className="mt-1 list-disc pl-5 text-sm">{a.positive_observations.map((p, i) => <li key={i}>{p}</li>)}</ul></div>
                    )}
                    {a.additional_inspection_needed?.length > 0 && (
                      <div><h4 className="flex items-center gap-1.5 text-sm font-semibold text-amber-800"><ShieldAlert className="h-4 w-4" /> Additional inspection needed</h4>
                        <ul className="mt-1 list-disc pl-5 text-sm">{a.additional_inspection_needed.map((p, i) => <li key={i}>{p}</li>)}</ul></div>
                    )}
                    {a.overall_assessment && <p className="rounded-md bg-brand-light px-3 py-2 text-sm"><b>Overall for this photo:</b> {a.overall_assessment}</p>}
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      <Card className="p-5">
        <h3 className="font-semibold text-navy">Limitations</h3>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted">
          <li>Based solely on user-provided photographs; hidden defects cannot be evaluated.</li>
          <li>Photographs may not reveal the full extent or cause of a defect.</li>
          <li>Not a certified structural inspection; code compliance cannot be conclusively established from images alone.</li>
          <li>Significant or uncertain concerns should be assessed by a qualified professional on site.</li>
        </ul>
      </Card>
    </div>
  );
}
