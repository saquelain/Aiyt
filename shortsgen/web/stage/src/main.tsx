import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import "@fontsource-variable/geist";
import "@fontsource-variable/geist-mono";
import "@fontsource-variable/inter-tight";
import "@fontsource/instrument-serif/400.css";
import "@fontsource/instrument-serif/400-italic.css";
import { createRoot } from "react-dom/client";
import "./index.css";
import { Stage } from "./Stage";
import { SITES } from "./sites";

// load the bundled fonts before the first render, so the stage measures final layout
const fonts = ['400 16px "Inter Variable"', '800 16px "Inter Variable"', '400 16px "JetBrains Mono Variable"',
  '600 16px "Geist Variable"', '400 16px "Geist Mono Variable"', '600 16px "Inter Tight Variable"',
  '400 16px "Instrument Serif"', 'italic 400 16px "Instrument Serif"'];
const root = createRoot(document.getElementById("root")!);
Promise.all(fonts.map(f => document.fonts.load(f))).finally(() => {
  // #preview=<site>: just the redesigned page at phone width, full length (design iteration)
  const pv = location.hash.match(/^#preview=(\w+)/);
  if (pv) {
    document.documentElement.style.cssText = document.body.style.cssText = "width:416px;height:auto;overflow:visible";
    const After = SITES[pv[1]].After;
    root.render(<div className="dark w-[416px]"><After /></div>);
  } else root.render(<Stage ep={window.__EP__} />);
});
