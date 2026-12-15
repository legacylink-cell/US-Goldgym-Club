import { Link } from "react-router-dom";
import { PricingDiscounts } from "@/components/common/PricingDiscounts";
import { PageHero } from "@/components/common/PageHero";
import { Reveal, SectionHeading } from "@/components/common/Reveal";
import { MagneticButton } from "@/components/common/MagneticButton";
import { IMG, CHEER_TRACKS } from "@/data/site";
import { Check, ArrowUpRight, CalendarClock } from "lucide-react";

const Cheer = () => {
  const track = CHEER_TRACKS[0];
  return (
  <div data-testid="cheer-page">
    <PageHero
      overline="All skill levels"
      title={<>Cheer Tumble<span className="text-lime">.</span></>}
      subtitle="From your first cartwheel to your first full - tumbling classes for school, competitive or just-for-fun cheerleaders."
      image={IMG.cheerJump}
    />

    <section className="bg-ink py-20 md:py-28">
      <div className="max-w-[1400px] mx-auto px-5 md:px-8">
        <SectionHeading overline="Cheer tumble classes" title="Build your tumbling" className="mb-12" />
        <div className="grid lg:grid-cols-[1.4fr_1fr] gap-6">
          <Reveal>
            <div className="relative overflow-hidden border border-white/15 group h-full flex flex-col" data-testid="cheer-track-0">
              <div className="h-64 overflow-hidden relative">
                <img loading="lazy" decoding="async" src={IMG[track.img]} alt={track.name} className="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105" />
                <div className="absolute inset-0 bg-gradient-to-t from-ink to-transparent" />
                <div className="absolute bottom-4 left-5">
                  <div className="text-coral text-xs uppercase tracking-[0.2em] font-bold">{track.tag}</div>
                  <div className="font-display text-4xl uppercase text-white leading-none">{track.name}</div>
                </div>
              </div>
              <div className="p-7 flex-1 flex flex-col">
                <p className="text-white/70 mb-5">{track.blurb}</p>
                <ul className="space-y-3 flex-1">
                  {track.points.map((p) => (
                    <li key={p} className="flex items-start gap-3 text-white/75">
                      <Check className="w-5 h-5 text-lime shrink-0 mt-0.5" /> {p}
                    </li>
                  ))}
                </ul>
                <div className="mt-7">
                  <Link
                    to="/contact?topic=Class%20Enrollment&program=Cheer%20Tumble%20Classes"
                    className="inline-flex bg-lime text-ink font-display uppercase px-6 py-3 hover:bg-white transition-colors items-center gap-2"
                    data-testid="cheer-request-pricing"
                  >
                    Request Pricing <ArrowUpRight className="w-5 h-5" />
                  </Link>
                </div>
              </div>
            </div>
          </Reveal>
          <Reveal delay={0.1}>
            <div className="border border-white/15 bg-white/[0.03] p-7 md:p-9 h-full flex flex-col justify-between gap-8" data-testid="cheer-schedule-card">
              <div>
                <CalendarClock className="w-8 h-8 text-coral" />
                <h3 className="font-display text-4xl uppercase text-white leading-none mt-5">Class times</h3>
                <p className="text-white/60 mt-4">
                  Cheer Tumble runs Monday through Thursday, including evening classes for 4th-8th and 6th-12th grade. 55 minutes, $90 / month.
                </p>
              </div>
              <MagneticButton as="link" to="/class-schedule" variant="coral" className="px-6 py-3 text-base self-start" data-testid="cheer-view-schedule">
                View Class Schedule <ArrowUpRight className="w-5 h-5" />
              </MagneticButton>
            </div>
          </Reveal>
        </div>

        <PricingDiscounts program="Cheer Tumble Classes" note="Tumble athletes often train twice a week, and cheer siblings are common around here - both earn a discount." />
      </div>
    </section>
  </div>
  );
};

export default Cheer;
