import { Link } from "react-router-dom";
import { api } from "../services/api";
import { useAsync } from "../hooks/useAsync";
import PageHeader from "../components/PageHeader";
import Section from "../components/Section";

export default function Settings() {
  const { data, error, loading } = useAsync(api.mailStatus);
  return (
    <>
      <PageHeader title="Settings" subtitle="How test emails are handled." />
      {loading && <p role="status" className="text-sm text-ink-soft">Loading…</p>}
      {error && <p role="alert" className="text-sm text-danger">{error}</p>}
      {data && (
        <div className="max-w-2xl space-y-6">
          <Section title="Test emails">
            <p className="text-sm"><span className="font-medium">Mode: </span>{data.mode === "smtp" ? "SMTP is configured. Test emails are really sent, to your own address only." : "Simulated. SMTP isn't configured, so test sends are recorded but no email leaves the server."}</p>
            <p className="mt-3 text-sm"><span className="font-medium">Test address: </span>{data.own_address || "Not set"}. {" "}
              <Link to="/profile" className="text-pine hover:underline">{data.own_address ? "Change in My Profile" : "Add it in My Profile"}</Link></p>
            <p className="mt-3 text-xs text-ink-faint">The address is the one you typed in My Profile. It isn't confirmed by a verification link. Founders are never emailed and no founder email addresses are stored. SMTP credentials live in the backend .env file only.</p>
          </Section>
        </div>
      )}
    </>
  );
}
