import { IconBattery3, IconBolt, IconDeviceMobile, IconDroplet, IconPhoneCall, IconPlug, IconShieldCheck, IconStarFilled, IconTool } from "@tabler/icons-react";
import { WobbleCard } from "@/components/ui/wobble-card";
import { Button as MovingButton } from "@/components/ui/moving-border";
import { Meteors } from "@/components/ui/meteors";
import { Logo } from "../Logo";

const SERVICES = [
  { icon: IconDeviceMobile, name: "Screen repair", time: "30 min", price: "from $59" },
  { icon: IconBattery3, name: "Battery", time: "20 min", price: "from $39" },
  { icon: IconPlug, name: "Charging port", time: "40 min", price: "from $45" },
  { icon: IconDroplet, name: "Water damage", time: "same day", price: "from $69" },
];

export function RepairAfter() {
  return (
    <div className="light min-h-[1250px] bg-[#f5f8ff] text-[#0f1b33]">
      <nav className="flex items-center justify-between px-5 py-4">
        <div className="flex items-center gap-2 text-[19px] font-extrabold"><IconTool className="text-blue-600" /> Quick<span className="text-blue-600">Fix</span></div>
        <span className="flex items-center gap-1 rounded-full bg-blue-100 px-3 py-1 text-[12px] font-bold text-blue-700"><IconStarFilled size={13} /> 4.8 · 900 reviews</span>
      </nav>
      <div className="px-4">
        <WobbleCard containerClassName="bg-gradient-to-br from-blue-600 to-indigo-700 rounded-[26px]" className="px-6 py-9">
          <h1 id="headline" className="text-[38px] font-extrabold leading-[1.06] tracking-tight text-white">Cracked screen?<br /><span className="text-sky-200">Fixed in 30&nbsp;min.</span></h1>
          <p className="mt-3 text-[15px] leading-relaxed text-blue-100">Phones, tablets and laptops. Original parts, 6-month warranty.</p>
        </WobbleCard>
      </div>
      <div id="call" className="px-4 pt-5">
        <MovingButton as="div" borderRadius="1rem" containerClassName="h-14 w-full" borderClassName="bg-[radial-gradient(#38bdf8_40%,transparent_60%)]"
          className="gap-2 border-blue-600 bg-blue-600 text-[18px] font-bold text-white"><IconPhoneCall size={20} /> Call 555-0142</MovingButton>
      </div>
      <div className="flex gap-2 px-4 pt-4 text-[12px] font-semibold text-slate-600">
        <span className="flex flex-1 items-center justify-center gap-1 rounded-xl bg-white py-2.5 shadow-sm"><IconShieldCheck size={15} className="text-blue-600" /> 6-mo warranty</span>
        <span className="flex flex-1 items-center justify-center gap-1 rounded-xl bg-white py-2.5 shadow-sm"><IconBolt size={15} className="text-blue-600" /> Walk-ins OK</span>
        <span className="flex flex-1 items-center justify-center gap-1 rounded-xl bg-white py-2.5 shadow-sm"><Logo name="siWhatsapp" size={14} /> WhatsApp</span>
      </div>
      <h3 className="px-5 pb-3 pt-7 text-[21px] font-bold tracking-tight">Repairs &amp; prices</h3>
      <div id="services" className="space-y-2.5 px-4">
        {SERVICES.map(({ icon: I, name, time, price }) => (
          <div key={name} className="flex items-center gap-3 rounded-2xl bg-white p-3.5 shadow-[0_3px_12px_rgba(15,27,51,0.06)]">
            <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-50 text-blue-600"><I size={24} /></div>
            <div className="flex-1"><div className="text-[15px] font-bold">{name}</div><div className="text-[12px] text-slate-500">{time}</div></div>
            <div className="text-[15px] font-extrabold text-blue-600">{price}</div>
          </div>
        ))}
      </div>
      <div className="relative mx-4 mt-5 overflow-hidden rounded-2xl bg-slate-900 p-5 text-white">
        <Meteors number={14} />
        <div className="relative text-[18px] font-bold">No fix, no fee.</div>
        <div className="relative mt-1 text-[13px] text-slate-400">If we can't repair it, you don't pay a thing.</div>
      </div>
      <div className="flex items-center justify-center gap-2 py-6 text-[12px] text-slate-500">
        Mon–Sat 9am–7pm · <Logo name="siVisa" size={22} /><Logo name="siMastercard" size={22} /><Logo name="siPaypal" size={18} />
      </div>
    </div>
  );
}
