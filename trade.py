"""Compatibility launcher for the single API; never starts trading."""
import uvicorn

if __name__ == "__main__":
    uvicorn.run("apps.api.main:create_app", factory=True, host="0.0.0.0", port=8000)
