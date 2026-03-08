
import sys
import os
import pandas as pd
import numpy as np
from pathlib import Path
from dotenv import load_dotenv

# Add src to python path for package imports
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
src_path = project_root / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from trading_bot.utils import setup_logging
from trading_bot.data import load_pair_data
from trading_bot.indicators import add_all_indicators
from trading_bot.ml.pipeline import DataPipeline
from trading_bot.ml.models import create_lstm_model

load_dotenv()
logger = setup_logging("train_model")

MODELS_DIR = Path("models")
MODELS_DIR.mkdir(exist_ok=True)

def train_predictor(pair="EURUSD", timeframe="15min", epochs=10):
    logger.info(f"Starting training for {pair} {timeframe}")
    
    # 1. Load Data
    pair_data = load_pair_data(pair, logger)
    if timeframe not in pair_data:
        logger.error(f"Timeframe {timeframe} not found for {pair}")
        return
    
    df = pair_data[timeframe]
    
    # 2. Add Indicators
    logger.info("Adding indicators...")
    df = add_all_indicators(df)
    
    # Drop NaNs created by indicators
    df = df.dropna()
    
    # 3. Preprocess
    logger.info("Preprocessing data...")
    # Features to use for prediction
    features = ['open', 'high', 'low', 'close', 'volume', 'rsi', 'macd', 'atr', 'sma50', 'adx']
    target_col = 'close' # Used to determine Up/Down labels
    
    pipeline = DataPipeline(feature_cols=features, target_col=target_col, sequence_length=60, prediction_horizon=1)
    
    # Split into Train/Test (80/20) - simple time based split
    train_size = int(len(df) * 0.8)
    train_df = df.iloc[:train_size]
    test_df = df.iloc[train_size:]
    
    X_train, y_train, _ = pipeline.prepare_data(train_df, is_training=True)
    X_test, y_test, _ = pipeline.prepare_data(test_df, is_training=False)
    
    logger.info(f"Training Data Shape: {X_train.shape}")
    logger.info(f"Test Data Shape: {X_test.shape}")
    
    # 4. Create Model
    input_shape = (X_train.shape[1], X_train.shape[2]) # (Sequence_Length, Num_Features)
    model = create_lstm_model(input_shape)
    
    # 5. Train
    logger.info(f"Training model for {epochs} epochs...")
    history = model.fit(
        X_train, y_train,
        epochs=epochs,
        batch_size=32,
        validation_data=(X_test, y_test),
        verbose=1
    )
    
    # 6. Save
    model_path = MODELS_DIR / f"{pair}_{timeframe}_lstm.h5"
    scaler_path = MODELS_DIR / f"{pair}_{timeframe}_scaler.joblib"
    
    model.save(model_path)
    pipeline.save_scaler(scaler_path)
    
    logger.info(f"Model saved to {model_path}")
    logger.info(f"Scaler saved to {scaler_path}")
    
    # Evaluation
    loss, accuracy = model.evaluate(X_test, y_test)
    logger.info(f"Test Accuracy: {accuracy:.4f}")

if __name__ == "__main__":
    # Example usage: python scripts/train_model.py EURUSD 15min
    args = sys.argv[1:]
    pair = args[0] if len(args) > 0 else "EURUSD"
    tf = args[1] if len(args) > 1 else "15min"
    
    train_predictor(pair, tf)
