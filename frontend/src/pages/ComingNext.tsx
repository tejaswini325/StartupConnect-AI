import PageHeader from "../components/PageHeader";
import EmptyState from "../components/EmptyState";

export default function ComingNext({ title, phase, blurb }: { title: string; phase: number; blurb: string }) {
  return (
    <>
      <PageHeader title={title} />
      <EmptyState title={`Not built yet (Phase ${phase})`}>{blurb}</EmptyState>
    </>
  );
}
