export const STATUS_LABELS: Record<string, string> = {
  draft: "Draft",
  ready_for_review: "Ready for review",
  test_sent: "Test sent (to you)",
  follow_up_due: "Follow-up due",
  replied: "Replied",
  closed: "Closed",
};

export function timeAgo(iso: string): string {
  const s = Math.max(0, (Date.now() - new Date(iso.endsWith("Z") ? iso : iso + "Z").getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}

export const wordCount = (t: string) => (t.trim() ? t.trim().split(/\s+/).length : 0);

export const TEST_SEND_LABELS: Record<string, string> = {
  none: "No test copy sent",
  simulated: "Test simulated (nothing sent)",
  sent: "Test copy emailed to you",
  failed: "Test send failed",
};

export function fmtDate(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso.length === 10 ? iso + "T00:00:00" : iso.endsWith("Z") ? iso : iso + "Z");
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}
