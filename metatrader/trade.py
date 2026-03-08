
import sys
import os
from pathlib import Path
import uvicorn

# Add project root to path so we can import 'server'
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    print(f"🚀 Starting XM Trading Bot Backend from {project_root}...")
    print(f"ℹ️  Ensure your MT5 Terminal is running!")
    
    # Run Uvicorn Server (which starts the bot loop in background)
    # reloading is enabled for dev convenience
    uvicorn.run("server.app:app", host="0.0.0.0", port=8000, reload=True, app_dir=str(project_root))
