import { STATUS_LABELS } from "../utils/format";
import EmptyState from "./EmptyState";
import { Link } from "react-router-dom";

const SHADES = ["#C9D6D0", "#9DB8AD", "#E3A02F", "#1E4D40", "#B3402F", "#76827B"];

export default function PipelineBar({ rows }: { rows: { status: string; count: number }[] }) {
  const total = rows.reduce((a, r) => a + r.count, 0);
  if (total === 0) {
    return (
      <EmptyState
        title="No outreach yet"
        action={<Link to="/discover" className="btn-quiet">Find founders to contact</Link>}
      >
        Every draft and test send you make shows up here by stage.
      </EmptyState>
    );
  }
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full bg-canvas" role="img" aria-label="Outreach by status">
        {rows.map((r, i) =>
          r.count ? <div key={r.status} style={{ width: `${(r.count / total) * 100}%`, background: SHADES[i] }} /> : null,
        )}
      </div>
      <ul className="mt-4 grid grid-cols-2 gap-x-6 gap-y-2 text-sm sm:grid-cols-3">
        {rows.map((r, i) => (
          <li key={r.status} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ background: SHADES[i] }} aria-hidden />
            <span className="text-ink-soft">{STATUS_LABELS[r.status]}</span>
            <span className="ml-auto font-medium tabular-nums">{r.count}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
