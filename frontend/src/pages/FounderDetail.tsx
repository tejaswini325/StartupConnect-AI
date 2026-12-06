import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { AlertCircle, ArrowLeft, ExternalLink, Loader2, RefreshCw, Users } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import type { SimilarFounder, Source } from "../types";
import { Avatar, DomainPill, MatchScore, Pill, VerificationBadge } from "../components/Badges";
import SaveButton from "../components/SaveButton";
import EmailDiscoveryPanel from "../components/EmailDiscoveryPanel";
import Section from "../components/Section";
import MatchBreakdown from "../components/MatchBreakdown";
import FounderCardView from "../components/FounderCardView";

const STATUS_TEXT: Record<string, string> = { verified: "Verified", listed: "Listed in a public source", inferred: "Inferred", unverified: "Unverified", unknown: "Unknown" };

function Fact({ label, value, status }: { label: string; value: React.ReactNode; status?: string }) {
  return (
    <div>
      <dt className="text-xs text-ink-faint">{label}{status && <span className="ml-1.5 rounded bg-canvas px-1.5 py-0.5">{STATUS_TEXT[status] ?? status}</span>}</dt>
      <dd className="mt-0.5 text-sm">{value}</dd>
    </div>
  );
}

function SourceList({ items, empty }: { items: Source[]; empty: string }) {
  if (items.length === 0) return <p className="text-sm text-ink-soft">{empty}</p>;
  return (
    <ul className="space-y-2.5">
      {items.map((s) => (
        <li key={s.url} className="text-sm">
          <a href={s.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-start gap-1.5 font-medium text-pine hover:underline">
            {s.title}<ExternalLink size={13} className="mt-1 shrink-0" aria-hidden />
          </a>
          <p className="text-ink-soft">{s.publisher}. {s.supports}</p>
          <p className="break-all text-xs text-ink-faint">{s.url}</p>
        </li>
      ))}
    </ul>
  );
}

export default function FounderDetail() {
  const { id = "" } = useParams();
  const { data: f, error, loading, reload } = useAsync(() => api.founder(id));
  const [saved, setSaved] = useState<boolean | null>(null);
  const [saveErr, setSaveErr] = useState<string | null>(null);
  const [sim, setSim] = useState<SimilarFounder[] | null>(null);
  const [simBusy, setSimBusy] = useState(false);
  const [simErr, setSimErr] = useState<string | null>(null);

  const simRef = useRef<HTMLDivElement>(null);
  useEffect(() => { setSim(null); setSimErr(null); }, [id]);
  useEffect(() => {
    if (!sim) return;
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    simRef.current?.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
  }, [sim]);

  async function findSimilar() {
    setSimBusy(true); setSimErr(null);
    try { setSim(await api.similar(id)); } catch (e) { setSimErr((e as Error).message); } finally { setSimBusy(false); }
  }

  if (loading) return <p role="status" className="text-sm text-ink-soft">Loading founder…</p>;
  if (error || !f) {
    return (
      <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
        <AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden />
        <div className="flex-1"><p className="font-medium">Couldn't load this founder</p><p className="text-ink-soft">{error}</p></div>
        <button className="btn-quiet" onClick={reload}><RefreshCw size={14} aria-hidden /> Retry</button>
        <Link to="/discover" className="btn-quiet">Back</Link>
      </div>
    );
  }

  const isSaved = saved ?? f.saved;
  const s = f.startup;
  const fs = f.field_status, ss = f.startup_field_status;
  return (
    <div className="space-y-6">
      <Link to="/discover" className="inline-flex items-center gap-1.5 text-sm text-ink-soft hover:text-ink"><ArrowLeft size={15} aria-hidden /> Discover Founders</Link>

      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-4">
            <Avatar name={f.name} size={64} />
            <div>
              <h1 className="text-3xl font-semibold tracking-tight">{f.name}</h1>
              <p className="mt-1 text-ink-soft">{f.designation}, {s.name}</p>
            </div>
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-1.5">
            <VerificationBadge status={f.verification_status} /><DomainPill domain={s.domain} />{s.location && <Pill>{s.location}</Pill>}<Pill>{s.stage ?? "Stage unknown"}</Pill>
          </div>
        </div>
        <MatchScore score={f.match.score} coverage={f.match.coverage} />
      </div>

      <div className="flex flex-wrap gap-2">
        <Link to={`/studio?founder=${f.id}`} className="btn-primary">Write email</Link>
        <SaveButton id={f.id} saved={isSaved} onChange={setSaved} onError={setSaveErr} />
        <button className="btn-quiet" onClick={() => void findSimilar()} disabled={simBusy}>
          {simBusy ? <Loader2 size={15} className="animate-spin" aria-hidden /> : <Users size={15} aria-hidden />} {simBusy ? "Finding…" : sim ? "Refresh similar founders" : "Find similar founders"}
        </button>
      </div>
      {saveErr && <p role="alert" className="text-sm text-danger">{saveErr}</p>}

      {f.verification_status !== "verified" && (
        <p className="rounded-lg bg-marigold-tint px-5 py-3 text-sm">This record hasn't been checked against a public source yet. Treat the details as unconfirmed, and check them before relying on them.</p>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Section title="Why this match">
          {f.match.reasons.length > 0 ? <ul className="mb-4 list-disc space-y-1 pl-5 text-sm">{f.match.reasons.map((r) => <li key={r}>{r}</li>)}</ul> : <p className="mb-4 text-sm text-ink-soft">{f.match.score === null ? "Your profile doesn't have enough information to score this founder yet." : "Nothing in your profile overlaps with this startup yet."}</p>}
          {f.match.relevant_projects.length > 0 && (
            <div className="mb-4 text-sm"><p className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">Relevant projects</p>
              <ul className="list-disc pl-5">{f.match.relevant_projects.map((p) => <li key={p.title}>{p.title}</li>)}</ul></div>
          )}
          <MatchBreakdown m={f.match} />
        </Section>

        <div className="space-y-6">
          <Section title="Startup overview">
            <p className="mb-4 text-sm">{f.description}</p>
            <dl className="grid gap-3 sm:grid-cols-2">
              <Fact label="Startup" value={s.name} status={f.startup_verification_status} />
              <Fact label="Domain" value={s.domain} />
              <Fact label="Location" value={s.location || "Unknown"} status={ss.location} />
              <Fact label="Funding stage" value={s.stage ?? "Unknown"} status={ss.stage} />
              <Fact label="Website" value={s.website ? <a className="break-all text-pine hover:underline" href={s.website} target="_blank" rel="noopener noreferrer">{s.website}</a> : "Unknown"} status={ss.website} />
              <Fact label="Last checked" value={f.last_checked ?? "Not checked"} />
            </dl>
            {f.notes && <p className="mt-4 text-sm text-ink-soft">{f.notes}</p>}
            {f.tags.length > 0 && <p className="mt-4 text-xs text-ink-faint">Focus areas used for matching (inferred from the product description): {f.tags.join(", ")}</p>}
          </Section>

          <Section title="Founder">
            <dl className="grid gap-3">
              <Fact label="Role" value={f.designation} status={fs.designation} />
              <Fact label="Public professional profile" status={fs.linkedin} value={f.linkedin_url ? <a className="break-all text-pine hover:underline" href={f.linkedin_url} target="_blank" rel="noopener noreferrer">{f.linkedin_url}</a> : "Not available"} />
              <Fact label="Education" status={fs.education} value={f.education.length ? <ul className="list-disc pl-5">{f.education.map((e) => <li key={e}>{e}</li>)}</ul> : "Unknown"} />
              <Fact label="Publicly documented experience" status={fs.experience} value={f.experience.length ? <ul className="list-disc pl-5">{f.experience.map((e) => <li key={e}>{e}</li>)}</ul> : "Unknown"} />
              <Fact label="Contact email" value="Not collected. No founder emails are stored." />
            </dl>
          </Section>
        </div>
      </div>

      <EmailDiscoveryPanel founderId={f.id} />

      <Section title="Sources">
        <div className="grid gap-6 md:grid-cols-2">
          <div><h3 className="mb-2 text-sm font-semibold">About {f.name}</h3><SourceList items={f.founder_sources} empty="No source has been checked for this founder yet." /></div>
          <div><h3 className="mb-2 text-sm font-semibold">About {s.name}</h3><SourceList items={f.startup_sources} empty="No source has been checked for this startup yet." /></div>
        </div>
      </Section>

      {simErr && <p role="alert" className="text-sm text-danger">{simErr}</p>}
      <div ref={simRef} className="scroll-mt-6" aria-live="polite">{simBusy && <p role="status" className="text-sm text-ink-soft">Finding similar founders…</p>}</div>
      {sim && (
        <Section title="Similar founders">
          {sim.length === 0 ? <p className="text-sm text-ink-soft">No similar founders found.</p> : (
            <div className="grid gap-4 md:grid-cols-2">
              {sim.map((x) => (
                <div key={x.founder.id}>
                  <p className="mb-1.5 text-xs text-ink-faint">{x.similarity}% similar. {x.why.join(" · ")}</p>
                  <FounderCardView f={x.founder} onSaved={(fid, sv) => setSim((cur) => cur && cur.map((y) => y.founder.id === fid ? { ...y, founder: { ...y.founder, saved: sv } } : y))} onError={setSaveErr} />
                </div>
              ))}
            </div>
          )}
        </Section>
      )}
    </div>
  );
}
