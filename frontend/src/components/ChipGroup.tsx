import { useState } from "react";

type Props = { legend: string; options: string[]; selected: string[]; onChange: (v: string[]) => void; allowCustom?: boolean; customLabel?: string };

export default function ChipGroup({ legend, options, selected, onChange, allowCustom, customLabel }: Props) {
  const [draft, setDraft] = useState("");
  const all = [...options, ...selected.filter((s) => !options.includes(s))];
  const toggle = (o: string) => onChange(selected.includes(o) ? selected.filter((s) => s !== o) : [...selected, o]);

  function addCustom() {
    const v = draft.trim();
    if (v && !selected.some((s) => s.toLowerCase() === v.toLowerCase())) onChange([...selected, v]);
    setDraft("");
  }

  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium">{legend}</legend>
      <div className="flex flex-wrap gap-2">
        {all.map((o) => {
          const on = selected.includes(o);
          return (
            <button
              key={o}
              type="button"
              aria-pressed={on}
              onClick={() => toggle(o)}
              className={`rounded-full border px-3 py-1.5 text-sm transition-colors ${on ? "border-pine bg-pine text-white" : "border-line bg-surface text-ink-soft hover:border-pine hover:text-ink"}`}
            >
              {o}
            </button>
          );
        })}
      </div>
      {allowCustom && (
        <div className="mt-3 flex max-w-sm gap-2">
          <input
            className="input"
            aria-label={customLabel ?? "Add another"}
            placeholder={customLabel ?? "Add another"}
            value={draft}
            maxLength={60}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); addCustom(); } }}
          />
          <button type="button" className="btn-quiet shrink-0" disabled={!draft.trim()} onClick={addCustom}>Add</button>
        </div>
      )}
    </fieldset>
  );
}
