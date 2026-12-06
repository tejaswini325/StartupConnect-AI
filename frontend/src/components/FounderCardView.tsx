import { Link } from "react-router-dom";
import { Check, MapPin } from "lucide-react";
import type { FounderCard } from "../types";
import { Avatar, DomainPill, MatchScore, Pill, VerificationBadge } from "./Badges";
import SaveButton from "./SaveButton";

type Props = { f: FounderCard; onSaved: (id: number, saved: boolean) => void; onError?: (m: string) => void };

export default function FounderCardView({ f, onSaved, onError }: Props) {
  const m = f.match;
  const accent = f.verification_status === "verified" ? "border-l-pine" : "border-l-marigold";
  return (
    <article className={`card card-hover flex animate-fade-up flex-col border-l-4 ${accent} p-5`}>
      <div className="flex items-start gap-3">
        <Avatar name={f.name} />
        <div className="min-w-0 flex-1">
          <h2 className="font-display text-lg font-semibold leading-tight">{f.name}</h2>
          <p className="text-sm text-ink-soft">{f.designation}, {f.startup.name}</p>
        </div>
        <MatchScore score={m.score} coverage={m.coverage} />
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-1.5">
        <DomainPill domain={f.startup.domain} />
        {f.startup.location && <Pill><span className="inline-flex items-center gap-1"><MapPin size={11} aria-hidden />{f.startup.location}</span></Pill>}
        <Pill>{f.startup.stage ?? "Stage unknown"}</Pill>
        <VerificationBadge status={f.verification_status} />
      </div>

      <p className="mt-3 text-sm leading-relaxed">{f.description}</p>

      <div className="mt-3 rounded-lg bg-canvas px-3.5 py-3 text-sm">
        {m.score === null ? (
          <p className="text-ink-soft">Add skills, projects, domains or locations to your profile to see why this founder fits.</p>
        ) : m.reasons.length > 0 ? (
          <>
            <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-ink-faint">Why this match</p>
            <ul className="space-y-1">{m.reasons.slice(0, 3).map((r) => <li key={r} className="flex gap-2"><Check size={15} className="mt-0.5 shrink-0 text-pine" aria-hidden />{r}</li>)}</ul>
          </>
        ) : (
          <p className="text-ink-soft">Nothing in your profile overlaps with this startup yet.</p>
        )}
        {m.missing.length > 0 && m.score !== null && <p className="mt-2 text-xs text-ink-faint">Not scored: {m.missing.length} item(s) missing. Open the profile for details.</p>}
      </div>

      <div className="mt-auto flex flex-wrap gap-2 pt-4">
        <Link to={`/founders/${f.id}`} className="btn-primary">View profile</Link>
        <Link to={`/studio?founder=${f.id}`} className="btn-quiet">Write email</Link>
        <SaveButton id={f.id} saved={f.saved} onChange={(s) => onSaved(f.id, s)} onError={onError} />
      </div>
    </article>
  );
}
