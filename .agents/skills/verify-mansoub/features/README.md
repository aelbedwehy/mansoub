# Mansoub feature map

One file per user-facing feature. Each says how a user reaches it, how to drive it with this skill's scripts, and what end state proves it works.

| Feature | File | Primary proof |
| --- | --- | --- |
| Command Center page loads with map + graph | [command-center.md](command-center.md) | Screenshot of `/` shows map, nodes, controls |
| Topology API + integrity validator | [topology.md](topology.md) | `doctor.sh` OK, 0 critical issues |
| Cascade simulation (DES + agent committee, fallback path) | [simulation.md](simulation.md) | `simulate.sh` → `status: completed`, events + debate logs |
| Admin console / auth (to be hidden for the hackathon) | [admin-auth.md](admin-auth.md) | `/login` renders; anonymous `POST /api/v1/nodes` → 401/403 |
