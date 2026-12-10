// Iron Pulse (made-up gym): cinematic dark redesign with real photography.
import { IconArrowRight, IconBarbell, IconCheck, IconFlame, IconStarFilled, IconUsers, IconTrophy } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const display = { fontFamily: '"Anton", sans-serif' };

const PROGRAMS = [
  { k: "gym-barbell", name: "Strength" },
  { k: "gym-ropes", name: "Conditioning" },
  { k: "gym-dumbbell", name: "Hypertrophy" },
];
const PLANS = [
  { name: "Basic", price: 29, note: "Gym floor, 5am – 11pm" },
  { name: "Plus", price: 49, note: "Everything + all 40 classes", popular: true },
  { name: "Elite", price: 89, note: "Plus a personal coach" },
];

export function GymAfter() {
  return (
    <div className="bg-[#080808] pb-2 text-white">
      {/* hero */}
      <section className="relative h-[540px] overflow-hidden">
        <img src={img("gym-hero")} className="absolute inset-0 h-full w-full object-cover object-[60%_20%]" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/70 via-black/20 to-[#080808]" />
        <div className="absolute -left-20 bottom-10 h-64 w-64 rounded-full bg-lime-400/25 blur-[90px]" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="flex items-center gap-2 text-[24px] tracking-wide" style={display}>
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-lime-300 text-black"><IconBarbell size={20} /></span>
            IRON<span className="text-lime-300">PULSE</span>
          </div>
          <span className="rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md">Open 5am – 11pm</span>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-lime-300/40 bg-lime-300/15 px-3 py-1 text-[12px] font-bold text-lime-300 backdrop-blur-md">
            <IconFlame size={14} /> New · 12-week strength plan
          </span>
          <h1 id="headline" className="mt-3 text-[70px] uppercase leading-[0.9]" style={display}>
            Get strong<br />in <span className="bg-gradient-to-r from-lime-300 to-emerald-400 bg-clip-text text-transparent">12 weeks</span>
          </h1>
          <p className="mt-3 max-w-[340px] text-[15px] leading-relaxed text-white/70">Coached plans, serious equipment and every class included. No contracts.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#ecfccb_40%,transparent_60%)]"
              className="justify-between border-lime-200/40 bg-lime-300 px-5 text-[17px] font-bold text-black">
              Start your free week
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-black text-lime-300"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* stats */}
      <section className="grid grid-cols-3 gap-2.5 px-5 pt-4">
        {[[IconStarFilled, "4.9", "rating"], [IconUsers, "40+", "classes"], [IconTrophy, "24", "coaches"]].map(([I, v, l]: any) => (
          <div key={l} className="rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-3.5">
            <I size={16} className="text-lime-300" />
            <div className="mt-1 text-[30px] leading-none" style={display}>{v}</div>
            <div className="mt-1 text-[11px] font-semibold uppercase tracking-wider text-white/50">{l}</div>
          </div>
        ))}
      </section>

      {/* programs */}
      <section className="pt-9">
        <h2 className="px-5 text-[34px] uppercase leading-none" style={display}>Train <span className="text-lime-300">your way</span></h2>
        <div className="mt-4 flex gap-3 overflow-hidden pl-5">
          {PROGRAMS.map(p => (
            <div key={p.k} className="relative h-[230px] w-[168px] shrink-0 overflow-hidden rounded-[22px] border border-white/10">
              <img src={img(p.k)} className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/10 to-transparent" />
              <div className="absolute inset-x-3 bottom-3 flex items-center justify-between">
                <span className="text-[20px] uppercase" style={display}>{p.name}</span>
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-lime-300 text-black"><IconArrowRight size={15} /></span>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* pricing */}
      <section className="px-5 pt-9">
        <h2 className="text-[34px] uppercase leading-none" style={display}>Simple <span className="text-lime-300">pricing</span></h2>
        <div id="plans" className="mt-4 space-y-3">
          {PLANS.map(p => {
            const body = (
              <div className={"flex items-center justify-between rounded-[20px] px-5 py-4 " + (p.popular ? "border border-lime-300/60 bg-lime-300/[0.07] shadow-[0_0_40px_-8px_rgba(190,242,100,0.55)]" : "border border-white/10 bg-white/[0.04]")}>
                <div>
                  <div className="flex items-center gap-2 text-[18px] font-bold">{p.name}
                    {p.popular && <span className="rounded-full bg-lime-300 px-2 py-0.5 text-[10px] font-extrabold uppercase text-black">Popular</span>}</div>
                  <div className="mt-0.5 flex items-center gap-1 text-[13px] text-white/60"><IconCheck size={14} className="text-lime-300" />{p.note}</div>
                </div>
                <div className="text-right"><span className="text-[34px] leading-none" style={display}>${p.price}</span><span className="text-[12px] text-white/50">/mo</span></div>
              </div>
            );
            return <div key={p.name}>{body}</div>;
          })}
        </div>
        <div className="flex items-center justify-center gap-2.5 py-6 text-[12px] text-white/50">
          Cancel anytime · pay with <Logo name="siApplepay" size={26} color="#a3a3a3" /><Logo name="siGooglepay" size={26} color="#a3a3a3" /><Logo name="siVisa" size={22} color="#a3a3a3" />
        </div>
      </section>

      {/* closing photo */}
      <section className="px-5">
        <div className="relative h-[200px] overflow-hidden rounded-[24px]">
          <img src={img("gym-rack")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-r from-black/90 to-black/20" />
          <div className="absolute inset-y-0 left-5 flex flex-col justify-center">
            <div className="text-[32px] uppercase leading-[0.95]" style={display}>First week<br /><span className="text-lime-300">on us.</span></div>
            <div className="mt-2 text-[13px] text-white/60">No card needed.</div>
          </div>
        </div>
      </section>
    </div>
  );
}
