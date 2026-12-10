// Download the free Aceternity UI components this stage uses from Aceternity's own registry
// into src/components/ui (git-ignored). Their licence forbids redistributing the source files,
// and this repo is public, so the code is fetched at build time and never committed.
import fs from "node:fs";
import path from "node:path";

const COMPONENTS = [
  "spotlight-new", "sparkles", "background-beams", "moving-border", "text-generate-effect",
  "hover-border-gradient", "pointer-highlight", "code-block", "hero-highlight", "flip-words",
  "lamp", "background-gradient", "meteors", "bento-grid", "glowing-effect", "wobble-card",
  "infinite-moving-cards", "colourful-text", "noise-background",
];
const root = path.resolve(import.meta.dirname, "..");
const seen = new Set();

async function fetchItem(url) {
  if (seen.has(url)) return;
  seen.add(url);
  const res = await fetch(url);
  if (!res.ok) throw new Error(`${url}: HTTP ${res.status}`);
  const item = await res.json();
  if (item.error) throw new Error(`${url}: ${item.error}`);
  for (const f of item.files) {
    const out = path.join(root, "src", f.path.replace(/^components\//, "components/"));
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, f.content);
  }
  for (const dep of item.registryDependencies || []) {
    if (dep.startsWith("http")) await fetchItem(dep);
  }
}

const dir = path.join(root, "src", "components", "ui");
const have = COMPONENTS.every(c => fs.existsSync(path.join(dir, c + ".tsx")));
if (have && !process.argv.includes("--force")) {
  console.log("aceternity components already present");
} else {
  for (const c of COMPONENTS) await fetchItem(`https://ui.aceternity.com/registry/${c}.json`);
  console.log(`fetched ${seen.size} aceternity registry items`);
}
