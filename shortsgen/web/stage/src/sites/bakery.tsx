// Crumb & Co (made-up bakery): warm editorial redesign with real photography.
import { IconArrowRight, IconArrowUpRight, IconClock, IconMapPin, IconStarFilled, IconWheat } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { BackgroundGradient } from "@/components/ui/background-gradient";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const serif = { fontFamily: '"Instrument Serif", serif' };

const BAKES = [
  { k: "bakery-croissant", name: "Pain au chocolat", price: "$3.20", tag: "Bestseller" },
  { k: "bakery-sliced", name: "Country rye", price: "$7.00", tag: "Daily" },
  { k: "bakery-muffin", name: "Blueberry muffin", price: "$3.00", tag: "Warm" },
  { k: "bakery-cookie", name: "Brown butter cookie", price: "$2.40", tag: "New" },
];

export function BakeryAfter() {
  return (
    <div className="light bg-[#f6efe4] pb-2 text-[#1f1611]">
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden">
        <img src={img("bakery-hero")} className="absolute inset-0 h-full w-full scale-110 object-cover" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/55 via-black/25 to-black/85" />
        <nav className="relative flex items-center justify-between px-5 pt-5 text-white">
          <div className="flex items-center gap-2 text-[26px] leading-none" style={serif}>
            <IconWheat size={22} className="text-amber-300" /> Crumb <span className="italic text-amber-300">&amp;</span> Co.
          </div>
          <div className="flex items-center gap-3">
            <span className="rounded-full border border-white/25 bg-white/10 px-3 py-1.5 text-[12px] font-semibold backdrop-blur-md">Menu</span>
            <Logo name="siInstagram" size={20} color="#fff" />
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-7 text-white">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-[12px] font-semibold backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_10px_#34d399]" /> Open today · 7am – 6pm
          </span>
          <h1 id="headline" className="mt-3 text-[58px] leading-[0.95] tracking-[-0.01em]" style={serif}>
            Fresh bread,<br />baked at <span className="italic text-amber-300">6&nbsp;AM.</span>
          </h1>
          <p className="mt-3 max-w-[330px] text-[15px] leading-relaxed text-white/80">Small-batch sourdough, flaky pastry and cakes to order. A family recipe since 1987.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#fbbf24_40%,transparent_60%)]"
              className="justify-between border-white/40 bg-[#f6efe4] px-5 text-[17px] font-semibold text-[#1f1611]">
              Order for pickup
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#1f1611] text-[#f6efe4]"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* today's bakes */}
      <section className="px-5 pt-9">
        <div className="text-[11px] font-bold uppercase tracking-[0.22em] text-amber-700">Today's bakes</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[40px] leading-none" style={serif}>Out of the <span className="italic">oven</span></h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] font-semibold text-[#7a6352]">All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="menu" className="mt-5 grid grid-cols-2 gap-3">
          {BAKES.map(b => (
            <div key={b.k} className="relative h-[210px] overflow-hidden rounded-[22px] shadow-[0_10px_30px_-12px_rgba(60,30,10,0.45)]">
              <img src={img(b.k)} className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-black/10 to-transparent" />
              <span className="absolute left-3 top-3 rounded-full bg-white/85 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-[#1f1611] backdrop-blur">{b.tag}</span>
              <div className="absolute inset-x-3 bottom-3 text-white">
                <div className="text-[19px] leading-tight" style={serif}>{b.name}</div>
                <div className="mt-0.5 text-[14px] font-bold text-amber-300">{b.price}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* loaf of the day */}
      <section className="px-5 pt-8">
        <BackgroundGradient className="flex items-center gap-4 rounded-[22px] bg-white p-3 pr-4">
          <img src={img("bakery-sourdough")} className="h-[86px] w-[86px] rounded-2xl object-cover" />
          <div className="flex-1">
            <div className="text-[11px] font-bold uppercase tracking-[0.18em] text-amber-700">Loaf of the day</div>
            <div className="text-[24px] leading-tight" style={serif}>Seeded sourdough</div>
            <div className="flex items-center gap-1 text-[13px] text-[#7a6352]"><IconClock size={14} /> Out at 6:00 · $6</div>
          </div>
        </BackgroundGradient>
      </section>

      {/* story */}
      <section className="px-5 pt-8">
        <div className="relative h-[250px] overflow-hidden rounded-[26px]">
          <img src={img("bakery-shop")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#1f1611]/90 to-transparent" />
          <div className="absolute inset-x-5 bottom-5 text-white">
            <div className="text-[32px] leading-[1.02]" style={serif}>Three generations,<br /><span className="italic text-amber-300">one oven.</span></div>
          </div>
        </div>
      </section>

      {/* review */}
      <section className="px-5 pt-8">
        <div className="rounded-[26px] bg-[#1f1611] p-6 text-[#f6efe4]">
          <div className="flex gap-1 text-amber-300">{[0, 1, 2, 3, 4].map(i => <IconStarFilled key={i} size={15} />)}</div>
          <p className="mt-3 text-[26px] leading-[1.15]" style={serif}>"The croissants are <span className="italic text-amber-300">dangerously</span> good. I come every Saturday."</p>
          <p className="mt-3 text-[12px] font-semibold uppercase tracking-[0.16em] text-[#f6efe4]/50">4.9 · 1,200 reviews</p>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[13px] text-[#7a6352]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> 12 Baker Lane</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siVisa" size={22} color="#7a6352" /><Logo name="siMastercard" size={22} color="#7a6352" /><Logo name="siApplepay" size={28} color="#7a6352" />
        </span>
      </footer>
    </div>
  );
}
