// The Website Makeover Short, 540x960 CSS px (captured at 2x = 1080x1920).
// Timeline (seconds, from the episode JSON): hook -> issues (tB, DI each) -> code (tC) ->
// reveal wipe (tD) -> fixes (tE, DF each) -> end card (tF) -> dur.
import { useLayoutEffect, useMemo, useRef, useState } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { motion } from "motion/react";
import * as Tabler from "@tabler/icons-react";
import { IconAlertTriangleFilled, IconCircleCheckFilled, IconMessage, IconSparkles } from "@tabler/icons-react";
import { BackgroundBeams } from "@/components/ui/background-beams";
import { Spotlight } from "@/components/ui/spotlight-new";
import { TextGenerateEffect } from "@/components/ui/text-generate-effect";
import { PointerHighlight } from "@/components/ui/pointer-highlight";
import { CodeBlock } from "@/components/ui/code-block";
import { SparklesCore } from "@/components/ui/sparkles";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { useNow } from "./time";
import { Logo } from "./Logo";
import { SITES } from "./sites";

// phone viewport (the page is 416 CSS px wide, like a real phone)
const VX = 62, VY = 214, VW = 416, VH = 528;
type Box = [number, number, number, number];

const ease = (x: number) => 1 - Math.pow(1 - Math.min(1, Math.max(0, x)), 3);

// a highlight rectangle around a box, kept inside the phone screen: a zero-size start point
// outside the clip never counts as "in view", so PointerHighlight would never grow
function ring(b: Box, scroll: number) {
  const left = Math.max(4, b[0] - 6), right = Math.min(VW - 4, b[0] + b[2] + 6);
  const top = Math.max(4, b[1] - scroll - 6), bottom = Math.min(VH - 4, b[1] - scroll + b[3] + 6);
  return { left, top, width: right - left, height: Math.max(8, bottom - top) };
}

function scrollTo(b: Box, pageH: number) {
  return Math.max(0, Math.min(pageH - VH, b[1] + b[3] / 2 - VH * 0.42));
}

// before pages can use {{IconName}} placeholders: replaced with Tabler SVGs, no emoji
function withIcons(html: string) {
  return html.replace(/\{\{(Icon\w+)(?::(\d+))?\}\}/g, (_, name, size) => {
    const Icon = (Tabler as any)[name];
    if (!Icon) throw new Error(`unknown tabler icon ${name}`);
    return renderToStaticMarkup(<Icon size={Number(size || 48)} stroke={1.6} />);
  });
}

