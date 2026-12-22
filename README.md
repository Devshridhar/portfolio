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
The models are Python scripts in `art/`, run by Blender without opening it. From `art/`:
```bash
blender -b --factory-startup -P zari.py -- ../bake/zari.glb
```
```bash
for p in city signs rim L0 L1 L2 L3 L4 P0 P1 P2 P3 P4; do blender -b --factory-startup -P bake.py -- $p 2048 200 ../bake; done
```
`L0` to `L4` are the floors' walls and `P0` to `P4` what stands in the rooms. A full bake takes about half an hour on an M5. Then, from the project folder, pack it for the web:
```bash
node art/pack.mjs bake
```
`still.py` renders the picture on the presenter medal card.

The live parts (sky, rain, ring, camera) are in `world/`; the opening where bots build the site is `world/build.ts`.

## Zari's voice
Her fixed lines are in `content/lines.ts` and in each item's `guide` text. After changing one, record it (free Gemini quota is small, so rerun the next day if it stops):
```bash
node --env-file=.env.local art/voice.mjs
```
Lines without a recording are read by the visitor's own device.
