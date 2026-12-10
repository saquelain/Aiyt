import "@fontsource-variable/inter";
import "@fontsource-variable/jetbrains-mono";
import { createRoot } from "react-dom/client";
import "./index.css";
import { Stage } from "./Stage";

// load the bundled fonts before the first render, so the stage measures final layout
Promise.all([
  document.fonts.load('400 16px "Inter Variable"'),
  document.fonts.load('800 16px "Inter Variable"'),
  document.fonts.load('400 16px "JetBrains Mono Variable"'),
]).finally(() => createRoot(document.getElementById("root")!).render(<Stage ep={window.__EP__} />));
