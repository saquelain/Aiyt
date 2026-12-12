// Ashgrove Roastery (made-up coffee roaster): white editorial redesign with one orange accent,
// theme "Hot orange" (Unbounded headings, Arimo body), real coffee photography.
import { IconArrowRight, IconArrowUpRight, IconFlame, IconMapPin, IconMenu2, IconTruckDelivery, IconRepeat } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const disp = { fontFamily: '"Unbounded Variable", sans-serif' };
const body = { fontFamily: '"Arimo", sans-serif' };
const OR = "text-[#fba92c]";

const BEANS = [
  { k: "roast-beans", name: "Ethiopia Guji", notes: "Peach · jasmine · honey", price: 18, tag: "Light" },
  { k: "roast-porta", name: "House Espresso", notes: "Cocoa · caramel · hazelnut", price: 15, tag: "Bestseller" },
  { k: "roast-latte", name: "Colombia Huila", notes: "Red apple · brown sugar", price: 17, tag: "Medium" },
  { k: "roast-flat", name: "Night Shift Decaf", notes: "Toffee · dark plum", price: 16, tag: "Decaf" },
];

export function RoasteryAfter() {
  return (
    <div className="bg-white pb-2 text-black" style={body}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden text-white">
        <img src={img("roast-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[45%_50%]" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/65 via-black/25 to-black/85" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="text-[15px] font-semibold tracking-[-0.03em]" style={disp}>ashgrove<span className={OR}>.</span></div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/25 bg-white/10 px-3.5 py-1.5 text-[12px] font-bold backdrop-blur-md">Shop</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/25 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-black/30 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.18em] backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-[#fba92c] shadow-[0_0_10px_#fba92c]" /> Small-batch · roasted weekly
          </span>
          <h1 id="headline" className="mt-3 text-[40px] font-semibold leading-[1.06] tracking-[-0.035em]" style={disp}>
            Roasted on<br /><span className={OR}>Tuesday.</span><br />In your cup by Friday.
          </h1>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#ffffff_40%,transparent_60%)]"
              className="justify-between border-white/20 bg-[#fba92c] px-5 text-[17px] font-bold text-black">
              Shop the beans
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-black text-[#fba92c]"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* marquee strip */}
      <div className="flex items-center justify-between border-b border-[#e3e3e3] px-5 py-3.5 text-[12px] font-bold uppercase tracking-[0.12em] text-[#565656]">
        <span className="flex items-center gap-1.5"><IconFlame size={15} className="text-[#e8901a]" /> Roasted to order</span>
        <span className="flex items-center gap-1.5"><IconTruckDelivery size={15} className="text-[#e8901a]" /> Free ship $30+</span>
      </div>

      {/* beans */}
      <section className="px-5 pt-8">
        <div className="text-[11px] font-bold uppercase tracking-[0.24em] text-[#e8901a]">This week's roasts</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[27px] font-semibold leading-none tracking-[-0.035em]" style={disp}>Pick your beans</h2>
          <span className="flex items-center gap-1 pb-0.5 text-[13px] font-bold text-[#565656]">All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="beans" className="mt-5 grid grid-cols-2 gap-3">
          {BEANS.map(b => (
            <div key={b.k} className="overflow-hidden rounded-[22px] bg-[#f6f6f6]">
              <div className="relative h-[150px]">
                <img src={img(b.k)} className="absolute inset-0 h-full w-full object-cover" />
                <span className="absolute left-2.5 top-2.5 rounded-full border border-white/40 bg-white/70 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider text-black backdrop-blur-md">{b.tag}</span>
              </div>
              <div className="px-3 pb-3 pt-2.5">
                <div className="text-[14px] font-semibold leading-tight tracking-[-0.04em]" style={disp}>{b.name}</div>
                <div className="mt-1 text-[12px] leading-snug text-[#565656]">{b.notes}</div>
                <div className="mt-2 flex items-center justify-between">
                  <span className="text-[15px] font-bold">${b.price}<span className="font-normal text-[#8a8a8a]"> / 250g</span></span>
                  <span className="flex h-7 w-7 items-center justify-center rounded-full bg-black text-white"><IconArrowRight size={14} /></span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* subscription */}
      <section className="px-5 pt-8">
        <div className="relative h-[250px] overflow-hidden rounded-[26px] text-white">
          <img src={img("roast-hands")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/35 to-transparent" />
          <span className="absolute left-5 top-5 inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/15 px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.16em] backdrop-blur-md"><IconRepeat size={14} /> Subscription</span>
          <div className="absolute inset-x-5 bottom-5">
            <div className="text-[23px] font-semibold leading-[1.12] tracking-[-0.03em]" style={disp}>Fresh beans every<br />two weeks. <span className={OR}>Skip anytime.</span></div>
            <div className="mt-2 text-[14px] text-white/70">From $14 a bag · roaster's choice or your favourite</div>
          </div>
        </div>
      </section>

      {/* visit */}
      <section className="px-5 pt-8">
        <div className="flex gap-3">
          <div className="relative h-[120px] w-[120px] shrink-0 overflow-hidden rounded-[20px]">
            <img src={img("roast-room")} className="absolute inset-0 h-full w-full object-cover" />
          </div>
          <div className="flex flex-col justify-center">
            <div className="text-[11px] font-bold uppercase tracking-[0.2em] text-[#e8901a]">Roastery café</div>
            <div className="mt-1 text-[18px] font-semibold leading-tight tracking-[-0.03em]" style={disp}>Watch the roaster, drink the result.</div>
            <div className="mt-1 text-[13px] text-[#565656]">Mon–Sat · 7am–4pm</div>
          </div>
        </div>
      </section>

      <footer className="mt-7 flex items-center justify-between border-t border-[#e3e3e3] px-5 py-6 text-[13px] text-[#565656]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> 14 Kiln Lane</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siInstagram" size={20} color="#565656" /><Logo name="siVisa" size={22} color="#565656" /><Logo name="siApplepay" size={28} color="#565656" />
        </span>
      </footer>
    </div>
  );
}
