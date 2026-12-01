import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { ScoreBar } from "../components/ScoreBar";
import { Button, Chip, ErrorNote, Field, Notice, PageHeader, Panel, STAGES, Spinner, StageChip, inputCls, useLoad } from "../components/ui";

function AIResultView({ kind, result }) {
  const d = result.data;
  return (
    <div className="space-y-3 text-sm">
      {result.injection_flags.length > 0 && <Notice tone="warn">This resume or job description contains instruction-like text ({result.injection_flags.join(", ")}). It was treated as data and did not affect scores. Review the document manually.</Notice>}
      {result.unverified_removed > 0 && <Notice tone="warn">{result.unverified_removed} AI statement(s) were removed because their supporting quote was not found in the resume.</Notice>}
      {kind === "summary" && (<>
        <p>{d.summary}</p>
        {d.strengths.length > 0 && <div><p className="mb-1 font-medium">Strengths</p><ul className="space-y-1">{d.strengths.map((s, i) => <li key={i}>{s.claim}<span className="block text-xs text-ink-mute">“{s.quote}”</span></li>)}</ul></div>}
        {d.concerns.length > 0 && <div><p className="mb-1 font-medium">Concerns</p><ul className="space-y-1">{d.concerns.map((s, i) => <li key={i}>{s.claim}{s.quote && <span className="block text-xs text-ink-mute">“{s.quote}”</span>}</li>)}</ul></div>}
        {d.missing_information.length > 0 && <div><p className="mb-1 font-medium">Not stated in the resume</p><ul className="list-disc pl-4 text-ink-soft">{d.missing_information.map((m, i) => <li key={i}>{m}</li>)}</ul></div>}
      </>)}
      {kind === "gap" && (<>
        <p>{d.overall}</p>
        <ul className="space-y-3">{d.gaps.map((g, i) => <li key={i} className="rounded-md border border-line p-3"><div className="mb-1 flex items-center gap-2"><b>{g.skill}</b><Chip tone={g.importance === "required" ? "bad" : "warn"}>{g.importance}</Chip></div>
          <p>{g.explanation}</p>{g.related_quote && <p className="mt-1 text-xs text-ink-mute">Related: “{g.related_quote}”</p>}{g.learning_suggestion && <p className="mt-1 text-xs text-ink-soft">Suggestion: {g.learning_suggestion}</p>}</li>)}</ul>
      </>)}
      {kind === "questions" && (
        <ol className="list-decimal space-y-3 pl-5">{d.questions.map((q, i) => <li key={i}><p>{q.question}</p><p className="text-xs text-ink-mute"><Chip>{q.category}</Chip> {q.rationale}</p>{q.based_on_quote && <p className="text-xs text-ink-mute">Based on: “{q.based_on_quote}”</p>}</li>)}</ol>
      )}
      <p className="border-t border-line pt-2 text-xs text-ink-mute">{result.disclaimer}</p>
    </div>
  );
}

function AIPanel({ apps }) {
  const [appId, setAppId] = useState(apps[0]?.id);
  const [kind, setKind] = useState(null);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [saved, setSaved] = useState(false);
  const paths = { summary: "summary", gap: "skill-gap", questions: "interview-questions" };

  const run = async (k) => {
    setBusy(true); setError(null); setResult(null); setKind(k); setSaved(false);
    try { setResult((await api.post(`/applications/${appId}/ai/${paths[k]}`)).data); }
    catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };
  const save = async () => {
    try { await api.post(`/applications/${appId}/interviews`, { questions: result.data.questions }); setSaved(true); }
    catch (e) { setError(errMsg(e)); }
  };

  return (
    <Panel title="AI assistance">
      <div className="space-y-4">
        <Field label="For job"><select className={inputCls} value={appId} onChange={(e) => { setAppId(Number(e.target.value)); setResult(null); }}>{apps.map((a) => <option key={a.id} value={a.id}>{a.job_title}</option>)}</select></Field>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" disabled={busy} onClick={() => run("summary")}>Summary</Button>
          <Button variant="secondary" disabled={busy} onClick={() => run("gap")}>Skill gaps</Button>
          <Button variant="secondary" disabled={busy} onClick={() => run("questions")}>Interview questions</Button>
        </div>
        {busy && <Spinner label="Asking Gemini" />}
        <ErrorNote>{error}</ErrorNote>
        {result && <AIResultView kind={kind} result={result} />}
        {result && kind === "questions" && <Button variant="ghost" disabled={saved} onClick={save}>{saved ? "Saved to interviews" : "Save as interview plan"}</Button>}
      </div>
    </Panel>
  );
}

