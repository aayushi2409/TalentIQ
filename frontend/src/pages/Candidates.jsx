import { useState } from "react";
import { Link } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { Button, Chip, Empty, ErrorNote, PageHeader, Spinner, inputCls, useLoad } from "../components/ui";

export default function Candidates() {
  const [q, setQ] = useState("");
  const [skill, setSkill] = useState("");
  const [applied, setApplied] = useState({ q: "", skill: "" });
  const { data, loading, error, reload } = useLoad(
    () => api.get("/candidates", { params: { q: applied.q || undefined, skill: applied.skill || undefined } }).then((r) => r.data), [applied]);
  const [err, setErr] = useState(null);

  const del = async (c) => {
    if (!window.confirm(`Permanently delete ${c.full_name}? This removes the resume file, scores and applications. It cannot be undone.`)) return;
    try { await api.delete(`/candidates/${c.id}`); reload(); } catch (e) { setErr(errMsg(e)); }
  };

  return (
    <>
      <PageHeader title="Candidates" subtitle="Everyone whose resume you have uploaded. Contact details are shown only on the profile page." />
      <form className="mb-4 flex flex-wrap gap-2" onSubmit={(e) => { e.preventDefault(); setApplied({ q, skill }); }}>
        <input className={`${inputCls} max-w-xs`} placeholder="Search by name" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search by name" />
        <input className={`${inputCls} max-w-xs`} placeholder="Filter by skill, e.g. python" value={skill} onChange={(e) => setSkill(e.target.value)} aria-label="Filter by skill" />
        <Button type="submit" variant="secondary">Search</Button>
      </form>
      {loading && <Spinner />}
      <ErrorNote>{(error && errMsg(error)) || err}</ErrorNote>
      {data?.length === 0 && <Empty title="No candidates found">Upload resumes to build your talent pool.</Empty>}
      {data?.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-line bg-white">
          <table className="w-full text-sm">
            <thead className="bg-canvas text-left text-ink-soft"><tr><th className="px-5 py-3 font-medium">Name</th><th className="px-5 py-3 font-medium">Experience</th><th className="px-5 py-3 font-medium">Top skills</th><th className="px-5 py-3 font-medium">Jobs</th><th className="px-5 py-3 font-medium">Resume</th><th /></tr></thead>
            <tbody>
              {data.map((c) => (
                <tr key={c.id} className="border-t border-line">
                  <td className="px-5 py-3"><Link className="font-medium text-accent hover:underline" to={`/candidates/${c.id}`}>{c.full_name}</Link></td>
                  <td className="px-5 py-3">{c.experience_years ? `${c.experience_years} yrs` : "Not stated"}</td>
                  <td className="px-5 py-3"><div className="flex flex-wrap gap-1">{c.top_skills.map((s) => <Chip key={s}>{s}</Chip>)}</div></td>
                  <td className="px-5 py-3">{c.application_count}</td>
                  <td className="px-5 py-3"><Chip tone={c.processing_status === "done" ? "good" : c.processing_status === "failed" ? "bad" : "plain"}>{c.processing_status}</Chip></td>
                  <td className="px-5 py-3 text-right"><button className="text-ink-mute hover:text-danger" onClick={() => del(c)}>Delete</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
