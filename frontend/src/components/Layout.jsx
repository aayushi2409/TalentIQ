import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV = [
  ["/", "Dashboard"], ["/jobs", "Jobs"], ["/upload", "Upload resumes"], ["/candidates", "Candidates"],
  ["/pipeline", "Pipeline"], ["/assistant", "AI assistant"], ["/analytics", "Analytics"],
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const link = ({ isActive }) =>
    `block rounded-md px-3 py-2 text-sm transition-colors ${isActive ? "bg-white/15 font-medium text-white" : "text-white/70 hover:bg-white/10 hover:text-white"}`;
  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 flex h-screen w-60 shrink-0 flex-col bg-ink px-4 py-6">
        <div className="mb-8 px-3 text-lg font-semibold tracking-tight text-white">Talent<span className="text-[#6FD3C0]">IQ</span></div>
        <nav className="flex-1 space-y-1" aria-label="Main">
          {NAV.map(([to, label]) => <NavLink key={to} to={to} end={to === "/"} className={link}>{label}</NavLink>)}
          {user?.role === "admin" && <NavLink to="/users" className={link}>Users</NavLink>}
        </nav>
        <div className="border-t border-white/10 pt-4">
          <p className="truncate px-3 text-sm text-white">{user?.full_name}</p>
          <p className="truncate px-3 text-xs text-white/50">{user?.role}</p>
          <button onClick={() => { logout(); navigate("/login"); }}
            className="mt-2 w-full rounded-md px-3 py-2 text-left text-sm text-white/70 hover:bg-white/10 hover:text-white">Sign out</button>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <main className="mx-auto w-full max-w-6xl flex-1 px-8 py-8"><Outlet /></main>
        <footer className="border-t border-line px-8 py-3 text-xs text-ink-mute">
          Scores come from explainable matching. AI text is advisory only. Recruiters make every hiring decision.
        </footer>
      </div>
    </div>
  );
}
