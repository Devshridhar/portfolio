# Devshri Dhar: portfolio

A multi-page 3D "museum" portfolio: Next.js, a ray-marched liquid guide (raw WebGL), GSAP + Lenis scroll animation, and a Gemini-powered chat.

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
