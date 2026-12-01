import { useState } from "react";
import { Link } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { Empty, ErrorNote, PageHeader, STAGES, Spinner, inputCls, useLoad } from "../components/ui";

export default function Pipeline() {
  const jobs = useLoad(() => api.get("/jobs").then((r) => r.data));
  const [jobId, setJobId] = useState("");
  const apps = useLoad(() => api.get("/applications", { params: jobId ? { job_id: jobId } : {} }).then((r) => r.data), [jobId]);
  const [error, setError] = useState(null);
  const [dragging, setDragging] = useState(null);

  const move = async (a, stage) => {
    if (a.stage === stage) return;
    const before = apps.data;
    apps.setData(before.map((x) => (x.id === a.id ? { ...x, stage } : x))); // optimistic update
    try { await api.patch(`/applications/${a.id}/stage`, { stage }); setError(null); }
    catch (e) { apps.setData(before); setError(errMsg(e)); }
  };

  return (
    <>
      <PageHeader title="Pipeline" subtitle="Drag a card to a new column, or use the stage menu. Only you move candidates. Nothing happens automatically.">
        <select className={`${inputCls} w-56`} value={jobId} onChange={(e) => setJobId(e.target.value)} aria-label="Filter by job">
          <option value="">All jobs</option>{jobs.data?.map((j) => <option key={j.id} value={j.id}>{j.title}</option>)}
        </select>
      </PageHeader>
      <ErrorNote>{error}</ErrorNote>
      {apps.loading && !apps.data && <Spinner />}
      {apps.data?.length === 0 && <Empty title="No applications yet">Upload resumes against a job to populate the pipeline.</Empty>}
      {apps.data?.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3 xl:grid-cols-6">
          {STAGES.map((stage) => {
            const items = apps.data.filter((a) => a.stage === stage);
            return (
              <div key={stage} onDragOver={(e) => e.preventDefault()} onDrop={() => dragging && move(dragging, stage)}
                className="min-h-[14rem] rounded-lg border border-line bg-white/60 p-2">
                <div className="mb-2 flex items-center justify-between px-1 text-sm font-medium">{stage}<span className="rounded bg-canvas px-1.5 text-xs text-ink-soft">{items.length}</span></div>
                <div className="space-y-2">
                  {items.map((a) => (
                    <div key={a.id} draggable onDragStart={() => setDragging(a)} onDragEnd={() => setDragging(null)}
                      className="cursor-grab rounded-md border border-line bg-white p-3 text-sm shadow-sm active:cursor-grabbing">
                      <Link to={`/candidates/${a.candidate_id}`} className="font-medium text-accent hover:underline">{a.candidate_name}</Link>
                      <p className="truncate text-xs text-ink-mute">{a.job_title}</p>
                      <p className="mt-1 text-xs">{a.match ? <>Score <b>{a.match.final_score.toFixed(1)}</b></> : <span className="text-ink-mute">Not scored</span>}</p>
                      <select className="mt-2 w-full rounded border border-line bg-white px-1 py-1 text-xs" value={a.stage} onChange={(e) => move(a, e.target.value)} aria-label={`Stage for ${a.candidate_name}`}>
                        {STAGES.map((s) => <option key={s}>{s}</option>)}
                      </select>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </>
  );
}
