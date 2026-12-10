import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@fontsource-variable/inter-tight";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/pinyon-script";
import "@fontsource/monsieur-la-doulaise";
import "@fontsource-variable/archivo";
import "@fontsource/arimo";
import "@fontsource/arimo/700.css";
import "@fontsource-variable/unbounded";
import "@fontsource-variable/newsreader";
import "@fontsource-variable/newsreader/wght-italic.css";
import "@fontsource/league-gothic";
import "@fontsource/fanwood-text";
import "@fontsource/fanwood-text/400-italic.css";
import "@fontsource-variable/league-spartan";
import "devices.css/dist/devices.min.css";
import "@fontsource-variable/big-shoulders-display";
import "@fontsource/instrument-serif/400-italic.css";
import { createRoot } from "react-dom/client";
import "./index.css";
import { Stage } from "./Stage";
import { SITES } from "./sites";

// load the bundled fonts before the first render, so the stage measures final layout
const fonts = ['400 16px "Inter Variable"', '800 16px "Inter Variable"', '400 16px "JetBrains Mono Variable"',
  '600 16px "Geist Variable"', '400 16px "Geist Mono Variable"', '600 16px "Inter Tight Variable"',
  '400 16px "Instrument Serif"', 'italic 400 16px "Instrument Serif"', '400 16px "Pinyon Script"',
  '400 16px "Monsieur La Doulaise"', '600 16px "Archivo Variable"', '400 16px "Arimo"', '700 16px "Arimo"',
  '600 16px "Unbounded Variable"', '400 16px "Newsreader Variable"', 'italic 400 16px "Newsreader Variable"',
  '400 16px "League Gothic"', '400 16px "Fanwood Text"', 'italic 400 16px "Fanwood Text"', '600 16px "League Spartan Variable"', '800 16px "Big Shoulders Display Variable"'];
const root = createRoot(document.getElementById("root")!);
Promise.all(fonts.map(f => document.fonts.load(f))).finally(() => {
  // #preview=<site>: just the redesigned page at phone width, full length (design iteration)
  // #preview=<site>-<n>: theme variant n of that site (sites that have themes)
  const pv = location.hash.match(/^#preview=(\w+?)(?:-(\d+))?$/);
  if (pv) {
    document.documentElement.style.cssText = document.body.style.cssText = "width:416px;height:auto;overflow:visible";
    const After = SITES[pv[1]].After as any;
    root.render(<div className="dark w-[416px]"><After {...(pv[2] ? { variant: Number(pv[2]) } : {})} /></div>);
  } else root.render(<Stage ep={window.__EP__} />);
});
