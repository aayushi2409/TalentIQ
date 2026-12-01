import { useState } from "react";
import api, { errMsg } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { Chip, ErrorNote, Notice, PageHeader, Spinner, useLoad } from "../components/ui";

export default function Users() {
  const { user } = useAuth();
  const { data, loading, error, reload } = useLoad(() => api.get("/auth/users").then((r) => r.data));
  const [err, setErr] = useState(null);
  const toggle = async (u) => {
    try { await api.patch(`/auth/users/${u.id}/active`, null, { params: { active: !u.is_active } }); reload(); } catch (e) { setErr(errMsg(e)); }
  };
  if (user.role !== "admin") return <ErrorNote>Admin access required.</ErrorNote>;
  return (
    <>
      <PageHeader title="Users" subtitle="Manage recruiter accounts." />
      <div className="mb-4"><Notice>Admins manage accounts only. Each recruiter's jobs, candidates and resumes stay private to that recruiter.</Notice></div>
      {loading && <Spinner />}
      <ErrorNote>{(error && errMsg(error)) || err}</ErrorNote>
      {data && (
        <div className="overflow-hidden rounded-lg border border-line bg-white">
          <table className="w-full text-sm">
            <thead className="bg-canvas text-left text-ink-soft"><tr><th className="px-5 py-3 font-medium">Name</th><th className="px-5 py-3 font-medium">Email</th><th className="px-5 py-3 font-medium">Role</th><th className="px-5 py-3 font-medium">Status</th><th /></tr></thead>
            <tbody>{data.map((u) => (
              <tr key={u.id} className="border-t border-line"><td className="px-5 py-3">{u.full_name}</td><td className="px-5 py-3">{u.email}</td><td className="px-5 py-3">{u.role}</td>
                <td className="px-5 py-3"><Chip tone={u.is_active ? "good" : "bad"}>{u.is_active ? "active" : "disabled"}</Chip></td>
                <td className="px-5 py-3 text-right">{u.id !== user.id && <button className="text-accent hover:underline" onClick={() => toggle(u)}>{u.is_active ? "Deactivate" : "Activate"}</button>}</td></tr>))}</tbody>
          </table>
        </div>
      )}
    </>
  );
}