export function Stage({ ep }: { ep: any }) {
  const t = useNow();
  const T = ep.times;
  const site = SITES[ep.site];
  const [before, setBefore] = useState<{ h: number; boxes: Box[] } | null>(null);
  const [after, setAfter] = useState<{ h: number; boxes: Box[] } | null>(null);
  const iframe = useRef<HTMLIFrameElement>(null);
  const afterRef = useRef<HTMLDivElement>(null);
  const html = useMemo(() => withIcons(ep.before_html), [ep]);

  // measure the "after" page once (it is rendered from the start, hidden, so its boxes are known)
  useLayoutEffect(() => {
    const root = afterRef.current!;
    const r0 = root.getBoundingClientRect();
    const boxes = ep.fixes.map(([sel]: [string]) => {
      const el = root.querySelector(sel);
      if (!el) throw new Error(`after: selector ${sel} not found`);
      const r = el.getBoundingClientRect();
      return [r.left - r0.left, r.top - r0.top, r.width, r.height] as Box;
    });
    setAfter({ h: root.scrollHeight, boxes });
  }, [ep]);

  const onBeforeLoad = () => {
    const doc = iframe.current!.contentDocument!;
    const boxes = ep.issues.map(([sel]: [string]) => {
      const el = doc.querySelector(sel);
      if (!el) throw new Error(`before: selector ${sel} not found`);
      const r = el.getBoundingClientRect();
      return [r.left, r.top + doc.documentElement.scrollTop, r.width, r.height] as Box;
    });
    setBefore({ h: Math.max(doc.documentElement.scrollHeight, VH), boxes });
  };

  useLayoutEffect(() => {
    if (!before || !after) return;
    // photos decoded before the first frame, so they never pop in
    const imgs = Array.from(afterRef.current!.querySelectorAll("img"));
    Promise.all([document.fonts.ready, ...imgs.map(i => i.decode().catch(() => { throw new Error(`image failed: ${i.src}`); }))])
      .then(() => (window.__READY__ = true));
  }, [before, after]);

  const nI = ep.issues.length, nF = ep.fixes.length;
  const [sb, sa] = ep.score;
  const phase = t < T.tC ? "rate" : t < T.tD ? "code" : t < T.tF ? "after" : "end";
  const iIssue = Math.min(nI - 1, Math.floor((t - T.tB) / T.DI));
  const iFix = Math.min(nF - 1, Math.floor((t - T.tE) / T.DF));

  // scroll positions
  let sBefore = 0, sAfter = 0;
  if (before) {
    const tg = before.boxes.map(b => scrollTo(b, before.h));
    if (t >= T.tB && t < T.tC) {
      const prev = iIssue > 0 ? tg[iIssue - 1] : 0;
      sBefore = prev + (tg[iIssue] - prev) * ease((t - T.tB - iIssue * T.DI) / 0.4);
    } else if (t >= T.tC) sBefore = tg[nI - 1] * (1 - ease((t - T.tC) / 0.5));
  }
  if (after && t >= T.tE) {
    const tg = after.boxes.map(b => scrollTo(b, after.h));
    if (t < T.tF) {
      const prev = iFix > 0 ? tg[iFix - 1] : 0;
      sAfter = prev + (tg[iFix] - prev) * ease((t - T.tE - iFix * T.DF) / 0.4);
    } else sAfter = tg[nF - 1] * (1 - ease((t - T.tF) / 0.8));
  }

  // score
  let score = "?", scoreTone = "neutral";
  if (t >= T.tB + 0.35 && t < T.tE) {
    const done = Math.min(nI, Math.max(0, Math.floor((t - T.tB - 0.35) / T.DI) + 1));
    score = String(Math.round(10 - (10 - sb) * done / nI)); scoreTone = "bad";
  } else if (t >= T.tE) {
    const done = Math.min(nF, Math.max(0, Math.floor((t - T.tE - 0.35) / T.DF) + 1));
    score = String(Math.round(sb + (sa - sb) * done / nF)); scoreTone = done ? "good" : "bad";
  }

  const wipe = t >= T.tD ? ease((t - T.tD) / (T.DW * 0.85)) : 0;
  const edge = VH * wipe;
  const headline = { rate: "Rating this website", code: "Let's fix it", after: "After the makeover", end: "Want YOUR site fixed?" }[phase];
  const typed = phase === "code" ? Math.floor(ep.code.length * Math.min(1, Math.max(0, (t - T.tC - 0.3) / 2.0))) : ep.code.length;

  return (
    <div className="relative h-[960px] w-[540px] overflow-hidden bg-neutral-950 text-white">
      <Spotlight />
      <BackgroundBeams className="opacity-60" />

      {/* header */}
      <div className="absolute left-0 right-0 top-[68px] flex justify-center">
        <MovingButton as="div" borderRadius="999px" duration={2600} containerClassName="h-9 w-60"
          borderClassName="bg-[radial-gradient(#38bdf8_40%,transparent_60%)]"
          className="gap-2 border-neutral-800 bg-neutral-950/90 text-[15px] font-semibold tracking-wide text-white">
          <IconSparkles size={16} className="text-sky-400" /> Website Makeover · #{ep.ep}
        </MovingButton>
      </div>
      <div key={phase} className="headline absolute left-4 right-4 top-[106px] text-center">
        <TextGenerateEffect words={headline} duration={0.4} className="[&_.text-2xl]:text-[30px] [&_.text-2xl]:leading-tight [&_.mt-4]:mt-0 [&_span]:bg-gradient-to-b [&_span]:from-white [&_span]:to-neutral-400 [&_span]:bg-clip-text [&_span]:text-transparent" />
      </div>
      <div className="absolute left-0 right-0 top-[156px] flex justify-center">
        <motion.div key={score + scoreTone} initial={{ scale: 1.25 }} animate={{ scale: 1 }} transition={{ duration: 0.3 }}
          className={"flex items-baseline gap-1 rounded-2xl border px-5 py-1 font-bold backdrop-blur " +
            (scoreTone === "bad" ? "border-red-500/50 bg-red-500/15 text-red-300 shadow-[0_0_30px_rgba(239,68,68,0.45)]" :
             scoreTone === "good" ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-300 shadow-[0_0_30px_rgba(16,185,129,0.5)]" :
             "border-neutral-700 bg-neutral-900/60 text-neutral-300")}>
          <span className="text-[30px] leading-none">{score}</span><span className="text-[16px] text-neutral-400">/ 10</span>
        </motion.div>
      </div>

      {/* phone */}
      <div className="absolute rounded-[46px] border border-neutral-700/70 bg-neutral-900 shadow-[0_0_60px_rgba(56,189,248,0.18)]"
        style={{ left: VX - 9, top: VY - 9, width: VW + 18, height: VH + 18 }} />
      <div className="absolute overflow-hidden rounded-[38px] bg-white" style={{ left: VX, top: VY, width: VW, height: VH }}>
        <iframe ref={iframe} srcDoc={html} onLoad={onBeforeLoad} scrolling="no" className="absolute left-0 top-0 border-0"
          style={{ width: VW, height: before?.h ?? VH, transform: `translateY(${-sBefore}px)` }} />
        <div className="absolute inset-0" style={{ clipPath: `inset(0 0 ${VH - edge}px 0)`, visibility: t >= T.tD ? "visible" : "hidden" }}>
          <div ref={afterRef} className="absolute left-0 top-0" style={{ width: VW, transform: `translateY(${-sAfter}px)` }}>
            <site.After key={t >= T.tD - 0.05 ? "live" : "measure"} />
          </div>
        </div>

        {/* issue highlights */}
        {before && phase === "rate" && before.boxes.map((b, i) => {
          const lt = t - T.tB - i * T.DI;
          if (lt < 0.3) return null;
          const r = ring(b, sBefore);
          return i === iIssue ? (
            <div key={i} className="absolute" style={{ left: r.left, top: r.top }}>
              <PointerHighlight rectangleClassName="rounded-xl border-2 border-red-500 dark:border-red-500 bg-red-500/10" pointerClassName="h-7 w-7 text-red-500">
                <div style={{ width: r.width, height: r.height }} />
              </PointerHighlight>
            </div>
          ) : (
            <div key={i} className="absolute rounded-xl border-2 border-red-500/60" style={r} />
          );
        })}
        {after && phase === "after" && t >= T.tE && after.boxes.map((b, i) => {
          const lt = t - T.tE - i * T.DF;
          if (lt < 0.3) return null;
          const r = ring(b, sAfter);
          return i === iFix ? (
            <div key={i} className="absolute" style={{ left: r.left, top: r.top }}>
              <PointerHighlight rectangleClassName="rounded-xl border-2 border-emerald-400 dark:border-emerald-400 bg-emerald-400/10" pointerClassName="h-7 w-7 text-emerald-400">
                <div style={{ width: r.width, height: r.height }} />
              </PointerHighlight>
            </div>
          ) : null;
        })}

        {/* reveal edge */}
        {t >= T.tD && wipe < 1 && (
          <div className="absolute left-0 right-0" style={{ top: edge - 30, height: 60 }}>
            <div className="absolute inset-x-0 top-[29px] h-[2px] bg-gradient-to-r from-transparent via-sky-400 to-transparent" />
            <div className="absolute inset-x-10 top-[28px] h-[4px] bg-gradient-to-r from-transparent via-indigo-400 to-transparent blur-sm" />
            <SparklesCore id="wipe" background="transparent" minSize={0.6} maxSize={1.6} particleDensity={900} particleColor="#FFFFFF" className="h-full w-full" />
          </div>
        )}

        {/* code panel */}
        {phase === "code" && (
          <motion.div initial={{ y: VH }} animate={{ y: 0 }} transition={{ duration: 0.35, ease: "easeOut" }}
            className="absolute inset-x-0 bottom-0 h-[330px] p-3 [&_pre]:!text-[15px] [&_pre]:!leading-[1.55]">
            <CodeBlock language="tsx" filename={ep.filename} code={ep.code.slice(0, typed)} />
          </motion.div>
        )}

        {/* end card */}
        {phase === "end" && (
          <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}
            className="absolute inset-x-3 bottom-3 flex flex-col items-center gap-3 rounded-3xl border border-white/10 bg-neutral-950/90 p-4 backdrop-blur">
            <MovingButton as="div" borderRadius="1rem" containerClassName="h-12 w-64" className="flex gap-2 border-neutral-800 bg-neutral-950 text-[16px] font-semibold text-white">
              <IconMessage size={20} /> Comment your website
            </MovingButton>
            <div className="text-[13px] font-medium text-neutral-300">Your own site only · free redesign · follow for #{ep.ep + 1}</div>
            <div className="flex items-center gap-2 text-[12px] text-neutral-500">
              built with <Logo name="siReact" size={16} /> React <Logo name="siTailwindcss" size={16} /> Tailwind <span className="font-semibold text-neutral-200">Aceternity UI</span>
            </div>
          </motion.div>
        )}
      </div>

      {/* labels (outside the clip so they never get cut) */}
      {before && phase === "rate" && iIssue >= 0 && t - T.tB - iIssue * T.DI > 0.5 && (
        <Label key={"i" + iIssue} box={before.boxes[iIssue]} scroll={sBefore} text={ep.issues[iIssue][1]} tone="bad" />
      )}
      {after && phase === "after" && t >= T.tE && iFix >= 0 && t - T.tE - iFix * T.DF > 0.5 && (
        <Label key={"f" + iFix} box={after.boxes[iFix]} scroll={sAfter} text={ep.fixes[iFix][1]} tone="good" />
      )}
    </div>
  );
}

