"""Demo user store — four pre-seeded accounts, one per role.

In a real app these would live in a database with hashed passwords.
Here they're a plain dict so the interview demo works without any
extra setup: interviewers can click a role button and log in instantly.
"""

from __future__ import annotations

from app.core.auth import UserRole

# email → {password, role, display_name}
DEMO_USERS: dict[str, dict] = {
    "admin@windconfig.demo": {
        "password": "admin123",
        "role": UserRole.admin,
        "name": "Alex Admin",
    },
    "publisher@windconfig.demo": {
        "password": "pub123",
        "role": UserRole.publisher,
        "name": "Parker Publisher",
    },
    "configurator@windconfig.demo": {
        "password": "conf123",
        "role": UserRole.configurator,
        "name": "Casey Configurator",
    },
    "viewer@windconfig.demo": {
        "password": "view123",
        "role": UserRole.viewer,
        "name": "Vic Viewer",
    },
}
