import { Link } from "react-router-dom";
import { CalendarDays, ArrowUpRight } from "lucide-react";
import { PageHero } from "@/components/common/PageHero";
import { ClassSchedule } from "@/components/common/ClassSchedule";
import { IMG } from "@/data/site";

const ClassSchedulePage = () => (
  <div data-testid="class-schedule-page">
    <PageHero
      overline="Weekly classes"
      title={<>Class Schedule<span className="text-lime">.</span></>}
      subtitle="Every weekly class by day and time - filter by program to find the right fit, then call us to book a free trial."
      image={IMG.facilityFloor}
      height="min-h-[45vh]"
    />
    <section className="bg-ink py-12 md:py-20">
      <div className="max-w-[1400px] mx-auto px-5 md:px-8">
        <ClassSchedule />
        <Link
          to="/calendar"
          className="mt-12 inline-flex items-center gap-2 text-lime uppercase tracking-wide font-bold text-sm hover:text-white transition-colors"
          data-testid="schedule-to-calendar"
        >
          <CalendarDays className="w-4 h-4" /> Looking for clinics, camps or closures? See the event calendar
          <ArrowUpRight className="w-4 h-4" />
        </Link>
      </div>
    </section>
  </div>
);

export default ClassSchedulePage;
