import { Link } from "react-router-dom";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { errMsg } from "../api/client";
import { Empty, ErrorNote, PageHeader, Panel, Spinner, useLoad } from "../components/ui";

export default function Dashboard() {
  const { data, loading, error } = useLoad(() => api.get("/analytics/overview").then((r) => r.data));
  if (loading) return <Spinner />;
  if (error) return <ErrorNote>{errMsg(error)}</ErrorNote>;
  const t = data.totals;
  const stats = [["Open jobs", t.open_jobs], ["Candidates", t.candidates], ["Applications", t.applications], ["Scored", t.scored], ["Selected", t.selected]];
  return (
    <>
      <PageHeader title="Dashboard" subtitle="Where your hiring stands right now.">
        <Link to="/jobs/new" className="rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-white hover:bg-accent-dark">New job</Link>
        <Link to="/upload" className="rounded-md border border-line bg-white px-3.5 py-2 text-sm font-medium hover:bg-canvas">Upload resumes</Link>
      </PageHeader>
      {t.jobs === 0 ? (
        <Empty title="Start by creating a job">Add a job description and TalentIQ will extract the required skills and experience. Then upload resumes to see ranked candidates.</Empty>
      ) : (
        <div className="space-y-6">
          <dl className="grid grid-cols-2 divide-x divide-line rounded-lg border border-line bg-white sm:grid-cols-5">
            {stats.map(([k, v]) => (
              <div key={k} className="px-5 py-4"><dt className="text-sm text-ink-soft">{k}</dt><dd className="mt-1 text-3xl font-semibold">{v}</dd></div>
            ))}
          </dl>
          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title="Pipeline funnel">
              <div className="h-64">
                <ResponsiveContainer>
                  <BarChart data={data.funnel} layout="vertical" margin={{ left: 20 }}>
                    <CartesianGrid horizontal={false} stroke="#D8DEDB" />
                    <XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="stage" width={100} />
                    <Tooltip /><Bar dataKey="count" fill="#0D6B5E" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Panel>
            <Panel title="Jobs">
              <table className="w-full text-sm">
                <thead className="text-left text-ink-mute"><tr><th className="pb-2 font-medium">Job</th><th className="pb-2 font-medium">Applicants</th><th className="pb-2 font-medium">Avg score</th></tr></thead>
                <tbody>
                  {data.jobs.map((j) => (
                    <tr key={j.job_id} className="border-t border-line">
                      <td className="py-2"><Link className="font-medium text-accent hover:underline" to={`/jobs/${j.job_id}`}>{j.title}</Link></td>
                      <td className="py-2">{j.applicants}</td><td className="py-2">{j.avg_score ?? "-"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Panel>
          </div>
        </div>
      )}
    </>
  );
}
