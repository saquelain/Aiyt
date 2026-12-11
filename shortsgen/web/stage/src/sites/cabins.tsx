// Pine Hollow (made-up cabin rental): navy-and-rose editorial redesign, theme "Sleek modern"
// (Big Shoulders Display uppercase with Newsreader italic accents), real cabin photography.
import { IconArrowRight, IconArrowUpRight, IconBed, IconCalendar, IconFlame, IconMapPin, IconMenu2, IconUsers } from "@tabler/icons-react";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { BackgroundGradient } from "@/components/ui/background-gradient";
import { Logo } from "../Logo";

const img = (k: string) => `./img/${k}.jpg`;
const disp = { fontFamily: '"Big Shoulders Display Variable", sans-serif' };
const serif = { fontFamily: '"Newsreader Variable", serif' };
const ROSE = "text-[#e09aa2]";

const CABINS = [
  { k: "cabin-moss", name: "The Moss", sleeps: 2, price: 129, tag: "Couples" },
  { k: "cabin-hammock", name: "The Hammock", sleeps: 4, price: 169, tag: "Most booked" },
  { k: "cabin-fern", name: "The Fern", sleeps: 6, price: 219, tag: "Hot tub" },
  { k: "cabin-dusk", name: "The Ridge", sleeps: 8, price: 259, tag: "Groups" },
];

