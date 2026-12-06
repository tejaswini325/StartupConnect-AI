import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, RefreshCw, Search } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import type { FounderList } from "../types";
import PageHeader from "../components/PageHeader";
import EmptyState from "../components/EmptyState";
import FounderCardView from "../components/FounderCardView";

const selectCls = "input !w-auto min-w-[150px]";

export default function Discover() {
  const filters = useAsync(api.founderFilters);
  const [q, setQ] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [domain, setDomain] = useState("");
  const [location, setLocation] = useState("");
  const [stage, setStage] = useState("");
  const [verification, setVerification] = useState("");
  const [sort, setSort] = useState("relevance");
  const [data, setData] = useState<FounderList | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => { const t = setTimeout(() => setDebouncedQ(q), 250); return () => clearTimeout(t); }, [q]);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    api.founders({ q: debouncedQ, domain, location, stage, verification, sort })
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, [debouncedQ, domain, location, stage, verification, sort]);
  useEffect(load, [load]);

  const active = Boolean(q || domain || location || stage || verification);
  const clear = () => { setQ(""); setDomain(""); setLocation(""); setStage(""); setVerification(""); };
  const onSaved = (id: number, saved: boolean) =>
    setData((d) => (d ? { ...d, items: d.items.map((f) => (f.id === id ? { ...f, saved } : f)) } : d));

  const fo = filters.data;
  return (
    <>
      <PageHeader
        title="Discover Founders"
        subtitle={fo ? `${fo.total_founders} founders across ${fo.domains.length} domains. ${fo.verified_founders} are verified against public sources; the rest are labelled Unverified.` : "Find founders worth writing to."}
      />

      <div className="mb-6 space-y-3">
        <div className="relative">
          <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-faint" aria-hidden />
          <input className="input !pl-9" type="search" aria-label="Search by founder or startup name" placeholder="Search by founder or startup name" value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <div className="flex flex-wrap gap-2">
          <select className={selectCls} aria-label="Domain" value={domain} onChange={(e) => setDomain(e.target.value)}>
            <option value="">All domains</option>{fo?.domains.map((d) => <option key={d}>{d}</option>)}
          </select>
          <select className={selectCls} aria-label="Location" value={location} onChange={(e) => setLocation(e.target.value)}>
            <option value="">All locations</option>{fo?.locations.map((d) => <option key={d}>{d}</option>)}
          </select>
          <select className={selectCls} aria-label="Funding stage" value={stage} onChange={(e) => setStage(e.target.value)}>
            <option value="">Any stage</option>{fo?.stages.map((d) => <option key={d} value={d}>{d === "unknown" ? "Stage unknown" : d}</option>)}
          </select>
          <select className={selectCls} aria-label="Verification" value={verification} onChange={(e) => setVerification(e.target.value)}>
            <option value="">Verified and unverified</option><option value="verified">Verified only</option><option value="unverified">Unverified only</option>
          </select>
          <select className={`${selectCls} sm:ml-auto`} aria-label="Sort by" value={sort} onChange={(e) => setSort(e.target.value)}>
            <option value="relevance">Sort: best match</option><option value="name">Sort: name A to Z</option>
          </select>
          {active && <button className="btn-quiet" onClick={clear}>Clear filters</button>}
        </div>
      </div>

      {toast && <p role="alert" className="mb-4 text-sm text-danger">{toast}</p>}
      {filters.error && <p role="alert" className="mb-4 text-sm text-danger">Filters couldn't load: {filters.error}</p>}

      {error && (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
          <AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden />
          <div className="flex-1"><p className="font-medium">Couldn't load founders</p><p className="text-ink-soft">{error}</p></div>
          <button className="btn-quiet" onClick={load}><RefreshCw size={14} aria-hidden /> Retry</button>
        </div>
      )}

      {loading && !data && <p role="status" className="text-sm text-ink-soft">Loading founders…</p>}

      {data && !error && (
        <div className={loading ? "opacity-60 transition-opacity" : ""} aria-busy={loading}>
          {!data.profile_has_data && (
            <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-lg bg-marigold-tint px-5 py-4 text-sm">
              <p><span className="font-medium">No match scores yet.</span> Add skills, projects, domains or locations to your profile and founders will be ranked for you.</p>
              <Link to="/profile" className="btn-primary">Complete profile</Link>
            </div>
          )}
          <p className="mb-3 text-sm text-ink-soft" role="status">{data.total} {data.total === 1 ? "founder" : "founders"}</p>
          {data.items.length === 0 ? (
            <EmptyState title="No founders match these filters" action={<button className="btn-quiet" onClick={clear}>Clear filters</button>}>Try a different name, or remove a filter.</EmptyState>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {data.items.map((f) => <FounderCardView key={f.id} f={f} onSaved={onSaved} onError={setToast} />)}
            </div>
          )}
        </div>
      )}
    </>
  );
}