function Label({ box, scroll, text, tone }: { box: Box; scroll: number; text: string; tone: "bad" | "good" }) {
  const w = Math.min(VW - 24, 30 + text.length * 9.6);
  const cx = Math.min(Math.max(VX + box[0] + box[2] / 2, VX + 12 + w / 2), VX + VW - 12 - w / 2);
  const top = VY + box[1] - scroll - 6;
  let y = top - 48 > VY + 6 ? top - 48 : VY + box[1] - scroll + box[3] + 14;
  y = Math.min(Math.max(y, VY + 6), VY + VH - 46);
  const Icon = tone === "bad" ? IconAlertTriangleFilled : IconCircleCheckFilled;
  return (
    <motion.div initial={{ opacity: 0, y: 10, scale: 0.9 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: 0.25 }}
      className={"absolute flex h-10 items-center justify-center gap-2 whitespace-nowrap rounded-full px-4 text-[17px] font-semibold text-white shadow-lg " +
        (tone === "bad" ? "bg-gradient-to-r from-rose-500 to-red-600 shadow-red-500/40" : "bg-gradient-to-r from-emerald-500 to-teal-500 shadow-emerald-500/40")}
      style={{ left: cx - w / 2, top: y, width: w }}>
      <Icon size={18} /> {text}
    </motion.div>
  );
}
