// QuickFix (made-up phone repair shop), theme #4 "Refined elegance" (the owner's pick).
// Type: League Gothic (headlines), Fanwood Text (body + italic accents), League Spartan (labels):
// all three from The League of Moveable Type (OFL). Icons: Heroicons (MIT). Device mockups:
// devices.css (MIT). Palette: stone #e4e4de / paper #efefe9 / ink #1b1b1b / olive #595f39
// (Webflow's "Refined elegance").
import { ArrowRightIcon, ArrowUpRightIcon, Bars2Icon, CheckIcon, PhoneIcon, ShieldCheckIcon, WrenchScrewdriverIcon, BoltIcon, ClockIcon } from "@heroicons/react/24/outline";
import { CheckCircleIcon } from "@heroicons/react/24/solid";
import type { CSSProperties, ReactNode } from "react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const C = { stone: "#e4e4de", paper: "#efefe9", ink: "#1b1b1b", olive: "#595f39", sage: "#c4c5ba", light: "#d3d6b4", muted: "#5f5f57" };
const gothic: CSSProperties = { fontFamily: '"League Gothic", sans-serif', textTransform: "uppercase", fontWeight: 400 };
const serif: CSSProperties = { fontFamily: '"Fanwood Text", serif' };
const italic: CSSProperties = { fontFamily: '"Fanwood Text", serif', fontStyle: "italic", textTransform: "none" };
const spartan: CSSProperties = { fontFamily: '"League Spartan Variable", sans-serif' };
const Label = ({ children, color = C.olive }: { children: ReactNode; color?: string }) => (
  <div className="text-[11px] font-semibold uppercase tracking-[0.28em]" style={{ ...spartan, color }}>{children}</div>
);

const STEPS = [
  { icon: ClockIcon, t: "Walk in or book", d: "No appointment needed before 6pm." },
  { icon: WrenchScrewdriverIcon, t: "We fix it while you wait", d: "Most repairs take under 30 minutes." },
  { icon: ShieldCheckIcon, t: "Leave with a warranty", d: "Six months on parts and labour." },
];
const PRICES = [["Screen", "30 min", "59"], ["Battery", "20 min", "39"], ["Charging port", "40 min", "45"], ["Back glass", "1 hr", "69"], ["Water damage", "same day", "69"]];

// a real device mockup (devices.css), scaled down
function Phone({ scale, children, style }: { scale: number; children: ReactNode; style?: CSSProperties }) {
  return (
    <div style={{ width: 428 * scale, height: 868 * scale, ...style }}>
      <div className="device device-iphone-14-pro device-spacegray" style={{ transform: `scale(${scale})`, transformOrigin: "top left" }}>
        <div className="device-frame"><div className="device-screen overflow-hidden">{children}</div></div>
        <div className="device-stripe" /><div className="device-header" /><div className="device-sensors" />
        <div className="device-btns" /><div className="device-power" /><div className="device-home" />
      </div>
    </div>
  );
}

