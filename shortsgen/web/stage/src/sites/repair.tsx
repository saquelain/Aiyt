// QuickFix (made-up phone repair shop): calm, light, technical redesign. Geist + Geist Mono,
// warm paper background, one cobalt accent, real repair photography.
import { IconArrowUpRight, IconCircleCheckFilled, IconPhoneCall, IconStarFilled, IconTool } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const geist = { fontFamily: '"Geist Variable", sans-serif' };
const mono = { fontFamily: '"Geist Mono Variable", monospace' };

const SERVICES = [
  { k: "repair-hero", name: "Screen", time: "30 min", price: "$59" },
  { k: "repair-wood", name: "Battery", time: "20 min", price: "$39" },
  { k: "repair-tablet", name: "Tablet glass", time: "1 hr", price: "$79" },
  { k: "repair-laptop", name: "Laptop", time: "Same day", price: "$99" },
];
const STEPS = [["Diagnosed", true], ["New screen", true], ["Final check", false]] as const;

export function RepairAfter() {
  return (
    <div className="light bg-[#f3f2ee] pb-2 text-[#111214]" style={geist}>
      <nav className="flex items-center justify-between px-5 pt-5">
        <div className="flex items-center gap-2 text-[19px] font-semibold tracking-[-0.03em]">
          <span className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-[#111214] text-white"><IconTool size={17} /></span>
          QuickFix
        </div>
        <span className="flex items-center gap-1.5 rounded-full border border-black/10 bg-white px-3 py-1.5 text-[12px] font-medium" style={mono}>
          <IconStarFilled size={12} className="text-[#2b59ff]" /> 4.8 (900)
        </span>
      </nav>

      {/* hero */}
      <section className="px-5 pt-8">
        <div className="flex items-center gap-2 text-[11px] font-medium uppercase tracking-[0.14em] text-[#6b6b6b]" style={mono}>
          <span className="h-2 w-2 rounded-full bg-emerald-500 shadow-[0_0_10px_#10b981]" /> Open now · walk-ins welcome
        </div>
        <h1 id="headline" className="mt-4 text-[52px] font-semibold leading-[0.98] tracking-[-0.055em]">
          Cracked screen?<br />Fixed in <span className="text-[#2b59ff]">30&nbsp;min.</span>
        </h1>
        <p className="mt-4 max-w-[340px] text-[15px] leading-relaxed text-[#6b6b6b]">Phones, tablets and laptops. Original parts and a six-month warranty on every repair.</p>
        <div id="call" className="mt-6">
          <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
            borderClassName="bg-[radial-gradient(#2b59ff_40%,transparent_60%)]"
            className="justify-between border-black/10 bg-[#111214] px-5 text-[17px] font-semibold text-white">
            Call 555-0142
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#2b59ff]"><IconPhoneCall size={18} /></span>
          </MovingButton>
        </div>
        <div className="mt-3 flex items-center justify-center gap-1.5 text-[13px] text-[#6b6b6b]">or message us on <Logo name="siWhatsapp" size={15} color="#25D366" /> WhatsApp</div>
      </section>

      {/* photo + live status */}
      <section className="px-5 pt-7">
        <div className="relative h-[310px] overflow-hidden rounded-[28px]">
          <img src={img("repair-bench")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/50 via-transparent to-transparent" />
          <div className="absolute inset-x-3 bottom-3 rounded-[20px] border border-white/40 bg-white/75 p-4 backdrop-blur-xl">
            <div className="flex items-center justify-between text-[13px]">
              <span className="font-semibold">Live repair status</span><span className="font-medium text-[#2b59ff]" style={mono}>18 min left</span>
            </div>
            <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-black/10"><div className="h-full w-[72%] rounded-full bg-[#2b59ff]" /></div>
            <div className="mt-3 flex justify-between text-[11px] text-[#444]">
              {STEPS.map(([s, done]) => (
                <span key={s} className="flex items-center gap-1">{done ? <IconCircleCheckFilled size={14} className="text-[#2b59ff]" /> : <span className="h-3 w-3 rounded-full border-2 border-[#2b59ff]" />}{s}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* numbers */}
      <section className="mx-5 mt-6 grid grid-cols-3 divide-x divide-black/10 rounded-[20px] border border-black/10 bg-white py-4 text-center">
        {[["6 mo", "warranty"], ["30 min", "average fix"], ["900+", "reviews"]].map(([v, l]) => (
          <div key={l}><div className="text-[22px] font-semibold tracking-[-0.04em]">{v}</div><div className="text-[10px] uppercase tracking-[0.14em] text-[#6b6b6b]" style={mono}>{l}</div></div>
        ))}
      </section>

      {/* prices */}
      <section className="px-5 pt-9">
        <div className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#2b59ff]" style={mono}>Repairs &amp; prices</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[34px] font-semibold leading-none tracking-[-0.05em]">No surprises.</h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] font-medium text-[#6b6b6b]">All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="services" className="mt-5 grid grid-cols-2 gap-3">
          {SERVICES.map(s => (
            <div key={s.name} className="overflow-hidden rounded-[22px] border border-black/[0.06] bg-white shadow-[0_10px_30px_-18px_rgba(0,0,0,0.35)]">
              <img src={img(s.k)} className="h-[112px] w-full object-cover" />
              <div className="p-3.5">
                <div className="text-[16px] font-semibold tracking-[-0.02em]">{s.name}</div>
                <div className="mt-1 flex items-baseline justify-between">
                  <span className="text-[11px] text-[#6b6b6b]" style={mono}>{s.time}</span>
                  <span className="text-[18px] font-semibold tracking-[-0.03em]"><span className="text-[11px] font-normal text-[#6b6b6b]">from </span>{s.price}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* guarantee */}
      <section className="px-5 pt-7">
        <div className="relative h-[180px] overflow-hidden rounded-[26px] bg-[#111214]">
          <img src={img("repair-board")} className="absolute inset-y-0 right-0 h-full w-[60%] object-cover opacity-70" />
          <div className="absolute inset-0 bg-gradient-to-r from-[#111214] via-[#111214]/85 to-transparent" />
          <div className="absolute inset-y-0 left-5 flex flex-col justify-center text-white">
            <div className="text-[32px] font-semibold leading-[1] tracking-[-0.05em]">No fix,<br /><span className="text-[#7c9bff]">no fee.</span></div>
            <div className="mt-2 text-[13px] text-white/60">Can't repair it? You don't pay.</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[12px] text-[#6b6b6b]" style={mono}>
        <span>Mon–Sat · 9am–7pm</span>
        <span className="flex items-center gap-2.5"><Logo name="siVisa" size={22} color="#8a8a8a" /><Logo name="siMastercard" size={20} color="#8a8a8a" /><Logo name="siApplepay" size={28} color="#8a8a8a" /></span>
      </footer>
    </div>
  );
}
