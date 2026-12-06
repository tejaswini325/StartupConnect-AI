import { Link } from "react-router-dom";
import { AlertCircle, RefreshCw } from "lucide-react";
import { useState } from "react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import PageHeader from "../components/PageHeader";
import EmptyState from "../components/EmptyState";
import FounderCardView from "../components/FounderCardView";

export default function Saved() {
  const { data, error, loading, reload } = useAsync(api.saved);
  const [removed, setRemoved] = useState<Set<number>>(new Set());
  const [toast, setToast] = useState<string | null>(null);
  const items = (data ?? []).filter((f) => !removed.has(f.id));

  return (
    <>
      <PageHeader title="Saved Founders" subtitle="Founders you've bookmarked. They stay saved until you remove them." />
      {loading && <p role="status" className="text-sm text-ink-soft">Loading saved founders…</p>}
      {toast && <p role="alert" className="mb-4 text-sm text-danger">{toast}</p>}
      {error && (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
          <AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden />
          <div className="flex-1"><p className="font-medium">Couldn't load saved founders</p><p className="text-ink-soft">{error}</p></div>
          <button className="btn-quiet" onClick={reload}><RefreshCw size={14} aria-hidden /> Retry</button>
        </div>
      )}
      {data && items.length === 0 && (
        <EmptyState title="No saved founders yet" action={<Link to="/discover" className="btn-primary">Discover founders</Link>}>Save founders from Discover to keep a shortlist here.</EmptyState>
      )}
      {items.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((f) => (
            <FounderCardView key={f.id} f={{ ...f, saved: true }} onError={setToast} onSaved={(id, saved) => { if (!saved) setRemoved((r) => new Set(r).add(id)); }} />
          ))}
        </div>
      )}
    </>
  );
}
