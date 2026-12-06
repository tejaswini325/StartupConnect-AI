import { useEffect, useMemo, useState, type ReactNode } from "react";
import { AlertCircle, CheckCircle2, Loader2, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import type { ParsedResume, Profile as ProfileT, ProfileData } from "../types";
import { computeCompletion } from "../utils/completion";
import PageHeader from "../components/PageHeader";
import ResumeUpload from "../components/ResumeUpload";
import CompletionPanel from "../components/CompletionPanel";
import TagInput from "../components/TagInput";
import ChipGroup from "../components/ChipGroup";
import { EducationEditor, EntryEditor } from "../components/EntryEditor";

const FORM_KEYS: (keyof ProfileData)[] = [
  "name", "email", "college", "education", "skills", "experience", "projects", "interests", "career_goals", "preferred_domains", "preferred_locations",
];

const toForm = (p: ProfileData): ProfileData =>
  Object.fromEntries(FORM_KEYS.map((k) => [k, p[k]])) as unknown as ProfileData;

function Block({ id, title, hint, children }: { id: string; title: string; hint?: string; children: ReactNode }) {
  return (
    <section id={`section-${id}`} className="scroll-mt-6 rounded-lg border border-line bg-surface p-5">
      <h2 className="text-base font-semibold">{title}</h2>
      {hint && <p className="mb-4 mt-0.5 text-sm text-ink-soft">{hint}</p>}
      {!hint && <div className="mb-4" />}
      {children}
    </section>
  );
}

export default function Profile() {
  const profileReq = useAsync(api.profile);
  const optionsReq = useAsync(api.profileOptions);

  const [form, setForm] = useState<ProfileData | null>(null);
  const [baseline, setBaseline] = useState("");
  const [saved, setSaved] = useState<ProfileT | null>(null);
  const [resumeText, setResumeText] = useState<string | null>(null); // null = unchanged
  const [hasResume, setHasResume] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [savedAt, setSavedAt] = useState<string | null>(null);

  function load(p: ProfileT) {
    const f = toForm(p);
    setSaved(p);
    setForm(f);
    setBaseline(JSON.stringify(f));
    setHasResume(p.has_resume);
    setResumeText(null);
  }

  useEffect(() => {
    if (profileReq.data) load(profileReq.data);
  }, [profileReq.data]);

  const dirty = form !== null && (JSON.stringify(form) !== baseline || resumeText !== null);

  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const completion = useMemo(() => (form ? computeCompletion(form) : null), [form]);
  const patch = (p: Partial<ProfileData>) => { setForm((f) => (f ? { ...f, ...p } : f)); setSavedAt(null); };

  function applyParsed(parsed: ParsedResume) {
    // Only overwrite fields the parser actually found; preferences and objective are never touched.
    setForm((f) => {
      if (!f) return f;
      const next = { ...f };
      for (const k of ["name", "email", "college", "education", "skills", "experience", "projects", "interests"] as const) {
        const v = parsed[k];
        if (Array.isArray(v) ? v.length > 0 : v) (next as Record<string, unknown>)[k] = v;
      }
      return next;
    });
    setResumeText(parsed.resume_text);
    setHasResume(true);
    setSavedAt(null);
    setSaveError(null);
  }

  async function save() {
    if (!form) return;
    setSaving(true);
    setSaveError(null);
    try {
      const saved = await api.saveProfile({ ...form, resume_text: resumeText });
      load(saved);
      setSavedAt(new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }));
    } catch (e) {
      setSaveError((e as Error).message);
    } finally {
      setSaving(false);
    }
  }

  function discard() {
    if (saved) load(saved);
    setSavedAt(null);
    setSaveError(null);
  }

  const loadError = profileReq.error ?? optionsReq.error;
  const options = optionsReq.data;

  return (
    <>
      <PageHeader title="My Profile" subtitle="This is what founders are matched against and what your emails are written from. Only include things that are true." />

      {(profileReq.loading || optionsReq.loading) && <p role="status" className="text-sm text-ink-soft">Loading your profile…</p>}

      {loadError && (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
          <AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden />
          <div className="flex-1"><p className="font-medium">Couldn't load your profile</p><p className="text-ink-soft">{loadError}</p></div>
          <button className="btn-quiet" onClick={() => { profileReq.reload(); optionsReq.reload(); }}><RefreshCw size={14} aria-hidden /> Retry</button>
        </div>
      )}

      {form && options && completion && (
        <div className="grid items-start gap-6 lg:grid-cols-[1fr_280px]">
          <div className="min-w-0 space-y-6">
            <Block id="resume" title="Resume">
              <ResumeUpload maxMb={options.max_upload_mb} hasResume={hasResume} onParsed={(p) => applyParsed(p)} />
            </Block>

            <Block id="basics" title="Basics">
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="name" className="mb-1.5 block text-sm font-medium">Full name</label>
                  <input id="name" className="input" value={form.name} maxLength={120} onChange={(e) => patch({ name: e.target.value })} />
                </div>
                <div>
                  <label htmlFor="email" className="mb-1.5 block text-sm font-medium">Email</label>
                  <input id="email" type="email" className="input" value={form.email} maxLength={200} onChange={(e) => patch({ email: e.target.value })} />
                </div>
                <div className="sm:col-span-2">
                  <label htmlFor="college" className="mb-1.5 block text-sm font-medium">College</label>
                  <input id="college" className="input" value={form.college} maxLength={200} onChange={(e) => patch({ college: e.target.value })} />
                </div>
              </div>
            </Block>

            <Block id="education" title="Education"><EducationEditor items={form.education} onChange={(v) => patch({ education: v })} /></Block>
            <Block id="skills" title="Skills"><TagInput id="skills-input" label="Skills" values={form.skills} onChange={(v) => patch({ skills: v })} placeholder="Type a skill and press Enter" hint="Separate several with commas." /></Block>
            <Block id="experience" title="Experience" hint="Internships and jobs."><EntryEditor noun="experience" items={form.experience} onChange={(v) => patch({ experience: v })} titlePlaceholder="Role | Organisation | Dates" /></Block>
            <Block id="projects" title="Projects"><EntryEditor noun="project" items={form.projects} onChange={(v) => patch({ projects: v })} titlePlaceholder="Project name | Tech used" /></Block>
            <Block id="interests" title="Interests"><TagInput id="interests-input" label="Interests" values={form.interests} onChange={(v) => patch({ interests: v })} placeholder="Type an interest and press Enter" /></Block>

            <Block id="objective" title="Career objective" hint="One or two sentences on what you're looking for. Emails use this to explain why you're writing.">
              <label htmlFor="goals" className="sr-only">Career objective</label>
              <textarea id="goals" className="input min-h-[96px]" maxLength={1000} value={form.career_goals} onChange={(e) => patch({ career_goals: e.target.value })} />
              <p className="mt-1 text-right text-xs text-ink-faint">{form.career_goals.length}/1000</p>
            </Block>

            <Block id="domains" title="Preferred startup domains" hint="Used to rank founders.">
              <ChipGroup legend="Startup domains" options={options.domains} selected={form.preferred_domains} onChange={(v) => patch({ preferred_domains: v })} />
            </Block>
            <Block id="locations" title="Preferred locations" hint="Pick from common cities or add your own.">
              <ChipGroup legend="Locations" options={options.location_suggestions} selected={form.preferred_locations} onChange={(v) => patch({ preferred_locations: v })} allowCustom customLabel="Add a city" />
            </Block>

            <div className="sticky bottom-0 -mx-4 flex flex-wrap items-center gap-3 border-t border-line bg-canvas/95 px-4 py-3 backdrop-blur sm:-mx-8 sm:px-8 lg:mx-0 lg:rounded-lg lg:border lg:px-4">
              <button className="btn-primary" disabled={!dirty || saving} onClick={() => void save()}>
                {saving ? <><Loader2 size={16} className="animate-spin" aria-hidden /> Saving…</> : "Save profile"}
              </button>
              <button className="btn-quiet" disabled={!dirty || saving} onClick={discard}>Discard changes</button>
              <div aria-live="polite" className="text-sm">
                {dirty && !saving && !saveError && <span className="text-ink-soft">Unsaved changes</span>}
                {saveError && <span role="alert" className="text-danger">{saveError}</span>}
                {savedAt && !dirty && <span className="flex items-center gap-1.5 text-pine"><CheckCircle2 size={15} aria-hidden /> Saved at {savedAt}</span>}
              </div>
            </div>
          </div>

          <aside className="lg:sticky lg:top-6 lg:order-last">
            <CompletionPanel c={completion} dirty={dirty} />
          </aside>
        </div>
      )}
    </>
  );
}
