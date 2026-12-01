import { useState } from "react";
import { Link } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { Button, Chip, ErrorNote, Notice, PageHeader, Panel, Spinner, inputCls, useLoad } from "../components/ui";

const SUGGESTIONS = ["Which candidates have FastAPI experience?", "Who has worked with Docker and AWS?", "Which candidates mention machine learning projects?"];

export default function Assistant() {
  const jobs = useLoad(() => api.get("/jobs").then((r) => r.data));
  const [jobId, setJobId] = useState("");
  const [q, setQ] = useState("");
  const [chat, setChat] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [info, setInfo] = useState(null);

  const ask = async (question) => {
    if (!question.trim()) return;
    setBusy(true); setError(null); setQ("");
    try {
      const { data } = await api.post("/assistant/ask", { question, job_id: jobId ? Number(jobId) : null });
      setChat((c) => [{ question, ...data }, ...c]);
    } catch (e) { setError(errMsg(e)); } finally { setBusy(false); }
  };
  const reindex = async () => {
    setInfo(null); setError(null);
    try { const { data } = await api.post("/assistant/reindex"); setInfo(`Re-indexed ${data.chunks_indexed} resume passages.`); } catch (e) { setError(errMsg(e)); }
  };

  return (
    <>
      <PageHeader title="AI recruiter assistant" subtitle="Ask about your candidates in plain language. Answers use only passages retrieved from your uploaded resumes, with citations you can open.">
        <select className={`${inputCls} w-56`} value={jobId} onChange={(e) => setJobId(e.target.value)} aria-label="Limit to job">
          <option value="">All candidates</option>{jobs.data?.map((j) => <option key={j.id} value={j.id}>Only: {j.title}</option>)}
        </select>
        <Button variant="secondary" onClick={reindex}>Re-index resumes</Button>
      </PageHeader>
      <form className="mb-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(q); }}>
        <input className={inputCls} placeholder="e.g. Who has built REST APIs with PostgreSQL?" value={q} onChange={(e) => setQ(e.target.value)} maxLength={600} aria-label="Question" />
        <Button type="submit" disabled={busy || q.trim().length < 3}>Ask</Button>
      </form>
      <div className="mb-6 flex flex-wrap items-center gap-2 text-xs text-ink-mute">Try:{SUGGESTIONS.map((s) => <button key={s} className="rounded-full border border-line bg-white px-3 py-1 text-ink-soft hover:bg-canvas" onClick={() => ask(s)}>{s}</button>)}</div>
      <ErrorNote>{error}</ErrorNote>
      {info && <Notice>{info}</Notice>}
      {busy && <Spinner label="Searching resumes" />}
      <div className="space-y-5">
        {chat.map((m, i) => (
          <Panel key={i}>
            <p className="mb-3 text-sm font-medium text-ink-soft">{m.question}</p>
            <p className="whitespace-pre-wrap">{m.answer}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              {m.mode === "retrieval_only" && <Chip tone="warn">Retrieval only, no AI-written answer</Chip>}
              {m.insufficient_information && <Chip tone="warn">Not enough information in the resumes</Chip>}
            </div>
            {m.notes?.map((n) => <p key={n} className="mt-2 text-xs text-amber">{n}</p>)}
            {m.citations.length > 0 && (
              <div className="mt-4 border-t border-line pt-3">
                <p className="mb-2 text-xs font-medium text-ink-mute">Sources</p>
                <ul className="space-y-2 text-sm">{m.citations.map((c) => (
                  <li key={c.ref}><Chip>{c.ref}</Chip> <Link className="font-medium text-accent hover:underline" to={`/candidates/${c.candidate_id}`}>{c.candidate_name}</Link>
                    <span className="text-xs text-ink-mute"> · relevance {c.similarity}</span><p className="mt-0.5 text-xs text-ink-soft">“{c.excerpt}”</p></li>))}</ul>
              </div>
            )}
          </Panel>
        ))}
      </div>
    </>
  );
}
