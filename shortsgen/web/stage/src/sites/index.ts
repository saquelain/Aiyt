// The "after" side of every makeover: one React page per site id (shortsgen/web/sites/<id>/).
import type { ComponentType } from "react";
import { BakeryAfter } from "./bakery";
import { GymAfter } from "./gym";
import { RepairAfter } from "./repair";

export const SITES: Record<string, { After: ComponentType }> = {
  bakery: { After: BakeryAfter },
  gym: { After: GymAfter },
  repair: { After: RepairAfter },
};
