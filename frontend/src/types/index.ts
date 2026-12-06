export type ActivityItem = { kind: string; text: string; at: string };

export type OverviewStats = {
  total_founders: number;
  recommended_founders: number;
  saved_founders: number;
  emails_drafted: number;
  test_emails_sent: number;
  test_emails_simulated: number;
  follow_ups_due: number;
  replies_recorded: number;
  profile_complete: boolean;
  profile_completion: number;
  founders_by_domain: { domain: string; count: number }[];
  outreach_by_status: { status: string; count: number }[];
  recent_activity: ActivityItem[];
  upcoming_follow_ups: FollowUpItem[];
};

export type EducationItem = { degree: string; institution: string; period: string };
export type EntryItem = { title: string; details: string };

export type ProfileData = {
  name: string;
  email: string;
  college: string;
  education: EducationItem[];
  skills: string[];
  experience: EntryItem[];
  projects: EntryItem[];
  interests: string[];
  career_goals: string;
  preferred_domains: string[];
  preferred_locations: string[];
};

export type Completion = { percent: number; items: { key: string; label: string; done: boolean }[] };

export type Profile = ProfileData & { has_resume: boolean; updated_at: string | null; completion: Completion };

export type ParsedResume = ProfileData & { resume_text: string; pages: number; not_found: string[] };

export type ProfileOptions = { domains: string[]; location_suggestions: string[]; max_upload_mb: number };

export type MatchComponent = { key: string; label: string; weight: number; available: boolean; score: number | null; detail: string; matched: string[] };
export type Match = {
  score: number | null; coverage: number; components: MatchComponent[]; reasons: string[]; missing: string[];
  relevant_projects: { title: string; matched: string[] }[]; overlapping_skills: string[];
};
export type StartupBrief = { id: number; name: string; domain: string; location: string; stage: string | null; website: string };
export type FounderCard = {
  id: number; name: string; designation: string; startup: StartupBrief; description: string;
  verification_status: "verified" | "unverified"; linkedin_url: string | null; saved: boolean; match: Match;
};
export type Source = { url: string; title: string; publisher: string; supports: string };
export type FounderDetail = FounderCard & {
  education: string[]; experience: string[]; tags: string[]; notes: string; startup_verification_status: string;
  last_checked: string | null; field_status: Record<string, string>; startup_field_status: Record<string, string>;
  startup_sources: Source[]; founder_sources: Source[];
};
export type FounderList = { items: FounderCard[]; total: number; profile_has_data: boolean };
export type FilterOptions = { domains: string[]; locations: string[]; stages: string[]; total_founders: number; verified_founders: number };
export type SimilarFounder = { founder: FounderCard; similarity: number; why: string[] };
export type FounderQuery = { q?: string; domain?: string; location?: string; stage?: string; verification?: string; sort?: string; limit?: number };

export type Fact = { kind: string; text: string; sources: { url: string; title: string }[] };
export type GeneratedEmail = { subject: string; body: string; facts_used: Fact[]; variant: number; warnings: string[]; word_count: number; founder_verified: boolean };
export type Draft = {
  id: number; founder_id: number; founder_name: string; startup_name: string; outreach_id: number | null; recipient: string; subject: string; body: string;
  facts_used: Fact[]; generator: string; status: string; test_send_status: string; test_sent_at: string | null; test_send_note: string; created_at: string; updated_at: string;
};
export type TestSendResult = { mode: "sent" | "simulated" | "failed"; message: string; draft: Draft };
export type MailStatus = { mode: "smtp" | "simulated"; own_address: string };
export type FollowUpItem = { outreach_id: number; founder_name: string; startup_name: string; date: string; state: string };
export type OutreachItem = {
  id: number; founder_id: number; founder_name: string; founder_designation: string; startup_name: string; startup_domain: string; draft_id: number | null;
  subject: string; status: string; test_send_status: string; test_sent_at: string | null; notes: string; next_follow_up: string | null;
  follow_up_state: string; created_at: string; updated_at: string; reply_recorded_at: string | null;
};
export type OutreachDetail = OutreachItem & { body: string; recipient: string; facts_used: Fact[]; events: ActivityItem[] };
export type OutreachSummary = {
  total: number; draft: number; ready_for_review: number; test_sent: number; follow_up_due: number; replied: number; closed: number;
  test_emails_sent: number; test_emails_simulated: number; overdue: FollowUpItem[]; upcoming: FollowUpItem[];
};
export type OutreachQuery = { status?: string; domain?: string; founder?: string; created_from?: string; sort?: string };

export type EmailDiscovery = {
  domain: string; status: "mx_found" | "no_mx" | "no_domain" | "unavailable" | "no_website"; mx_hosts: string[]; provider: string | null; note: string;
  website_verified: boolean; pattern_templates: string[]; caveats: string[];
};
