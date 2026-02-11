# Tailscale Setup - Access Ghost from Anywhere

Tailscale creates a secure private network between your devices, letting you access Ghost on your Windows PC from your Mac (or phone) anywhere in the world.

## How It Works

```
┌──────────────────────────────────────────────────────────────┐
│                      Tailscale Network                        │
│                                                               │
│   Windows PC (home)              Mac (anywhere)               │
│   ┌─────────────────┐            ┌─────────────────┐         │
│   │ Ghost running   │            │ Just a browser  │         │
│   │ IP: 100.x.x.10  │◄──────────│ IP: 100.x.x.20  │         │
│   └─────────────────┘  encrypted └─────────────────┘         │
│                        connection                             │
│                                                               │
│   Phone (anywhere)                                            │
│   ┌─────────────────┐                                        │
│   │ IP: 100.x.x.30  │────────────────────────────────────────┤
│   └─────────────────┘                                        │
└──────────────────────────────────────────────────────────────┘
```

All devices get a `100.x.x.x` IP address. These IPs work from anywhere - home, coffee shop, abroad.

---

## Step 1: Create a Tailscale Account

1. Go to https://tailscale.com
2. Click "Get Started" 
3. Sign up with Google, Microsoft, GitHub, or email
4. Free tier includes up to 100 devices (more than enough)

---

## Step 2: Install on Windows PC (Ghost host)

1. Download from: https://tailscale.com/download/windows
2. Run the installer
3. Click the Tailscale icon in the system tray
4. Click "Log in" and sign in with your account
5. Note your Windows PC's Tailscale IP (shown in the app, starts with `100.`)

### Find your Tailscale IP

After connecting, Tailscale shows your IP. You can also run in PowerShell:

```powershell
tailscale ip
```

Example output: `100.64.0.1`

---

## Step 3: Install on Mac

1. Download from: https://tailscale.com/download/mac
   - Or install via Homebrew: `brew install --cask tailscale`
2. Open Tailscale from Applications
3. Click "Log in" and sign in with the same account
4. Your Mac now has its own `100.x.x.x` IP

---

## Step 4: Install on Phone (optional)

- **iOS:** Download "Tailscale" from App Store
- **Android:** Download "Tailscale" from Play Store
- Sign in with the same account

---

## Step 5: Update Ghost Configuration

Ghost needs to know it can be accessed via the Tailscale IP.

### On your Windows PC:

1. Open `docker-compose.yml` in your froject folder
2. Change the `url` line:

**From:**
```yaml
url: http://localhost:2368
```

**To (use your actual Tailscale IP):**
```yaml
url: http://100.64.0.1:2368
```

3. Restart Ghost:

```powershell
docker compose down
docker compose up -d
```

---

## Step 6: Access from Anywhere

From your Mac, phone, or any device with Tailscale:

- **Your site:** `http://100.64.0.1:2368`
- **Admin panel:** `http://100.64.0.1:2368/ghost`

Replace `100.64.0.1` with your Windows PC's actual Tailscale IP.

---

## Using a Friendly Name (Optional)

Instead of remembering `100.64.0.1`, you can use the device name:

```
http://your-pc-name:2368
```

Tailscale automatically creates DNS names for your devices. Check the Tailscale admin console (https://login.tailscale.com/admin/machines) to see your device names.

---

## Important Notes

### Windows PC must be on
- Ghost only runs when your Windows PC is on
- If the PC is off or sleeping, you can't access Ghost
- Consider disabling sleep or using "Wake on LAN" for reliability

### Tailscale must be running
- Tailscale needs to be running on both devices
- It starts automatically on boot by default
- Check the system tray (Windows) or menu bar (Mac) to verify

### Security
- Only devices signed into YOUR Tailscale account can access your Ghost
- Traffic is encrypted end-to-end
- No ports exposed to the public internet
- Much safer than port forwarding

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Can't connect from Mac | Verify Tailscale is running on both devices |
| "Connection refused" | Make sure Ghost is running on Windows (`docker compose ps`) |
| Site loads but looks broken | Update the `url` in docker-compose.yml to Tailscale IP |
| Tailscale shows "offline" | Check internet connection, try disconnecting/reconnecting |

### Check connectivity

From your Mac terminal:
```bash
ping 100.64.0.1  # Use your Windows Tailscale IP
```

If ping works but Ghost doesn't load, the issue is with Ghost/Docker, not Tailscale.

---

## Tailscale Admin Console

Manage your devices at: https://login.tailscale.com/admin/machines

Here you can:
- See all connected devices
- Check which are online
- Remove old devices
- See device IPs