export default function CandidateProfile() {
  const { id } = useParams();
  const navigate = useNavigate();
  const cand = useLoad(() => api.get(`/candidates/${id}`).then((r) => r.data), [id]);
  const jobs = useLoad(() => api.get("/jobs").then((r) => r.data));
  const [apps, setApps] = useState([]);
  const [error, setError] = useState(null);
  const [addJob, setAddJob] = useState("");

  const loadApps = () => api.get("/applications").then((r) => setApps(r.data.filter((a) => a.candidate_id === Number(id)))).catch(() => {});
  useEffect(() => { loadApps(); }, [id, cand.data]); // eslint-disable-line

  const setStage = async (a, stage) => {
    try { await api.patch(`/applications/${a.id}/stage`, { stage }); loadApps(); } catch (e) { setError(errMsg(e)); }
  };
  const link = async () => {
    try { await api.post("/applications", { candidate_id: Number(id), job_id: Number(addJob) }); setAddJob(""); cand.reload(); } catch (e) { setError(errMsg(e)); }
  };
  const download = async (r) => {
    try {
      const { data } = await api.get(`/resumes/${r.id}/file`, { responseType: "blob" });
      const url = URL.createObjectURL(data);
      const a = document.createElement("a"); a.href = url; a.download = r.filename; a.click(); URL.revokeObjectURL(url);
    } catch (e) { setError(errMsg(e)); }
  };
  const del = async () => {
    if (!window.confirm("Permanently delete this candidate, their resume files, scores and applications? This cannot be undone.")) return;
    try { await api.delete(`/candidates/${id}`); navigate("/candidates"); } catch (e) { setError(errMsg(e)); }
  };

  if (cand.loading) return <Spinner />;
  if (cand.error) return <ErrorNote>{errMsg(cand.error)}</ErrorNote>;
  const c = cand.data;
  const linked = new Set(c.applications.map((a) => a.job_id));
  const flags = [...new Set(c.resumes.flatMap((r) => r.injection_flags))];
  const processed = c.resumes.some((r) => r.status === "done");

  return (
    <>
      <PageHeader title={c.full_name} subtitle={c.experience_years ? `About ${c.experience_years} years of experience (estimated from the resume)` : "Experience not stated in the resume"}>
        <Button variant="secondary" onClick={del}>Delete candidate</Button>
      </PageHeader>
      <ErrorNote>{error}</ErrorNote>
      {flags.length > 0 && <div className="mb-4"><Notice tone="warn">This resume contains instruction-like text ({flags.join(", ")}). It is treated purely as data, but please review the document yourself.</Notice></div>}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {apps.map((a) => (
            <Panel key={a.id} title={a.job_title} action={<Link className="text-sm text-accent hover:underline" to={`/jobs/${a.job_id}`}>Open job</Link>}>
              <div className="grid gap-5 sm:grid-cols-2">
                <ScoreBar match={a.match} />
                <div className="space-y-3">
                  <Field label="Stage (set by you)"><select className={inputCls} value={a.stage} onChange={(e) => setStage(a, e.target.value)}>{STAGES.map((s) => <option key={s}>{s}</option>)}</select></Field>
                  {a.match && <div className="flex flex-wrap gap-1">{a.match.matched_skills.map((s) => <Chip key={s} tone="good">{s}</Chip>)}{a.match.missing_skills.map((s) => <Chip key={s.skill} tone={s.importance === "required" ? "bad" : "warn"} title={`missing, ${s.importance}`}>{s.skill}</Chip>)}</div>}
                </div>
              </div>
            </Panel>
          ))}
          {apps.length > 0 && processed && <AIPanel apps={apps} />}
          <Panel title="Skills found">
            <div className="flex flex-wrap gap-2">
              {c.skills.map((s) => <span key={s.name} title={s.evidence ? `“${s.evidence}”` : "Listed without a supporting sentence"}><Chip tone="good">{s.name}</Chip></span>)}
              {!c.skills.length && <span className="text-sm text-ink-mute">No taxonomy skills detected.</span>}
            </div>
            <p className="mt-2 text-xs text-ink-mute">Hover a skill to see the resume sentence it was found in.</p>
          </Panel>
          <Panel title="Education">{c.education.length ? <ul className="space-y-1 text-sm">{c.education.map((e, i) => <li key={i}><Chip>{e.level}</Chip> {e.text}</li>)}</ul> : <p className="text-sm text-ink-mute">Not stated in the resume.</p>}</Panel>
          <Panel title="Projects">{c.projects.length ? <ul className="space-y-3 text-sm">{c.projects.map((p, i) => <li key={i}><b>{p.title}</b>{p.description && <p className="text-ink-soft">{p.description}</p>}</li>)}</ul> : <p className="text-sm text-ink-mute">No projects section found.</p>}</Panel>
          <Panel title="Work history">{c.work_history.length ? <ul className="list-disc space-y-1 pl-4 text-sm">{c.work_history.map((w, i) => <li key={i}>{w.text}</li>)}</ul> : <p className="text-sm text-ink-mute">No experience section found.</p>}</Panel>
        </div>
        <div className="space-y-6">
          <Panel title="Contact"><dl className="space-y-2 text-sm"><div><dt className="text-ink-mute">Email</dt><dd>{c.email || "Not found"}</dd></div><div><dt className="text-ink-mute">Phone</dt><dd>{c.phone || "Not found"}</dd></div></dl>
            <p className="mt-3 text-xs text-ink-mute">Contact details are never used for scoring or sent to the AI.</p></Panel>
          <Panel title="Resumes">
            <ul className="space-y-3 text-sm">{c.resumes.map((r) => (
              <li key={r.id}><div className="flex items-center justify-between gap-2"><span className="truncate">{r.filename}</span><Chip tone={r.status === "done" ? "good" : r.status === "failed" ? "bad" : "plain"}>{r.status}</Chip></div>
                {r.error_message && <p className="text-xs text-amber">{r.error_message}</p>}
                <button className="text-xs text-accent hover:underline" onClick={() => download(r)}>Download original</button></li>))}</ul>
          </Panel>
          <Panel title="Add to another job">
            <div className="flex gap-2"><select className={inputCls} value={addJob} onChange={(e) => setAddJob(e.target.value)} aria-label="Job"><option value="">Choose a job</option>{jobs.data?.filter((j) => !linked.has(j.id)).map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}</select>
              <Button disabled={!addJob} onClick={link}>Add</Button></div>
            <p className="mt-2 text-xs text-ink-mute">Then run matching on that job to score this candidate.</p>
          </Panel>
        </div>
      </div>
    </>
  );
}
