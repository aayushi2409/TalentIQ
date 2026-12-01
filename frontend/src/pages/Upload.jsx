import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { Button, Chip, ErrorNote, Field, Notice, PageHeader, Panel, inputCls, useLoad } from "../components/ui";

const MAX_MB = 5;
const okType = (f) => /\.(pdf|docx)$/i.test(f.name);

export default function Upload() {
  const [params] = useSearchParams();
  const jobs = useLoad(() => api.get("/jobs").then((r) => r.data));
  const [jobId, setJobId] = useState(params.get("job") || "");
  const [files, setFiles] = useState([]);
  const [results, setResults] = useState(null);
  const [status, setStatus] = useState({});
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const [matchMsg, setMatchMsg] = useState(null);
  const input = useRef();
  const timer = useRef();

  const addFiles = (list) => setFiles((prev) => [...prev, ...Array.from(list)]);
  const problems = (f) => (!okType(f) ? "Only PDF or DOCX" : f.size > MAX_MB * 1024 * 1024 ? `Over ${MAX_MB} MB` : null);
  const valid = files.filter((f) => !problems(f));

  const upload = async () => {
    setBusy(true); setError(null); setResults(null); setMatchMsg(null); setStatus({});
    const fd = new FormData();
    valid.forEach((f) => fd.append("files", f));
    if (jobId) fd.append("job_id", jobId);
    try {
      const { data } = await api.post("/resumes/upload", fd);
      setResults(data.results); setFiles([]);
    } catch (e) { setError(errMsg(e)); setBusy(false); }
  };

  // Poll processing status until every accepted resume is done or failed.
  useEffect(() => {
    const ids = (results || []).filter((r) => r.status === "accepted").map((r) => r.resume_id);
    if (!ids.length) { setBusy(false); return; }
    let tries = 0;
    const tick = async () => {
      tries += 1;
      try {
        const { data } = await api.get(`/resumes/status?ids=${ids.join(",")}`);
        const map = Object.fromEntries(data.map((d) => [d.resume_id, d]));
        setStatus(map);
        const finished = data.length === ids.length && data.every((d) => d.status === "done" || d.status === "failed");
        if (finished) {
          setBusy(false);
          if (jobId && data.some((d) => d.status === "done")) {
            try { const m = await api.post(`/jobs/${jobId}/match`); setMatchMsg(`Matching complete: ${m.data.scored} candidate(s) scored.`); }
            catch (e) { setMatchMsg("Resumes processed, but matching failed: " + errMsg(e)); }
          }
          return;
        }
      } catch { /* keep polling */ }
      if (tries < 90) timer.current = setTimeout(tick, 2000); else setBusy(false);
    };
    tick();
    return () => clearTimeout(timer.current);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [results]);

  const label = (r) => {
    if (r.status !== "accepted") return <Chip tone={r.status === "duplicate" ? "warn" : "bad"}>{r.status}</Chip>;
    const s = status[r.resume_id]?.status || "pending";
    return <Chip tone={s === "done" ? "good" : s === "failed" ? "bad" : "plain"}>{s}</Chip>;
  };

  return (
    <>
      <PageHeader title="Upload resumes" subtitle={`PDF or DOCX, up to ${MAX_MB} MB each. Files are checked by content, stored under random names, and parsed in the background.`} />
      <div className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-4 lg:col-span-3">
          <Field label="Apply these candidates to a job (optional)">
            <select className={inputCls} value={jobId} onChange={(e) => setJobId(e.target.value)}>
              <option value="">No job. Add them to the talent pool only</option>
              {jobs.data?.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
            </select>
          </Field>
          <div onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}
            className="rounded-lg border-2 border-dashed border-line bg-white p-10 text-center">
            <p className="font-medium">Drop resumes here</p>
            <p className="mt-1 text-sm text-ink-soft">or</p>
            <input
  ref={input}
  type="file"
  multiple
  accept=".pdf,.docx"
  className="mt-3 block w-full text-sm"
  onChange={(e) => {
    const selected = Array.from(e.currentTarget.files || []);

    console.log("Selected resume files:", selected);

    if (selected.length > 0) {
      setFiles((prev) => [...prev, ...selected]);
    }

    e.currentTarget.value = "";
  }}
/>
          </div>
          {files.length > 0 && (
            <ul className="divide-y divide-line rounded-lg border border-line bg-white text-sm">
              {files.map((f, i) => (
                <li key={i} className="flex items-center justify-between px-4 py-2">
                  <span className="truncate">{f.name}</span>
                  <span className="flex items-center gap-3">{problems(f) ? <Chip tone="bad">{problems(f)}</Chip> : <span className="text-ink-mute">{(f.size / 1024).toFixed(0)} KB</span>}
                    <button className="text-ink-mute hover:text-danger" aria-label={`Remove ${f.name}`} onClick={() => setFiles(files.filter((_, j) => j !== i))}>✕</button></span>
                </li>
              ))}
            </ul>
          )}
          <ErrorNote>{error}</ErrorNote>
          <Button onClick={upload} disabled={busy || !valid.length}>{busy ? "Working…" : `Upload ${valid.length || ""} file${valid.length === 1 ? "" : "s"}`}</Button>
        </div>
        <div className="lg:col-span-2">
          <Panel title="Results">
            {!results && <p className="text-sm text-ink-mute">Upload results and processing progress appear here.</p>}
            {results && (
              <ul className="space-y-3 text-sm">
                {results.map((r, i) => (
                  <li key={i}>
                    <div className="flex items-center justify-between gap-2"><span className="truncate">{r.filename}</span>{label(r)}</div>
                    {r.reason && <p className="text-xs text-ink-mute">{r.reason}</p>}
                    {status[r.resume_id]?.error && <p className="text-xs text-danger">{status[r.resume_id].error}</p>}
                  </li>
                ))}
              </ul>
            )}
            {matchMsg && <div className="mt-4"><Notice>{matchMsg} {jobId && <Link className="font-medium underline" to={`/jobs/${jobId}`}>View ranking</Link>}</Notice></div>}
            {results && !busy && !jobId && <p className="mt-4 text-sm"><Link className="font-medium text-accent hover:underline" to="/candidates">View candidates</Link></p>}
          </Panel>
        </div>
      </div>
    </>
  );
}