export function CabinsAfter() {
  return (
    <div className="bg-[#111c30] pb-2 text-[#f1ece6]" style={serif}>
      {/* hero */}
      <section className="relative h-[530px] overflow-hidden">
        <img src={img("cabin-hero")} className="absolute inset-0 h-full w-full scale-105 object-cover object-[50%_40%]" />
        <div className="absolute inset-0 bg-gradient-to-b from-[#111c30]/70 via-[#111c30]/25 to-[#111c30]" />
        <nav className="relative flex items-center justify-between px-5 pt-5">
          <div className="text-[22px] font-extrabold uppercase tracking-[0.06em]" style={disp}>Pine <span className={ROSE}>Hollow</span></div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-white/20 bg-white/10 px-3.5 py-1.5 text-[12px] font-semibold backdrop-blur-md" style={{ fontFamily: '"Archivo Variable"' }}>Stay</span>
            <span className="flex h-8 w-8 items-center justify-center rounded-full border border-white/20 bg-white/10 backdrop-blur-md"><IconMenu2 size={16} /></span>
          </div>
        </nav>
        <div className="absolute inset-x-0 bottom-0 px-5 pb-6">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-[#111c30]/50 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.2em] backdrop-blur-md" style={{ fontFamily: '"Archivo Variable"' }}><span className="h-2 w-2 rounded-full bg-[#e09aa2] shadow-[0_0_10px_#e09aa2]" /> 4 cabins · one quiet lake</span>
          <h1 id="headline" className="mt-2 text-[66px] font-extrabold uppercase leading-[0.9] tracking-[-0.01em]" style={disp}>
            Log off by<br /><span className={"text-[60px] font-normal normal-case italic tracking-[-0.02em] " + ROSE} style={serif}>the lake.</span>
          </h1>
          <p className="mt-2 max-w-[330px] text-[16px] leading-snug text-[#f1ece6]/75">Wood stoves, a private dock and nothing on the calendar. Two hours from the city.</p>
          <div id="cta" className="mt-5">
            <MovingButton as="div" borderRadius="1.1rem" duration={2400} containerClassName="h-[58px] w-full"
              borderClassName="bg-[radial-gradient(#f3c1c7_40%,transparent_60%)]"
              className="justify-between border-white/25 bg-[#9a4d55] px-5 text-[17px] font-semibold text-white" >
              <span className="flex items-center gap-2" style={{ fontFamily: '"Archivo Variable"' }}><IconCalendar size={18} /> Check dates</span>
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-white text-[#9a4d55]"><IconArrowRight size={18} /></span>
            </MovingButton>
          </div>
        </div>
      </section>

      {/* cabins */}
      <section className="px-5 pt-9">
        <div className={"text-[11px] font-bold uppercase tracking-[0.24em] " + ROSE} style={{ fontFamily: '"Archivo Variable"' }}>The cabins</div>
        <div className="mt-1 flex items-end justify-between">
          <h2 className="text-[42px] font-extrabold uppercase leading-none" style={disp}>Pick <span className={"font-normal normal-case italic " + ROSE} style={serif}>your</span> hideout</h2>
          <span className="flex items-center gap-1 pb-1 text-[13px] text-[#a59b91]">All <IconArrowUpRight size={15} /></span>
        </div>
        <div id="cabins" className="mt-5 grid grid-cols-2 gap-3">
          {CABINS.map(c => (
            <div key={c.k} className="relative h-[220px] overflow-hidden rounded-[22px] border border-white/10">
              <img src={img(c.k)} className="absolute inset-0 h-full w-full object-cover" />
              <div className="absolute inset-0 bg-gradient-to-t from-[#0b1322]/95 via-black/10 to-transparent" />
              <span className="absolute left-3 top-3 rounded-full border border-white/25 bg-white/15 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wider backdrop-blur-md" style={{ fontFamily: '"Archivo Variable"' }}>{c.tag}</span>
              <div className="absolute inset-x-3 bottom-3">
                <div className="text-[24px] font-extrabold uppercase leading-none" style={disp}>{c.name}</div>
                <div className="mt-1 flex items-center justify-between text-[13px]" style={{ fontFamily: '"Archivo Variable"' }}>
                  <span className="flex items-center gap-1 text-[#f1ece6]/70"><IconUsers size={14} /> {c.sleeps}</span>
                  <span className={"font-bold " + ROSE}>${c.price}<span className="font-normal text-[#f1ece6]/50">/night</span></span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* included */}
      <section className="px-5 pt-8">
        <BackgroundGradient className="rounded-[22px] bg-[#16233b] p-5">
          <div className="text-[30px] italic leading-tight">Every stay includes</div>
          <div className="mt-3 grid grid-cols-3 gap-2 text-center text-[13px]" style={{ fontFamily: '"Archivo Variable"' }}>
            {[[IconFlame, "Firewood"], [IconBed, "Linen"], [IconMapPin, "Dock + kayaks"]].map(([I, l]: any) => (
              <div key={l} className="rounded-2xl border border-white/10 bg-white/5 py-3"><I size={22} className="mx-auto text-[#e09aa2]" /><div className="mt-1 text-[#f1ece6]/80">{l}</div></div>
            ))}
          </div>
        </BackgroundGradient>
      </section>

      {/* story card */}
      <section className="px-5 pt-8">
        <div className="relative h-[240px] overflow-hidden rounded-[26px]">
          <img src={img("cabin-hero")} className="absolute inset-0 h-full w-full object-cover object-[50%_88%]" />
          <div className="absolute inset-0 bg-gradient-to-t from-[#111c30]/95 to-transparent" />
          <div className="absolute inset-x-5 bottom-5">
            <div className="text-[40px] font-extrabold uppercase leading-[0.95]" style={disp}>No wifi in the cabins.</div>
            <div className={"text-[30px] italic " + ROSE}>You're welcome.</div>
          </div>
        </div>
      </section>

      <footer className="flex items-center justify-between px-5 py-7 text-[13px] text-[#a59b91]" style={{ fontFamily: '"Archivo Variable"' }}>
        <span className="flex items-center gap-1"><IconMapPin size={16} /> Hollow Lake Rd</span>
        <span className="flex items-center gap-2.5">
          <Logo name="siInstagram" size={20} color="#a59b91" /><Logo name="siVisa" size={22} color="#a59b91" /><Logo name="siApplepay" size={28} color="#a59b91" />
        </span>
      </footer>
    </div>
  );
}
