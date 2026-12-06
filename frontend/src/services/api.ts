import type { Draft, EmailDiscovery, GeneratedEmail, MailStatus, OutreachDetail, OutreachItem, OutreachQuery, OutreachSummary, TestSendResult, FilterOptions, FounderCard, FounderDetail, FounderList, FounderQuery, OverviewStats, ParsedResume, Profile, ProfileData, ProfileOptions, SimilarFounder } from "../types";

const BASE = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running on port 8000.");
  }
  if (!res.ok) {
    const detail = await res.json().then((j) => j.detail).catch(() => null);
    if (typeof detail === "string") throw new ApiError(detail);
    if (Array.isArray(detail) && detail.length) {
      // FastAPI validation errors: [{ loc: ["body", "email"], msg: "Value error, ..." }]
      const msgs = detail.map((d: { loc?: string[]; msg?: string }) => {
        const field = (d.loc ?? []).slice(1).join(" › ");
        const msg = (d.msg ?? "Invalid value").replace(/^Value error, /, "");
        return field ? `${field}: ${msg}` : msg;
      });
      throw new ApiError(msgs.join(" "));
    }
    throw new ApiError(`Request failed (${res.status}).`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

const json = <T,>(path: string, method: string, body: unknown) =>
  request<T>(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

export const api = {
  overview: () => request<OverviewStats>("/api/overview"),
  profile: () => request<Profile>("/api/profile"),
  profileOptions: () => request<ProfileOptions>("/api/profile/options"),
  saveProfile: (body: ProfileData & { resume_text: string | null }) =>
    request<Profile>("/api/profile", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }),
  founders: (q: FounderQuery) => {
    const sp = new URLSearchParams();
    Object.entries(q).forEach(([k, v]) => v !== undefined && v !== "" && sp.set(k, String(v)));
    return request<FounderList>(`/api/founders?${sp}`);
  },
  founderFilters: () => request<FilterOptions>("/api/founders/filters"),
  founder: (id: number | string) => request<FounderDetail>(`/api/founders/${id}`),
  emailDiscovery: (id: number | string) => request<EmailDiscovery>(`/api/founders/${id}/email-discovery`),
  similar: (id: number | string) => request<SimilarFounder[]>(`/api/founders/${id}/similar`),
  saved: () => request<FounderCard[]>("/api/saved"),
  save: (id: number) => request<void>(`/api/saved/${id}`, { method: "POST" }),
  unsave: (id: number) => request<void>(`/api/saved/${id}`, { method: "DELETE" }),
  mailStatus: () => request<MailStatus>("/api/email/status"),
  generateEmail: (founder_id: number, variant: number) => json<GeneratedEmail>("/api/email/generate", "POST", { founder_id, variant }),
  drafts: () => request<Draft[]>("/api/email/drafts"),
  draft: (id: number | string) => request<Draft>(`/api/email/drafts/${id}`),
  createDraft: (b: { founder_id: number; recipient: string; subject: string; body: string; facts_used: unknown[]; generator: string }) => json<Draft>("/api/email/drafts", "POST", b),
  updateDraft: (id: number, b: { recipient: string; subject: string; body: string }) => json<Draft>(`/api/email/drafts/${id}`, "PUT", b),
  testSend: (draft_id: number, recipient: string) => json<TestSendResult>("/api/email/test-send", "POST", { draft_id, recipient, confirm: true }),
  outreachList: (q: OutreachQuery) => {
    const sp = new URLSearchParams();
    Object.entries(q).forEach(([k, v]) => v && sp.set(k, String(v)));
    return request<{ items: OutreachItem[]; total: number }>(`/api/outreach?${sp}`);
  },
  outreachSummary: () => request<OutreachSummary>("/api/outreach/summary"),
  outreach: (id: number | string) => request<OutreachDetail>(`/api/outreach/${id}`),
  setStatus: (id: number, status: string) => json<OutreachDetail>(`/api/outreach/${id}/status`, "POST", { status }),
  setFollowUp: (id: number, date: string | null) => json<OutreachDetail>(`/api/outreach/${id}/follow-up`, "POST", { date }),
  completeFollowUp: (id: number) => request<OutreachDetail>(`/api/outreach/${id}/follow-up/complete`, { method: "POST" }),
  saveNotes: (id: number, notes: string) => json<OutreachDetail>(`/api/outreach/${id}`, "PUT", { notes }),
  deleteOutreach: (id: number) => request<void>(`/api/outreach/${id}?confirm=true`, { method: "DELETE" }),
  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<ParsedResume>("/api/profile/resume", { method: "POST", body: fd });
  },
};
