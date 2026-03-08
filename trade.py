import uvicorn

if __name__ == "__main__":
    print("🚀 Starting XM Trading Bot Backend...")
    print("ℹ️  Ensure your MT5 Terminal is running!")
    print("📡 API docs → http://localhost:8000/docs")
    print("🌐 Frontend → http://localhost:3000")
    uvicorn.run("trading_backend.app:app", host="0.0.0.0", port=8000, reload=True)
