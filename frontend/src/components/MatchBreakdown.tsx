import type { Match } from "../types";

export default function MatchBreakdown({ m }: { m: Match }) {
  return (
    <div>
      <ul className="space-y-4">
        {m.components.map((c) => (
          <li key={c.key}>
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="font-medium">{c.label} <span className="font-normal text-ink-faint">({c.weight}%)</span></span>
              <span className="tabular-nums">{c.available ? `${c.score}%` : "Not scored"}</span>
            </div>
            <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-canvas" role="progressbar" aria-label={c.label} aria-valuenow={c.score ?? 0} aria-valuemin={0} aria-valuemax={100}>
              {c.available && <div className="h-full rounded-full bg-pine" style={{ width: `${c.score}%` }} />}
            </div>
            <p className="mt-1 text-sm text-ink-soft">{c.detail}</p>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-xs text-ink-faint">
        Overall {m.score === null ? "score unavailable" : `${m.score}%`}, calculated from {m.coverage}% of the criteria. Missing information is left out, never counted as a match or a miss.
      </p>
      {m.missing.length > 0 && (
        <div className="mt-4 rounded bg-canvas px-3 py-2.5 text-sm">
          <p className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">Missing or unavailable</p>
          <ul className="list-disc space-y-0.5 pl-4">{m.missing.map((x) => <li key={x}>{x}</li>)}</ul>
        </div>
      )}
    </div>
  );
}
