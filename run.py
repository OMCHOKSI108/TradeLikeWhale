"""TradeLikeWhale process entry points. Importing this module has no side effects."""
import argparse
import subprocess
import sys

COMMANDS = {
    "api": ["-m", "uvicorn", "apps.api.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"],
    "worker": ["-m", "apps.worker.main"],
    "research": ["-m", "apps.worker.research.main"],
    "migrate": ["-m", "shared.persistence.migrate"],
    "seed-user": ["-m", "apps.api.bootstrap"],
}

def main():
    from dotenv import load_dotenv
    load_dotenv()
    parser = argparse.ArgumentParser(description="TradeLikeWhale")
    parser.add_argument("command", choices=COMMANDS)
    arguments = parser.parse_args()
    return subprocess.call([sys.executable, *COMMANDS[arguments.command]])

if __name__ == "__main__":
    raise SystemExit(main())
