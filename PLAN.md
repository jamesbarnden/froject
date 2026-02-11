# Personal Photography & Blog Website Plan

## Overview

A self-hosted personal website with photography galleries and a blog, starting on your local home network with the option to expose to the internet later.

## Tasks

### Completed (Mac testing)
- [x] Install Docker Desktop on Mac
- [x] Set up Ghost CMS locally using Docker Compose
- [x] Explore the Ghost admin panel, create test posts with images
- [x] Decide on gallery approach (using posts with built-in gallery, Edge theme)

### Next: Migrate to Windows PC
- [ ] Export content from Mac (see "Migration Steps" below)
- [ ] Install Docker Desktop on Windows PC
- [ ] Copy `docker-compose.yml` to Windows
- [ ] Start Ghost on Windows
- [ ] Import content and images
- [ ] Upload Edge theme

### Later
- [ ] Set up Tailscale for remote access (see `TAILSCALE_SETUP.md`)
- [ ] Set up dedicated hosting hardware (Pi or mini PC) if desired
- [ ] (Optional) Configure Cloudflare Tunnel for public access

---

## Migration Steps: Mac to Windows

### Step 1: Export from Mac

**Export posts/pages/settings:**
1. Go to http://localhost:2368/ghost
2. Settings → Advanced → Import/Export
3. Click "Export your content" → downloads a `.json` file

**Export images:**
1. Same location: Settings → Advanced → Import/Export
2. Click "Export media" → downloads a `.zip` file

**Save the Edge theme:**
1. Settings → Design → Change theme
2. Click the "..." menu on Edge → "Download"
3. Saves the theme as a `.zip` file

**Files to transfer to Windows:**
- `ghost-export.json` (your content)
- `media-export.zip` (your images)
- `edge.zip` (the theme)
- `docker-compose.yml` (from this repo)

### Step 2: Transfer files

Options:
- USB drive
- Cloud storage (Google Drive, Dropbox, OneDrive)
- Email to yourself
- Git (push this repo, clone on Windows)

### Step 3: Set up on Windows

Follow `WINDOWS_SETUP.md` in this repo.

### Step 4: Import content

1. Create admin account on Windows Ghost
2. Settings → Advanced → Import → upload `.json` file
3. Settings → Advanced → Import → upload media `.zip`
4. Settings → Design → Upload theme → upload Edge `.zip`
5. Activate the Edge theme

Your site should now match what you had on Mac.

---

## Key Decisions to Make

### 1. What Hardware Will Host It?

You need something running 24/7 on your home network:

- **Your existing computer** - Fine for testing, but needs to stay on
- **Raspberry Pi 4/5** (~$50-100) - Low power, always-on, popular for self-hosting
- **Old laptop/desktop** - Repurpose existing hardware
- **Mini PC** (Intel NUC, etc.) - More powerful than Pi, still compact

**Recommendation:** Start on your current computer for testing, then move to a Raspberry Pi or mini PC for always-on hosting.

---

### 2. Which CMS Platform?

For a beginner wanting visual content management:

| Platform               | Pros                                                                | Cons                                     |
| ---------------------- | ------------------------------------------------------------------- | ---------------------------------------- |
| **Ghost**              | Beautiful editor, great for blogs with photos, modern               | Less gallery-focused                     |
| **WordPress**          | Huge plugin ecosystem, many gallery plugins, very beginner-friendly | Can feel bloated, needs more maintenance |
| **PhotoPrism + Ghost** | PhotoPrism excels at photo management, Ghost for blog               | Two systems to maintain                  |

**Recommendation:** Start with **Ghost** - it has an excellent visual editor, handles images well in blog posts, and is lighter than WordPress. You can add dedicated gallery pages.

---

### 3. Photography-Specific Considerations

- **Image optimization** - Large photos will slow your site. The CMS should auto-resize/compress
- **Gallery layout** - Do you want grids, masonry layouts, or simple photo posts?
- **Organization** - By date? By album/project? Tags?
- **Full-resolution downloads** - Do you want visitors to download original files?

---

### 4. Local Network Setup

To access from any device in your home:

```
Your Computer/Pi (192.168.x.x) runs the website
     ↓
All devices on your WiFi can visit http://192.168.x.x:2368
```

- You'll use your device's local IP address
- Can set up a local DNS name (like `photos.local`) for convenience
- No internet exposure at this stage

---

### 5. Opening to the Internet (Later)

When you want to share links with others, options include:

1. **Cloudflare Tunnel** (Free) - Secure, no port forwarding needed, recommended
2. **Tailscale** (Free) - Share with specific people who install the app
3. **Port forwarding** - Traditional approach, requires router config, less secure
4. **Paid hosting** - Eventually move to a VPS if traffic grows

**Recommendation:** Cloudflare Tunnel is the safest, easiest option when ready.

---

### 6. Storage Considerations

Photography sites need storage:

- A 20MP photo is ~5-10MB
- 1000 photos = 5-10GB
- Ghost/WordPress will create multiple sizes per image

**Options:**

- Local storage on your hosting device
- External hard drive attached to Pi/computer
- Eventually: cloud storage integration

---

### 7. Backup Strategy

Self-hosting means you're responsible for backups:

- Regular exports of your content
- Backup your original photos separately
- Consider automated backup to cloud storage

---

## Recommended Starting Stack

```
┌─────────────────────────────────────────────┐
│           Your Home Network                  │
│  ┌───────────────────────────────────────┐  │
│  │     Raspberry Pi / Your Computer       │  │
│  │  ┌─────────────────────────────────┐  │  │
│  │  │         Docker                   │  │  │
│  │  │  ┌───────────┐  ┌────────────┐  │  │  │
│  │  │  │   Ghost   │  │  Database  │  │  │  │
│  │  │  │   CMS     │  │  (MySQL)   │  │  │  │
│  │  │  └───────────┘  └────────────┘  │  │  │
│  │  └─────────────────────────────────┘  │  │
│  └───────────────────────────────────────┘  │
│                                              │
│  📱 Phone  💻 Laptop  🖥️ Desktop            │
│     All can access the site                  │
└─────────────────────────────────────────────┘
```

---

## Learning Path

1. **Install Docker** on your computer (simplifies running Ghost)
2. **Run Ghost locally** using Docker Compose
3. **Create your first posts** and understand the admin panel
4. **Set up a gallery page** or photo-heavy posts
5. **Move to dedicated hardware** (Pi or always-on device)
6. **Set up Cloudflare Tunnel** when ready to share externally

---

## Questions to Consider

1. Do you have a Raspberry Pi or always-on device, or will you need to acquire one?
2. For your photography, do you want separate gallery pages, or photos primarily within blog posts?
3. How many photos do you anticipate hosting (hundreds, thousands)?
