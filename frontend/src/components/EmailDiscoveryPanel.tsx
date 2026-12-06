import { useState } from "react";
import { Loader2, Search } from "lucide-react";
import { api } from "../services/api";
import type { EmailDiscovery } from "../types";
import Section from "./Section";

const STATUS: Record<string, string> = {
  mx_found: "Accepts email", no_mx: "No mail servers published", no_domain: "Domain doesn't resolve", unavailable: "Check couldn't complete", no_website: "No website recorded",
};

export default function EmailDiscoveryPanel({ founderId }: { founderId: number }) {
  const [res, setRes] = useState<EmailDiscovery | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  async function run() {
    setBusy(true); setErr(null);
    try { setRes(await api.emailDiscovery(founderId)); } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  }

  return (
    <Section title="Email discovery (domain level)">
      <p className="mb-3 text-sm text-ink-soft">No founder email address is stored or guessed here. This checks what can be known about the company's domain, which is the safe first step of finding a legitimate contact route.</p>
      <button className="btn-quiet" disabled={busy} onClick={() => void run()}>
        {busy ? <Loader2 size={15} className="animate-spin" aria-hidden /> : <Search size={15} aria-hidden />} Check domain
      </button>
      {err && <p role="alert" className="mt-3 text-sm text-danger">{err}</p>}
      {res && (
        <div className="mt-4 space-y-3 text-sm" aria-live="polite">
          <dl className="grid gap-3 sm:grid-cols-3">
            <div><dt className="text-xs text-ink-faint">Domain</dt><dd>{res.domain || "Unknown"}{res.domain && !res.website_verified && <span className="ml-1.5 rounded bg-marigold-tint px-1.5 py-0.5 text-xs">Website unverified</span>}</dd></div>
            <div><dt className="text-xs text-ink-faint">Mail (live DNS lookup)</dt><dd>{STATUS[res.status]}</dd></div>
            <div><dt className="text-xs text-ink-faint">Provider</dt><dd>{res.provider ?? "Unknown"}</dd></div>
          </dl>
          <p className="text-ink-soft">{res.note}</p>
          <div>
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-ink-faint">Common pattern templates (not evidence about this company)</p>
            <p className="flex flex-wrap gap-1.5">{res.pattern_templates.map((p) => <code key={p} className="rounded bg-canvas px-2 py-0.5 text-xs">{p}</code>)}</p>
          </div>
          <ul className="list-disc space-y-0.5 pl-5 text-xs text-ink-faint">{res.caveats.map((c) => <li key={c}>{c}</li>)}</ul>
        </div>
      )}
    </Section>
  );
}
