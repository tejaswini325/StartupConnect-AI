import { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { ShieldCheck, Bookmark, Compass, LayoutDashboard, Mail, Menu, Send, Settings, UserRound, X } from "lucide-react";

const NAV = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/profile", label: "My Profile", icon: UserRound },
  { to: "/discover", label: "Discover Founders", icon: Compass },
  { to: "/saved", label: "Saved Founders", icon: Bookmark },
  { to: "/studio", label: "Email Studio", icon: Mail },
  { to: "/tracker", label: "Outreach Tracker", icon: Send },
  { to: "/settings", label: "Settings", icon: Settings },
];

function NavList({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <nav aria-label="Main" className="flex flex-col gap-0.5">
      {NAV.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
          onClick={onNavigate}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded px-3 py-2 text-sm ${
              isActive ? "bg-pine-tint font-medium text-pine shadow-[inset_3px_0_0_#1E4D40]" : "text-ink-soft hover:bg-canvas hover:text-ink"
            }`
          }
        >
          <Icon size={17} aria-hidden />
          {label}
        </NavLink>
      ))}
    </nav>
  );
}

function Brand() {
  return (
    <div className="flex items-center gap-2.5 px-3">
      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-pine font-display text-lg font-semibold text-white" aria-hidden>S</span>
      <div>
        <div className="font-display text-lg font-semibold leading-none text-pine">StartupConnect</div>
        <div className="mt-1 text-xs text-ink-faint">Cold email, done honestly</div>
      </div>
    </div>
  );
}

export default function AppLayout() {
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
      <aside className="sticky top-0 hidden h-screen flex-col gap-8 border-r border-line bg-surface px-3 py-6 lg:flex">
        <Brand />
        <NavList />
        <div className="mt-auto flex gap-2 rounded-lg bg-pine-tint px-3 py-3 text-xs leading-relaxed text-pine">
          <ShieldCheck size={16} className="mt-0.5 shrink-0" aria-hidden />
          <p>Demo mode: emails go to your own address or are simulated. Nothing reaches a real founder.</p>
        </div>
      </aside>

      <header className="flex items-center justify-between border-b border-line bg-surface px-4 py-3 lg:hidden">
        <Brand />
        <button className="btn-quiet !p-2" aria-label={open ? "Close menu" : "Open menu"} aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? <X size={18} /> : <Menu size={18} />}
        </button>
      </header>
      {open && (
        <div className="border-b border-line bg-surface p-3 lg:hidden">
          <NavList onNavigate={() => setOpen(false)} />
        </div>
      )}

      <main className="min-w-0 bg-[linear-gradient(180deg,#E9F0EB_0,#F3F4F0_300px)] px-4 py-8 sm:px-8 lg:px-12 lg:py-10">
        <div className="mx-auto max-w-5xl animate-fade-up">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
