import type { ProfileData } from "../types";

// Mirrors backend/app/services/profile.py COMPLETION_FIELDS so the meter updates live while editing.
export const COMPLETION_FIELDS: { key: keyof ProfileData; label: string; anchor: string }[] = [
  { key: "name", label: "Name", anchor: "basics" },
  { key: "email", label: "Email", anchor: "basics" },
  { key: "college", label: "College", anchor: "basics" },
  { key: "education", label: "Education", anchor: "education" },
  { key: "skills", label: "Skills", anchor: "skills" },
  { key: "experience", label: "Experience", anchor: "experience" },
  { key: "projects", label: "Projects", anchor: "projects" },
  { key: "interests", label: "Interests", anchor: "interests" },
  { key: "career_goals", label: "Career objective", anchor: "objective" },
  { key: "preferred_domains", label: "Preferred domains", anchor: "domains" },
  { key: "preferred_locations", label: "Preferred locations", anchor: "locations" },
];

function filled(p: ProfileData, key: keyof ProfileData): boolean {
  if (key === "education") return p.education.some((e) => e.degree.trim() || e.institution.trim());
  if (key === "experience" || key === "projects") return p[key].some((e) => e.title.trim());
  const v = p[key];
  return typeof v === "string" ? v.trim().length > 0 : v.length > 0;
}

export function computeCompletion(p: ProfileData) {
  const items = COMPLETION_FIELDS.map((f) => ({ ...f, done: filled(p, f.key) }));
  const done = items.filter((i) => i.done).length;
  return { percent: Math.round((100 * done) / items.length), items };
}
