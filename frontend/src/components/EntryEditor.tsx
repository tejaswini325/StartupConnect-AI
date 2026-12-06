import { Plus, Trash2 } from "lucide-react";
import type { EducationItem, EntryItem } from "../types";

export function EducationEditor({ items, onChange }: { items: EducationItem[]; onChange: (v: EducationItem[]) => void }) {
  const set = (i: number, patch: Partial<EducationItem>) => onChange(items.map((e, j) => (j === i ? { ...e, ...patch } : e)));
  return (
    <div className="space-y-3">
      {items.length === 0 && <p className="text-sm text-ink-soft">No education added yet.</p>}
      {items.map((e, i) => (
        <div key={i} className="grid gap-2 rounded-lg border border-line p-3 sm:grid-cols-[1fr_1fr_130px_auto]">
          <input className="input" aria-label={`Education ${i + 1} institution`} placeholder="Institution" value={e.institution} maxLength={200} onChange={(ev) => set(i, { institution: ev.target.value })} />
          <input className="input" aria-label={`Education ${i + 1} degree`} placeholder="Degree" value={e.degree} maxLength={200} onChange={(ev) => set(i, { degree: ev.target.value })} />
          <input className="input" aria-label={`Education ${i + 1} period`} placeholder="2023 – 2027" value={e.period} maxLength={60} onChange={(ev) => set(i, { period: ev.target.value })} />
          <button type="button" className="btn-quiet !px-2.5" aria-label={`Remove education ${i + 1}`} onClick={() => onChange(items.filter((_, j) => j !== i))}><Trash2 size={15} aria-hidden /></button>
        </div>
      ))}
      <button type="button" className="btn-quiet" onClick={() => onChange([...items, { institution: "", degree: "", period: "" }])}><Plus size={15} aria-hidden /> Add education</button>
    </div>
  );
}

export function EntryEditor({ noun, items, onChange, titlePlaceholder }: { noun: string; items: EntryItem[]; onChange: (v: EntryItem[]) => void; titlePlaceholder: string }) {
  const set = (i: number, patch: Partial<EntryItem>) => onChange(items.map((e, j) => (j === i ? { ...e, ...patch } : e)));
  return (
    <div className="space-y-3">
      {items.length === 0 && <p className="text-sm text-ink-soft">No {noun}s added yet.</p>}
      {items.map((e, i) => (
        <div key={i} className="space-y-2 rounded-lg border border-line p-3">
          <div className="flex gap-2">
            <input className="input" aria-label={`${noun} ${i + 1} title`} placeholder={titlePlaceholder} value={e.title} maxLength={250} onChange={(ev) => set(i, { title: ev.target.value })} />
            <button type="button" className="btn-quiet !px-2.5" aria-label={`Remove ${noun} ${i + 1}`} onClick={() => onChange(items.filter((_, j) => j !== i))}><Trash2 size={15} aria-hidden /></button>
          </div>
          <textarea className="input min-h-[84px]" aria-label={`${noun} ${i + 1} details`} placeholder="What you did, one point per line" value={e.details} maxLength={1500} onChange={(ev) => set(i, { details: ev.target.value })} />
        </div>
      ))}
      <button type="button" className="btn-quiet" onClick={() => onChange([...items, { title: "", details: "" }])}><Plus size={15} aria-hidden /> Add {noun}</button>
    </div>
  );
}
