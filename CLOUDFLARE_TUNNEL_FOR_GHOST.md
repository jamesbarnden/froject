# Exposing Ghost with Cloudflare Tunnel (for Netlify builds)

So that Netlify can call your Ghost Content API when building the static site, Ghost needs a public HTTPS URL. Cloudflare Tunnel gives you that without opening ports on your router.

## What you need

- A Cloudflare account (free).
- Ghost running on a machine that has internet access (e.g. your Windows PC at home).

## Steps

### 1. Install cloudflared

- **Windows:** Download from [developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads), or use `winget install Cloudflare.cloudflared`.
- **Mac:** `brew install cloudflared`.

### 2. Log in to Cloudflare

```bash
cloudflared tunnel login
```

A browser window opens; pick your domain (or use the free `*.trycloudflare.com` tunnel and skip adding a custom domain).

### 3. Create a tunnel

```bash
cloudflared tunnel create ghost
```

Note the tunnel ID (shown in the output). Credentials are stored in `~/.cloudflared/` (or `%USERPROFILE%\.cloudflared\` on Windows).

### 4. Configure the tunnel

Create a config file. On Windows: `%USERPROFILE%\.cloudflared\config.yml`. On Mac/Linux: `~/.cloudflared/config.yml`.

Example (replace `YOUR_TUNNEL_ID` with the ID from step 3):

```yaml
tunnel: YOUR_TUNNEL_ID
credentials-file: /Users/yourusername/.cloudflared/YOUR_TUNNEL_ID.json

ingress:
  - hostname: ghost.yourdomain.com   # optional: use a custom hostname
    service: http://localhost:2368
  - service: http://localhost:2368   # catch-all for trycloudflare.com URL
```

If you don't use a custom hostname, Cloudflare assigns a URL like `https://YOUR_TUNNEL_ID.cfargotunnel.com` or you can use the quick tunnel (see step 5).

### 5. Run the tunnel

**Quick tunnel (no config file, no custom domain):**

```bash
cloudflared tunnel --url http://localhost:2368
```

This prints a URL like `https://random-words.trycloudflare.com`. Use that as `GHOST_API_URL` in Netlify. The URL changes each time you restart the tunnel unless you use a named tunnel + config.

**Named tunnel (stable URL):**

```bash
cloudflared tunnel run ghost
```

Run this whenever Ghost is running and you want the static site build to reach it. For a stable URL, use a named tunnel and (optionally) a hostname in your Cloudflare DNS.

### 6. Set Ghost URL (if using a custom hostname)

If Ghost is served at a different URL than `http://localhost:2368`, Ghost must know its public URL for correct links and assets. Set the `url` in your Ghost config (e.g. in `docker-compose.yml` or Ghost’s config) to the tunnel URL (e.g. `https://ghost.yourdomain.com`). Then restart Ghost.

### 7. Netlify

In Netlify’s environment variables, set:

- `GHOST_API_URL` = your tunnel URL (e.g. `https://random-words.trycloudflare.com` or `https://ghost.yourdomain.com`) — **no trailing slash**.

Trigger a new build; Netlify will fetch posts from Ghost via the tunnel.

## Security

- Only the Ghost Content API (read-only) is exposed. Admin (`/ghost`) is reachable too, so use a strong password and consider restricting admin access (e.g. by IP or Cloudflare Access) if you use a custom domain.
- The Content API key in Netlify is read-only; it does not allow editing content.
