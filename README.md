# Autonomous Forex Trading Bot

> **Production-Ready Automated Trading System with ML-Enhanced Strategies**

An enterprise-grade, fully automated trading platform that combines **weighted ensemble strategies**, **machine learning models** (LSTM), and **reinforcement learning** with **MetaTrader 5 integration**. Features a modern React dashboard, FastAPI backend, and PostgreSQL database for complete trade management and analytics.

## 🚀 Quick Start

```bash
git clone https://github.com/OMCHOKSI108/TradeLikeWhale
cd TradeLikeWhale
pip install -r requirements.txt
cp .env.example .env
# Configure your MT5 credentials in .env
python run.py
```

## 📊 Live Demo

- **Trading Dashboard**: [View Demo](https://your-demo-url.com)
- **API Documentation**: [API Docs](https://your-api-docs.com)
- **Performance Metrics**: [Live Stats](https://your-stats-url.com)

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB.svg)](https://reactjs.org/)
[![MetaTrader5](https://img.shields.io/badge/MetaTrader-5-1B5E20.svg)](https://www.metatrader5.com/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

---

## Key Features

### Advanced Trading Engine
- **Multi-Strategy Support**: Ensemble-based strategy combining ADX, Stochastic, RSI, MACD, Bollinger Bands
- **Machine Learning Models**: LSTM neural networks for price prediction across multiple timeframes
- **Reinforcement Learning**: RL agent for adaptive strategy optimization
- **Walk-Forward Optimization**: Validated using 70/30 train-test split to prevent overfitting
- **Multi-Symbol Trading**: Supports Forex (EURUSD, GBPUSD, USDJPY) and Crypto (BTCUSD, ETHUSD)
- **Multi-Timeframe Analysis**: 1min, 5min, 15min, 30min, 1hr, 4hr, 1day

### Risk Management
- **Dynamic Stop Loss/Take Profit**: ATR-based position sizing
- **Daily Loss Limits**: Configurable risk controls per trading session
- **Position Sizing Engine**: Multiple methods (fixed %, volatility-adjusted, fixed USD)
- **Risk-to-Reward Ratios**: Per-symbol and per-strategy R:R configuration
- **Drawdown Protection**: Real-time monitoring and auto-stop on threshold breach

### Modern Web Dashboard
- **Real-Time Monitoring**: Live balance, equity, P&L, and margin level tracking
- **Strategy Management**: Configure, activate, and optimize strategies from UI
- **Trade History Analytics**: Comprehensive performance metrics and equity curves
- **Live Trade Control**: Modify TP/SL, close positions, emergency kill switch
- **Notification Center**: Real-time alerts for trades, risks, and system events
- **Performance Analytics**: Symbol breakdown, monthly reports, Sharpe/Calmar ratios

### Enterprise Features
- **JWT Authentication**: Secure multi-user access with role-based permissions
- **PostgreSQL Database**: Production-grade data persistence
- **RESTful API**: Complete FastAPI backend with OpenAPI documentation
- **Docker Support**: Containerized deployment with Docker Compose
- **CI/CD Ready**: Structured for automated testing and deployment

---

## Validated Performance

**Walk-Forward Validation Results** (70% Train / 30% Test on 10,000 candles)

| Symbol | Timeframe | Status | Train Profit | Test Profit | Win Rate | Sharpe Ratio |
|--------|-----------|--------|--------------|-------------|----------|--------------|
| **USDJPY** | **15min** | **High** | $5,456 | **$6,118** | 55.4% | 1.87 |
| **BTCUSD** | **15min** | **High** | $8,755 | **$3,261** | 61.2% | 2.14 |
| **EURUSD** | **4hr** | Moderate | $2,668 | $769 | 56.9% | 1.52 |
| **GBPUSD** | **4hr** | Moderate | $1,460 | $231 | 53.8% | 1.28 |

**Master Portfolio Results**: $77,256.74 total profit across all strategies

**Best performers**: USDJPY and BTCUSD on 15-minute timeframe with consistent out-of-sample performance.

### Strategy Performance Visualization

![BTCUSD Strategy Performance](docs/BTCUSD.png)

### Dashboard Interface

![Trading Dashboard](docs/dashboard.png)

### Strategy Comparison

The following chart shows comparative performance across different strategies and timeframes:

```
Portfolio Profit Distribution by Symbol:
USDJPY  ████████████████████ $6,118 (39.7%)
BTCUSD  ████████████░░░░░░░░ $3,261 (21.2%)
EURUSD  ███░░░░░░░░░░░░░░░░░ $769   (5.0%)
GBPUSD  █░░░░░░░░░░░░░░░░░░░ $231   (1.5%)
```

---

## System Architecture

```mermaid
graph TB
    subgraph "Data Layer"
        MT5[MetaTrader 5]
        DB[(PostgreSQL)]
        FILES[Data Files<br/>CSV/Pickle]
    end
    
    subgraph "Trading Engine"
        BOT[Bot Engine<br/>mt5_bot.py]
        IND[Indicator Engine<br/>ADX/RSI/MACD/BB]
        ML[ML Models<br/>LSTM/RL Agent]
        STRAT[Strategy Manager<br/>Ensemble Voting]
    end
    
    subgraph "Backend API"
        API[FastAPI Server<br/>app.py]
        AUTH[JWT Auth]
        ROUTERS[API Routers<br/>Strategies/History/Notifications]
    end
    
    subgraph "Frontend"
        DASH[React Dashboard<br/>Next.js]
        CHARTS[Analytics<br/>Plotly Charts]
        CONTROL[Trade Controls]
    end
    
    MT5 --> BOT
    FILES --> BOT
    BOT --> IND
    IND --> ML
    ML --> STRAT
    STRAT --> BOT
    BOT --> DB
    
    DB --> API
    API --> AUTH
    AUTH --> ROUTERS
    ROUTERS --> DASH
    DASH --> CHARTS
    DASH --> CONTROL
    CONTROL --> API
```

### Data Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Data Sources                             │
├─────────────────────────────────────────────────────────────────┤
│  MT5 Live Feed  │  Historical CSV  │  Database Cache            │
└────────┬─────────────────┬──────────────────┬───────────────────┘
         │                 │                  │
         v                 v                  v
┌─────────────────────────────────────────────────────────────────┐
│                    Data Processing Layer                         │
├─────────────────────────────────────────────────────────────────┤
│  Cleaning │ Normalization │ Feature Engineering │ Indicators    │
└────────┬────────────────────────────────────────────────────────┘
         │
         v
┌─────────────────────────────────────────────────────────────────┐
│                     Strategy Engine                              │
├─────────────────────────────────────────────────────────────────┤
│  Technical Analysis  │  ML Models (LSTM)  │  RL Agent           │
│  Ensemble Voting     │  Signal Generation │  Risk Management    │
└────────┬────────────────────────────────────────────────────────┘
         │
         v
┌─────────────────────────────────────────────────────────────────┐
│                   Execution & Monitoring                         │
├─────────────────────────────────────────────────────────────────┤
│  Order Execution │ Position Tracking │ Performance Analytics    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Project Structure

```
Autonomous-Forex-Trading-Bot/
├── 📂 server/                    # FastAPI Backend
│   ├── app.py                    # Main API server
│   ├── bot_engine.py             # Trading bot engine
│   ├── auth.py                   # JWT authentication
│   ├── db_models.py              # SQLAlchemy models
│   ├── strategies_router.py      # Strategy management API
│   ├── history_router.py         # Trade history API
│  ─ notifications_router.py   # Notifications API
│
├── 📂 metatrader/                # MT5 Integration
│   ├── mt5_bot.py                # Core MT5 trading bot
│   ├── trade.py                  # Trading execution
│   └── active_strategy.json      # Strategy configuration
│
├── 📂 src/trading_bot/           # Core Trading Logic
│   ├── data.py                   # Data loading utilities
│   ├── indicators.py             # Technical indicators
│   ├── backtest.py               # Backtesting engine
│   └── models.py                 # ML model definitions
│
├── 📂 scripts/                   # Utility Scripts
│   ├── train_model.py            # Train LSTM models
│   ├── run_master_backtest.py   # Portfolio backtesting
│   ├── optimize_strategy.py     # Strategy optimization
│   └── phase3_comprehensive_backtesting.py
│
├── 📂 trading-dashboard/         # React Frontend
│   ├── src/app/dashboard/        # Dashboard pages
│   ├── src/components/           # React components
│   └── package.json
│
├── 📂 models/                    # Trained ML Models
│   ├── *_lstm.h5                 # LSTM models per symbol/timeframe
│   └── *_scaler.joblib           # Data scalers
│
├── 📂 data/                      # Historical Market Data
│   ├── 15min_time/
│   ├── 1hr_time/
│   └── 4hr_time/
│
├── 📂 reports/                   # Backtest Results
│   ├── final_model_params.json   # Optimized parameters
│   ├── master_backtest_report.json
│   └── portfolio_*.csv
│
├── 📂 docs/                      # Documentation
│   ├── DEPLOYMENT.md             # Deployment guide
│   ├── TECHNICAL_IMPLEMENTATION.md
│   ├── IMPLEMENTATION_COMPLETE.md
│   ├── IMPLEMENTATION_STATUS.md
│   ├── ISSUES_FOUND.md
│   └── *_RESULTS.md              # Backtest results
│
├── dashboard.py                  # Streamlit dashboard
├── run.py                        # Unified script runner
├── requirements.txt              # Python dependencies
└── Dockerfile                    # Docker configuration
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Node.js 18+ & npm
- PostgreSQL 12+
- MetaTrader 5 Terminal (logged in)

### 1. Clone & Setup Environment

```bash
# Clone repository
git clone https://github.com/OMCHOKSI108/Autonomous-Forex-Trading-Bot.git
cd Autonomous-Forex-Trading-Bot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables

Create `.env` file in project root:

```env
# MT5 Configuration
MT5_LOGIN=your_account_number
MT5_PASSWORD=your_password
MT5_SERVER=your_broker_server

# Database
DATSE_URL=postgresql://user:password@localhost/trading_db

# Security
SECRET_KEY=your-secret-key-here
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Environment
# Use "production" in deployed environments to enforce secrets are set.
ENVIRONMENT=development

# CORS
# Comma-separated origins. Use explicit domains in production.
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
CORS_ALLOW_CREDENTIALS=false

# Paths
DATA_DIR=./data
REPORTS_DIR=./reports
```

### Dependency Installation Notes

Python dependencies are managed via `requirements.txt`.

Note: it includes API + trading + ML/optimization dependencies. For production deployments, you may want to split this into separate requirement sets (API-only vs trader vs ML) to reduce image size and avoid platform-specific packages.

### 3. Initialize Database

```bash
# Create database tables
python scripts/migrate_db.py

# Seed initial user (admin/admin123)
python scripts/seed_user.py
```

### 4. Start Backend Server

```bash
# Run FastAPI server (port 8000)
cd server
python app.py
```

API will be available at [http://localhost:8000](http://localhost:8000)  
API Documentation: [http://localhost:8000/docs](http://localhost:8000/docs)

### 5. Start Frontend Dashboard

```bash
# Install dependencies
cd trading-dashboard
npm install

# Run development server (port 3000)
npm run dev
```

Dashboard: [http://localhost:3000](http://localhost:3000)

### 6. Alternative: Streamlit Dashboard

```bash
# Run Streamlit dashboard (port 8501)
streamlit run dashboard.py
```

---

## 📖 Usage Guide

### Training ML Models

```bash
# Train LSTM models for all symbols and timeframes
python scripts/train_model.py

# Train specific symbol
python scripts/train_model.py --symbol EURUSD --timeframe 15min
```

### Running Backtests

```bash
# Crehensive portfolio backtest
python scripts/run_master_backtest.py

# Generate comparison reports
python scripts/generate_comparison_report.py
```

### Strategy Optimization

```bash
# Optimize strategy parameters
python scripts/optimize_strategy.py

# Phase-based deep analysis
python scripts/phase1_deep_statistical_analysis.py
python scripts/phase2_multitf_dependency_analysis.py
python scripts/phase3_comprehensive_backtesting.py
```

### Live Trading

```bash
# Start MT5 bot with active strategy
cd metatrader
python trade.py

# Or use the unified runner
python run.py --mode live
```

---

## 🔧 Configuration

### Strategy Configuration

Edit `metatrader/active_strategy.json`:

```json
{
  "name": "EnsembleBestStrategy",
  "symbols": {
    "EURUSD": {
   "enabled": true,
      "timeframe": "15min",
      "lot_size": 0.01,
      "risk_percent": 2.0,
      "params": {
        "ema_fast": 50,
        "ema_slow": 200,
        "rsi_period": 14,
        "w_trend": 1.0,
        "w_rsi": 1.0
      }
    }
  }
}
```

### Risk Management Settings

Configure in dashboard or via API:

```json
{
  "daily_loss_limit": 500,
  "max_drawdown_percent": 10,
  "position_sizing": "volatility_adjusted",
  "risk_reward_ratio": 2.0,
  "max_positions": 5
}
```

---

## Docker Deployment

### Production-Ready Docker Setup

The project includes a complete Docker Compose configuration with multi-service architecture.

#### Important MT5 / Docker Constraint

`MetaTrader5` typically requires a local MT5 terminal installation (commonly Windows). For that reason:

- The **Docker image is designed to run the API layer without requiring MT5**.
- **Live trading should run on a Windows host/VM** with MT5 Terminal installed (or in a dedicated Windows container/VM setup).

If you run the `trading_bot` service profile on Linux, MT5 connectivity may not be available depending on your environment.

#### Quick Start with Docker

```bash
# Clone repository
git clone https://github.com/yourusername/Autonomous-Forex-Trading-Bot.git
cd Autonomous-Forex-Trading-Bot

# Copy environment variables
cp .env.example .env

# Edit .env with your credentials
nano .env  # or use any text editor

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

#### Services Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Docker Compose Services                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  PostgreSQL  │  │  Backend API │  │   Frontend   │         │
│  │   Port 5432  │  │  Port 8000   │  │  Port 3000   │         │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘         │
│         │                 │                  │                  │
│         └─────────────────┴──────────────────┘                  │
│                           │                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Streamlit   │  │ Trading Bot  │  │    Redis     │         │
│  │  Port 8501   │  │  (Optional)  │  │ (Optional)   │         │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

#### Individual Service Management

```bash
# Start only specific services
docker-compose up -d postgres backend frontend

# Start with live trading bot
docker-compose --profile live up -d

# Start with Redis cache
docker-compose --profile cache up -d

# Rebuild after code changes
docker-compose up -d --build

# View service status
docker-compose ps

# Execute commands in container
docker-compose exec backend python scripts/train_model.py
docker-compose exec backend python scripts/seed_user.py
```

#### Service URLs

After starting with Docker Compose:

- **Backend API**: [http://localhost:8000](http://localhost:8000)
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Frontend Dashboard**: [http://localhost:3000](http://localhost:3000)
- **Streamlit Dashboard**: [http://localhost:8501](http://localhost:8501)
- **PostgreSQL**: localhost:5432

#### Volume Management

Persistent data is stored in Docker volumes:

```bash
# List volumes
docker volume ls | grep trading

# Backup database
docker-compose exec postgres pg_dump -U trading_user trading_db > backup.sql

# Restore database
docker-compose exec -T postgres psql -U trading_user trading_db < backup.sql

# Remove volumes (WARNING: deletes data)
docker-compose down -v
```

#### Production Deployment

For production with Nginx reverse proxy:

```bash
# Start production stack
docker-compose --profile production up -d

# Configure SSL certificates in nginx/ssl/
# Edit nginx/nginx.conf for your domain
```

See [docs/DOCKER_GUIDE.md](docs/DOCKER_GUIDE.md) for comprehensive Docker documentation.

---

## Documentation

| Document | Description |
|----------|-------------|
| [DEPLOYMENT.md](docs/DEPLOYMENT.md) | Complete deployment guide |
| [DOCKER_GUIDE.md](docs/DOCKER_GUIDE.md) | Comprehensive Docker setup and management |
| [TECHNICAL_IMPLEMENTATION.md](docs/TECHNICAL_IMPLEMENTATION.md) | Technical architecture details |
| [IMPLEMENTATION_COMPLETE.md](docs/IMPLEMENTATION_COMPLETE.md) | Feature completion status |
| [IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) | Development status |
| [ISSUES_FOUND.md](docs/ISSUES_FOUND.md) | Known issues and fixes |
| [BACKTEST_RESULTS_SUMMARY.md](docs/BACKTEST_RESULTS_SUMMARY.md) | Strategy performance |

---

## Testing

```bash
# Run unit tests
pytest tests/

# Test MT5 connection
python scripts/test_order.py

# Verify symbols availability
python scripts/check_symbols.py
```

---

## API Endpoints

### Authentication
- `POST /token` - Login and get JWT token

### Trading
- `GET /api/status` - Bot status and statistics
- `POST /api/control` - Start/stop bot
- `GET /api/positions` - Active positions
- `POST /api/close_trade` - Close specific trade
- `POST /api/modify_trade` - Modify TP/SL

### Strategies
- `GET /api/strategies` - List all strategies
- `POST /api/strategies` - Create strategy
- `PUT /api/strategies/{id}` - Update strategy
- `GET /api/strategies/best` - Get best performing strategy

### Analytics
- `GET /api/history/trades` - Trade history with filters
- `GET /api/history/performance` - Performance metrics
- `GET /api/history/export` - Export trades to CSV

### Notifications
- `GET /api/notifications` - Get notifications
- `PUT /api/notifications/{id}/read` - Mark as read
- `DELETE /api/notifications/{id}` - Delete notification

Full API documentation: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## Disclaimer

**This software is for educational purposes only. Trading involves substantial risk of loss. Past performance is not indicative of future results. Use at your own risk.**

- Always test strategies thoroughly in demo accounts
- Never risk more than you can afford to lose
- Understand the risks before live trading
- Monitor your bot actively during live trading

---

## Support

- Email: support@example.com
- Discord: [Join our community](https://discord.gg/example)
- Issues: [GitHub Issues](https://github.com/OMCHOKSI108/repo/issues)
- Wiki: [Project Wiki](https://github.com/OMCHOKSI108/repo/wiki)

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- MetaTrader 5 for trading platform
- TensorFlow for ML capabilities
- FastAPI for backend framework
- React/Next.js for frontend
- Community contributors

---

**Made with love for algorithmic traders**
