// Real brand logos from Simple Icons (CC0 SVG paths).
import * as si from "simple-icons";

export function Logo({ name, size = 20, color }: { name: string; size?: number; color?: string }) {
  const icon = (si as any)[name];
  if (!icon) throw new Error(`no simple-icon ${name}`);
  return (
    <svg role="img" viewBox="0 0 24 24" width={size} height={size} fill={color ?? `#${icon.hex}`}>
      <title>{icon.title}</title>
      <path d={icon.path} />
    </svg>
  );
}
