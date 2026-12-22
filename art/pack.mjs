// Shrinks the Blender exports for the web. Usage: node art/pack.mjs <bake folder>
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import { mkdirSync, readdirSync, statSync } from "node:fs";
import sharp from "sharp";
const from = process.argv[2], to = "public/world";
const run = promisify(execFile);
mkdirSync(to, { recursive: true });
let total = 0;
await Promise.all(readdirSync(from).map(async (f) => {
  if (f.endsWith(".glb")) {
    const tmp = `${from}/_${f}`.replace(".glb", ".tmp.glb");
    if (f.startsWith("_")) return;
    await run("npx", ["--yes", "@gltf-transform/cli", "webp", `${from}/${f}`, tmp, "--quality", "85"]);
    if (f === "zari.glb") await run("npx", ["--yes", "@gltf-transform/cli", "resize", tmp, tmp, "--pattern", "skin_{orm,nor}*", "--width", "1024", "--height", "1024"]);
    await run("npx", ["--yes", "@gltf-transform/cli", "meshopt", tmp, `${to}/${f}`, "--level", "medium"]);
    total += statSync(`${to}/${f}`).size;
  } else if (f.endsWith(".png")) {
    const s = sharp(`${from}/${f}`);
    const { width } = await sharp(`${from}/${f}`).metadata();
    await s.clone().webp({ quality: 84 }).toFile(`${to}/${f.replace(".png", ".webp")}`);
    await s.clone().resize(Math.min(1024, width)).webp({ quality: 80 }).toFile(`${to}/${f.replace(".png", "-s.webp")}`);
    total += statSync(`${to}/${f.replace(".png", ".webp")}`).size;
  }
}));
console.log(`packed, ${(total / 1e6).toFixed(2)} MB for a desktop visit`);
