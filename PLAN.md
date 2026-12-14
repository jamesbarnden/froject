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

## Next: Automated Ghost backups (spec, ready to implement)

> **Status:** Agreed, not started. Implementation was deferred because it has to be built and tested on the Raspberry Pi, which was not reachable from the machine where this was planned. Any agent can pick this up from this section alone.

### Why
All site content (posts, pages, images, settings) exists only in Ghost's Docker volumes on the Pi. The static site in `froject-site` is generated from them, so losing them loses the site's source. There is currently no backup.

### Environment facts (verify before relying on them)
- Everything runs on a **Raspberry Pi**: Ghost + MySQL (this repo's `docker-compose.yml`) and the deploy (`froject-site/publish.sh`).
- `froject` and `froject-site` are sibling folders on the Pi.
- Runs **unattended**: nobody watches `publish.sh`. Scripts must never prompt, and must work with a minimal `PATH` (`froject-site/publish.sh` already calls `node` directly instead of `npm` for this reason).
- The Pi's SD card is small. A **4TB external volume** is attached and should hold anything large. **Its mount path is unknown: ask the user.**
- Compose services: `ghost` (content at `/var/lib/ghost/content`) and `db` (`mysql:8.0`, database `ghost`, root password in the container's `MYSQL_ROOT_PASSWORD` env var).

### Requirements
1. New script **`froject/backup.sh`** (bash, `set -euo pipefail`).
2. Each run creates a fresh folder **`$BACKUP_DIR/YYYY-MM-DD_HHMMSS/`** containing:
   - `ghost.sql.gz`: run `mysqldump --single-transaction` **inside the `db` container**, using the container's own `MYSQL_ROOT_PASSWORD`. Don't hardcode passwords.
   - `content.tar.gz`: archive of `/var/lib/ghost/content` taken from the `ghost` container (images, themes, settings). Stream it out with `docker compose exec -T ghost tar ...` so the volume name doesn't matter.
3. **`BACKUP_DIR`** is read from `froject/.env` (gitignored). Intended value: a new, dedicated folder on the 4TB volume, e.g. `<mount>/froject-backups`. Add `froject/.env.example` documenting it.
4. **Drive check:** refuse to run (non-zero exit, clear message) if `BACKUP_DIR` is not on a mounted external volume, e.g. by checking `findmnt -T "$BACKUP_DIR"` or `mountpoint` on the drive's mount. If the drive is unplugged, writing to the path would silently fill the SD card.
5. **Retention: keep the newest 15 backups** and delete older backup folders. Only delete folders matching the timestamp pattern.
6. Use `docker compose`, falling back to `docker-compose` if the plugin is missing. Use absolute paths.
7. If either step fails, delete that run's partial folder and exit non-zero. Never leave a half-written backup that looks complete.
8. **Hook into `froject-site/publish.sh`:** run the backup **first**, before building, while Ghost is guaranteed up. **If the backup fails, abort the publish.** Locate froject via `FROJECT_DIR`, defaulting to `../froject`.
9. Add a **Restore** section to `froject/README.md`: stop Ghost, load `ghost.sql.gz` into `db`, extract `content.tar.gz` into the `ghost` container's content folder, restart. Test it once against a throwaway copy.

### Acceptance criteria
- [ ] `./backup.sh` on the Pi produces both files in a new timestamped folder on the external drive.
- [ ] With the drive unmounted, it exits non-zero and writes nothing to the SD card.
- [ ] After 16 runs, exactly 15 backup folders remain.
- [ ] `publish.sh` stops before building if `backup.sh` fails.
- [ ] A restore from a backup into a fresh Ghost brings back posts and images.

### Caveats (tell the user, don't silently work around)
- **Same-drive risk:** if Ghost's Docker volumes are also on the 4TB drive, these backups won't survive that drive failing. They protect against bad upgrades, accidental deletion and corruption, not hardware loss. A second copy elsewhere (another disk or cloud) is a possible later step.
- **Disk usage:** each backup includes every image, and a backup happens on every publish. 15 full copies of the image library can be large, though fine on 4TB. Revisit if the library grows a lot.
- **Retention covers publishes, not days:** because it runs on every publish, 15 backups may cover only a short period during busy weeks.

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
- [ ] Automate backups of Ghost content: see **Next: Automated Ghost backups** above for the agreed spec
- [ ] Move Docker's storage off the Pi's SD card: Docker keeps volumes in `/var/lib/docker` by default, which is on the SD card. Move Docker's `data-root` (or bind-mount the Ghost/MySQL volumes) to the 4TB external volume.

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
