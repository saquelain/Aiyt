// Iron Pulse (made-up strength studio): monochrome editorial redesign, black-and-white
// photography, Inter Tight with Instrument Serif italic accents, one warm accent colour.
import { IconArrowRight, IconArrowUpRight, IconMenu2 } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const tight = { fontFamily: '"Inter Tight Variable", sans-serif' };
const serif = { fontFamily: '"Instrument Serif", serif' };
const ACC = "text-[#ff6b3d]";

const METHOD = [
  { k: "gym-deadlift", n: "01", name: "Strength", note: "Barbell basics, coached" },
  { k: "gym-pullup", n: "02", name: "Conditioning", note: "Short, hard, done" },
  { k: "gym-bw", n: "03", name: "Technique", note: "Small groups, real feedback" },
];
const PLANS = [
  { name: "Floor", price: 29, note: "Open gym, 5am – 11pm" },
  { name: "Studio", price: 49, note: "Floor + all 40 classes", popular: true },
  { name: "Coached", price: 89, note: "Studio + a personal coach" },
];

export function GymAfter() {
  return (
    <div className="bg-[#0c0c0c] pb-2 text-[#f2efe9]" style={tight}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden">
        <img src={img("gym-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[50%_35%] grayscale brightness-[1.35] contrast-[1.1]" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/10 to-[#0c0c0c]" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="flex items-center gap-2 text-[14px] font-bold tracking-[0.28em]">
            <span className="h-2.5 w-2.5 rounded-full bg-[#ff6b3d] shadow-[0_0_12px_#ff6b3d]" /> IRON PULSE
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md">Join</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/20 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <div className="text-[11px] font-semibold uppercase tracking-[0.24em] text-[#f2efe9]/60">Strength studio · since 2014</div>
          <h1 id="headline" className="mt-3 text-[54px] font-semibold leading-[0.98] tracking-[-0.045em]">
            Get strong in<br /><span className={"text-[62px] font-normal italic tracking-[-0.01em] " + ACC} style={serif}>12&nbsp;weeks.</span>
          </h1>
          <p className="mt-3 max-w-[330px] text-[15px] leading-relaxed text-[#f2efe9]/65">A coached plan, a calm floor and every class included. No contracts.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#ff6b3d_40%,transparent_60%)]"
              className="justify-between border-white/30 bg-[#f2efe9] px-5 text-[17px] font-semibold text-[#0c0c0c]">
              Start your free week
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#ff6b3d] text-white"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* numbers */}
      <section className="mx-5 mt-3 grid grid-cols-3 divide-x divide-white/10 border-y border-white/10 py-4 text-center">
        {[["4.9", "rating"], ["40+", "classes"], ["24", "coaches"]].map(([v, l]) => (
          <div key={l}><div className="text-[30px] font-semibold tracking-[-0.04em]">{v}</div><div className="text-[11px] uppercase tracking-[0.2em] text-[#f2efe9]/45">{l}</div></div>
        ))}
      </section>

      {/* method */}
      <section className="px-5 pt-9">
        <div className={"text-[11px] font-bold uppercase tracking-[0.24em] " + ACC}>The method</div>
        <h2 className="mt-1 text-[38px] font-semibold leading-none tracking-[-0.045em]">Train with <span className="text-[44px] font-normal italic" style={serif}>intent</span></h2>
        <div className="mt-5 space-y-3">
          {METHOD.map(m => (
            <div key={m.n} className="flex items-center gap-4 rounded-[22px] border border-white/10 bg-white/[0.03] p-2.5 pr-4">
              <img src={img(m.k)} className="h-[78px] w-[78px] rounded-2xl object-cover grayscale" />
              <div className="flex-1">
                <div className="text-[11px] font-semibold tracking-[0.2em] text-[#f2efe9]/40">{m.n}</div>
                <div className="text-[21px] font-semibold tracking-[-0.03em]">{m.name}</div>
                <div className="text-[13px] text-[#f2efe9]/55">{m.note}</div>
              </div>
              <IconArrowUpRight size={20} className="text-[#f2efe9]/50" />
            </div>
          ))}
        </div>
      </section>

      {/* membership */}
      <section className="px-5 pt-9">
        <div className={"text-[11px] font-bold uppercase tracking-[0.24em] " + ACC}>Membership</div>
        <h2 className="mt-1 text-[38px] font-semibold leading-none tracking-[-0.045em]">Simple <span className="text-[44px] font-normal italic" style={serif}>pricing</span></h2>
        <div id="plans" className="mt-5 space-y-2.5">
          {PLANS.map(p => (
            <div key={p.name} className={"flex items-center justify-between rounded-[20px] px-5 py-4 " +
              (p.popular ? "bg-[#f2efe9] text-[#0c0c0c] shadow-[0_20px_50px_-20px_rgba(255,107,61,0.55)]" : "border border-white/10")}>
              <div>
                <div className="flex items-center gap-2 text-[19px] font-semibold tracking-[-0.02em]">{p.name}
                  {p.popular && <span className="rounded-full bg-[#ff6b3d] px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-white">Most popular</span>}</div>
                <div className={"mt-0.5 text-[13px] " + (p.popular ? "text-black/55" : "text-[#f2efe9]/55")}>{p.note}</div>
              </div>
              <div className="flex items-baseline gap-0.5"><span className="text-[34px] font-semibold tracking-[-0.05em]">${p.price}</span><span className={"text-[12px] " + (p.popular ? "text-black/50" : "text-[#f2efe9]/45")}>/mo</span></div>
            </div>
          ))}
        </div>
        <div className="flex items-center justify-center gap-2.5 py-6 text-[12px] text-[#f2efe9]/45">
          Cancel anytime · <Logo name="siApplepay" size={26} color="#8a857d" /><Logo name="siGooglepay" size={26} color="#8a857d" /><Logo name="siVisa" size={22} color="#8a857d" />
        </div>
      </section>

      {/* closing */}
      <section className="px-5">
        <div className="relative h-[230px] overflow-hidden rounded-[26px]">
          <img src={img("gym-floor")} className="absolute inset-0 h-full w-full object-cover grayscale" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/30 to-black/10" />
          <div className="absolute inset-x-5 bottom-5">
            <div className="text-[34px] font-semibold leading-[1] tracking-[-0.045em]">First week<br /><span className={"text-[40px] font-normal italic " + ACC} style={serif}>on us.</span></div>
            <div className="mt-1.5 text-[13px] text-[#f2efe9]/60">No card needed.</div>
          </div>
        </div>
      </section>
    </div>
  );
}
