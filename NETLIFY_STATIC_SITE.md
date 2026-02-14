# Deploying the Static Site to Netlify

The **froject-site** repo is a static Astro frontend that pulls content from Ghost at build time. Deploy it to Netlify for free.

## 1. Push the static site repo

If you haven't already, push `froject-site` to GitHub (e.g. `github.com/yourusername/froject-site`).

## 2. Create a Netlify site

1. Go to [app.netlify.com](https://app.netlify.com) and sign in.
2. **Add new site** → **Import an existing project**.
3. Connect GitHub and choose the `froject-site` repo.
4. Build settings (from `netlify.toml`):
   - **Build command:** `npm run build`
   - **Publish directory:** `dist`
5. Click **Deploy site**. The first build may fail if Ghost env vars are missing (see below).

## 3. Environment variables

In Netlify: **Site settings** → **Environment variables** → **Add variable** (or **Add from .env**).

Add:

| Variable | Value | Notes |
|----------|--------|--------|
| `GHOST_API_URL` | Your Ghost URL | Must be reachable from the internet (e.g. Cloudflare Tunnel URL). No trailing slash. |
| `GHOST_CONTENT_KEY` | Content API key | From Ghost Admin → Settings → Integrations → your integration. |

Without these, the build runs but the site will have no posts. For Netlify to fetch content, Ghost must be reachable at `GHOST_API_URL` (see **Making Ghost reachable** below).

## 4. Build hook (optional, for auto-rebuilds)

To rebuild the static site whenever you publish or update a post in Ghost:

1. In Netlify: **Site settings** → **Build & deploy** → **Build hooks** → **Add build hook**.
   - Name: e.g. `Ghost publish`
   - Branch: `main` (or your default)
   - Copy the webhook URL.
2. In Ghost Admin: **Settings** → **Integrations** → **Webhooks** → **Add webhook**.
   - Event: **Post published** (and optionally **Post updated**).
   - URL: paste the Netlify build hook URL.

After that, each publish/update in Ghost triggers a new Netlify build and your live site updates.

## Making Ghost reachable from Netlify

Netlify builds run on Netlify’s servers, so they must be able to call your Ghost API. If Ghost runs on your home machine:

1. **Option A – Cloudflare Tunnel (recommended)**  
   Expose Ghost with a Cloudflare Tunnel so it has a public HTTPS URL. In Netlify, set `GHOST_API_URL` to that URL (e.g. `https://ghost.yourdomain.com` or the `*.trycloudflare.com` URL). See `CLOUDFLARE_TUNNEL_FOR_GHOST.md` in this repo.

2. **Option B – Build locally**  
   Run `npm run build` on your own machine (where Ghost is reachable at `http://localhost:2368`), then deploy the `dist/` folder to Netlify manually (e.g. drag-and-drop in Netlify’s **Deploys** tab). No tunnel needed, but no automatic rebuilds from webhooks.

3. **Option C – Ghost on a VPS**  
   Run Ghost on a small VPS with a public URL and set `GHOST_API_URL` to that. Then Netlify can always reach it.

## Summary

- **froject** = Ghost (CMS) – you run it (Docker at home or on a server).
- **froject-site** = Static site (Astro) – Netlify builds and hosts it; build fetches content from Ghost via `GHOST_API_URL` and `GHOST_CONTENT_KEY`.
