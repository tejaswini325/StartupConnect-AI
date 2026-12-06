import { Link } from "react-router-dom";
import { FollowUpChip } from "../components/Badges";
import { AlertCircle, ArrowRight, RefreshCw } from "lucide-react";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import PageHeader from "../components/PageHeader";
import StatStrip from "../components/StatStrip";
import PipelineBar from "../components/PipelineBar";
import DomainChart from "../components/DomainChart";
import ActivityList from "../components/ActivityList";
import Section from "../components/Section";
import EmptyState from "../components/EmptyState";
import { useEffect, useState } from "react";
import type { FounderCard } from "../types";

export default function Overview() {
  const { data, error, loading, reload } = useAsync(api.overview);
  const [top, setTop] = useState<FounderCard[]>([]);
  useEffect(() => {
    api.founders({ sort: "relevance", limit: 3 }).then((r) => setTop(r.items.filter((f) => f.match.score !== null && f.match.score >= 50))).catch(() => setTop([]));
  }, []);

  return (
    <>
      <PageHeader
        title="Overview"
        subtitle="Your outreach at a glance. Every number here comes from your saved data."
        actions={
          <Link to="/discover" className="btn-primary">
            Discover founders <ArrowRight size={16} aria-hidden />
          </Link>
        }
      />

      {loading && <p role="status" className="text-sm text-ink-soft">Loading your overview…</p>}

      {error && (
        <div role="alert" className="flex items-start gap-3 rounded-lg border border-danger/30 bg-white p-4 text-sm">
          <AlertCircle size={18} className="mt-0.5 text-danger" aria-hidden />
          <div className="flex-1">
            <p className="font-medium">Couldn't load the overview</p>
            <p className="text-ink-soft">{error}</p>
          </div>
          <button className="btn-quiet" onClick={reload}><RefreshCw size={14} aria-hidden /> Retry</button>
        </div>
      )}

      {data && (
        <div className="space-y-6">
          {!data.profile_complete && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg bg-marigold-tint px-5 py-4">
              <p className="text-sm">
                <span className="font-medium">Your profile is {data.profile_completion}% complete.</span>{" "}
                Upload a resume and pick the startup domains you care about to get matched.
              </p>
              <Link to="/profile" className="btn-primary">Set up profile</Link>
            </div>
          )}

          <StatStrip s={data} />

          <div className="grid gap-6 lg:grid-cols-5">
            <div className="space-y-6 lg:col-span-3">
              <Section title="Outreach by stage"><PipelineBar rows={data.outreach_by_status} /></Section>
              <Section title="Recommended founders">
                {top.length > 0 ? (
                  <ul className="divide-y divide-line">
                    {top.map((f) => (
                      <li key={f.id} className="flex items-center justify-between gap-4 py-3">
                        <div className="min-w-0">
                          <Link to={`/founders/${f.id}`} className="font-medium hover:text-pine">{f.name}</Link>
                          <p className="truncate text-sm text-ink-soft">{f.designation}, {f.startup.name}. {f.match.reasons[0]}</p>
                        </div>
                        <span className="font-display text-xl font-semibold tabular-nums text-pine">{f.match.score}%</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <EmptyState
                    title={data.profile_complete ? "No strong matches yet" : "Complete your profile first"}
                    action={<Link to={data.profile_complete ? "/discover" : "/profile"} className="btn-quiet">{data.profile_complete ? "Browse founders" : "Go to My Profile"}</Link>}
                  >
                    Matches are scored from your skills, domains and locations, with a breakdown you can inspect.
                  </EmptyState>
                )}
              </Section>
            </div>
            <div className="space-y-6 lg:col-span-2">
              <Section title="Founders by domain"><DomainChart rows={data.founders_by_domain} /></Section>
              <Section title="Upcoming follow-ups">
                {data.upcoming_follow_ups.length === 0 ? <EmptyState title="No follow-ups scheduled">Set a reminder date on any outreach record.</EmptyState> : (
                  <ul className="divide-y divide-line">
                    {data.upcoming_follow_ups.map((f) => (
                      <li key={f.outreach_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm">
                        <Link to={`/tracker/${f.outreach_id}`} className="font-medium hover:text-pine">{f.founder_name}</Link>
                        <FollowUpChip date={f.date} state={f.state} />
                      </li>
                    ))}
                  </ul>
                )}
              </Section>
              <Section title="Recent activity"><ActivityList items={data.recent_activity} /></Section>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
