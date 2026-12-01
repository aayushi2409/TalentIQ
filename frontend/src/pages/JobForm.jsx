import { useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { Button, ErrorNote, Field, Notice, PageHeader, Panel, inputCls } from "../components/ui";

const toList = (s) => s.split(",").map((x) => x.trim().toLowerCase()).filter(Boolean);

export default function JobForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const fileRef = useRef();
  const [f, setF] = useState({ title: "", description_text: "", required: "", preferred: "", years: "", status: "open" });
  const [extracted, setExtracted] = useState(false);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  useEffect(() => {
    if (!id) return;
    api.get(`/jobs/${id}`).then(({ data: j }) => {
      setF({ title: j.title, description_text: j.description_text, required: j.required_skills.join(", "),
        preferred: j.preferred_skills.join(", "), years: String(j.min_experience_years || ""), status: j.status });
      setExtracted(true);
    }).catch((e) => setError(errMsg(e)));
  }, [id]);

  const readFile = async (file) => {
    if (!file) return;
    setError(null);
    const fd = new FormData(); fd.append("file", file);
    try { const { data } = await api.post("/jobs/parse-file", fd); setF((p) => ({ ...p, description_text: data.text })); }
    catch (e) { setError(errMsg(e)); }
  };

  const preview = async () => {
    setError(null);
    try {
      const { data } = await api.post("/jobs/extract", { description_text: f.description_text });
      setF((p) => ({ ...p, required: data.required_skills.join(", "), preferred: data.preferred_skills.join(", "), years: String(data.min_experience_years || "") }));
      setExtracted(true);
    } catch (e) { setError(errMsg(e)); }
  };

  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError(null);
    const body = { title: f.title, description_text: f.description_text, status: f.status };
    if (extracted) { // only send skills if the recruiter reviewed them; otherwise the server extracts them
      body.required_skills = toList(f.required); body.preferred_skills = toList(f.preferred);
      body.min_experience_years = Number(f.years) || 0;
    }
    try {
      const { data } = id ? await api.put(`/jobs/${id}`, body) : await api.post("/jobs", body);
      navigate(`/jobs/${data.id}`);
    } catch (err) { setError(errMsg(err)); setBusy(false); }
  };

  return (
    <>
      <PageHeader title={id ? "Edit job" : "New job"} subtitle="Paste or upload the job description. TalentIQ extracts skills and experience, and you can correct them before saving." />
      <form onSubmit={submit} className="grid gap-6 lg:grid-cols-5">
        <div className="space-y-4 lg:col-span-3">
          <Field label="Job title"><input required className={inputCls} value={f.title} onChange={set("title")} placeholder="e.g. Backend Python Engineer" /></Field>
          <Field label="Job description" hint="Headings like Requirements, Responsibilities and Nice to have help the extractor.">
            <textarea required minLength={20} rows={14} className={inputCls} value={f.description_text} onChange={set("description_text")} />
          </Field>
          <div className="flex flex-wrap gap-2">
            <input ref={fileRef} type="file" accept=".pdf,.docx" hidden onChange={(e) => readFile(e.target.files[0])} />
            <Button type="button" variant="secondary" onClick={() => fileRef.current.click()}>Upload PDF or DOCX</Button>
            <Button type="button" variant="secondary" disabled={f.description_text.length < 20} onClick={preview}>Extract skills</Button>
          </div>
        </div>
        <div className="lg:col-span-2">
          <Panel title="Extracted requirements">
            {!extracted && <Notice>Click “Extract skills” to review them, or save and let the system extract them automatically.</Notice>}
            {extracted && (
              <div className="space-y-4">
                <Field label="Required skills" hint="Comma separated."><textarea rows={3} className={inputCls} value={f.required} onChange={set("required")} /></Field>
                <Field label="Preferred skills"><textarea rows={2} className={inputCls} value={f.preferred} onChange={set("preferred")} /></Field>
                <Field label="Minimum years of experience"><input type="number" min="0" step="0.5" className={inputCls} value={f.years} onChange={set("years")} /></Field>
              </div>
            )}
            <div className="mt-4"><Field label="Status">
              <select className={inputCls} value={f.status} onChange={set("status")}><option value="open">Open</option><option value="draft">Draft</option><option value="closed">Closed</option></select>
            </Field></div>
          </Panel>
          <div className="mt-4 space-y-3">
            <ErrorNote>{error}</ErrorNote>
            <Button type="submit" disabled={busy} className="w-full">{busy ? "Saving…" : id ? "Save changes" : "Create job"}</Button>
          </div>
        </div>
      </form>
    </>
  );
}
