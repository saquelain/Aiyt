// The Dog-Ear Bookshop (made-up independent bookshop): black-and-gold editorial redesign, theme
// "Black & gold" (Archivo with a Monsieur La Doulaise script accent), real bookshop photography.
import { IconArrowRight, IconArrowUpRight, IconBookmark, IconClock, IconCoffee, IconMapPin, IconMenu2, IconRefresh } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { BackgroundGradient } from "@/components/ui/background-gradient";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const sans = { fontFamily: '"Archivo Variable", sans-serif' };
const script = { fontFamily: '"Monsieur La Doulaise", cursive' };
const GOLD = "text-[#d8ab4e]";

const PICKS = [
  { k: "books-spines", name: "Used classics", note: "Hand-picked, read once", price: "from $6", tag: "Staff pick" },
  { k: "books-shelf", name: "New fiction", note: "This month's arrivals", price: "from $14", tag: "New" },
  { k: "books-coffee", name: "Sunday reads", note: "Short, slow, good", price: "from $9", tag: "Cosy" },
  { k: "books-wall", name: "Rare & signed", note: "Ask at the counter", price: "from $40", tag: "Rare" },
];
const HOURS = [["Mon – Sat", "10am – 7pm"], ["Friday", "open till 9pm"], ["Sunday", "12pm – 5pm"]];

export function BookshopAfter() {
  return (
    <div className="bg-[#050505] pb-2 text-[#f3efe6]" style={sans}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden">
        <img src={img("books-hero")} className="absolute inset-0 h-full w-full scale-110 object-cover" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/75 via-black/40 to-[#050505]" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="text-[13px] font-semibold uppercase tracking-[0.3em]">The Dog-Ear <span className={GOLD}>Books</span></div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md">Browse</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/20 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-[#d8ab4e]/40 bg-black/45 px-3 py-1.5 text-[12px] font-semibold backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-[#d8ab4e] shadow-[0_0_10px_#d8ab4e]" /> 12,000 books · since 1987
          </span>
          <h1 id="headline" className="mt-3 text-[50px] font-semibold leading-[1] tracking-[-0.035em]">
            Get lost in<br /><span className={"text-[72px] font-normal leading-[1.05] tracking-normal " + GOLD} style={script}>a good book.</span>
          </h1>
          <p className="mt-2 max-w-[330px] text-[15px] leading-snug text-[#f3efe6]/75">New and used, two floors of shelves, and coffee on the landing.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#fff1c9_40%,transparent_60%)]"
              className="justify-between border-[#d8ab4e]/40 bg-[#d8ab4e] px-5 text-[17px] font-semibold text-[#050505] dark:border-[#d8ab4e]/40 dark:bg-[#d8ab4e] dark:text-[#050505]">
              <span className="flex items-center gap-2"><IconBookmark size={18} /> Reserve a book</span>
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#050505] text-[#d8ab4e]"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* picks */}
      <section className="px-5 pt-9">
        <div className={"text-[11px] font-bold uppercase tracking-[0.24em] " + GOLD}>On the front table</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[34px] font-semibold leading-none tracking-[-0.04em]">Staff <span className={"text-[46px] font-normal tracking-normal " + GOLD} style={script}>picks</span></h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] text-[#9a9488]">All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="picks" className="mt-5 grid grid-cols-2 gap-3">
          {PICKS.map(p => (
            <div key={p.k} className="relative h-[220px] overflow-hidden rounded-[22px] border border-white/10">
              <img src={img(p.k)} className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-black/95 via-black/20 to-transparent" />
              <span className="absolute left-3 top-3 rounded-full border border-white/20 bg-black/45 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider backdrop-blur-md">{p.tag}</span>
              <div className="absolute inset-x-3 bottom-3">
                <div className="text-[18px] font-semibold leading-tight tracking-[-0.03em]">{p.name}</div>
                <div className="text-[12px] text-[#f3efe6]/60">{p.note}</div>
                <div className={"mt-1 text-[13px] font-bold " + GOLD}>{p.price}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* hours + perks */}
      <section className="px-5 pt-8">
        <BackgroundGradient className="rounded-[22px] bg-[#101010] p-5">
          <div className="flex items-center gap-2 text-[13px] font-semibold uppercase tracking-[0.2em] text-[#9a9488]"><IconClock size={16} /> Opening hours</div>
          <div className="mt-2 divide-y divide-white/10">
            {HOURS.map(([d, h]) => (
              <div key={d} className="flex justify-between py-2 text-[15px]"><span>{d}</span><span className={GOLD}>{h}</span></div>
            ))}
          </div>
          <div className="mt-3 grid grid-cols-2 gap-2 text-[13px]">
            {[[IconRefresh, "Trade in your books"], [IconCoffee, "Coffee upstairs"]].map(([I, l]: any) => (
              <div key={l} className="flex items-center gap-2 rounded-2xl border border-white/10 bg-white/5 px-3 py-3"><I size={20} className="text-[#d8ab4e]" /><span className="text-[#f3efe6]/80">{l}</span></div>
            ))}
          </div>
        </BackgroundGradient>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[13px] text-[#9a9488]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> 14 Alder Lane, 1st floor</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siInstagram" size={20} color="#9a9488" /><Logo name="siVisa" size={22} color="#9a9488" /><Logo name="siApplepay" size={28} color="#9a9488" />
        </span>
      </footer>
    </div>
  );
}
