import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import api, { errMsg } from "../api/client";
import { ErrorNote, PageHeader, Panel, Spinner, useLoad } from "../components/ui";

const Chart = ({ children, h = "h-64" }) => <div className={h}><ResponsiveContainer>{children}</ResponsiveContainer></div>;

export default function Analytics() {
  const { data, loading, error } = useLoad(() => api.get("/analytics/overview").then((r) => r.data));
  if (loading) return <Spinner />;
  if (error) return <ErrorNote>{errMsg(error)}</ErrorNote>;
  const noScores = data.totals.scored === 0;
  return (
    <>
      <PageHeader title="Analytics" subtitle="Pipeline statistics and match-score distribution across your jobs." />
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Applications by stage"><Chart><BarChart data={data.funnel}><CartesianGrid vertical={false} stroke="#D8DEDB" /><XAxis dataKey="stage" tick={{ fontSize: 11 }} /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#0D6B5E" radius={[4, 4, 0, 0]} /></BarChart></Chart></Panel>
        <Panel title="Match score distribution">
          {noScores ? <p className="py-16 text-center text-sm text-ink-mute">No scores yet. Run matching on a job.</p> :
            <Chart><BarChart data={data.score_distribution}><CartesianGrid vertical={false} stroke="#D8DEDB" /><XAxis dataKey="range" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="count" fill="#B7791F" radius={[4, 4, 0, 0]} /></BarChart></Chart>}
        </Panel>
        <Panel title="Most common candidate skills">
          {data.top_skills.length === 0 ? <p className="py-16 text-center text-sm text-ink-mute">No skills yet.</p> :
            <Chart><BarChart data={data.top_skills} layout="vertical" margin={{ left: 30 }}><CartesianGrid horizontal={false} stroke="#D8DEDB" /><XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="skill" width={110} tick={{ fontSize: 12 }} /><Tooltip /><Bar dataKey="count" fill="#4F9A8F" radius={[0, 4, 4, 0]} /></BarChart></Chart>}
        </Panel>
        <Panel title="New applications per week"><Chart><LineChart data={data.applications_per_week}><CartesianGrid vertical={false} stroke="#D8DEDB" /><XAxis dataKey="week" /><YAxis allowDecimals={false} /><Tooltip /><Line type="monotone" dataKey="count" stroke="#16212B" strokeWidth={2} dot={{ r: 3 }} /></LineChart></Chart></Panel>
      </div>
    </>
  );
}
