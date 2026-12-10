import { motion } from "motion/react";
import { IconBarbell, IconCheck, IconFlame, IconTrophy, IconUsers } from "@tabler/icons-react";
import { Spotlight } from "@/components/ui/spotlight-new";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { BackgroundGradient } from "@/components/ui/background-gradient";
import { Logo } from "../Logo";

const PLANS = [
  { name: "Basic", price: 29, note: "Gym floor, 5am – 11pm" },
  { name: "Plus", price: 49, note: "Everything + all classes", pop: true },
  { name: "Elite", price: 99, note: "Plus a personal coach" },
];

export function GymAfter() {
  return (
    <div className="min-h-[1250px] bg-slate-950 text-white">
      <nav className="relative z-[60] flex items-center justify-between px-5 py-4">
        <div className="flex items-center gap-2 text-[18px] font-black tracking-wider"><IconBarbell className="text-lime-300" /> IRON<span className="text-lime-300">PULSE</span></div>
        <span className="rounded-full border border-white/15 px-3 py-1 text-[12px] font-semibold text-slate-300">Open 5am – 11pm</span>
      </nav>
      <section className="relative overflow-hidden px-5 pb-6 pt-10">
        <Spotlight />
        <div className="absolute inset-x-0 top-0 h-40 bg-gradient-to-b from-lime-300/10 to-transparent" />
        <span className="relative inline-flex items-center gap-1.5 rounded-full border border-lime-300/30 bg-lime-300/10 px-3 py-1 text-[12px] font-bold text-lime-300"><IconFlame size={14} /> New: 12-week strength plan</span>
        <motion.h1 id="headline" initial={{ opacity: 0.4, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15, duration: 0.7, ease: "easeOut" }}
          className="relative mt-4 bg-gradient-to-br from-white to-slate-400 bg-clip-text text-[44px] font-extrabold leading-[1.04] tracking-tight text-transparent">
          Get strong in<br /><span className="bg-gradient-to-r from-lime-300 to-emerald-400 bg-clip-text text-transparent">12 weeks.</span>
        </motion.h1>
      </section>
      <div className="px-5">
        <p className="text-[15px] leading-relaxed text-slate-400">Coached plans, modern equipment and every class included. No contracts.</p>
        <div id="cta" className="mt-5 flex justify-center">
          <MovingButton as="div" borderRadius="1rem" containerClassName="h-14 w-full" borderClassName="bg-[radial-gradient(#bef264_40%,transparent_60%)]"
            className="gap-2 border-lime-300/20 bg-lime-300 text-[17px] font-bold text-slate-950"><IconFlame size={20} /> Start your free week</MovingButton>
        </div>
        <div className="mt-5 grid grid-cols-3 gap-2 text-center text-[12px] text-slate-400">
          {[[IconTrophy, "4.9", "rating"], [IconUsers, "40+", "classes"], [IconFlame, "24", "coaches"]].map(([I, a, b]: any) => (
            <div key={b} className="rounded-2xl border border-white/10 bg-white/[0.03] py-3"><I size={18} className="mx-auto mb-1 text-lime-300" /><b className="block text-[18px] text-white">{a}</b>{b}</div>
          ))}
        </div>
        <h3 className="pb-3 pt-7 text-[22px] font-bold tracking-tight">Simple pricing</h3>
        <div id="plans" className="space-y-3">
          {PLANS.map(p => {
            const card = (
              <div className={"flex items-center justify-between rounded-[20px] p-5 " + (p.pop ? "bg-slate-950" : "border border-white/10 bg-white/[0.03]")}>
                <div><div className="flex items-center gap-2 text-[17px] font-bold">{p.name}{p.pop && <span className="rounded-full bg-lime-300 px-2 py-0.5 text-[10px] font-black text-slate-950">POPULAR</span>}</div>
                  <div className="mt-1 flex items-center gap-1 text-[13px] text-slate-400"><IconCheck size={14} className="text-lime-300" />{p.note}</div></div>
                <div className="text-[26px] font-extrabold">${p.price}<span className="text-[13px] font-medium text-slate-400">/mo</span></div>
              </div>);
            return p.pop ? <BackgroundGradient key={p.name} containerClassName="rounded-[22px]" className="rounded-[20px]">{card}</BackgroundGradient> : <div key={p.name}>{card}</div>;
          })}
        </div>
        <div className="flex items-center justify-center gap-3 py-7 text-[13px] text-slate-500">
          Cancel anytime · pay with <Logo name="siApplepay" size={24} color="#cbd5e1" /><Logo name="siGooglepay" size={26} color="#cbd5e1" />
        </div>
      </div>
    </div>
  );
}
