// QuickFix (made-up phone repair shop). One editorial layout, five type + colour themes
// (the owner's font pairings, with free OFL stand-ins, and palettes from design blogs).
// The episode uses DEFAULT; #preview=repair-<n> shows the others.
import { IconArrowRight, IconArrowUpRight, IconCircleCheckFilled, IconMenu2, IconPhoneCall } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;

type Theme = {
  name: string; pairing: string; palette: string;
  dark: boolean; bg: string; surface: string; ink: string; muted: string; line: string;
  accent: string; heroAccent: string; btn: string; btnInk: string; btnCls: string; glowCls: string;
  body: string; head: string; accentFont: string;
  headCls: string; accentCls: string; upper?: boolean; hw: string; h2: string;
};

export const THEMES: Theme[] = [
  { name: "Navy on cloud", pairing: "Inter + Pinyon Script (for Inter + Tempting)", palette: "Monochromatic blues, Webflow",
    dark: false, bg: "#f4f7fb", surface: "#ffffff", ink: "#0d1b2e", muted: "#5b6b80", line: "rgba(13,27,46,0.12)",
    accent: "#167bb6", heroAccent: "#9fd3e0", btn: "#f4f7fb", btnInk: "#0d1b2e", btnCls: "bg-[#f4f7fb] text-[#0d1b2e]", glowCls: "bg-[radial-gradient(#9fd3e0_40%,transparent_60%)]",
    body: '"Inter Variable"', head: '"Inter Variable"', accentFont: '"Pinyon Script"',
    headCls: "text-[50px] font-semibold leading-[1] tracking-[-0.045em]", accentCls: "text-[58px] leading-[1.1] font-normal", hw: "font-semibold tracking-[-0.045em]", h2: "text-[36px]" },
  { name: "Black & gold", pairing: "Archivo + Monsieur La Doulaise (for Helvetica + Citadel Script)", palette: "Black & gold, Hook Agency",
    dark: true, bg: "#050505", surface: "#101010", ink: "#f3efe6", muted: "#9a9488", line: "rgba(243,239,230,0.12)",
    accent: "#d8ab4e", heroAccent: "#e3bd66", btn: "#d8ab4e", btnInk: "#050505", btnCls: "bg-[#d8ab4e] text-[#050505]", glowCls: "bg-[radial-gradient(#fff1c9_40%,transparent_60%)]",
    body: '"Archivo Variable"', head: '"Archivo Variable"', accentFont: '"Monsieur La Doulaise"',
    headCls: "text-[50px] font-semibold leading-[1] tracking-[-0.04em]", accentCls: "text-[66px] leading-[1] font-normal", hw: "font-semibold tracking-[-0.045em]", h2: "text-[36px]" },
  { name: "Hot orange", pairing: "Arimo + Unbounded (for Arial + Epic Pro)", palette: "Bonjour Paris, Hook Agency",
    dark: false, bg: "#ffffff", surface: "#f6f6f6", ink: "#000000", muted: "#565656", line: "#e3e3e3",
    accent: "#e8901a", heroAccent: "#fba92c", btn: "#fba92c", btnInk: "#000000", btnCls: "bg-[#fba92c] text-[#000000]", glowCls: "bg-[radial-gradient(#ffffff_40%,transparent_60%)]",
    body: '"Arimo"', head: '"Unbounded Variable"', accentFont: '"Unbounded Variable"',
    headCls: "text-[34px] font-semibold leading-[1.1] tracking-[-0.04em]", accentCls: "text-[34px] font-semibold tracking-[-0.04em]", hw: "font-semibold tracking-[-0.04em]", h2: "text-[27px]" },
  { name: "Refined elegance", pairing: "Newsreader + League Gothic (for Athelas + Moara)", palette: "Refined elegance, Webflow",
    dark: false, bg: "#e4e4de", surface: "#efefe9", ink: "#1b1b1b", muted: "#5f5f57", line: "rgba(27,27,27,0.14)",
    accent: "#595f39", heroAccent: "#d3d6b4", btn: "#e4e4de", btnInk: "#1b1b1b", btnCls: "bg-[#e4e4de] text-[#1b1b1b]", glowCls: "bg-[radial-gradient(#d3d6b4_40%,transparent_60%)]",
    body: '"Newsreader Variable"', head: '"League Gothic"', accentFont: '"Newsreader Variable"',
    headCls: "text-[64px] font-normal leading-[0.92] tracking-[0.005em]", accentCls: "text-[50px] italic font-normal normal-case tracking-[-0.02em]", upper: true, hw: "", h2: "text-[40px]" },
  { name: "Sleek modern", pairing: "Newsreader + Big Shoulders Display (for Athelas + Vanguard)", palette: "Sleek modern, Hook Agency",
    dark: true, bg: "#111c30", surface: "#16233b", ink: "#f1ece6", muted: "#a59b91", line: "rgba(241,236,230,0.13)",
    accent: "#d48a93", heroAccent: "#e09aa2", btn: "#9a4d55", btnInk: "#ffffff", btnCls: "bg-[#9a4d55] text-[#ffffff]", glowCls: "bg-[radial-gradient(#f3c1c7_40%,transparent_60%)]",
    body: '"Newsreader Variable"', head: '"Big Shoulders Display Variable"', accentFont: '"Newsreader Variable"',
    headCls: "text-[56px] font-extrabold leading-[0.92] tracking-[-0.01em]", accentCls: "text-[48px] italic font-normal normal-case tracking-[-0.02em]", upper: true, hw: "font-bold", h2: "text-[40px]" },
];
export const DEFAULT = 3; // the owner picked #4 (Newsreader + League Gothic, refined elegance) on 12-10

