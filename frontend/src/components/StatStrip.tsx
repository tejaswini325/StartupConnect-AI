import { Bookmark, Mail, MessageSquareReply, Send, Sparkles, Users } from "lucide-react";
import type { OverviewStats } from "../types";

export default function StatStrip({ s }: { s: OverviewStats }) {
  const items = [
    { label: "Founders in database", value: s.total_founders, icon: Users, hint: "" },
    { label: "Recommended for you", value: s.recommended_founders, icon: Sparkles, hint: "50%+ match" },
    { label: "Saved", value: s.saved_founders, icon: Bookmark, hint: "" },
    { label: "Emails drafted", value: s.emails_drafted, icon: Mail, hint: "" },
    { label: "Test emails to you", value: s.test_emails_sent, icon: Send, hint: s.test_emails_simulated ? `${s.test_emails_simulated} simulated` : "" },
    { label: "Replies recorded", value: s.replies_recorded, icon: MessageSquareReply, hint: "marked by you" },
  ];
  return (
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
      {items.map(({ label, value, icon: Icon, hint }) => (
        <div key={label} className="card card-hover animate-fade-up p-4">
          <span className="mb-3 inline-flex h-8 w-8 items-center justify-center rounded-full bg-pine-tint text-pine"><Icon size={16} aria-hidden /></span>
          <dd className="font-display text-3xl font-semibold tabular-nums leading-none">{value}</dd>
          <dt className="mt-1.5 text-xs text-ink-soft">{label}</dt>
          {hint && <p className="text-xs text-ink-faint">{hint}</p>}
        </div>
      ))}
    </dl>
  );
}
