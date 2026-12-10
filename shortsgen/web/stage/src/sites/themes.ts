// Font + palette themes built for the owner's favourite pairings (12-10), with free OFL
// stand-ins for the paid originals, and palettes from design blogs. Reuse them for new sites.
// The owner picked #4 (index 3, "Refined elegance") for the repair site.
export type Theme = {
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
