import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { AlertCircle, ArrowLeft, Check, Loader2, MessageSquareReply, Pencil, Trash2, XCircle } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import type { OutreachDetail as Detail } from "../types";
import Section from "../components/Section";
import { FollowUpChip, StatusBadge } from "../components/Badges";
import { fmtDate, STATUS_LABELS, TEST_SEND_LABELS, timeAgo } from "../utils/format";

export default function OutreachDetail() {
  const { id = "" } = useParams();
  const nav = useNavigate();
  const { data, error: loadError, loading } = useAsync(() => api.outreach(id));
  const [d, setD] = useState<Detail | null>(null);
  const [notes, setNotes] = useState("");
  const [date, setDate] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const apply = (x: Detail) => { setD(x); setNotes(x.notes); setDate(x.next_follow_up ?? ""); };
  useEffect(() => { if (data) apply(data); }, [data]);

  async function run(fn: () => Promise<Detail>, ok: string) {
    setBusy(true); setError(null); setMsg(null);
    try { apply(await fn()); setMsg(ok); } catch (e) { setError((e as Error).message); } finally { setBusy(false); }
  }

  if (loading) return <p role="status" className="text-sm text-ink-soft">Loading…</p>;
  if (loadError || !d) return (
    <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm"><AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden />
      <p className="flex-1">{loadError ?? "Not found."}</p><Link to="/tracker" className="btn-quiet">Back to tracker</Link></div>
  );
  const oid = d.id;
  const notesDirty = notes.trim() !== d.notes;

  return (
    <div className="space-y-6">
      <Link to="/tracker" className="inline-flex items-center gap-1.5 text-sm text-ink-soft hover:text-ink"><ArrowLeft size={15} aria-hidden /> Outreach Tracker</Link>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">{d.founder_name}, {d.startup_name}</h1>
          <p className="mt-1 text-sm text-ink-soft">Created {fmtDate(d.created_at)} · Updated {fmtDate(d.updated_at)} · <Link className="text-pine hover:underline" to={`/founders/${d.founder_id}`}>Founder profile</Link></p>
        </div>
        <div className="flex items-center gap-2"><StatusBadge status={d.status} />{d.reply_recorded_at && <span className="text-xs text-ink-faint">Reply marked {fmtDate(d.reply_recorded_at)}</span>}</div>
      </div>
      <p className="rounded-lg bg-canvas px-4 py-3 text-sm text-ink-soft">This is your own tracking. No email has been sent to the founder from this app. <span className="font-medium text-ink">{TEST_SEND_LABELS[d.test_send_status]}</span>{d.test_sent_at ? ` (${fmtDate(d.test_sent_at)})` : ""}.</p>

      <div aria-live="polite">
        {error && <p role="alert" className="text-sm text-danger">{error}</p>}
        {msg && !error && <p className="flex items-center gap-1.5 text-sm text-pine"><Check size={15} aria-hidden /> {msg}</p>}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <Section title="Status">
            <label htmlFor="status" className="sr-only">Status</label>
            <select id="status" className="input" value={d.status} disabled={busy} onChange={(e) => void run(() => api.setStatus(oid, e.target.value), "Status updated.")}>
              {Object.entries(STATUS_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
            <div className="mt-3 flex flex-wrap gap-2">
              <button className="btn-quiet" disabled={busy || d.status === "replied"} onClick={() => void run(() => api.setStatus(oid, "replied"), "Reply recorded. You marked this manually.")}><MessageSquareReply size={15} aria-hidden /> Mark reply received</button>
              <button className="btn-quiet" disabled={busy || d.status === "closed"} onClick={() => void run(() => api.setStatus(oid, "closed"), "Closed.")}><XCircle size={15} aria-hidden /> Close</button>
            </div>
            <p className="mt-2 text-xs text-ink-faint">Replies are never detected automatically. There's no inbox connection.</p>
          </Section>

          <Section title="Follow-up reminder">
            <div className="mb-3"><FollowUpChip date={d.next_follow_up} state={d.follow_up_state} /></div>
            <div className="flex flex-wrap gap-2">
              <label htmlFor="fu" className="sr-only">Follow-up date</label>
              <input id="fu" type="date" className="input !w-auto" value={date} onChange={(e) => setDate(e.target.value)} />
              <button className="btn-primary" disabled={busy || !date || date === d.next_follow_up} onClick={() => void run(() => api.setFollowUp(oid, date), "Follow-up date saved.")}>Set date</button>
              <button className="btn-quiet" disabled={busy || !d.next_follow_up} onClick={() => void run(() => api.setFollowUp(oid, null), "Follow-up cleared.")}>Clear</button>
              <button className="btn-quiet" disabled={busy || !d.next_follow_up} onClick={() => void run(() => api.completeFollowUp(oid), "Follow-up marked completed.")}><Check size={15} aria-hidden /> Mark completed</button>
            </div>
            <p className="mt-2 text-xs text-ink-faint">A reminder only. The app never sends follow-up emails.</p>
          </Section>

          <Section title="Private notes">
            <label htmlFor="notes" className="sr-only">Private notes</label>
            <textarea id="notes" className="input min-h-[120px]" maxLength={5000} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Only you can see these." />
            <button className="btn-primary mt-3" disabled={busy || !notesDirty} onClick={() => void run(() => api.saveNotes(oid, notes), "Notes saved.")}>{busy ? <Loader2 size={15} className="animate-spin" aria-hidden /> : null} Save notes</button>
          </Section>
        </div>

        <div className="space-y-6">
          <Section title="Draft">
            <p className="text-xs text-ink-faint">To: {d.recipient || "(your address)"}</p>
            <p className="mb-3 mt-1 border-b border-line pb-2 text-sm font-medium">{d.subject}</p>
            <p className="whitespace-pre-wrap text-sm leading-relaxed">{d.body}</p>
            {d.draft_id && <Link to={`/studio?draft=${d.draft_id}`} className="btn-quiet mt-4"><Pencil size={15} aria-hidden /> Edit draft</Link>}
          </Section>
          <Section title="History">
            <ul className="space-y-2 text-sm">{d.events.map((e, i) => <li key={i} className="flex justify-between gap-3"><span>{e.text}</span><time className="shrink-0 text-xs text-ink-faint" dateTime={e.at}>{timeAgo(e.at)}</time></li>)}</ul>
          </Section>
          <Section title="Delete">
            {confirmDelete ? (
              <div role="alertdialog" aria-label="Confirm delete" className="text-sm">
                <p>Delete this record and its draft permanently? This can't be undone.</p>
                <div className="mt-3 flex gap-2">
                  <button className="btn bg-danger text-white hover:opacity-90" disabled={busy} onClick={() => { setBusy(true); api.deleteOutreach(oid).then(() => nav("/tracker")).catch((e: Error) => { setError(e.message); setBusy(false); setConfirmDelete(false); }); }}>Delete permanently</button>
                  <button className="btn-quiet" onClick={() => setConfirmDelete(false)}>Cancel</button>
                </div>
              </div>
            ) : <button className="btn-quiet text-danger" onClick={() => setConfirmDelete(true)}><Trash2 size={15} aria-hidden /> Delete record and draft</button>}
          </Section>
        </div>
      </div>
    </div>
  );
}
