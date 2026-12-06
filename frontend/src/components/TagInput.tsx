import { useState } from "react";
import { X } from "lucide-react";

type Props = { id: string; label: string; values: string[]; onChange: (v: string[]) => void; placeholder?: string; hint?: string };

export default function TagInput({ id, label, values, onChange, placeholder, hint }: Props) {
  const [draft, setDraft] = useState("");

  function add(raw: string) {
    const parts = raw.split(/[,\n]/).map((s) => s.trim()).filter(Boolean);
    if (!parts.length) return;
    const next = [...values];
    for (const p of parts) if (!next.some((v) => v.toLowerCase() === p.toLowerCase())) next.push(p);
    onChange(next);
    setDraft("");
  }

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">{label}</label>
      {values.length > 0 && (
        <ul className="mb-2 flex flex-wrap gap-1.5">
          {values.map((v) => (
            <li key={v} className="flex items-center gap-1 rounded-full bg-pine-tint py-1 pl-3 pr-1.5 text-sm text-pine">
              {v}
              <button type="button" aria-label={`Remove ${v}`} className="rounded-full p-0.5 hover:bg-pine/10" onClick={() => onChange(values.filter((x) => x !== v))}>
                <X size={13} aria-hidden />
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="flex gap-2">
        <input
          id={id}
          className="input"
          value={draft}
          placeholder={placeholder}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") { e.preventDefault(); add(draft); }
            if (e.key === "Backspace" && !draft && values.length) onChange(values.slice(0, -1));
          }}
          onBlur={() => add(draft)}
        />
        <button type="button" className="btn-quiet shrink-0" onClick={() => add(draft)} disabled={!draft.trim()}>Add</button>
      </div>
      {hint && <p className="mt-1 text-xs text-ink-faint">{hint}</p>}
    </div>
  );
}
