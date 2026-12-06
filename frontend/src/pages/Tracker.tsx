import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CalendarClock, Check, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import type { OutreachItem, OutreachSummary } from "../types";
import PageHeader from "../components/PageHeader";
import Section from "../components/Section";
import EmptyState from "../components/EmptyState";
import { FollowUpChip, StatusBadge } from "../components/Badges";
import { fmtDate, STATUS_LABELS, TEST_SEND_LABELS } from "../utils/format";

const sel = "input !w-auto min-w-[150px]";

function Metrics({ s }: { s: OutreachSummary }) {
  const items = [
    ["Total drafts", s.total, ""], ["Ready for review", s.ready_for_review, ""],
    ["Test emails to you", s.test_emails_sent + s.test_emails_simulated, s.test_emails_simulated ? `${s.test_emails_sent} sent, ${s.test_emails_simulated} simulated` : ""],
    ["Replies recorded", s.replied, "marked by you"], ["Follow-ups due", s.follow_up_due, ""], ["Closed", s.closed, ""],
  ] as const;
  return (
    <dl className="grid grid-cols-2 divide-x divide-y divide-line overflow-hidden rounded-lg border border-line bg-surface sm:grid-cols-3 lg:grid-cols-6 lg:divide-y-0">
      {items.map(([label, value, hint]) => (
        <div key={label} className="px-4 py-4">
          <dd className="font-display text-3xl font-semibold tabular-nums">{value}</dd>
          <dt className="mt-1 text-xs text-ink-soft">{label}</dt>
          {hint && <p className="text-xs text-ink-faint">{hint}</p>}
        </div>
      ))}
    </dl>
  );
}

export default function Tracker() {
  const summary = useAsync(api.outreachSummary);
  const filters = useAsync(api.founderFilters);
  const [status, setStatus] = useState("");
  const [domain, setDomain] = useState("");
  const [founder, setFounder] = useState("");
  const [from, setFrom] = useState("");
  const [sort, setSort] = useState("updated");
  const [items, setItems] = useState<OutreachItem[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = useCallback(() => {
    setLoading(true); setError(null);
    api.outreachList({ status, domain, founder, created_from: from, sort })
      .then((r) => setItems(r.items)).catch((e: Error) => setError(e.message)).finally(() => setLoading(false));
  }, [status, domain, founder, from, sort]);
  useEffect(() => { const t = setTimeout(load, founder ? 250 : 0); return () => clearTimeout(t); }, [load, founder]);

  async function complete(id: number) {
    setBusyId(id);
    try { await api.completeFollowUp(id); summary.reload(); load(); } catch (e) { setError((e as Error).message); } finally { setBusyId(null); }
  }

  const s = summary.data;
  const followUps = s ? [...s.overdue, ...s.upcoming] : [];
  const active = Boolean(status || domain || founder || from);

  return (
    <>
      <PageHeader title="Outreach Tracker" subtitle="Your own record of who you plan to contact and what happened. Nothing here is sent to a founder, and replies appear only when you mark them." />
      {summary.error && <p role="alert" className="mb-4 text-sm text-danger">{summary.error}</p>}
      {s && <Metrics s={s} />}

      {s && followUps.length > 0 && (
        <div className="mt-6">
          <Section title="Follow-ups">
            <ul className="divide-y divide-line">
              {followUps.map((f) => (
                <li key={f.outreach_id} className="flex flex-wrap items-center justify-between gap-3 py-2.5 text-sm">
                  <div className="flex items-center gap-3"><CalendarClock size={16} className={f.state === "overdue" ? "text-danger" : "text-ink-faint"} aria-hidden />
                    <Link to={`/tracker/${f.outreach_id}`} className="font-medium hover:text-pine">{f.founder_name}, {f.startup_name}</Link>
                    <FollowUpChip date={f.date} state={f.state} /></div>
                  <button className="btn-quiet" disabled={busyId === f.outreach_id} onClick={() => void complete(f.outreach_id)}><Check size={14} aria-hidden /> Mark completed</button>
                </li>
              ))}
            </ul>
            <p className="mt-3 text-xs text-ink-faint">Reminders only. The app never sends follow-up emails.</p>
          </Section>
        </div>
      )}

      <div className="mb-4 mt-6 flex flex-wrap gap-2">
        <input className="input !w-auto min-w-[200px]" type="search" aria-label="Search founder or startup" placeholder="Founder or startup" value={founder} onChange={(e) => setFounder(e.target.value)} />
        <select className={sel} aria-label="Status" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>{Object.entries(STATUS_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <select className={sel} aria-label="Startup domain" value={domain} onChange={(e) => setDomain(e.target.value)}>
          <option value="">All domains</option>{filters.data?.domains.map((d) => <option key={d}>{d}</option>)}
        </select>
        <label className="flex items-center gap-2 text-sm text-ink-soft">Created after <input type="date" className="input !w-auto" value={from} onChange={(e) => setFrom(e.target.value)} /></label>
        <select className={`${sel} sm:ml-auto`} aria-label="Sort by" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="updated">Recently updated</option><option value="oldest">Oldest first</option><option value="follow_up">Follow-up date</option>
        </select>
        {active && <button className="btn-quiet" onClick={() => { setStatus(""); setDomain(""); setFounder(""); setFrom(""); }}>Clear filters</button>}
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
          <AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden /><p className="flex-1">{error}</p>
          <button className="btn-quiet" onClick={load}><RefreshCw size={14} aria-hidden /> Retry</button>
        </div>
      )}
      {loading && !items && <p role="status" className="text-sm text-ink-soft">Loading outreach…</p>}
      {items && items.length === 0 && (
        active ? <EmptyState title="No records match these filters" action={<button className="btn-quiet" onClick={() => { setStatus(""); setDomain(""); setFounder(""); setFrom(""); }}>Clear filters</button>} />
          : <EmptyState title="No outreach yet" action={<Link to="/studio" className="btn-primary">Write your first email</Link>}>Save a draft in Email Studio and it appears here.</EmptyState>
      )}
      {items && items.length > 0 && (
        <ul className={`space-y-3 ${loading ? "opacity-60" : ""}`}>
          {items.map((i) => (
            <li key={i.id} className="rounded-lg border border-line bg-surface p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <Link to={`/tracker/${i.id}`} className="font-display text-base font-semibold hover:text-pine">{i.founder_name}, {i.startup_name}</Link>
                  <p className="truncate text-sm text-ink-soft">{i.subject}</p>
                </div>
                <StatusBadge status={i.status} />
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-ink-faint">
                <span>{TEST_SEND_LABELS[i.test_send_status]}</span><FollowUpChip date={i.next_follow_up} state={i.follow_up_state} />
                <span>Created {fmtDate(i.created_at)}</span><span>Updated {fmtDate(i.updated_at)}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
