# Contributing to TradeLikeWhale

Thank you for your interest in contributing to this autonomous forex trading bot! This document provides guidelines for contributors.

## Getting Started

### Prerequisites
- Python 3.9+
- MetaTrader 5 terminal
- Docker (optional)
- Git

### Setup
1. Fork the repository
2. Clone your fork locally
3. Install dependencies: `pip install -r requirements.txt`
4. Configure environment variables using `.env.example`
5. Set up MetaTrader 5 API access

## Development Guidelines

### Code Style
- Follow PEP 8 Python style guidelines
- Use meaningful variable and function names
- Add docstrings to all functions and classes
- Keep functions small and focused

### Testing
- Write unit tests for new features
- Test trading strategies with historical data
- Verify API endpoints work correctly
- Test Docker deployment locally

### Commit Messages
- Use present tense ("Add feature" not "Added feature")
- Be descriptive but concise
- Reference issue numbers if applicable

## Project Structure

```
├── server/          # FastAPI backend
├── trading-dashboard/ # React frontend
├── src/            # Core trading logic
├── metatrader/     # MT5 integration
├── scripts/        # Utility scripts
├── docs/          # Documentation
└── dashboard.py   # Streamlit dashboard
```

## Contributing Areas

### Trading Strategies
- Implement new technical indicators
- Optimize existing strategy parameters
- Add machine learning models

### Backend Development
- Improve API performance
- Add new endpoints
- Enhance security features

### Frontend Development
- Improve UI/UX
- Add new charts and visualizations
- Implement real-time updates

### Documentation
- Improve README
- Add API documentation
- Create tutorials

## Submitting Changes

1. Create a feature branch: `git checkout -b feature-name`
2. Make your changes
3. Add tests if applicable
4. Commit your changes
5. Push to your fork
6. Create a pull request

## Code Review Process

- All changes require review
- Ensure CI/CD passes
- Address reviewer feedback
- Maintain backward compatibility

## Questions?

Feel free to open an issue for questions or suggestions.