const STEPS = [
  ["01", "Walk in or book", "No appointment needed before 6pm."],
  ["02", "We fix it while you wait", "Most repairs take under 30 minutes."],
  ["03", "Leave with a warranty", "Six months on parts and labour."],
];
const PRICES = [
  ["Screen", "30 min", "$59"], ["Battery", "20 min", "$39"], ["Charging port", "40 min", "$45"],
  ["Back glass", "1 hr", "$69"], ["Water damage", "same day", "$69"],
];
const LIVE = [["Diagnosed", true], ["New screen", true], ["Final check", false]] as const;

export function RepairAfter({ variant = DEFAULT }: { variant?: number }) {
  const T = THEMES[variant];
  const head = { fontFamily: `${T.head}, sans-serif` };
  const acc = { fontFamily: `${T.accentFont}, serif` };
  const label = "text-[11px] font-semibold uppercase tracking-[0.24em]";
  return (
    <div className={(T.dark ? "" : "light ") + "pb-2"} style={{ background: T.bg, color: T.ink, fontFamily: `${T.body}, sans-serif` }}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden text-white">
        <img src={img("repair-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[50%_40%]" />
        <div className="absolute inset-0" style={{ background: `linear-gradient(to bottom, rgba(0,0,0,0.6), rgba(0,0,0,0.25) 35%, rgba(0,0,0,0.55) 62%, ${T.bg})` }} />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="flex items-center gap-2 text-[22px] tracking-[-0.02em]" style={head}>
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: T.heroAccent, boxShadow: `0 0 12px ${T.heroAccent}` }} />
            <span className={T.upper ? "uppercase tracking-[0.04em]" : "font-semibold"}>QuickFix</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/25 bg-white/10 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md">Book</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/25 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <div className={label + " text-white/70"}>Phone · tablet · laptop repair</div>
          <h1 id="headline" className={"mt-3 " + T.headCls + (T.upper ? " uppercase" : "")} style={head}>
            Cracked screen?<br />Fixed in{T.upper ? <br /> : " "}<span className={"inline-block whitespace-nowrap " + T.accentCls} style={{ ...acc, color: T.heroAccent }}>30 minutes.</span>
          </h1>
          <p className="mt-3 max-w-[340px] text-[15px] leading-relaxed text-white/75">Original parts, a six-month warranty, and you wait with a coffee.</p>
          <div id="call" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName={T.glowCls}
              className={"justify-between border-white/30 px-5 text-[17px] font-semibold " + T.btnCls}>
              Call 555-0142
              <span className="flex h-9 w-9 items-center justify-center rounded-full" style={{ background: T.btnInk, color: T.btn }}><IconPhoneCall size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* numbers */}
      <section className="mx-5 mt-3 grid grid-cols-3 border-y py-4 text-center" style={{ borderColor: T.line }}>
        {[["30 min", "average fix"], ["6 mo", "warranty"], ["4.9", "900 reviews"]].map(([v, l], i) => (
          <div key={l} style={{ borderLeft: i ? `1px solid ${T.line}` : undefined }}>
            <div className={"text-[26px] " + (T.upper ? "uppercase " : "") + T.hw} style={head}>{v}</div>
            <div className="text-[10px] uppercase tracking-[0.18em]" style={{ color: T.muted }}>{l}</div>
          </div>
        ))}
      </section>

      {/* how it works */}
      <section className="px-5 pt-9">
        <div className={label} style={{ color: T.accent }}>How it works</div>
        <h2 className={"mt-1 leading-[1.05] " + T.h2 + " " + (T.upper ? "uppercase " : "") + T.hw} style={head}>
          Three steps, <span className={T.accentCls.replace(/text-\[\d+px\]/, T.upper ? "text-[34px]" : T.h2 === "text-[27px]" ? "text-[27px]" : "text-[40px]")} style={{ ...acc, color: T.accent }}>one coffee.</span>
        </h2>
        <div className="mt-4">
          {STEPS.map(([n, t, d]) => (
            <div key={n} className="flex gap-4 border-b py-3.5" style={{ borderColor: T.line }}>
              <div className="w-8 pt-0.5 text-[13px] font-semibold tracking-[0.1em]" style={{ color: T.accent }}>{n}</div>
              <div className="flex-1"><div className="text-[18px] font-semibold tracking-[-0.02em]">{t}</div><div className="text-[14px]" style={{ color: T.muted }}>{d}</div></div>
            </div>
          ))}
        </div>
      </section>

      {/* live status */}
      <section className="px-5 pt-8">
        <div className="relative h-[280px] overflow-hidden rounded-[26px]">
          <img src={img("repair-bench")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-x-3 bottom-3 rounded-[20px] border border-white/30 bg-white/80 p-4 text-[#111] backdrop-blur-xl">
            <div className="flex items-center justify-between text-[13px]"><span className="font-semibold">Live repair status</span><span className="font-semibold" style={{ color: T.dark ? "#111" : T.accent }}>18 min left</span></div>
            <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-black/10"><div className="h-full w-[72%] rounded-full" style={{ background: T.dark ? T.btn : T.accent }} /></div>
            <div className="mt-3 flex justify-between text-[11px] text-[#444]">
              {LIVE.map(([s, done]) => (
                <span key={s} className="flex items-center gap-1">{done ? <IconCircleCheckFilled size={14} style={{ color: T.dark ? T.btn : T.accent }} /> : <span className="h-3 w-3 rounded-full border-2" style={{ borderColor: T.dark ? T.btn : T.accent }} />}{s}</span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* prices */}
      <section className="px-5 pt-9">
        <div className={label} style={{ color: T.accent }}>Repairs &amp; prices</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className={"leading-none " + T.h2 + " " + (T.upper ? "uppercase " : "") + T.hw} style={head}>
            Honest <span className={T.accentCls.replace(/text-\[\d+px\]/, T.upper ? "text-[34px]" : T.h2 === "text-[27px]" ? "text-[27px]" : "text-[40px]")} style={{ ...acc, color: T.accent }}>prices.</span>
          </h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] font-semibold" style={{ color: T.muted }}>All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="services" className="mt-4 rounded-[22px] border px-4" style={{ borderColor: T.line, background: T.surface }}>
          {PRICES.map(([n, t, p], i) => (
            <div key={n} className="flex items-baseline gap-3 py-3.5" style={{ borderTop: i ? `1px solid ${T.line}` : undefined }}>
              <span className="text-[17px] font-semibold tracking-[-0.02em]">{n}</span>
              <span className="text-[11px] uppercase tracking-[0.14em]" style={{ color: T.muted }}>{t}</span>
              <span className="flex-1" />
              <span className="text-[11px]" style={{ color: T.muted }}>from</span>
              <span className={"text-[24px] " + T.hw} style={head}>{p}</span>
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
              <span className={"text-[18px] " + (T.upper ? "uppercase " : "") + T.hw} style={head}>{l}</span>
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-white/90 text-black"><IconArrowRight size={14} /></span>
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
            <div className={"text-[36px] leading-[1] " + (T.upper ? "uppercase " : "") + T.hw} style={head}>
              No fix,<br /><span className={T.accentCls.replace(/text-\[\d+px\]/, "text-[42px]")} style={{ ...acc, color: T.heroAccent }}>no fee.</span>
            </div>
            <div className="mt-2 text-[13px] text-white/65">Can't repair it? You don't pay.</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[12px]" style={{ color: T.muted }}>
        <span>Mon–Sat · 9am–7pm</span>
        <span className="flex items-center gap-2.5"><Logo name="siWhatsapp" size={16} color={T.muted} /><Logo name="siVisa" size={22} color={T.muted} /><Logo name="siMastercard" size={20} color={T.muted} /></span>
      </footer>
    </div>
  );
}
