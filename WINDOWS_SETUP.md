# Setting Up Ghost on Windows

This guide walks you through running Ghost on your Windows PC.

## Prerequisites

- Windows 10/11 (64-bit)
- Admin access
- ~4GB free disk space

---

## Step 1: Install Docker Desktop for Windows

1. Download Docker Desktop from: https://www.docker.com/products/docker-desktop/
2. Run the installer
3. **Important:** When prompted, ensure "Use WSL 2 instead of Hyper-V" is checked (recommended)
4. Restart your computer if prompted
5. Launch Docker Desktop from the Start menu
6. Wait for it to fully start (icon in system tray stops animating)

### First-time setup

Docker may prompt you to:
- Install WSL 2 (Windows Subsystem for Linux) - accept this
- Sign in - you can skip this, it's optional

---

## Step 2: Get the Project Files

### Option A: Clone from Git (if you've pushed to a remote repo)
```powershell
git clone <your-repo-url>
cd froject
```

### Option B: Copy files manually
Copy these files from your Mac to the Windows PC (USB, cloud drive, etc.):
- `docker-compose.yml`

Place them in a folder, e.g., `C:\Users\YourName\froject\`

---

## Step 3: Start Ghost

Open **PowerShell** or **Command Prompt** and navigate to your project folder:

```powershell
cd C:\Users\YourName\froject
```

Start Ghost:

```powershell
docker compose up -d
```

First run will download the images (~500MB), then start the containers.

Check it's running:

```powershell
docker compose ps
```

You should see both `ghost` and `db` containers with status "Up".

---

## Step 4: Access Ghost

- **Your site:** http://localhost:2368
- **Admin panel:** http://localhost:2368/ghost

Create your admin account (or import your content - see below).

---

## Step 5: Import Your Content (Optional)

If you exported content from your Mac, you'll have these files:
- `ghost-export.json` - Your posts, pages, tags, settings
- `media-export.zip` - All uploaded images
- `edge.zip` - The Edge theme (or whichever theme you used)

### Import order matters!

**1. First: Create admin account**
- Go to http://localhost:2368/ghost
- Create your new admin account

**2. Second: Import content (.json)**
- Settings → Advanced → Import/Export
- Click **Import content**
- Upload your `ghost-export.json` file
- This restores all posts, pages, tags, and settings

**3. Third: Import images (.zip)**
- Same section: Settings → Advanced → Import/Export
- Click **Import media** (or "Upload media")  
- Upload your `media-export.zip` file
- Ghost will match images to posts automatically

**4. Fourth: Upload theme**
- Settings → Design → Change theme
- Click **Upload theme**
- Upload your `edge.zip` file
- Click **Activate**

### Verifying the import

After importing:
- Check your posts - images should display correctly
- If images show as broken, the media import may have failed - try re-importing
- Preview your site at http://localhost:2368

### Troubleshooting image imports

| Problem | Solution |
|---------|----------|
| Images show as broken | Re-import the media `.zip` file |
| "Import failed" error | Ensure Ghost is fully started, try again |
| Some images missing | Check original export included all media |
| Wrong image sizes | Ghost regenerates sizes automatically, may take time |

---

## Making Ghost Accessible on Your Home Network

To access Ghost from your phone or other devices on WiFi:

### 1. Find your Windows PC's local IP

Open PowerShell and run:

```powershell
ipconfig
```

Look for "IPv4 Address" under your active adapter (usually starts with `192.168.`).

### 2. Update docker-compose.yml

Change the `url` line from:

```yaml
url: http://localhost:2368
```

To (replace with your actual IP):

```yaml
url: http://192.168.1.XXX:2368
```

### 3. Restart Ghost

```powershell
docker compose down
docker compose up -d
```

### 4. Access from other devices

On your phone/tablet/laptop, open: `http://192.168.1.XXX:2368`

---

## Common Commands

| Command | What it does |
|---------|--------------|
| `docker compose up -d` | Start Ghost in background |
| `docker compose down` | Stop Ghost |
| `docker compose ps` | Check container status |
| `docker compose logs ghost` | View Ghost logs |
| `docker compose logs -f ghost` | Follow logs in real-time |

---

## Troubleshooting

### "Docker daemon not running"
- Make sure Docker Desktop is running (check system tray)

### "Port 2368 already in use"
- Another app is using that port
- Change `"2368:2368"` to `"2369:2368"` in docker-compose.yml, then access via port 2369

### Ghost keeps restarting
- Check logs: `docker compose logs ghost`
- Usually means database isn't ready yet - wait 30 seconds and check again

### Can't access from other devices
- Make sure Windows Firewall allows port 2368
- Verify you're using the correct IP address
- Ensure other devices are on the same WiFi network
