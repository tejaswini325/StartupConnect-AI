import { timeAgo } from "../utils/format";
import type { ActivityItem } from "../types";
import EmptyState from "./EmptyState";

export default function ActivityList({ items }: { items: ActivityItem[] }) {
  if (items.length === 0) return <EmptyState title="Nothing yet">Saved drafts and status changes appear here.</EmptyState>;
  return (
    <ul className="divide-y divide-line">
      {items.map((a, i) => (
        <li key={i} className="flex items-baseline justify-between gap-4 py-2.5 text-sm">
          <span>{a.text}</span>
          <time className="shrink-0 text-xs text-ink-faint" dateTime={a.at}>{timeAgo(a.at)}</time>
        </li>
      ))}
    </ul>
  );
}
