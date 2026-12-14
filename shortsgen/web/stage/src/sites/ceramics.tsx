// Slow Fire Ceramics (made-up pottery studio): stone-and-olive editorial redesign, theme
// "Refined elegance" (League Gothic uppercase with Newsreader italic accents), real pottery photography.
import { IconArrowRight, IconArrowUpRight, IconFlame, IconMapPin, IconMenu2, IconTruckDelivery, IconUsers } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { BackgroundGradient } from "@/components/ui/background-gradient";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const disp = { fontFamily: '"League Gothic", sans-serif' };
const serif = { fontFamily: '"Newsreader Variable", serif' };
const OLIVE = "text-[#595f39]";

const PIECES = [
  { k: "ceramics-vases", name: "Ash bottles", note: "Set of three", price: 84, tag: "Bestseller" },
  { k: "ceramics-cups", name: "Oat cups", note: "Speckled stoneware", price: 32, tag: "New glaze" },
  { k: "ceramics-plates", name: "Tide plates", note: "Celadon, 27 cm", price: 38, tag: "Dinner" },
  { k: "ceramics-moon", name: "Moon jar", note: "Wheel thrown, 30 cm", price: 160, tag: "One of one" },
];

export function CeramicsAfter() {
  return (
    <div className="bg-[#e4e4de] pb-2 text-[#1b1b1b]" style={serif}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden">
        <img src={img("ceramics-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[50%_45%]" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/55 via-black/10 to-black/75" />
        <nav className="relative flex items-center justify-between px-5 pt-5 text-[#f3f3ee]">
          <div className="text-[26px] uppercase leading-none tracking-[0.04em]" style={disp}>Slow Fire <span className="text-[20px] normal-case italic tracking-normal" style={serif}>ceramics</span></div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/25 bg-white/10 px-3.5 py-1.5 text-[13px] backdrop-blur-md">Shop</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/25 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6 text-[#f3f3ee]">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-black/30 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.2em] backdrop-blur-md"><span className="h-2 w-2 rounded-full bg-[#d3d6b4] shadow-[0_0_10px_#d3d6b4]" /> Kiln opens Friday</span>
          <h1 id="headline" className="mt-2 text-[74px] uppercase leading-[0.9] tracking-[0.005em]" style={disp}>
            Made slowly.<br /><span className="text-[56px] normal-case italic tracking-[-0.02em] text-[#d3d6b4]" style={serif}>kept forever.</span>
          </h1>
          <p className="mt-2 max-w-[320px] text-[16px] leading-snug text-white/80">Stoneware thrown and glazed by hand, a few dozen pieces per firing.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#d3d6b4_40%,transparent_60%)]"
              className="justify-between border-white/25 bg-[#e4e4de] px-5 text-[17px] font-semibold text-[#1b1b1b] dark:border-white/25 dark:bg-[#e4e4de] dark:text-[#1b1b1b]">
              <span>Shop the kiln</span>
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#595f39] text-[#e4e4de]"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* pieces */}
      <section className="px-5 pt-9">
        <div className={"text-[11px] font-bold uppercase tracking-[0.24em] " + OLIVE}>This firing</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[46px] uppercase leading-none" style={disp}>Fresh from <span className={"normal-case italic " + OLIVE} style={serif}>the kiln</span></h2>
          <span className="flex items-center gap-1 pb-1 text-[14px] text-[#5f5f57]">All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="pieces" className="mt-5 grid grid-cols-2 gap-3">
          {PIECES.map(p => (
            <div key={p.k} className="overflow-hidden rounded-[22px] border border-black/10 bg-[#efefe9]">
              <div className="relative h-[160px]">
                <img src={img(p.k)} className="absolute inset-0 h-full w-full object-cover" />
                <span className="absolute left-2.5 top-2.5 rounded-full border border-white/20 bg-black/45 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-white backdrop-blur-md">{p.tag}</span>
              </div>
              <div className="px-3 pb-3 pt-2">
                <div className="text-[24px] uppercase leading-none" style={disp}>{p.name}</div>
                <div className="mt-1 flex items-center justify-between text-[13px]">
                  <span className="italic text-[#5f5f57]">{p.note}</span>
                  <span className={"font-semibold " + OLIVE}>${p.price}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* classes */}
      <section className="px-5 pt-8">
        <BackgroundGradient className="rounded-[22px] bg-[#efefe9] p-5">
          <div className="text-[30px] italic leading-tight">Beginner wheel classes</div>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center text-[13px]">
            {[[IconUsers, "6 per class"], [IconFlame, "We fire it"], [IconTruckDelivery, "Ships in 3 days"]].map(([I, l]: any) => (
              <div key={l} className="rounded-2xl border border-black/10 bg-white/50 py-3"><I size={22} className="mx-auto text-[#595f39]" /><div className="mt-1 text-[#1b1b1b]/80">{l}</div></div>
            ))}
          </div>
        </BackgroundGradient>
      </section>

      {/* story card */}
      <section className="px-5 pt-8">
        <div className="relative h-[240px] overflow-hidden rounded-[26px]">
          <img src={img("ceramics-bottles")} className="absolute inset-0 h-full w-full object-cover object-[50%_60%]" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/75 via-black/10 to-transparent" />
          <div className="absolute inset-x-5 bottom-5 text-[#f3f3ee]">
            <div className="text-[44px] uppercase leading-[0.95]" style={disp}>No two alike.</div>
            <div className="text-[28px] italic text-[#d3d6b4]">That's the point.</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[13px] text-[#5f5f57]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> Kiln Yard, Unit 4</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siInstagram" size={20} color="#5f5f57" /><Logo name="siVisa" size={22} color="#5f5f57" /><Logo name="siApplepay" size={28} color="#5f5f57" />
        </span>
      </footer>
    </div>
  );
}
