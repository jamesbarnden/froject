# Froject — Personal Photography & Blog Website

## Overview

A personal website for photography and writing. Ghost CMS is used as a headless content editor, Astro generates a static frontend, and Netlify hosts the public site for free.

Ghost runs locally (via Docker) and only needs to be running when you want to edit content or rebuild the site.

---

## Architecture

```
┌──────────────────────────────────┐
│  Your Computer (Docker)          │
│  ┌────────────┐  ┌────────────┐ │
│  │   Ghost    │  │   MySQL    │ │
│  │ (editor +  │  │ (database) │ │
│  │ Content    │  │            │ │
│  │    API)    │  │            │ │
│  └────────────┘  └────────────┘ │
└──────────┬───────────────────────┘
           │  Content API (localhost:2368)
           ▼
┌──────────────────────────────────┐
│  Astro (static site generator)   │
│  Fetches posts + pages at build  │
│  Outputs plain HTML/CSS/images   │
└──────────┬───────────────────────┘
           │  dist/ folder
           ▼
┌──────────────────────────────────┐
│  Netlify (free static hosting)   │
│  https://jamesbarnden.xyz        │
└──────────────────────────────────┘
```

---

## Completed

### Phase 1: Local Ghost CMS setup (Mac)
- [x] Install Docker Desktop
- [x] Set up Ghost + MySQL with Docker Compose (`docker-compose.yml`)
- [x] Create admin account, explore Ghost editor
- [x] Create test posts with gallery card and featured images
- [x] Install and configure the Edge theme
- [x] Customise Edge theme to show post titles on homepage

### Phase 2: Headless CMS + Static frontend
- [x] Set up Astro project (`froject-site/`)
- [x] Create Ghost Content API client (`src/lib/ghost.ts`)
- [x] Build homepage with photo grid layout pulling from Ghost posts
- [x] Build dynamic post pages (`[slug].astro`) rendering Ghost HTML
- [x] Build About page pulling from Ghost "About this site" page
- [x] Add site header with navigation (Home, About)
- [x] Add 404 page

### Phase 3: Public hosting on Netlify
- [x] Deploy Astro static site to Netlify (`calmlife.netlify.app`)
- [x] Set up local build + Netlify CLI deploy workflow (`publish.sh`)
- [x] Configure Netlify environment variables for Ghost API

### Phase 4: Remote access to Ghost admin
- [x] Set up Cloudflare Tunnel to expose Ghost Content API
- [x] Document Cloudflare Tunnel setup (`CLOUDFLARE_TUNNEL_FOR_GHOST.md`)
- [x] Document Tailscale option (`TAILSCALE_SETUP.md`)

### Phase 5: Polish & custom domain
- [x] Buy custom domain (`jamesbarnden.xyz` via Porkbun)
- [x] Configure DNS (Porkbun) and add domain to Netlify
- [x] HTTPS certificate provisioned automatically by Netlify
- [x] Add post-build image download script so images are served from Netlify
- [x] Add publish date display on homepage cards

---

## Current workflow

1. Start Docker Desktop and run `docker compose up -d` in the `froject/` repo
2. Open http://localhost:2368/ghost to create/edit content in Ghost
3. When happy, run `./publish.sh` in the `froject-site/` repo to build and deploy
4. Site is live at https://jamesbarnden.xyz

---

## Next: Migrate to Windows PC

See `WINDOWS_SETUP.md` for the full guide. Summary:

### On your Mac (before you start)
1. Export content from Ghost: Settings → Advanced → Export (JSON file)
2. Export media: Settings → Advanced → Export media (ZIP file)
3. Download Edge theme: Settings → Design → Change theme → "..." on Edge → Download

### On your Windows PC
1. Install Docker Desktop (with WSL 2)
2. Install Git, Node.js (LTS), and Netlify CLI (`npm install -g netlify-cli`)
3. Clone both repos: `froject` and `froject-site`
4. Start Ghost: `docker compose up -d` in the `froject/` folder
5. Import content, media, and theme into Ghost
6. Set up `.env` in `froject-site/` with Ghost API URL and Content Key
7. Link Netlify: `netlify link` in the `froject-site/` folder
8. Test build and deploy: `./publish.sh` (or `bash publish.sh` on Windows)

After this, your Windows PC becomes the primary machine for editing and deploying.

---

## Future plans

### Content & design
- [ ] Clean up post titles (remove date prefixes, rely on publish date display)
- [ ] Write real About page content in Ghost
- [ ] Add more photography posts and galleries
- [ ] Customise Astro frontend styling (fonts, colours, spacing)
- [ ] Add tags/categories page to browse posts by topic
- [ ] Add individual post navigation (next/previous)
- [ ] Improve responsive design for mobile

### Infrastructure
- [ ] Set up Tailscale for remote Ghost admin access across devices
- [ ] Consider a permanent Cloudflare Tunnel for automated Netlify builds
- [ ] Set up Ghost webhook to auto-trigger Netlify rebuild on publish
- [ ] Automate backups of Ghost content (JSON export + images)

### Features to explore
- [ ] RSS feed for the blog
- [ ] Image optimisation (responsive sizes, lazy loading, WebP)
- [ ] SEO improvements (Open Graph tags, sitemap)
- [ ] Email subscription (Buttondown or similar — Ghost's Subscribe buttons don't work via Content API)
- [ ] Dark mode toggle

---

## Key files

| File / Folder | Purpose |
| --- | --- |
| `froject/docker-compose.yml` | Runs Ghost + MySQL locally |
| `froject/PLAN.md` | This file — project plan and progress |
| `froject/WINDOWS_SETUP.md` | Guide to migrate Ghost to Windows |
| `froject/TAILSCALE_SETUP.md` | Remote access via Tailscale |
| `froject/CLOUDFLARE_TUNNEL_FOR_GHOST.md` | Expose Ghost API via Cloudflare |
| `froject/NETLIFY_STATIC_SITE.md` | Netlify deployment guide |
| `froject-site/` | Astro frontend project |
| `froject-site/src/lib/ghost.ts` | Ghost Content API client |
| `froject-site/src/pages/index.astro` | Homepage (photo grid) |
| `froject-site/src/pages/[slug].astro` | Individual post pages |
| `froject-site/src/pages/about.astro` | About page (pulls from Ghost) |
| `froject-site/src/layouts/BaseLayout.astro` | Shared layout with header/footer |
| `froject-site/publish.sh` | Build locally and deploy to Netlify |

---

## Notes

- Ghost Content API key: stored in `froject-site/.env` (not committed to Git)
- Ghost admin: http://localhost:2368/ghost/#/signin (email + password login)
- Ghost strips membership/subscription elements from the Content API — Subscribe buttons won't appear on the static site
- The Edge theme customisation (showing post titles) is in `froject/edge-theme/`
