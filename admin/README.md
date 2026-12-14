# Froject Site Admin panel

A small web panel on the Pi for previewing, updating and deploying the static site
(`froject-site`). Runs as the systemd service `site-admin` on port **8090**
(http://192.168.8.200:8090). Python standard library only; no dependencies.

| Panel | What it does |
|---|---|
| Update from GitHub | Shows the Pi's commit vs GitHub; **Pull latest** fast-forwards `froject-site` and reinstalls dependencies if `package-lock.json` changed |
| Preview | Runs `astro dev` on port 4321 |
| Deploy to Netlify | Runs `froject-site/publish.sh` |

## Safety rules (built in)
- Only `git fetch`, `status`, `merge --ff-only`, `rev-list`, `log`. Never reset, clean, checkout or force.
- Pull refuses if tracked files have local changes, and lists them.
- Only one of Pull / Preview / Deploy / Reinstall runs at a time.
- Dependencies install with `npm ci --no-bin-links`: the T7 is exFAT and cannot hold symlinks.
- If an install fails, the panel says "Dependencies broken" and blocks Deploy until **Reinstall dependencies** succeeds.

## Install / update the service (on the Pi)
```bash
sudo cp /etc/systemd/system/site-admin.service /etc/systemd/system/site-admin.service.bak  # first time only
sudo cp /media/pi/T7/froject/admin/site-admin.service /etc/systemd/system/site-admin.service
sudo systemctl daemon-reload
sudo systemctl restart site-admin
systemctl status site-admin --no-pager
```
After changing `server.py`, only the last two commands are needed.

## Roll back to the old panel
The original copy is kept at `/home/pi/site-admin/server.py`.
```bash
sudo cp /etc/systemd/system/site-admin.service.bak /etc/systemd/system/site-admin.service
sudo systemctl daemon-reload
sudo systemctl restart site-admin
```

## Requirements on the Pi
- `froject-site` at `/media/pi/T7/froject-site`, with `git config core.fileMode false` (exFAT can't store permissions).
- Its `origin` uses the read-only deploy key (`git@github-froject-site:...`, see `~/.ssh/config`).
- The service runs as `pi`, so it uses `pi`'s SSH key and known_hosts.
