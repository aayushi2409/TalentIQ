/** Shows how a match score is built: each segment is one component's contribution (in points). */
export const PARTS = [
  { key: "keyword", label: "Skill coverage", color: "#0D6B5E" },
  { key: "tfidf", label: "Text similarity", color: "#4F9A8F" },
  { key: "semantic", label: "Meaning similarity", color: "#B7791F" },
  { key: "experience", label: "Experience", color: "#16212B" },
];

export function ScoreBar({ match, compact = false }) {
  if (!match) return <span className="text-sm text-ink-mute">Not scored</span>;
  const c = match.contributions || {};
  return (
    <div className={compact ? "w-44" : "w-full"}>
      <div className="mb-1 flex items-baseline justify-between">
        <span className={compact ? "text-sm font-semibold" : "text-2xl font-semibold"}>{match.final_score.toFixed(1)}</span>
        {!compact && <span className="text-xs text-ink-mute">out of 100</span>}
      </div>
      <div className="flex h-2.5 overflow-hidden rounded-full bg-canvas" role="img"
        aria-label={`Score ${match.final_score.toFixed(1)}: ` + PARTS.map((p) => `${p.label} ${(c[p.key] || 0).toFixed(1)}`).join(", ")}>
        {PARTS.map((p) => (
          <div key={p.key} style={{ width: `${c[p.key] || 0}%`, background: p.color }} title={`${p.label}: ${(c[p.key] || 0).toFixed(1)} points`} />
        ))}
      </div>
      {!compact && (
        <ul className="mt-3 grid grid-cols-1 gap-x-6 gap-y-1 text-sm sm:grid-cols-2">
          {PARTS.map((p) => (
            <li key={p.key} className="flex items-center justify-between gap-2">
              <span className="flex items-center gap-2"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: p.color }} />{p.label}</span>
              <span className="text-ink-soft">
                {p.key === "semantic" && match.semantic_score == null ? "n/a" : `${(c[p.key] || 0).toFixed(1)} pts`}
                <span className="text-ink-mute"> · weight {Math.round((match.weights_used?.[p.key] || 0) * 100)}%</span>
              </span>
            </li>
          ))}
        </ul>
      )}
      {!compact && match.notes?.map((n) => <p key={n} className="mt-2 text-xs text-amber">{n}</p>)}
    </div>
  );
}
