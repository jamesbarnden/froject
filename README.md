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

## Stack

- **Ghost** - Content management system
- **MySQL** - Database
- **Docker** - Containerization
- **Edge theme** - Photography-focused Ghost theme
