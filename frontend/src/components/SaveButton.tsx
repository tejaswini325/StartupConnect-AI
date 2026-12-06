import { useState } from "react";
import { Bookmark, BookmarkCheck, Loader2 } from "lucide-react";
import { api } from "../services/api";

type Props = { id: number; saved: boolean; onChange: (saved: boolean) => void; onError?: (m: string) => void };

export default function SaveButton({ id, saved, onChange, onError }: Props) {
  const [busy, setBusy] = useState(false);
  async function toggle() {
    setBusy(true);
    try {
      if (saved) await api.unsave(id); else await api.save(id);
      onChange(!saved);
    } catch (e) {
      onError?.((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <button type="button" className="btn-quiet" aria-pressed={saved} disabled={busy} onClick={() => void toggle()}>
      {busy ? <Loader2 size={15} className="animate-spin" aria-hidden /> : saved ? <BookmarkCheck size={15} className="text-pine" aria-hidden /> : <Bookmark size={15} aria-hidden />}
      {saved ? "Saved" : "Save founder"}
    </button>
  );
}
