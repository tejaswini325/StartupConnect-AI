import { Check, Circle } from "lucide-react";
import type { computeCompletion } from "../utils/completion";

export default function CompletionPanel({ c, dirty }: { c: ReturnType<typeof computeCompletion>; dirty: boolean }) {
  return (
    <div className="rounded-lg border border-line bg-surface p-5">
      <div className="flex items-baseline justify-between">
        <h2 className="text-base font-semibold">Profile completion</h2>
        <span className="font-display text-2xl font-semibold tabular-nums">{c.percent}%</span>
      </div>
      <div className="mt-3 h-2 overflow-hidden rounded-full bg-canvas" role="progressbar" aria-valuenow={c.percent} aria-valuemin={0} aria-valuemax={100} aria-label="Profile completion">
        <div className="h-full rounded-full bg-pine transition-[width]" style={{ width: `${c.percent}%` }} />
      </div>
      {dirty && <p className="mt-2 text-xs text-ink-faint">Includes unsaved changes.</p>}
      <ul className="mt-4 space-y-1.5 text-sm">
        {c.items.map((i) => (
          <li key={i.key}>
            <a href={`#section-${i.anchor}`} className={`flex items-center gap-2 ${i.done ? "text-ink-soft" : "text-ink hover:text-pine"}`}>
              {i.done ? <Check size={15} className="text-pine" aria-hidden /> : <Circle size={15} className="text-ink-faint" aria-hidden />}
              {i.label}
              <span className="sr-only">{i.done ? "(done)" : "(missing)"}</span>
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
