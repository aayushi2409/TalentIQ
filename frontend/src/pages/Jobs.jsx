import { Link } from "react-router-dom";
import api, { errMsg } from "../api/client";
import { Chip, Empty, ErrorNote, PageHeader, Spinner, useLoad } from "../components/ui";

export default function Jobs() {
  const { data, loading, error } = useLoad(() => api.get("/jobs").then((r) => r.data));
  return (
    <>
      <PageHeader title="Jobs" subtitle="Open positions and the skills the system extracted from each description.">
        <Link to="/jobs/new" className="rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-white hover:bg-accent-dark">New job</Link>
      </PageHeader>
      {loading && <Spinner />}
      <ErrorNote>{error && errMsg(error)}</ErrorNote>
      {data && data.length === 0 && <Empty title="No jobs yet">Create your first job to begin matching candidates.</Empty>}
      {data && data.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-line bg-white">
          <table className="w-full text-sm">
            <thead className="bg-canvas text-left text-ink-soft"><tr><th className="px-5 py-3 font-medium">Title</th><th className="px-5 py-3 font-medium">Required skills</th><th className="px-5 py-3 font-medium">Experience</th><th className="px-5 py-3 font-medium">Applicants</th><th className="px-5 py-3 font-medium">Status</th></tr></thead>
            <tbody>
              {data.map((j) => (
                <tr key={j.id} className="border-t border-line">
                  <td className="px-5 py-3"><Link to={`/jobs/${j.id}`} className="font-medium text-accent hover:underline">{j.title}</Link></td>
                  <td className="px-5 py-3"><div className="flex flex-wrap gap-1">{j.required_skills.slice(0, 5).map((s) => <Chip key={s}>{s}</Chip>)}{j.required_skills.length > 5 && <Chip>+{j.required_skills.length - 5}</Chip>}</div></td>
                  <td className="px-5 py-3">{j.min_experience_years ? `${j.min_experience_years}+ yrs` : "Not specified"}</td>
                  <td className="px-5 py-3">{j.applicant_count}</td>
                  <td className="px-5 py-3"><Chip tone={j.status === "open" ? "good" : "plain"}>{j.status}</Chip></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
