// Wren Street Flowers (made-up florist): calm navy-on-cloud editorial redesign, theme
// "Navy on cloud" (Inter with a Pinyon Script accent), real flower photography.
import { IconArrowRight, IconArrowUpRight, IconClock, IconMapPin, IconMenu2, IconTruckDelivery, IconLeaf } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const sans = { fontFamily: '"Inter Variable", sans-serif' };
const script = { fontFamily: '"Pinyon Script", cursive' };

const BOUQUETS = [
  { k: "florist-jar", name: "The Blush", note: "Garden roses · eucalyptus", price: 48 },
  { k: "florist-tulips", name: "Spring Tulips", note: "20 stems · seasonal", price: 39 },
  { k: "florist-moody", name: "After Dark", note: "Ranunculus · anemone", price: 62 },
  { k: "florist-sun", name: "Sunday Sun", note: "Sunflowers · wildflowers", price: 42 },
];

export function FloristAfter() {
  return (
    <div className="bg-[#f4f7fb] pb-2 text-[#0d1b2e]" style={sans}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden text-white">
        <img src={img("florist-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[50%_35%]" />
        <div className="absolute inset-0 bg-gradient-to-b from-[#0d1b2e]/60 via-[#0d1b2e]/20 to-[#0d1b2e]/95" />
        <div className="absolute inset-x-0 bottom-0 h-[62%] bg-gradient-to-t from-[#0d1b2e]/90 via-[#0d1b2e]/60 to-transparent" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="text-[13px] font-semibold uppercase tracking-[0.3em]">Wren Street</div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/25 bg-white/15 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md">Shop</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/25 bg-white/15 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/25 bg-[#0d1b2e]/35 px-3 py-1.5 text-[12px] font-semibold backdrop-blur-md">
            <span className="h-2 w-2 rounded-full bg-[#9fd3e0] shadow-[0_0_10px_#9fd3e0]" /> Same-day delivery before 2pm
          </span>
          <h1 id="headline" className="mt-3 text-[50px] font-semibold leading-[1] tracking-[-0.045em]">
            Flowers that<br /><span className="text-[64px] font-normal leading-[1.1] tracking-normal text-[#9fd3e0]" style={script}>say it for you</span>
          </h1>
          <p className="mt-1 max-w-[330px] text-[15px] leading-relaxed text-white/75">Hand-tied bouquets from the market that morning, delivered across town.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#9fd3e0_40%,transparent_60%)]"
              className="justify-between border-white/30 bg-[#f4f7fb] px-5 text-[17px] font-semibold text-[#0d1b2e]">
              Order for today
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#0d1b2e] text-white"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* bouquets */}
      <section className="px-5 pt-9">
        <div className="text-[11px] font-bold uppercase tracking-[0.24em] text-[#167bb6]">This week's bouquets</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[34px] font-semibold leading-none tracking-[-0.045em]">Fresh <span className="text-[46px] font-normal tracking-normal text-[#167bb6]" style={script}>picks</span></h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] font-semibold text-[#5b6b80]">See all <IconArrowUpRight size={15} /></span>
        </div>
        <div id="bouquets" className="mt-5 grid grid-cols-2 gap-3">
          {BOUQUETS.map(b => (
            <div key={b.k} className="relative h-[230px] overflow-hidden rounded-[22px] shadow-[0_10px_30px_-18px_rgba(13,27,46,0.5)]">
              <img src={img(b.k)} className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0d1b2e]/90 via-[#0d1b2e]/10 to-transparent" />
              <span className="absolute right-3 top-3 rounded-full border border-white/30 bg-[#0d1b2e]/45 px-2.5 py-1 text-[12px] font-bold text-white backdrop-blur-md">${b.price}</span>
              <div className="absolute inset-x-3 bottom-3 text-white">
                <div className="text-[17px] font-semibold leading-tight tracking-[-0.02em]">{b.name}</div>
                <div className="mt-0.5 text-[12px] text-white/70">{b.note}</div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* how it works */}
      <section className="px-5 pt-8">
        <div className="rounded-[22px] border border-[#0d1b2e]/10 bg-white p-5">
          <div className="text-[30px] leading-none text-[#167bb6]" style={script}>How it works</div>
          <div className="mt-3 divide-y divide-[#0d1b2e]/10">
            {[[IconLeaf, "Pick a bouquet or say “florist's choice”"], [IconClock, "Order by 2pm for today"], [IconTruckDelivery, "Hand-delivered with your note"]].map(([I, l]: any) => (
              <div key={l} className="flex items-center gap-3 py-2.5 text-[15px]"><span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#e6eef7] text-[#167bb6]"><I size={17} /></span>{l}</div>
            ))}
          </div>
        </div>
      </section>

      {/* weddings card */}
      <section className="px-5 pt-8">
        <div className="relative h-[240px] overflow-hidden rounded-[26px] text-white">
          <img src={img("florist-pink")} className="absolute inset-0 h-full w-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#0d1b2e]/85 to-transparent" />
          <div className="absolute inset-x-5 bottom-5">
            <div className="text-[30px] font-semibold leading-[1.02] tracking-[-0.045em]">Weddings & events.</div>
            <div className="text-[40px] leading-[1.1] text-[#9fd3e0]" style={script}>Let's talk flowers</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[13px] text-[#5b6b80]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> 31 Wren Street</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siInstagram" size={20} color="#5b6b80" /><Logo name="siVisa" size={22} color="#5b6b80" /><Logo name="siApplepay" size={28} color="#5b6b80" />
        </span>
      </footer>
    </div>
  );
}
