// Download the Unsplash photos listed in src/sites/photos.json into public/img (git-ignored).
// Unsplash License: free for commercial use, no attribution required. Fetched, not committed,
// to keep the public repo small. Skips files already present unless --force.
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const photos = JSON.parse(fs.readFileSync(path.join(root, "src/sites/photos.json"), "utf8"));
const dir = path.join(root, "public/img");
fs.mkdirSync(dir, { recursive: true });
let n = 0;
for (const [key, id] of Object.entries(photos)) {
  if (key.startsWith("_")) continue;
  const out = path.join(dir, key + ".jpg");
  if (fs.existsSync(out) && !process.argv.includes("--force")) continue;
  const res = await fetch(`https://images.unsplash.com/photo-${id}?w=900&q=80&fm=jpg&fit=crop`);
  if (!res.ok) throw new Error(`photo ${key} (${id}): HTTP ${res.status}`);
  fs.writeFileSync(out, Buffer.from(await res.arrayBuffer()));
  n++;
}
console.log(`photos: ${n} downloaded`);
