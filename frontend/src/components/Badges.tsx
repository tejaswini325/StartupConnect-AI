import { BadgeCheck, CircleHelp } from "lucide-react";
import { STATUS_LABELS, fmtDate } from "../utils/format";

export function VerificationBadge({ status }: { status: string }) {
  const ok = status === "verified";
  return (
    <span
      title={ok ? "Checked against the public sources listed on the profile." : "Real company and founder from general knowledge, not yet checked against a source."}
      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${ok ? "bg-pine-tint text-pine" : "bg-marigold-tint text-[#7A5410]"}`}
    >
      {ok ? <BadgeCheck size={13} aria-hidden /> : <CircleHelp size={13} aria-hidden />}
      {ok ? "Verified" : "Unverified"}
    </span>
  );
}

export function Pill({ children }: { children: React.ReactNode }) {
  return <span className="rounded-full border border-line bg-surface px-2 py-0.5 text-xs text-ink-soft">{children}</span>;
}

const DOMAIN_STYLE: Record<string, string> = {
  "AI/ML": "bg-[#E8EEF9] text-[#2B4C8C]",
  "Developer Tools": "bg-[#EDE9F7] text-[#51358F]",
  SaaS: "bg-[#E4F2F4] text-[#1F6470]",
  FinTech: "bg-[#E3EEE9] text-[#1E4D40]",
  HealthTech: "bg-[#F9E8E6] text-[#9B3B2E]",
  EdTech: "bg-[#FBF0D9] text-[#7A5410]",
  ClimateTech: "bg-[#E6F2DF] text-[#3B6B1F]",
  "Enterprise Tech": "bg-[#EAEAEA] text-[#444444]",
};

export function DomainPill({ domain }: { domain: string }) {
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${DOMAIN_STYLE[domain] ?? "bg-canvas text-ink-soft"}`}>{domain}</span>;
}

const AVATAR_STYLE = ["bg-[#E3EEE9] text-[#1E4D40]", "bg-[#E8EEF9] text-[#2B4C8C]", "bg-[#EDE9F7] text-[#51358F]", "bg-[#FBF0D9] text-[#7A5410]", "bg-[#F9E8E6] text-[#9B3B2E]", "bg-[#E4F2F4] text-[#1F6470]"];

export function Avatar({ name, size = 44 }: { name: string; size?: number }) {
  const parts = name.trim().split(/\s+/);
  const initials = ((parts[0]?.[0] ?? "") + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
  const hash = [...name].reduce((a, c) => a + c.charCodeAt(0), 0);
  return (
    <span aria-hidden style={{ width: size, height: size, fontSize: size * 0.36 }} className={`inline-flex shrink-0 items-center justify-center rounded-full font-display font-semibold ${AVATAR_STYLE[hash % AVATAR_STYLE.length]}`}>
      {initials}
    </span>
  );
}

export function ScoreRing({ score, size = 64 }: { score: number | null; size?: number }) {
  const r = (size - 8) / 2;
  const c = 2 * Math.PI * r;
  const color = score === null ? "#C9D0CA" : score >= 75 ? "#1E4D40" : score >= 50 ? "#C98A1B" : "#76827B";
  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} role="img" aria-label={score === null ? "No match score yet" : `${score}% match`}>
      <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#E6E9E2" strokeWidth={6} />
      {score !== null && (
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth={6} strokeLinecap="round"
          strokeDasharray={`${(c * score) / 100} ${c}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      )}
      <text x="50%" y="50%" dominantBaseline="central" textAnchor="middle" fontWeight={600} fill={score === null ? "#76827B" : "#16201B"} className="font-display" fontSize={size * 0.29}>
        {score === null ? "–" : score}
        {score !== null && <tspan fontSize={size * 0.17}>%</tspan>}
      </text>
    </svg>
  );
}

export function MatchScore({ score, coverage }: { score: number | null; coverage: number }) {
  return (
    <div className="flex shrink-0 flex-col items-center text-center" title={score === null ? "Add profile details to get a score." : `Scored on ${coverage}% of the criteria that have data on both sides.`}>
      <ScoreRing score={score} />
      <span className="mt-1 text-[11px] leading-tight text-ink-faint">{score === null ? "No score yet" : `match · ${coverage}% of criteria`}</span>
    </div>
  );
}

const STATUS_STYLE: Record<string, string> = {
  draft: "bg-canvas text-ink-soft", ready_for_review: "bg-marigold-tint text-[#7A5410]", test_sent: "bg-pine-tint text-pine",
  follow_up_due: "bg-[#F6E1DC] text-danger", replied: "bg-pine text-white", closed: "bg-line text-ink-soft",
};

export function StatusBadge({ status }: { status: string }) {
  return <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${STATUS_STYLE[status] ?? ""}`}>{STATUS_LABELS[status] ?? status}</span>;
}

export function FollowUpChip({ date, state }: { date: string | null; state: string }) {
  if (!date || state === "none") return <span className="text-xs text-ink-faint">No follow-up</span>;
  const cls = state === "overdue" ? "bg-[#F6E1DC] text-danger" : state === "due_today" ? "bg-marigold-tint text-[#7A5410]" : "bg-canvas text-ink-soft";
  const label = state === "overdue" ? "Overdue" : state === "due_today" ? "Due today" : "Upcoming";
  return <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${cls}`}>{label}: {fmtDate(date)}</span>;
}
