
import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler
import joblib
from pathlib import Path

class DataPipeline:
    """
    Handles data preprocessing, normalization, and sequence creation for LSTM models.
    """
    def __init__(self, feature_cols=None, target_col='close', sequence_length=60, prediction_horizon=1):
        self.feature_cols = feature_cols if feature_cols else ['open', 'high', 'low', 'close', 'volume', 'rsi', 'macd', 'atr']
        self.target_col = target_col
        self.sequence_length = sequence_length
        self.prediction_horizon = prediction_horizon
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        self.is_fitted = False

    def prepare_data(self, df, is_training=True):
        """
        Main method to prepare data:
        1. Select features
        2. Normalize
        3. Create sequences
        """
        # Ensure regex features exists
        missing_cols = [c for c in self.feature_cols if c not in df.columns]
        if missing_cols:
            raise ValueError(f"Missing columns in dataframe: {missing_cols}")

        data = df[self.feature_cols].values

        if is_training:
            scaled_data = self.scaler.fit_transform(data)
            self.is_fitted = True
        else:
            if not self.is_fitted:
                raise ValueError("Scaler not fitted. Run with is_training=True first or load a saved scaler.")
            scaled_data = self.scaler.transform(data)

        X, y = self._create_sequences(scaled_data, df[self.target_col].values)
        return X, y, self.scaler

    def _create_sequences(self, data, target_values):
        """
        Creates sequences of length `sequence_length` to predict `prediction_horizon` steps ahead.
        Target: 1 if Price[t+h] > Price[t], else 0 (Binary Classification)
        """
        X = []
        y = []
        
        # We need unscaled target values to determine direction, or we can use scaled. 
        # Using raw prices for direction is safer generally to avoid scaler artifacts, 
        # but we passed 'data' which is scaled. 
        # Let's rely on the passed 'target_values' (raw prices) for labelling.
        
        total_len = len(data)
        
        for i in range(self.sequence_length, total_len - self.prediction_horizon):
            # Input sequence: t-N to t
            X.append(data[i-self.sequence_length:i])
            
            # Target: Price at t+horizon vs Price at t
            current_price = target_values[i - 1] # Last close of input sequence
            future_price = target_values[i + self.prediction_horizon - 1]
            
            # Label: 1 if UP, 0 if DOWN
            label = 1 if future_price > current_price else 0
            y.append(label)
            
        return np.array(X), np.array(y)

    def save_scaler(self, path):
        joblib.dump(self.scaler, path)
        
    def load_scaler(self, path):
        self.scaler = joblib.load(path)
        self.is_fitted = True
