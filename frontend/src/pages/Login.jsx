import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import { errMsg } from "../api/client";
import { Button, ErrorNote, Field, inputCls } from "../components/ui";

export default function Login() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ full_name: "", email: "", password: "" });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError(null);
    try {
      mode === "login" ? await login(form.email, form.password) : await register(form.full_name, form.email, form.password);
    } catch (err) { setError(errMsg(err)); } finally { setBusy(false); }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-ink p-12 text-white lg:flex">
        <div className="text-xl font-semibold">Talent<span className="text-[#6FD3C0]">IQ</span></div>
        <div>
          <h1 className="max-w-md text-3xl font-semibold leading-tight">See why a candidate fits, not just a number.</h1>
          <p className="mt-4 max-w-md text-white/70">Every score is broken into skill coverage, text similarity, meaning similarity and experience, with the resume evidence behind it.</p>
        </div>
        <p className="text-sm text-white/50">Recruiters make the final hiring decision.</p>
      </div>
      <div className="flex items-center justify-center px-6 py-12">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <h2 className="text-2xl font-semibold">{mode === "login" ? "Sign in" : "Create your account"}</h2>
          {mode === "register" && <Field label="Full name"><input required className={inputCls} value={form.full_name} onChange={set("full_name")} autoComplete="name" /></Field>}
          <Field label="Email"><input required type="email" className={inputCls} value={form.email} onChange={set("email")} autoComplete="email" /></Field>
          <Field label="Password" hint={mode === "register" ? "At least 8 characters." : undefined}>
            <input required type="password" minLength={mode === "register" ? 8 : undefined} className={inputCls} value={form.password} onChange={set("password")}
              autoComplete={mode === "login" ? "current-password" : "new-password"} />
          </Field>
          <ErrorNote>{error}</ErrorNote>
          <Button type="submit" disabled={busy} className="w-full">{busy ? "Please wait…" : mode === "login" ? "Sign in" : "Create account"}</Button>
          <p className="text-sm text-ink-soft">
            {mode === "login" ? "New recruiter?" : "Already registered?"}{" "}
            <button type="button" className="font-medium text-accent hover:underline" onClick={() => { setMode(mode === "login" ? "register" : "login"); setError(null); }}>
              {mode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
        </form>
      </div>
    </div>
  );
}
