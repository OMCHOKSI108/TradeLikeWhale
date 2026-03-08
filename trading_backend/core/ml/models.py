
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout

def create_lstm_model(input_shape, units=50, dropout=0.2):
    """
    Creates a basic LSTM classification model.
    Output: 1 neuron (sigmoid) -> Probability of Price UP
    """
    model = Sequential()
    
    # Layer 1
    model.add(LSTM(units=units, return_sequences=True, input_shape=input_shape))
    model.add(Dropout(dropout))
    
    # Layer 2
    model.add(LSTM(units=units, return_sequences=False))
    model.add(Dropout(dropout))
    
    # Output Layer (Binary Classification: UP vs DOWN)
    model.add(Dense(1, activation='sigmoid'))
    
    model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])
    return model
