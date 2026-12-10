import { IconArrowRight, IconBread, IconCake, IconClock, IconCoffee, IconCookie, IconMapPin, IconBaguette, IconStarFilled } from "@tabler/icons-react";
import { HeroHighlight, Highlight } from "@/components/ui/hero-highlight";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { BackgroundGradient } from "@/components/ui/background-gradient";
import { BentoGrid, BentoGridItem } from "@/components/ui/bento-grid";
import { Logo } from "../Logo";

const MENU = [
  { icon: IconBaguette, title: "Butter croissant", price: "$2.50" },
  { icon: IconBread, title: "Sourdough loaf", price: "$6.00" },
  { icon: IconCake, title: "Blueberry muffin", price: "$3.00" },
  { icon: IconCookie, title: "Choc-chip cookie", price: "$1.20" },
];

export function BakeryAfter() {
  return (
    <div className="light min-h-[1300px] bg-[#fbf6ef] text-[#2b1d14]">
      <nav className="flex items-center justify-between px-5 py-4">
        <div className="flex items-center gap-2 text-[19px] font-extrabold tracking-tight"><IconBread className="text-amber-600" /> Crumb<span className="text-amber-600">&amp;</span>Co</div>
        <Logo name="siInstagram" size={20} />
      </nav>
      <HeroHighlight containerClassName="h-auto items-start bg-[#fbf6ef] py-6" className="px-5">
        <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-[12px] font-bold text-amber-800"><IconClock size={14} /> Open today 7am – 6pm</span>
        <h1 id="headline" className="mt-4 text-[40px] font-extrabold leading-[1.08] tracking-[-0.04em]">
          Fresh bread, baked at <Highlight className="from-amber-300 to-orange-300 text-[#2b1d14]">6&nbsp;AM.</Highlight>
        </h1>
        <p className="mt-3 text-[16px] leading-relaxed text-[#6b5646]">Small-batch sourdough, flaky croissants and cakes made to order. A family recipe since 1987.</p>
        <div id="cta" className="mt-6">
          <MovingButton as="div" borderRadius="1rem" containerClassName="h-14 w-full" borderClassName="bg-[radial-gradient(#f59e0b_40%,transparent_60%)]"
            className="gap-2 border-[#2b1d14] bg-[#2b1d14] text-[17px] font-bold text-white">Order for pickup <IconArrowRight size={18} /></MovingButton>
        </div>
      </HeroHighlight>
      <div className="px-5 pt-2">
        <BackgroundGradient className="flex items-center gap-4 rounded-[22px] bg-white p-5">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-amber-300 to-orange-400 text-white"><IconBread size={36} /></div>
          <div><div className="text-[17px] font-bold">Sourdough of the day</div><div className="text-[14px] text-[#6b5646]">Out of the oven at 6:00 · $6</div></div>
        </BackgroundGradient>
      </div>
      <h3 className="px-5 pb-3 pt-7 text-[22px] font-bold tracking-tight">Today's favourites</h3>
      <div id="menu" className="px-5">
        <BentoGrid className="grid-cols-2 gap-3 md:grid-cols-2 md:auto-rows-auto">
          {MENU.map(({ icon: I, title, price }) => (
            <BentoGridItem key={title} className="space-y-2 rounded-2xl p-4"
              header={<div className="flex h-12 w-12 items-center justify-center rounded-xl bg-amber-100 text-amber-700"><I size={26} /></div>}
              title={<span className="text-[15px] text-[#2b1d14]">{title}</span>}
              description={<span className="text-[15px] font-extrabold text-amber-600">{price}</span>} />
          ))}
        </BentoGrid>
      </div>
      <div className="mx-5 mt-6 rounded-2xl bg-[#2b1d14] p-5 text-[#fbf6ef]">
        <div className="flex gap-0.5 text-amber-300">{[0, 1, 2, 3, 4].map(i => <IconStarFilled key={i} size={16} />)}</div>
        <p className="mt-2 text-[15px] leading-relaxed">"The croissants are dangerously good. I come every Saturday."</p>
        <p className="mt-1 text-[12px] text-amber-200/70">Priya, regular since 2021</p>
      </div>
      <div className="mx-5 mt-6 flex items-center justify-between rounded-2xl bg-white p-4 text-[13px] text-[#6b5646]">
        <span className="flex items-center gap-1"><IconMapPin size={16} /> 12 Baker Lane</span>
        <span className="flex items-center gap-2"><Logo name="siVisa" size={22} /><Logo name="siMastercard" size={22} /><Logo name="siGooglepay" size={26} /><Logo name="siApplepay" size={26} /></span>
      </div>
      <div className="flex items-center justify-center gap-1 py-6 text-[13px] text-[#6b5646]"><IconCoffee size={16} /> Coffee from 7am</div>
    </div>
  );
}
