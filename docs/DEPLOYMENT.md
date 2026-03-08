# Deploying the Fullstack Trading System

This guide covers how to run the new React-based Admin Panel and the hardened FastAPI backend.

## Prerequisites

- Python 3.8+
- Node.js 18+ & npm
- MetaTrader 5 Terminal installed and logged in.

## Quick Start (Local)

1. **Configure Environment**:
   - Ensure `.env` has your MT5 credentials.
2. **Run Backend (Trading Engine)**:
   ```bash
   cd metatrader
   python trade.py
   ```
3. **Run Frontend (Dashboard)**:
   ```bash
   cd frontend
   npm run dev
   ```

## Manual Startup

### Backend
This runs the API server + MT5 Bot loop.
```bash
cd metatrader
python trade.py
```
*Note: Ensure your virtual environment is active if using one.*

### Frontend
This runs the React development server.
```bash
cd frontend
npm run dev
```
Access at: `http://localhost:5173`

## Remote Access (Ngrok)

To access the dashboard from your phone:
1. Run backend locally.
2. Expose backend: `ngrok http 8000`. Copy the URL (e.g., `https://xxxx.ngrok-free.app`).
3. **Frontend Config**:
   - Create `frontend/.env.local`:
     ```
     VITE_API_URL=https://xxxx.ngrok-free.app
     ```
   - Restart frontend: `npm run dev -- --host` (to expose on LAN) or deploy to Vercel below.

## Vercel Deployment

1. Push code to GitHub.
2. Import `frontend/` directory project into Vercel.
3. **Environment Variables**:
   - Set `VITE_API_URL` to your Ngrok URL (or VPS IP).
4. Deploy!

## Important Notes
-   **Keep your PC running**: The backend must be running for the dashboard to work.
-   **Ngrok URL changes**: On the free plan, the Ngrok URL changes every time you restart it. You will need to update the frontend code if you restart Ngrok. (Pro tip: Use a Static Domain on Ngrok paid plan).
