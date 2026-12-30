"""Create new fictional-demo secrets only inside GitHub Codespaces."""
import os
from pathlib import Path
import secrets

if os.environ.get("CODESPACES") != "true" and os.environ.get("GITHUB_ACTIONS") != "true":
    raise SystemExit("This initializer runs only in GitHub Codespaces or Actions; no local files changed.")
root = Path(__file__).resolve().parents[1]
folder = root / ".secrets"
folder.mkdir(exist_ok=True, mode=0o700)
folder.chmod(0o700)
for name in ("db_admin_password", "db_app_password", "db_worker_password", "grafana_password", "synthetic_password"):
    path = folder / (name + ".txt")
    if not path.exists():
        with path.open("x", encoding="utf-8") as stream:
            stream.write(secrets.token_urlsafe(36) + "\n")
    # Host directory stays owner-only; individual Compose file mounts must
    # be readable by non-root service UIDs inside their assigned containers.
    path.chmod(0o444)
env = root / ".env"
if not env.exists():
    env.write_text("API_PORT=8000\n", encoding="utf-8")
print("Cloud-only demo secret files ready; existing secrets preserved; values never printed.")
