// The "after" side of every makeover: one React page per site id (shortsgen/web/sites/<id>/).
import type { ComponentType } from "react";
import { BakeryAfter } from "./bakery";
import { BarAfter } from "./bar";
import { CabinsAfter } from "./cabins";
import { FloristAfter } from "./florist";
import { GymAfter } from "./gym";
import { RepairAfter } from "./repair";
import { RoasteryAfter } from "./roastery";

export const SITES: Record<string, { After: ComponentType }> = {
  bakery: { After: BakeryAfter },
  bar: { After: BarAfter },
  cabins: { After: CabinsAfter },
  florist: { After: FloristAfter },
  gym: { After: GymAfter },
  repair: { After: RepairAfter },
  roastery: { After: RoasteryAfter },
};
