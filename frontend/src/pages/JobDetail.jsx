import { Fragment, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { ScoreBar } from "../components/ScoreBar";
import { Button, Chip, Empty, ErrorNote, Field, Notice, PageHeader, Panel, Spinner, StageChip, inputCls, useLoad } from "../components/ui";

const DEFAULT_W = { keyword: 0.4, tfidf: 0.15, semantic: 0.35, experience: 0.1 };

export default function JobDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const job = useLoad(() => api.get(`/jobs/${id}`).then((r) => r.data), [id]);
  const rank = useLoad(() => api.get(`/jobs/${id}/ranking`).then((r) => r.data), [id]);
  const [open, setOpen] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);
  const [showW, setShowW] = useState(false);
  const [w, setW] = useState(DEFAULT_W);
  const sum = Object.values(w).reduce((a, b) => a + Number(b), 0);

  const run = async (custom) => {
    setBusy(true); setError(null); setMsg(null);
    try {
      const { data } = await api.post(`/jobs/${id}/match`, custom ? Object.fromEntries(Object.entries(w).map(([k, v]) => [k, Number(v)])) : undefined);
      setMsg(`Scored ${data.scored} candidate(s).` + (data.skipped_unprocessed ? ` ${data.skipped_unprocessed} skipped: resume not processed.` : "") +
        (data.scored && !data.semantic_used ? " Semantic similarity was unavailable, so its weight was redistributed." : ""));
      rank.reload();
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };

  const remove = async () => {
    if (!window.confirm("Delete this job and its applications? Candidates themselves are kept.")) return;
    try { await api.delete(`/jobs/${id}`); navigate("/jobs"); } catch (e) { setError(errMsg(e)); }
  };

  if (job.loading) return <Spinner />;
  if (job.error) return <ErrorNote>{errMsg(job.error)}</ErrorNote>;
  const j = job.data;
  return (
    <>
      <PageHeader title={j.title} subtitle={`${j.min_experience_years ? j.min_experience_years + "+ years experience · " : ""}${j.applicant_count} applicant(s)`}>
        <Link to={`/upload?job=${id}`} className="rounded-md border border-line bg-white px-3.5 py-2 text-sm font-medium hover:bg-canvas">Upload resumes</Link>
        <Link to={`/jobs/${id}/edit`} className="rounded-md border border-line bg-white px-3.5 py-2 text-sm font-medium hover:bg-canvas">Edit</Link>
        <Button variant="secondary" onClick={remove}>Delete</Button>
      </PageHeader>

      <div className="mb-6 grid gap-6 lg:grid-cols-3">
        <Panel title="Required skills"><div className="flex flex-wrap gap-1.5">{j.required_skills.length ? j.required_skills.map((s) => <Chip key={s} tone="good">{s}</Chip>) : <span className="text-sm text-ink-mute">None extracted. Edit the job to add some.</span>}</div></Panel>
        <Panel title="Preferred skills"><div className="flex flex-wrap gap-1.5">{j.preferred_skills.length ? j.preferred_skills.map((s) => <Chip key={s}>{s}</Chip>) : <span className="text-sm text-ink-mute">None</span>}</div></Panel>
        <Panel title="Responsibilities">{j.responsibilities.length ? <ul className="list-disc space-y-1 pl-4 text-sm">{j.responsibilities.slice(0, 5).map((r) => <li key={r}>{r}</li>)}</ul> : <span className="text-sm text-ink-mute">None extracted</span>}</Panel>
      </div>

      <Panel title="Ranked candidates" action={
        <div className="flex gap-2">
          <Button variant="ghost" onClick={() => setShowW(!showW)}>Weights</Button>
          <Button onClick={() => run(false)} disabled={busy}>{busy ? "Scoring…" : "Run matching"}</Button>
        </div>}>
        {showW && (
          <div className="mb-5 rounded-md border border-line bg-canvas p-4">
            <p className="mb-3 text-sm text-ink-soft">Final score = 100 × (w₁·skill coverage + w₂·text similarity + w₃·meaning similarity + w₄·experience). Weights must sum to 1.</p>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              {Object.keys(w).map((k) => <Field key={k} label={k}><input type="number" step="0.05" min="0" max="1" className={inputCls} value={w[k]} onChange={(e) => setW({ ...w, [k]: e.target.value })} /></Field>)}
            </div>
            <div className="mt-3 flex items-center gap-3">
              <Button onClick={() => run(true)} disabled={busy || Math.abs(sum - 1) > 0.01}>Run with these weights</Button>
              <span className={`text-sm ${Math.abs(sum - 1) > 0.01 ? "text-danger" : "text-ink-mute"}`}>Sum: {sum.toFixed(2)}</span>
            </div>
          </div>
        )}
        {msg && <div className="mb-4"><Notice>{msg}</Notice></div>}
        {error && <div className="mb-4"><ErrorNote>{error}</ErrorNote></div>}
        {rank.loading && <Spinner />}
        {rank.data?.length === 0 && <Empty title="No applicants yet">Upload resumes for this job, then run matching.</Empty>}
        {rank.data?.length > 0 && (
          <table className="w-full text-sm">
            <thead className="text-left text-ink-mute"><tr><th className="pb-2 font-medium">#</th><th className="pb-2 font-medium">Candidate</th><th className="pb-2 font-medium">Score</th><th className="pb-2 font-medium">Skills</th><th className="pb-2 font-medium">Stage</th><th /></tr></thead>
            <tbody>
              {rank.data.map((a, i) => (
                <Fragment key={a.id}>
                  <tr className="border-t border-line align-top">
                    <td className="py-3 pr-3 text-ink-mute">{a.match ? i + 1 : "-"}</td>
                    <td className="py-3 pr-3"><Link className="font-medium text-accent hover:underline" to={`/candidates/${a.candidate_id}`}>{a.candidate_name}</Link>
                      {a.processing_status && a.processing_status !== "done" && <div className="text-xs text-amber">Resume {a.processing_status}</div>}</td>
                    <td className="py-3 pr-3"><ScoreBar match={a.match} compact /></td>
                    <td className="py-3 pr-3 text-ink-soft">{a.match ? <>{a.match.matched_skills.length} matched · {a.match.missing_skills.length} missing</> : "-"}</td>
                    <td className="py-3 pr-3"><StageChip stage={a.stage} /></td>
                    <td className="py-3 text-right">{a.match && <button className="text-accent hover:underline" onClick={() => setOpen(open === a.id ? null : a.id)}>{open === a.id ? "Hide" : "Why?"}</button>}</td>
                  </tr>
                  {open === a.id && a.match && (
                    <tr className="bg-canvas/60"><td /><td colSpan={5} className="space-y-3 py-4 pr-3">
                      <ScoreBar match={a.match} />
                      <div><p className="mb-1 text-xs font-medium text-ink-mute">Matched skills</p><div className="flex flex-wrap gap-1">{a.match.matched_skills.map((s) => <Chip key={s} tone="good">{s}</Chip>)}{!a.match.matched_skills.length && <span className="text-sm text-ink-mute">None</span>}</div></div>
                      <div><p className="mb-1 text-xs font-medium text-ink-mute">Missing skills</p><div className="flex flex-wrap gap-1">{a.match.missing_skills.map((s) => <Chip key={s.skill} tone={s.importance === "required" ? "bad" : "warn"} title={s.importance}>{s.skill}</Chip>)}{!a.match.missing_skills.length && <span className="text-sm text-ink-mute">None</span>}</div></div>
                      {a.match.evidence.length > 0 && <div><p className="mb-1 text-xs font-medium text-ink-mute">Evidence from the resume</p><ul className="space-y-1 text-sm">{a.match.evidence.slice(0, 5).map((e) => <li key={e.skill}><b>{e.skill}:</b> <span className="text-ink-soft">“{e.snippet}”</span></li>)}</ul></div>}
                    </td></tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        )}
      </Panel>
    </>
  );
}
