# Devshri Dhar: portfolio

A multi-page 3D portfolio: a white museum sunk into a neon city, one floor per page, with Zari, a robot guide who talks. Next.js, three.js and Lenis; models and light come from Blender scripts; chat and speech from Gemini.

## Edit the content
Everything on the site lives in `content/profile.ts`.
- **Add a certificate:** put the image in `public/exhibits/` (WebP or JPG), then add an item to the right wing in `records`.
- **Add a skill / job / school:** add an entry to `skills`, `work` or `education`.
- **Contact form:** paste the Google Form link into `contactFormUrl`.

## Environment variables (Vercel → Project → Settings → Environment Variables)
| Name | Value |
| --- | --- |
| `GEMINI_API_KEY` | Google AI key used by the guide's chat |
| `GEMINI_MODEL` | optional, defaults to `gemini-flash-lite-latest` |

## Run locally
```bash
npm install
npm run dev
```

## Change the 3D world
Everything is modelled, textured and lit by Python scripts in `art/`, run by Blender without opening it. Work from `art/`, with `OUT` set to an empty folder outside the project.

First time only, fetch the scanned materials and weave the vest's brocade:
```bash
uv run --with requests python fetch_textures.py && uv run --with pillow --with numpy --with scipy python brocade.py
```
Look at a room before baking it (0 About, 1 Work, 2 Skills, 3 Awards, 4 Contact, 9 roof):
```bash
blender -b --factory-startup -P look.py -- 1 "$OUT/work.png"
```
Bake the rooms (`P`), their walls (`L`), the roof and the signs. `bk.sh` retries when the graphics memory is short:
```bash
bash bk.sh b:rim:2048:64 b:signs:1024:64 b:L0:2048:64 b:L1:2048:64 b:L2:2048:64 b:L3:2048:64 b:L4:2048:64 b:P0:2048:96 b:P1:2048:96 b:P2:2048:96 b:P3:2048:96 b:P4:2048:96
```
Zari, the build crew and the data cores:
```bash
bash bk.sh z:zari
```
The skyline, then its two web plates (save them as `public/world/sky_far.webp` and `sky_mid.webp`, plus half-size `-s` copies):
```bash
bash bk.sh s:far:4096:64 s:mid:4096:64 && uv run --with OpenEXR --with numpy --with pillow --with scipy python plate.py "$OUT"
```
From the project folder, pack the bakes for the web:
```bash
node art/pack.mjs "$OUT"
```
`still.py` renders the picture on the presenter medal card, `poster_vest.py` the vest on the East Vest billboard, `medal_cut.py` cuts the medal out of its photo. Billboard wording is in `world/posters.ts`.

The live parts (sky, rain, ring, camera, Zari's flight) are in `world/`; the opening where bots build the site is `world/build.ts`.

## Zari's voice
His fixed lines are in `content/lines.ts` and in each item's `guide` text. After changing one, record it (free Gemini quota is small, so rerun the next day if it stops):
```bash
node --env-file=.env.local art/voice.mjs
```
Lines without a recording are read by the visitor's own device.
