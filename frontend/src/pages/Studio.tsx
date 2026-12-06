import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { AlertCircle, CheckCircle2, ExternalLink, Eye, Loader2, RefreshCw, Save, Send, Sparkles } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import type { Draft, Fact, FounderDetail, TestSendResult } from "../types";
import { MatchScore, Pill, StatusBadge, VerificationBadge } from "../components/Badges";
import PageHeader from "../components/PageHeader";
import Section from "../components/Section";
import EmptyState from "../components/EmptyState";
import { fmtDate, TEST_SEND_LABELS, wordCount } from "../utils/format";

const KIND_LABEL: Record<string, string> = {
  user_project: "Your project", user_skills: "Your skills", user_education: "Your education", user_experience: "Your experience",
  user_goal: "Your career objective", startup_description: "Startup (from sources)", founder_background: "Founder background (from sources)", domain: "Domain label",
};

export default function Studio() {
  const [params, setParams] = useSearchParams();
  const draftParam = params.get("draft");
  const founderParam = params.get("founder");

  const founders = useAsync(() => api.founders({ sort: "relevance", limit: 200 }));
  const drafts = useAsync(api.drafts);
  const mail = useAsync(api.mailStatus);

  const [founderId, setFounderId] = useState<number | null>(founderParam ? Number(founderParam) : null);
  const [founder, setFounder] = useState<FounderDetail | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [recipient, setRecipient] = useState("");
  const [facts, setFacts] = useState<Fact[]>([]);
  const [warnings, setWarnings] = useState<string[]>([]);
  const [variant, setVariant] = useState(-1);
  const [generated, setGenerated] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState<"" | "generate" | "save" | "send" | "ready">("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [preview, setPreview] = useState(false);
  const [confirmRegen, setConfirmRegen] = useState(false);
  const [confirmSend, setConfirmSend] = useState(false);
  const [result, setResult] = useState<TestSendResult | null>(null);

  const own = mail.data?.own_address ?? "";
  useEffect(() => { if (own && !recipient) setRecipient(own); }, [own, recipient]);

  function loadDraft(d: Draft) {
    setDraft(d); setFounderId(d.founder_id); setSubject(d.subject); setBody(d.body); setRecipient(d.recipient || own);
    setFacts(d.facts_used); setWarnings([]); setGenerated(true); setDirty(false); setResult(null); setVariant(0);
  }

  // Reopen a saved draft (survives a browser refresh because the id is in the URL).
  useEffect(() => {
    if (!draftParam) return;
    api.draft(draftParam).then(loadDraft).catch((e: Error) => setError(e.message));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [draftParam]);

  useEffect(() => {
    if (founderId === null) { setFounder(null); return; }
    api.founder(founderId).then(setFounder).catch((e: Error) => setError(e.message));
  }, [founderId]);

  function pickFounder(id: number | null) {
    setFounderId(id); setDraft(null); setSubject(""); setBody(""); setFacts([]); setWarnings([]); setGenerated(false);
    setDirty(false); setVariant(-1); setResult(null); setError(null); setNotice(null); setPreview(false);
    setParams(id ? { founder: String(id) } : {});
  }

  async function generate(next: number) {
    if (founderId === null) return;
    setBusy("generate"); setError(null); setNotice(null); setConfirmRegen(false);
    try {
      const g = await api.generateEmail(founderId, next);
      setSubject(g.subject); setBody(g.body); setFacts(g.facts_used); setWarnings(g.warnings); setVariant(g.variant);
      setGenerated(true); setDirty(true); setResult(null);
    } catch (e) { setError((e as Error).message); } finally { setBusy(""); }
  }

  const validation = useMemo(() => {
    const v: string[] = [];
    if (!subject.trim()) v.push("Add a subject.");
    if (!body.trim()) v.push("The email body can't be empty.");
    if (own && recipient.trim().toLowerCase() !== own.toLowerCase()) v.push(`Test emails can only go to your own address (${own}).`);
    if (!own) v.push("Add your email address in My Profile to enable saving and test sends.");
    return v;
  }, [subject, body, recipient, own]);

  async function save(): Promise<Draft | null> {
    if (validation.length || founderId === null) { setError(validation[0] ?? "Choose a founder first."); return null; }
    setBusy("save"); setError(null);
    try {
      const d = draft
        ? await api.updateDraft(draft.id, { recipient, subject, body })
        : await api.createDraft({ founder_id: founderId, recipient, subject, body, facts_used: facts, generator: "template-v1" });
      setDraft(d); setDirty(false); setNotice(`Draft saved at ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}.`);
      if (!draft) setParams({ draft: String(d.id) }, { replace: true });
      drafts.reload();
      return d;
    } catch (e) { setError((e as Error).message); return null; } finally { setBusy(""); }
  }

  async function markReady() {
    const d = draft ?? (await save());
    if (!d?.outreach_id) return;
    setBusy("ready");
    try { await api.setStatus(d.outreach_id, "ready_for_review"); setDraft({ ...d, status: "ready_for_review" }); setNotice("Marked ready for review."); drafts.reload(); }
    catch (e) { setError((e as Error).message); } finally { setBusy(""); }
  }

  async function sendTest() {
    setConfirmSend(false); setError(null); setResult(null);
    const d = dirty || !draft ? await save() : draft;
    if (!d) return;
    setBusy("send");
    try { const r = await api.testSend(d.id, recipient); setResult(r); setDraft(r.draft); drafts.reload(); }
    catch (e) { setError((e as Error).message); } finally { setBusy(""); }
  }

  const wc = wordCount(body);
  const wcNote = wc === 0 ? "" : wc < 100 ? "Shorter than the 100–160 word target" : wc > 160 ? "Longer than the 160-word target" : "Within the 100–160 word target";
  const items = founders.data?.items ?? [];
  const saved = items.filter((f) => f.saved);
  const smtp = mail.data?.mode === "smtp";

  return (
    <>
      <PageHeader title="Email Studio" subtitle="Write a personalised email from facts in your profile and the founder's record. Test copies go to your own address only. Founders are never emailed." />

      <div className="grid items-start gap-6 lg:grid-cols-[300px_1fr]">
        <aside className="space-y-6">
          <Section title="Founder">
            <label htmlFor="founder" className="sr-only">Founder</label>
            <select id="founder" className="input" value={founderId ?? ""} onChange={(e) => pickFounder(e.target.value ? Number(e.target.value) : null)} disabled={founders.loading}>
              <option value="">Choose a founder…</option>
              {saved.length > 0 && <optgroup label="Saved founders">{saved.map((f) => <option key={`s${f.id}`} value={f.id}>{f.name}, {f.startup.name}</option>)}</optgroup>}
              <optgroup label="All founders">{items.map((f) => <option key={f.id} value={f.id}>{f.name}, {f.startup.name}</option>)}</optgroup>
            </select>
            {founders.error && <p role="alert" className="mt-2 text-sm text-danger">{founders.error}</p>}
            <p className="mt-2 text-xs text-ink-faint">Or open one from <Link className="text-pine hover:underline" to="/discover">Discover</Link>.</p>
          </Section>

          <Section title="Your drafts">
            {drafts.loading ? <p className="text-sm text-ink-soft">Loading…</p> : (drafts.data ?? []).length === 0 ? (
              <p className="text-sm text-ink-soft">No saved drafts yet.</p>
            ) : (
              <ul className="divide-y divide-line">
                {drafts.data!.map((d) => (
                  <li key={d.id} className="py-2.5">
                    <button className="w-full text-left" onClick={() => setParams({ draft: String(d.id) })} aria-current={draft?.id === d.id}>
                      <p className="text-sm font-medium">{d.founder_name}, {d.startup_name}</p>
                      <p className="truncate text-xs text-ink-soft">{d.subject}</p>
                      <p className="mt-1 flex items-center gap-2 text-xs text-ink-faint"><StatusBadge status={d.status} />{fmtDate(d.updated_at)}</p>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </Section>
        </aside>

        <div className="min-w-0 space-y-6">
          {error && (
            <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
              <AlertCircle size={18} className="mt-0.5 shrink-0 text-danger" aria-hidden />
              <p className="flex-1">{error} {/name|email address/i.test(error) && <Link to="/profile" className="font-medium text-pine hover:underline">Open My Profile</Link>}</p>
            </div>
          )}

          {!founder ? (
            <EmptyState title="Choose a founder to start" action={<Link to="/discover" className="btn-quiet">Browse Discover</Link>}>Pick someone from the list, or open a founder profile and press Write email.</EmptyState>
          ) : (
            <>
              <Section title="About this founder">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div>
                    <p className="font-display text-lg font-semibold">{founder.name}</p>
                    <p className="text-sm text-ink-soft">{founder.designation}, {founder.startup.name}</p>
                    <div className="mt-2 flex flex-wrap gap-1.5"><VerificationBadge status={founder.verification_status} /><Pill>{founder.startup.domain}</Pill>{founder.startup.location && <Pill>{founder.startup.location}</Pill>}</div>
                  </div>
                  <MatchScore score={founder.match.score} coverage={founder.match.coverage} />
                </div>
                {founder.match.reasons.length > 0 && <ul className="mt-3 list-disc space-y-0.5 pl-5 text-sm">{founder.match.reasons.slice(0, 3).map((r) => <li key={r}>{r}</li>)}</ul>}
                <Link to={`/founders/${founder.id}`} className="mt-3 inline-block text-sm text-pine hover:underline">Open full profile and sources</Link>
                {founder.verification_status !== "verified" && <p className="mt-3 rounded bg-marigold-tint px-3 py-2 text-sm">This founder isn't source-verified, so the email will mention only the company name and domain. No product or background claims.</p>}
              </Section>

              {!generated ? (
                <div className="rounded-lg border border-dashed border-line p-6 text-center">
                  <p className="mb-1 text-sm font-medium">No email yet</p>
                  <p className="mx-auto mb-4 max-w-md text-sm text-ink-soft">The email is built only from facts in your saved profile and this founder's record. You can edit everything afterwards.</p>
                  <button className="btn-primary" disabled={busy !== ""} onClick={() => void generate(0)}>
                    {busy === "generate" ? <><Loader2 size={16} className="animate-spin" aria-hidden /> Generating…</> : <><Sparkles size={16} aria-hidden /> Generate email</>}
                  </button>
                </div>
              ) : (
                <>
                  {warnings.length > 0 && <ul className="space-y-1 rounded-lg bg-marigold-tint px-5 py-3 text-sm">{warnings.map((w) => <li key={w}>{w}</li>)}</ul>}

                  <Section title={draft ? `Draft #${draft.id}` : "New email (not saved yet)"}>
                    <div className="space-y-4">
                      <div>
                        <label htmlFor="to" className="mb-1.5 block text-sm font-medium">To (test copy)</label>
                        <input id="to" type="email" className="input" value={recipient} onChange={(e) => { setRecipient(e.target.value); setDirty(true); }} />
                        <p className="mt-1 text-xs text-ink-faint">Locked to your own address by the server. Founders are never emailed from this app.</p>
                      </div>
                      <div>
                        <label htmlFor="subject" className="mb-1.5 block text-sm font-medium">Subject</label>
                        <input id="subject" className="input" maxLength={300} value={subject} onChange={(e) => { setSubject(e.target.value); setDirty(true); }} />
                      </div>
                      <div>
                        <label htmlFor="body" className="mb-1.5 block text-sm font-medium">Email</label>
                        <textarea id="body" className="input min-h-[300px] leading-relaxed" maxLength={5000} value={body} onChange={(e) => { setBody(e.target.value); setDirty(true); }} />
                        <p className="mt-1 flex justify-between text-xs text-ink-faint"><span>{wc} words{wcNote && ` · ${wcNote}`}</span><span>{body.length}/5000 characters</span></p>
                      </div>
                    </div>

                    {validation.length > 0 && <ul role="alert" className="mt-4 space-y-0.5 text-sm text-danger">{validation.map((v) => <li key={v}>{v}</li>)}</ul>}

                    <div className="mt-5 flex flex-wrap gap-2">
                      <button className="btn-primary" disabled={busy !== "" || validation.length > 0} onClick={() => void save()}>
                        {busy === "save" ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <Save size={16} aria-hidden />} Save draft
                      </button>
                      <button className="btn-quiet" onClick={() => setPreview((p) => !p)} aria-pressed={preview}><Eye size={16} aria-hidden /> {preview ? "Hide preview" : "Preview"}</button>
                      {confirmRegen ? (
                        <span className="flex items-center gap-2 rounded border border-line px-3 py-1.5 text-sm">Replace your edits?
                          <button className="font-medium text-pine" onClick={() => void generate(variant + 1)}>Yes, regenerate</button>
                          <button className="text-ink-soft" onClick={() => setConfirmRegen(false)}>Cancel</button></span>
                      ) : (
                        <button className="btn-quiet" disabled={busy !== ""} onClick={() => (dirty ? setConfirmRegen(true) : void generate(variant + 1))}>
                          {busy === "generate" ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <RefreshCw size={16} aria-hidden />} Regenerate
                        </button>
                      )}
                      <button className="btn-quiet" disabled={busy !== "" || validation.length > 0 || draft?.status === "ready_for_review"} onClick={() => void markReady()}>
                        <CheckCircle2 size={16} aria-hidden /> {draft?.status === "ready_for_review" ? "Ready for review" : "Mark ready for review"}
                      </button>
                      <button className="btn-quiet" disabled={busy !== "" || validation.length > 0} onClick={() => setConfirmSend(true)}>
                        {busy === "send" ? <Loader2 size={16} className="animate-spin" aria-hidden /> : <Send size={16} aria-hidden />} Send test email
                      </button>
                    </div>

                    <div aria-live="polite">
                      {notice && !error && <p className="mt-3 flex items-center gap-1.5 text-sm text-pine"><CheckCircle2 size={15} aria-hidden /> {notice}{dirty ? " (unsaved edits since)" : ""}</p>}
                      {dirty && !notice && <p className="mt-3 text-sm text-ink-soft">Unsaved changes</p>}
                    </div>

                    {confirmSend && (
                      <div role="alertdialog" aria-label="Confirm test email" className="mt-4 rounded-lg border border-line bg-canvas p-4 text-sm">
                        <p className="font-medium">Send a test copy to {recipient}?</p>
                        <p className="mt-1 text-ink-soft">
                          {smtp ? "SMTP is configured, so this email will really be sent, to you only." : "SMTP isn't configured, so this will be simulated. Nothing will be emailed."}{" "}
                          No founder will receive anything either way.
                        </p>
                        <div className="mt-3 flex gap-2"><button className="btn-primary" onClick={() => void sendTest()}>{smtp ? "Send test email" : "Run simulated send"}</button><button className="btn-quiet" onClick={() => setConfirmSend(false)}>Cancel</button></div>
                      </div>
                    )}

                    {result && (
                      <p role="status" className={`mt-4 rounded-lg px-4 py-3 text-sm ${result.mode === "failed" ? "bg-[#F6E1DC] text-danger" : result.mode === "sent" ? "bg-pine-tint text-pine" : "bg-marigold-tint"}`}>
                        <span className="font-medium">{result.mode === "sent" ? "Sent to you only." : result.mode === "simulated" ? "Simulated, not sent." : "Not sent."}</span> {result.message}
                      </p>
                    )}
                    {draft && draft.test_send_status !== "none" && !result && <p className="mt-3 text-xs text-ink-faint">{TEST_SEND_LABELS[draft.test_send_status]}{draft.test_sent_at ? `, ${fmtDate(draft.test_sent_at)}` : ""}</p>}
                  </Section>

                  {preview && (
                    <Section title="Preview">
                      <div className="rounded border border-line bg-white p-5 text-sm">
                        <p className="text-xs text-ink-faint">To: {recipient || "(your address)"}</p>
                        <p className="mb-4 mt-1 border-b border-line pb-3 font-medium">{subject || "(no subject)"}</p>
                        <p className="whitespace-pre-wrap leading-relaxed">{body}</p>
                      </div>
                    </Section>
                  )}

                  <Section title="What this email is based on">
                    {facts.length === 0 ? <p className="text-sm text-ink-soft">No specific facts were used. The email is intentionally neutral.</p> : (
                      <ul className="space-y-3">
                        {facts.map((f, i) => (
                          <li key={i} className="text-sm">
                            <p className="text-xs font-medium uppercase tracking-wide text-ink-faint">{KIND_LABEL[f.kind] ?? f.kind}</p>
                            <p>{f.text}</p>
                            {f.sources.map((s) => <a key={s.url} href={s.url} target="_blank" rel="noopener noreferrer" className="mr-3 inline-flex items-center gap-1 text-xs text-pine hover:underline">{s.title}<ExternalLink size={11} aria-hidden /></a>)}
                          </li>
                        ))}
                      </ul>
                    )}
                    <p className="mt-4 text-xs text-ink-faint">Facts you add by editing the text aren't tracked here. Only include things that are true.</p>
                  </Section>
                </>
              )}
            </>
          )}
        </div>
      </div>
    </>
  );
}
