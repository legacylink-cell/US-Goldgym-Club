import { Link } from "react-router-dom";
import { CalendarClock } from "lucide-react";

const LINKS = [
  { label: "Preschool", to: "/preschool" },
  { label: "Recreational", to: "/recreational" },
  { label: "Competitive", to: "/competitive" },
  { label: "Cheer Tumble", to: "/cheer" },
  { label: "College Recruits", to: "/college-recruits" },
];

export const QuickLinksBar = () => (
  <nav aria-label="Programs" className="flex gap-2 overflow-x-auto pb-1 -mx-5 px-5 md:mx-0 md:px-0 md:flex-wrap md:overflow-visible" data-testid="hero-quick-links">
    <Link
      to="/class-schedule"
      className="shrink-0 inline-flex items-center gap-2 bg-white text-ink px-4 py-3 text-xs uppercase tracking-wide font-bold hover:bg-lime transition-colors"
      data-testid="quick-link-class-schedule"
    >
      <CalendarClock className="w-4 h-4" /> Class Schedule
    </Link>
    {LINKS.map((l) => (
      <Link
        key={l.to}
        to={l.to}
        className="shrink-0 border border-white/25 bg-ink/40 backdrop-blur-md text-white px-4 py-3 text-xs uppercase tracking-wide font-bold hover:border-lime hover:text-lime transition-colors"
        data-testid={`quick-link-${l.to.slice(1)}`}
      >
        {l.label}
      </Link>
    ))}
  </nav>
);

export default QuickLinksBar;