// the shop's live-tracking app, shown inside the phone mockups (390 x 830 screen)
// devices.css sets display:block on everything inside .device, so flex rows need it inline
const FLEX: CSSProperties = { display: "flex" };
function TrackerScreen() {
  const rows = [["Diagnosed", "10:02", true], ["Old screen removed", "10:09", true], ["New screen fitted", "10:21", true], ["Final check", "~10:39", false]] as const;
  return (
    <div className="h-full w-full px-7 pt-16" style={{ background: C.paper, color: C.ink, ...serif }}>
      <div className="items-center justify-between" style={FLEX}><span className="text-[34px]" style={gothic}>QuickFix</span><span className="text-[15px] font-semibold uppercase tracking-[0.2em]" style={{ ...spartan, color: C.olive }}>Live</span></div>
      <div className="mt-8 text-[15px] font-semibold uppercase tracking-[0.24em]" style={{ ...spartan, color: C.muted }}>Repair N°2841</div>
      <div className="mt-2 text-[88px] leading-[0.9]" style={gothic}>18 min</div>
      <div className="text-[30px]" style={italic}>until it's ready.</div>
      <div className="mt-7 h-3 overflow-hidden rounded-full" style={{ background: C.sage }}><div className="h-full w-[72%] rounded-full" style={{ background: C.olive }} /></div>
      <div className="mt-8 space-y-6">
        {rows.map(([s, time, done]) => (
          <div key={s} className="items-center gap-4 text-[26px]" style={FLEX}>
            {done ? <CheckCircleIcon className="h-9 w-9" style={{ color: C.olive }} /> : <span className="h-9 w-9 shrink-0 rounded-full border-[3px]" style={{ borderColor: C.olive }} />}
            <span className="flex-1">{s}</span><span className="text-[20px]" style={{ ...spartan, color: C.muted }}>{time}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
function ReadyScreen() {
  return (
    <div className="relative h-full w-full">
      <div className="absolute inset-0" style={{ background: `linear-gradient(160deg, #2a2d1c, ${C.olive} 55%, #8a8f62)` }} />
      <div className="absolute inset-x-0 top-24 text-center" style={{ color: C.stone }}>
        <div className="text-[30px]" style={italic}>Thursday</div>
        <div className="text-[150px] leading-[0.9]" style={gothic}>10:39</div>
      </div>
      <div className="absolute left-16 right-5 top-[330px] rounded-[30px] p-6" style={{ background: "rgba(239,239,233,0.92)", color: C.ink }}>
        <div className="items-center gap-3 text-[18px] font-semibold uppercase tracking-[0.18em]" style={{ ...spartan, ...FLEX, color: C.olive }}><BoltIcon className="h-7 w-7" /> QuickFix · now</div>
        <div className="mt-3 text-[50px] leading-[0.95]" style={gothic}>Ready for pickup</div>
        <div className="mt-1 text-[26px]" style={italic}>Your phone looks brand new.</div>
      </div>
    </div>
  );
}

export function RepairAfter() {
  return (
    <div className="light pb-0" style={{ background: C.stone, color: C.ink, ...serif }}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden text-white">
        <img src={img("repair-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[50%_40%]" />
        <div className="absolute inset-0" style={{ background: `linear-gradient(to bottom, rgba(0,0,0,0.6), rgba(0,0,0,0.2) 35%, rgba(0,0,0,0.55) 62%, ${C.stone})` }} />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="flex items-baseline gap-2.5">
            <span className="text-[28px] leading-none tracking-[0.03em]" style={gothic}>QuickFix</span>
            <span className="text-[10px] font-semibold uppercase tracking-[0.26em] text-white/70" style={spartan}>Est. 2011</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/30 bg-white/10 px-4 py-1.5 text-[12px] font-semibold uppercase tracking-[0.16em] backdrop-blur-md" style={spartan}>Book</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/30 bg-white/10 backdrop-blur-md"><Bars2Icon className="h-4 w-4" /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <Label color="rgba(255,255,255,0.75)">Phone · tablet · laptop repair</Label>
          <h1 id="headline" className="mt-3 text-[66px] leading-[0.9] tracking-[0.005em]" style={gothic}>
            Cracked screen?<br />Fixed in<br /><span className="text-[54px] leading-[1.05]" style={{ ...italic, color: C.light }}>30 minutes.</span>
          </h1>
          <p className="mt-2 max-w-[330px] text-[17px] leading-snug text-white/80">Original parts, a six-month warranty, and you wait with a coffee.</p>
          <div id="call" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#d3d6b4_40%,transparent_60%)]"
              className="justify-between border-white/30 bg-[#e4e4de] px-5 text-[#1b1b1b]">
              <span className="text-[15px] font-semibold uppercase tracking-[0.16em]" style={spartan}>Call 555-0142</span>
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#1b1b1b] text-[#e4e4de]"><PhoneIcon className="h-[18px] w-[18px]" /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* service band */}
      <div className="mt-2 flex items-center justify-between px-5 py-3 text-[11px] font-semibold uppercase tracking-[0.22em]" style={{ ...spartan, background: C.ink, color: C.stone }}>
        <span>Screens</span><span style={{ color: C.light }}>✦</span><span>Batteries</span><span style={{ color: C.light }}>✦</span><span>Ports</span><span style={{ color: C.light }}>✦</span><span>Water</span>
      </div>

      {/* big numeral */}
      <section className="relative px-5 pt-8">
        <div className="flex items-end gap-4">
          <div className="text-[190px] leading-[0.78]" style={{ ...gothic, color: "transparent", WebkitTextStroke: `1.5px ${C.ink}` }}>30</div>
          <div className="pb-2">
            <div className="text-[32px] leading-[1]" style={italic}>minutes,<br />on average.</div>
            <div className="mt-2 text-[14px] leading-snug" style={{ color: C.muted }}>From the moment you hand it over.</div>
          </div>
        </div>
        <div className="mt-6 grid grid-cols-2 border-y" style={{ borderColor: "rgba(27,27,27,0.15)" }}>
          {[["6 months", "warranty on every fix"], ["4.9 / 5", "from 900 reviews"]].map(([v, l], i) => (
            <div key={v} className="py-4" style={{ borderLeft: i ? "1px solid rgba(27,27,27,0.15)" : undefined, paddingLeft: i ? 18 : 0 }}>
              <div className="text-[34px] leading-none" style={gothic}>{v}</div>
              <div className="mt-1 text-[14px]" style={{ ...italic, color: C.muted }}>{l}</div>
            </div>
          ))}
        </div>
      </section>

      {/* how it works */}
      <section className="px-5 pt-10">
        <Label>How it works</Label>
        <h2 className="mt-1 text-[46px] leading-[0.95]" style={gothic}>Three steps, <span className="text-[40px]" style={{ ...italic, color: C.olive }}>one coffee.</span></h2>
        <div className="mt-4">
          {STEPS.map(({ icon: I, t, d }, i) => (
            <div key={t} className="flex items-center gap-4 border-b py-4" style={{ borderColor: "rgba(27,27,27,0.15)" }}>
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-full" style={{ background: C.olive, color: C.stone }}><I className="h-6 w-6" /></span>
              <div className="flex-1">
                <div className="text-[11px] font-semibold tracking-[0.2em]" style={{ ...spartan, color: C.olive }}>N°0{i + 1}</div>
                <div className="text-[21px] leading-tight">{t}</div>
                <div className="text-[15px]" style={{ ...italic, color: C.muted }}>{d}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* app mockups */}
      <section className="mt-10 overflow-hidden px-5 pb-0 pt-10" style={{ background: C.olive, color: C.stone }}>
        <Label color={C.light}>QuickFix Live</Label>
        <h2 className="mt-1 text-[46px] leading-[0.95]" style={gothic}>Watch your repair, <span className="text-[40px]" style={{ ...italic, color: C.light }}>as it happens.</span></h2>
        <p className="mt-2 text-[16px] leading-snug text-[#e4e4de]/75">Every step lands on your phone. We text you the moment it's ready.</p>
        <div className="relative mt-7 h-[420px]">
          <Phone scale={0.46} style={{ position: "absolute", right: -22, top: 46, transform: "rotate(7deg)", filter: "drop-shadow(0 30px 30px rgba(0,0,0,0.35))" }}><ReadyScreen /></Phone>
          <Phone scale={0.5} style={{ position: "absolute", left: 4, top: 0, transform: "rotate(-5deg)", filter: "drop-shadow(0 30px 40px rgba(0,0,0,0.45))" }}><TrackerScreen /></Phone>
        </div>
      </section>

      {/* prices */}
      <section className="px-5 pt-10">
        <Label>Repairs &amp; prices</Label>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[46px] leading-[0.95]" style={gothic}>Honest <span className="text-[40px]" style={{ ...italic, color: C.olive }}>prices.</span></h2>
          <span className="flex items-center gap-1 pb-2 text-[11px] font-semibold uppercase tracking-[0.18em]" style={{ ...spartan, color: C.muted }}>All <ArrowUpRightIcon className="h-3.5 w-3.5" /></span>
        </div>
        <div id="services" className="mt-3 rounded-[22px] px-4 py-1" style={{ background: C.paper }}>
          {PRICES.map(([n, t, p], i) => (
            <div key={n} className="flex items-baseline gap-2 py-3" style={{ borderTop: i ? "1px solid rgba(27,27,27,0.12)" : undefined }}>
              <span className="text-[20px]">{n}</span>
              <span className="text-[10px] font-semibold uppercase tracking-[0.16em]" style={{ ...spartan, color: C.muted }}>{t}</span>
              <span className="mx-1 flex-1 border-b border-dotted" style={{ borderColor: "rgba(27,27,27,0.35)" }} />
              <span className="text-[13px]" style={{ ...italic, color: C.muted }}>from</span>
              <span className="text-[30px] leading-none" style={gothic}>${p}</span>
            </div>
          ))}
        </div>
      </section>

      {/* devices */}
      <section className="grid grid-cols-2 gap-3 px-5 pt-4">
        {[["repair-tablet", "Tablets"], ["repair-laptop", "Laptops"]].map(([k, l]) => (
          <div key={k} className="relative h-[150px] overflow-hidden rounded-[22px]">
            <img src={img(k)} className="absolute inset-0 h-full w-full object-cover" />
            <div className="absolute inset-0 bg-gradient-to-t from-black/70 to-transparent" />
            <div className="absolute inset-x-3 bottom-3 flex items-center justify-between text-white">
              <span className="text-[26px] leading-none" style={gothic}>{l}</span>
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/90 text-black"><ArrowRightIcon className="h-3.5 w-3.5" /></span>
            </div>
          </div>
        ))}
      </section>

      {/* guarantee */}
      <section className="px-5 pt-4">
        <div className="relative h-[190px] overflow-hidden rounded-[26px] text-white">
          <img src={img("repair-board")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-r from-black/90 via-black/60 to-black/10" />
          <div className="absolute inset-y-0 left-5 flex flex-col justify-center">
            <div className="text-[48px] leading-[0.9]" style={gothic}>No fix,<br /><span className="text-[44px]" style={{ ...italic, color: C.light }}>no fee.</span></div>
            <div className="mt-2 flex items-center gap-1.5 text-[15px] text-white/70" style={italic}><CheckIcon className="h-4 w-4" /> Can't repair it? You don't pay.</div>
          </div>
        </div>
      </section>

      {/* footer wordmark */}
      <footer className="mt-10 px-5 pb-6 pt-6" style={{ background: C.ink, color: C.stone }}>
        <div className="flex items-center justify-between text-[11px] font-semibold uppercase tracking-[0.2em]" style={{ ...spartan, color: C.sage }}>
          <span>Mon–Sat · 9am–7pm</span>
          <span className="flex items-center gap-2.5"><Logo name="siWhatsapp" size={15} color={C.sage} /><Logo name="siVisa" size={22} color={C.sage} /><Logo name="siMastercard" size={20} color={C.sage} /></span>
        </div>
        <div className="mt-3 text-center text-[150px] leading-[0.85] tracking-[0.01em]" style={gothic}>QuickFix</div>
      </footer>
    </div>
  );
}
