// Shrinks the Blender exports for the web. Usage: node art/pack.mjs <bake folder>
import { execFileSync } from "node:child_process";
import { mkdirSync, readdirSync, statSync } from "node:fs";
import sharp from "sharp";
const from = process.argv[2], to = "public/world";
mkdirSync(to, { recursive: true });
let total = 0;
for (const f of readdirSync(from)) {
  if (f.endsWith(".glb")) {
    const tmp = `${from}/_${f}`.replace(".glb", ".tmp.glb");
    if (f.startsWith("_")) continue;
    execFileSync("npx", ["--yes", "@gltf-transform/cli", "webp", `${from}/${f}`, tmp, "--quality", "85"], { stdio: "pipe" });
    execFileSync("npx", ["--yes", "@gltf-transform/cli", "meshopt", tmp, `${to}/${f}`, "--level", "medium"], { stdio: "pipe" });
    total += statSync(`${to}/${f}`).size;
  } else if (f.endsWith(".png")) {
    const s = sharp(`${from}/${f}`).median(3);
    const { width } = await sharp(`${from}/${f}`).metadata();
    await s.clone().webp({ quality: 84 }).toFile(`${to}/${f.replace(".png", ".webp")}`);
    await s.clone().resize(Math.min(1024, width)).webp({ quality: 80 }).toFile(`${to}/${f.replace(".png", "-s.webp")}`);
    total += statSync(`${to}/${f.replace(".png", ".webp")}`).size;
  }
}
console.log(`packed, ${(total / 1e6).toFixed(2)} MB for a desktop visit`);
