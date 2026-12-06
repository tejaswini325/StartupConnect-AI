import { useRef, useState, type DragEvent } from "react";
import { AlertCircle, CheckCircle2, FileUp, Loader2 } from "lucide-react";
import { api } from "../services/api";
import type { ParsedResume } from "../types";

type Props = { maxMb: number; hasResume: boolean; onParsed: (p: ParsedResume, filename: string) => void };

export default function ResumeUpload({ maxMb, hasResume, onParsed }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<{ name: string; pages: number; notFound: string[] } | null>(null);
  const [drag, setDrag] = useState(false);

  async function handle(file: File | undefined) {
    if (!file) return;
    setError(null);
    setDone(null);
    if (!file.name.toLowerCase().endsWith(".pdf")) return setError("Upload a PDF file (.pdf).");
    if (file.size > maxMb * 1024 * 1024) return setError(`The file is larger than ${maxMb} MB.`);
    if (file.size === 0) return setError("The file is empty.");
    setBusy(true);
    try {
      const parsed = await api.uploadResume(file);
      onParsed(parsed, file.name);
      setDone({ name: file.name, pages: parsed.pages, notFound: parsed.not_found });
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDrag(false);
    if (!busy) void handle(e.dataTransfer.files[0]);
  };

  return (
    <div>
      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={onDrop}
        className={`flex flex-wrap items-center gap-4 rounded-lg border border-dashed px-5 py-5 ${drag ? "border-pine bg-pine-tint" : "border-line"}`}
      >
        <FileUp size={22} className="text-pine" aria-hidden />
        <div className="min-w-[200px] flex-1">
          <p className="text-sm font-medium">{hasResume ? "Replace your resume" : "Upload your resume"}</p>
          <p className="text-sm text-ink-soft">PDF with selectable text, up to {maxMb} MB. Drop it here or choose a file. The PDF isn't stored, only its text.</p>
        </div>
        <input ref={input} type="file" accept="application/pdf,.pdf" className="sr-only" aria-label="Resume PDF" tabIndex={-1} onChange={(e) => void handle(e.target.files?.[0])} />
        <button type="button" className="btn-primary" disabled={busy} onClick={() => input.current?.click()}>
          {busy ? <><Loader2 size={16} className="animate-spin" aria-hidden /> Reading resume…</> : "Choose PDF"}
        </button>
      </div>

      <div aria-live="polite">
        {error && (
          <p role="alert" className="mt-3 flex items-start gap-2 text-sm text-danger"><AlertCircle size={16} className="mt-0.5 shrink-0" aria-hidden />{error}</p>
        )}
        {done && (
          <div className="mt-3 flex items-start gap-2 text-sm">
            <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-pine" aria-hidden />
            <p>
              Read {done.name} ({done.pages} {done.pages === 1 ? "page" : "pages"}). Review the fields below, then save.
              {done.notFound.length > 0 && <> Couldn't find: <span className="font-medium">{done.notFound.join(", ")}</span>. Fill these in yourself.</>}
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
