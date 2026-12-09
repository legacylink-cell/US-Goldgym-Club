import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUpRight, CalendarClock } from "lucide-react";

const AGE_GROUPS = [
  {
    key: "tots",
    label: "Walking – 3",
    programs: [{ name: "Preschool", note: "Tots & Young 3 classes", to: "/preschool" }],
  },
  {
    key: "preschool",
    label: "3 – 5",
    programs: [
      { name: "Preschool", note: "Gym I, II & III", to: "/preschool" },
      { name: "Boys Sport", note: "Boys ages 4 – 5", to: "/preschool" },
    ],
  },
  {
    key: "six-up",
    label: "6 & up",
    programs: [
      { name: "Recreational", note: "Beginner to Advanced", to: "/recreational" },
      { name: "Cheer Tumble", note: "All skill levels", to: "/cheer" },
      { name: "Competitive Team", note: "By evaluation", to: "/competitive" },
    ],
  },
];

export const ProgramFinder = () => {
  const [group, setGroup] = useState(AGE_GROUPS[0]);
  return (
    <div className="border border-white/15 bg-ink/70 backdrop-blur-xl p-5 md:p-6 w-full" data-testid="program-finder">
      <div className="text-pinklt text-xs uppercase tracking-[0.2em] font-bold">Find a class</div>
      <div className="font-display text-2xl md:text-3xl uppercase text-white leading-none mt-2">How old is your athlete?</div>
      <div className="grid grid-cols-3 gap-2 mt-4" role="tablist">
        {AGE_GROUPS.map((g) => (
          <button
            key={g.key}
            role="tab"
            aria-selected={group.key === g.key}
            onClick={() => setGroup(g)}
            className={`py-3 px-1 text-[11px] sm:text-sm whitespace-nowrap uppercase font-bold tracking-wide transition-colors ${
              group.key === g.key ? "bg-lime text-ink" : "border border-white/20 text-white/75 hover:border-lime hover:text-white"
            }`}
            data-testid={`finder-age-${g.key}`}
          >
            {g.label}
          </button>
        ))}
      </div>
      <AnimatePresence mode="wait">
        <motion.div
          key={group.key}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.2 }}
          className="mt-4 space-y-2"
          data-testid="finder-results"
        >
          {group.programs.map((p) => (
            <Link
              key={p.name}
              to={p.to}
              className="group flex items-center justify-between gap-3 border-l-2 border-lime bg-white/[0.05] hover:bg-white/[0.1] px-4 py-3 transition-colors"
              data-testid={`finder-program-${p.name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`}
            >
              <span>
                <span className="block text-white font-bold">{p.name}</span>
                <span className="block text-white/50 text-xs uppercase tracking-wide font-bold mt-0.5">{p.note}</span>
              </span>
              <ArrowUpRight className="w-5 h-5 text-lime shrink-0 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
            </Link>
          ))}
        </motion.div>
      </AnimatePresence>
      <Link
        to="/class-schedule"
        className="mt-4 inline-flex items-center gap-2 text-lime text-xs uppercase tracking-wide font-bold hover:text-white transition-colors"
        data-testid="finder-schedule-link"
      >
        <CalendarClock className="w-4 h-4" /> See class days &amp; times
      </Link>
    </div>
  );
};

export default ProgramFinder;
