import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import EmptyState from "./EmptyState";

export default function DomainChart({ rows }: { rows: { domain: string; count: number }[] }) {
  if (rows.length === 0) {
    return <EmptyState title="No founders loaded yet">The founder directory will fill this chart by startup domain.</EmptyState>;
  }
  return (
    <div style={{ height: Math.max(160, rows.length * 34) }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={rows} layout="vertical" margin={{ left: 8, right: 16 }}>
          <XAxis type="number" allowDecimals={false} hide />
          <YAxis type="category" dataKey="domain" width={110} tickLine={false} axisLine={false} tick={{ fontSize: 12, fill: "#4A5750" }} />
          <Tooltip cursor={{ fill: "#F3F4F0" }} />
          <Bar dataKey="count" name="Founders" fill="#1E4D40" radius={[0, 4, 4, 0]} barSize={16} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
