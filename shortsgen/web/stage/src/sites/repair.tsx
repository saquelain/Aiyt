// QuickFix (made-up phone repair shop): dark, techy redesign with real photography.
import { IconBattery3, IconCircleCheckFilled, IconDeviceMobile, IconDroplet, IconPhoneCall, IconPlug, IconShieldCheck, IconStarFilled, IconTool, IconBolt, IconCpu } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { StarsBackground } from "@/components/ui/stars-background";
import { ShootingStars } from "@/components/ui/shooting-stars";
import { Meteors } from "@/components/ui/meteors";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const grotesk = { fontFamily: '"Space Grotesk Variable", sans-serif' };

const SERVICES = [
  { icon: IconDeviceMobile, name: "Screen repair", time: "30 min", price: "$59" },
  { icon: IconBattery3, name: "Battery swap", time: "20 min", price: "$39" },
  { icon: IconPlug, name: "Charging port", time: "40 min", price: "$45" },
  { icon: IconDroplet, name: "Water damage", time: "Same day", price: "$69" },
];
const STEPS = [["Diagnosed", true], ["New screen fitted", true], ["Quality check", false]] as const;

export function RepairAfter() {
  return (
    <div className="bg-[#05070f] pb-2 text-white" style={grotesk}>
      {/* hero */}
      <section className="relative overflow-hidden pb-6">
        <StarsBackground starDensity={0.0004} />
        <ShootingStars starColor="#7dd3fc" trailColor="#2563eb" minDelay={900} maxDelay={2200} />
        <div className="absolute -top-24 left-1/2 h-72 w-[520px] -translate-x-1/2 rounded-full bg-blue-600/30 blur-[100px]" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="flex items-center gap-2 text-[21px] font-bold tracking-tight">
            <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-sky-400 to-blue-600"><IconTool size={18} /></span>
            QuickFix
          </div>
          <span className="flex items-center gap-1 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-[12px] font-semibold backdrop-blur"><IconStarFilled size={12} className="text-amber-300" /> 4.8 · 900 reviews</span>
        </nav>
        <div className="relative px-5 pt-7">
          <span className="inline-flex items-center gap-2 rounded-full border border-sky-400/30 bg-sky-400/10 px-3 py-1 text-[12px] font-semibold text-sky-300">
            <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]" /> Open now · walk-ins welcome
          </span>
          <h1 id="headline" className="mt-4 text-[50px] font-bold leading-[1.0] tracking-[-0.035em]">
            Cracked screen?<br />Fixed in <span className="bg-gradient-to-r from-sky-300 via-blue-400 to-indigo-400 bg-clip-text text-transparent">30&nbsp;min.</span>
          </h1>
          <p className="mt-3 text-[15px] leading-relaxed text-slate-400">Phones, tablets and laptops. Original parts, 6‑month warranty.</p>
          <div id="call" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#7dd3fc_40%,transparent_60%)]"
              className="gap-2 border-sky-300/30 bg-gradient-to-r from-sky-500 to-blue-600 text-[18px] font-bold text-white">
              <IconPhoneCall size={20} /> Call 555-0142
            </MovingButton>
          </div>
        </div>
      </section>

      {/* live repair card */}
      <section className="px-5">
        <div className="relative h-[300px] overflow-hidden rounded-[28px] border border-white/10">
          <img src={img("repair-hero")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#05070f] via-[#05070f]/30 to-transparent" />
          <div className="absolute inset-x-3 bottom-3 rounded-2xl border border-white/15 bg-white/10 p-4 backdrop-blur-xl">
            <div className="flex items-center justify-between text-[13px]">
              <span className="font-bold">Live repair status</span><span className="font-semibold text-sky-300">18 min left</span>
            </div>
            <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-white/15"><div className="h-full w-[72%] rounded-full bg-gradient-to-r from-sky-400 to-blue-500" /></div>
            <div className="mt-3 flex justify-between text-[11px] text-slate-300">
              {STEPS.map(([s, done]) => (
                <span key={s} className="flex items-center gap-1">{done ? <IconCircleCheckFilled size={14} className="text-emerald-400" /> : <span className="h-3 w-3 rounded-full border-2 border-sky-300" />}{s}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* trust row */}
      <section className="grid grid-cols-3 gap-2 px-5 pt-4 text-[12px] font-semibold text-slate-300">
        {[[IconShieldCheck, "6-mo warranty"], [IconCpu, "Original parts"], [IconBolt, "Walk-ins OK"]].map(([I, l]: any) => (
          <span key={l} className="flex items-center justify-center gap-1.5 rounded-xl border border-white/10 bg-white/[0.04] py-3"><I size={15} className="text-sky-400" />{l}</span>
        ))}
      </section>

      {/* prices */}
      <section className="px-5 pt-8">
        <h2 className="text-[28px] font-bold tracking-tight">Repairs <span className="text-slate-500">&amp; prices</span></h2>
        <div id="services" className="mt-3 divide-y divide-white/10 overflow-hidden rounded-[22px] border border-white/10 bg-white/[0.03]">
          {SERVICES.map(({ icon: I, name, time, price }) => (
            <div key={name} className="flex items-center gap-3 px-4 py-3.5">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-sky-400/20 to-blue-600/20 text-sky-300 ring-1 ring-sky-400/20"><I size={22} /></div>
              <div className="flex-1"><div className="text-[16px] font-semibold">{name}</div><div className="text-[12px] text-slate-400">{time}</div></div>
              <div className="text-right"><div className="text-[10px] uppercase tracking-wider text-slate-500">from</div><div className="text-[20px] font-bold">{price}</div></div>
            </div>
          ))}
        </div>
      </section>

      {/* guarantee */}
      <section className="px-5 pt-6">
        <div className="relative h-[170px] overflow-hidden rounded-[22px] border border-white/10">
          <img src={img("repair-pair")} className="absolute inset-0 h-full w-full object-cover object-right opacity-80" />
          <div className="absolute inset-0 bg-gradient-to-r from-[#05070f] via-[#05070f]/80 to-transparent" />
          <Meteors number={12} />
          <div className="absolute inset-y-0 left-5 flex flex-col justify-center">
            <div className="text-[28px] font-bold leading-tight tracking-tight">No fix,<br /><span className="text-sky-300">no fee.</span></div>
            <div className="mt-1 text-[13px] text-slate-400">Can't repair it? You don't pay.</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-center gap-2.5 py-6 text-[12px] text-slate-500">
        Mon–Sat 9am–7pm · <Logo name="siWhatsapp" size={16} color="#64748b" /><Logo name="siVisa" size={22} color="#64748b" /><Logo name="siMastercard" size={20} color="#64748b" /><Logo name="siPaypal" size={16} color="#64748b" />
      </footer>
    </div>
  );
}
