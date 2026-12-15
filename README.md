# Froject

A self-hosted personal website with photography galleries and blog, powered by Ghost CMS.

## Quick Start

```bash
# Start Ghost (requires Docker)
docker compose up -d

# Access your site
open http://localhost:2368

# Access admin panel
open http://localhost:2368/ghost
```

## Documentation

| File | Purpose |
|------|---------|
| [PLAN.md](PLAN.md) | Project overview, tasks, and decisions |
| [WINDOWS_SETUP.md](WINDOWS_SETUP.md) | Setting up Ghost on Windows |
| [TAILSCALE_SETUP.md](TAILSCALE_SETUP.md) | Access Ghost from anywhere |
| [NETLIFY_STATIC_SITE.md](NETLIFY_STATIC_SITE.md) | Deploy static frontend to Netlify |
| [CLOUDFLARE_TUNNEL_FOR_GHOST.md](CLOUDFLARE_TUNNEL_FOR_GHOST.md) | Expose Ghost for Netlify builds |
| [admin/README.md](admin/README.md) | Site admin panel on the Pi (update, preview, deploy) |

## Static site (Netlify)

The **froject-site** repo is an Astro frontend that fetches content from this Ghost instance at build time. Deploy it to Netlify for free; see [NETLIFY_STATIC_SITE.md](NETLIFY_STATIC_SITE.md).

## Stack

- **Ghost** - Content management system
- **MySQL** - Database
- **Docker** - Containerization
- **Edge theme** - Photography-focused Ghost theme

## Backups and restore

Ghost is backed up nightly at 03:00 by the Pi's homelab backup (`/home/pi/backup.sh`) to `/media/pi/T7/pi-backups/YYYY-MM-DD/`, keeping the newest 7. For what's included, see **Backups** in [PLAN.md](PLAN.md).

### Restore Ghost from a backup (on the Pi)

> Not yet rehearsed: see "Restore drill" in PLAN.md. Restoring overwrites the current posts and images.

```bash
B=/media/pi/T7/pi-backups/2026-12-15        # pick the backup
cd ~/froject
docker compose stop ghost

# 1. Database: replaces Ghost's tables with the backup's
gunzip -c "$B/databases/ghost_mysql.sql.gz" | docker exec -i froject-db-1 mysql -u ghost -pghostdbpass ghost

# 2. Content (images, themes, settings): extract INTO the Docker volume.
#    Not onto the T7: it's exFAT and can't hold the theme symlinks.
V=$(sudo docker volume inspect froject_ghost_content -f '{{.Mountpoint}}')
sudo tar -C "$V" -xf "$B/app-state/ghost-content.tar"

# 3. Settings, only if ~/froject/.env is missing
[ -f .env ] || cp "$B/configs/froject/.env" .env

docker compose start ghost
```
Resized images (`images/size/`) aren't backed up. Ghost recreates them the first time each one is requested, so the first build after a restore is slower.
