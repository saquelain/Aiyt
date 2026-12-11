// The Gilded Hour (made-up cocktail bar): black-and-gold editorial redesign, theme "Black & gold"
// (Archivo with a Monsieur La Doulaise script accent), real bar photography.
import { IconArrowRight, IconArrowUpRight, IconClock, IconMapPin, IconMenu2 } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const sans = { fontFamily: '"Archivo Variable", sans-serif' };
const script = { fontFamily: '"Monsieur La Doulaise", cursive' };
const GOLD = "text-[#d8ab4e]";

const DRINKS = [
  { k: "bar-pour", name: "Gilded Old Fashioned", note: "Bourbon · orange · smoke", price: "$16" },
  { k: "bar-smash", name: "Midnight Smash", note: "Rye · rosemary · honey", price: "$15" },
  { k: "bar-bramble", name: "Blackberry Bramble", note: "Gin · blackberry · lemon", price: "$14" },
  { k: "bar-spritz", name: "Blood Orange Spritz", note: "Aperitivo · bubbles", price: "$13" },
];
const HOURS = [["Tue – Thu", "5pm – 12am"], ["Fri – Sat", "5pm – 2am"], ["Sunday", "4pm – 11pm"]];

export function BarAfter() {
  return (
    <div className="bg-[#050505] pb-2 text-[#f3efe6]" style={sans}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden">
        <img src={img("bar-hero")} className="absolute inset-0 h-full w-full scale-110 object-cover" />
        <div className="absolute inset-0 bg-gradient-to-b from-black/70 via-black/35 to-[#050505]" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="text-[13px] font-semibold uppercase tracking-[0.32em]">The Gilded <span className={GOLD}>Hour</span></div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md">Menu</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/20 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-[#d8ab4e]/40 bg-black/40 px-3 py-1.5 text-[12px] font-semibold backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-[#d8ab4e] shadow-[0_0_10px_#d8ab4e]" /> Open tonight · from 5pm
          </span>
          <h1 id="headline" className="mt-3 text-[50px] font-semibold leading-[1] tracking-[-0.045em]">
            Cocktails worth<br /><span className={"text-[70px] font-normal leading-[1.05] tracking-normal " + GOLD} style={script}>staying up for.</span>
          </h1>
          <p className="mt-2 max-w-[330px] text-[15px] leading-relaxed text-[#f3efe6]/65">A low-lit room, a short menu of house cocktails and a bar that remembers your order.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#fff1c9_40%,transparent_60%)]"
              className="justify-between border-[#d8ab4e]/40 bg-[#d8ab4e] px-5 text-[17px] font-semibold text-[#050505]">
              Book a table
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#050505] text-[#d8ab4e]"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* signature drinks */}
      <section className="px-5 pt-9">
        <div className={"text-[11px] font-bold uppercase tracking-[0.24em] " + GOLD}>House signatures</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[36px] font-semibold leading-none tracking-[-0.04em]">Tonight's <span className={"text-[48px] font-normal tracking-normal " + GOLD} style={script}>pours</span></h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] font-semibold text-[#9a9488]">Full menu <IconArrowUpRight size={15} /></span>
        </div>
        <div id="menu" className="mt-5 grid grid-cols-2 gap-3">
          {DRINKS.map(d => (
            <div key={d.k} className="relative h-[220px] overflow-hidden rounded-[22px] border border-white/10">
              <img src={img(d.k)} className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-black/90 via-black/20 to-transparent" />
              <span className="absolute right-3 top-3 rounded-full border border-white/20 bg-black/40 px-2.5 py-1 text-[12px] font-bold text-[#d8ab4e] backdrop-blur-md">{d.price}</span>
              <div className="absolute inset-x-3 bottom-3">
                <div className="text-[17px] font-semibold leading-tight tracking-[-0.02em]">{d.name}</div>
                <div className="mt-0.5 text-[12px] text-[#f3efe6]/60">{d.note}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* hours */}
      <section className="px-5 pt-8">
        <div className="rounded-[22px] border border-[#d8ab4e]/30 bg-gradient-to-b from-[#16130c] to-[#0c0c0c] p-5 shadow-[0_0_40px_-18px_#d8ab4e]">
          <div className="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.2em] text-[#d8ab4e]"><IconClock size={15} /> Opening hours</div>
          <div className="mt-3 divide-y divide-white/10">
            {HOURS.map(([d, h]) => (
              <div key={d} className="flex justify-between py-2.5 text-[16px]"><span className="text-[#f3efe6]/70">{d}</span><span className="font-semibold">{h}</span></div>
            ))}
          </div>
        </div>
      </section>

      {/* the room */}
      <section className="px-5 pt-8">
        <div className="relative h-[250px] overflow-hidden rounded-[26px]">
          <img src={img("bar-room")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/90 to-transparent" />
          <div className="absolute inset-x-5 bottom-5">
            <div className="text-[30px] font-semibold leading-[1.02] tracking-[-0.04em]">Private room for 24.</div>
            <div className={"text-[44px] leading-[1] " + GOLD} style={script}>Birthdays, done right</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[13px] text-[#9a9488]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> 9 Lantern Row</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siInstagram" size={20} color="#9a9488" /><Logo name="siApplepay" size={28} color="#9a9488" />
        </span>
      </footer>
    </div>
  );
}
