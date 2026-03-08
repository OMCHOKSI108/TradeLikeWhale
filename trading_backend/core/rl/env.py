
import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandas as pd

class TradingEnv(gym.Env):
    """
    Custom Trading Environment that follows gymnasium interface.
    The agent interacts with the market by Buying, Selling, or Holding.
    """
    metadata = {'render_modes': ['human']}

    def __init__(self, df, initial_balance=10000, max_steps=None):
        super(TradingEnv, self).__init__()
        
        self.df = df
        self.initial_balance = initial_balance
        self.max_steps = len(df) if max_steps is None else max_steps
        
        # Actions: 0=Hold, 1=Buy, 2=Sell
        self.action_space = spaces.Discrete(3)
        
        # Observation: [Open, High, Low, Close, Volume, RSI, MACD, Position_Status, Current_Balance]
        # We assume 9 features for simplicity in this V1
        self.observation_space = spaces.Box(
            low=-np.inf, high=np.inf, shape=(9,), dtype=np.float32
        )
        
        # State variables
        self.current_step = 0
        self.balance = initial_balance
        self.crypto_held = 0 # Amount of asset held (simplified to single unit types or fractions)
        self.net_worth = initial_balance
        
        # Position tracking (0=None, 1=Long, -1=Short) 
        # Simplified: Only Long (1) or None (0) for V1 to keep it stable
        self.position = 0 
        self.entry_price = 0

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
        
        self.current_step = 0
        self.balance = self.initial_balance
        self.net_worth = self.initial_balance
        self.crypto_held = 0
        self.position = 0
        self.entry_price = 0
        
        observation = self._next_observation()
        info = {}
        return observation, info

    def _next_observation(self):
        # Get data for current step
        frame = self.df.iloc[self.current_step]
        
        # Construct observation vector
        obs = np.array([
            frame['open'], frame['high'], frame['low'], frame['close'], frame['volume'],
            frame.get('rsi', 50), frame.get('macd', 0),
            self.position,
            self.balance / 100000 # Scaling balance slightly
        ], dtype=np.float32)
        
        return obs

    def step(self, action):
        current_price = self.df.iloc[self.current_step]['close']
        
        # Execute Action
        if action == 1: # Buy / Long
            if self.position == 0:
                # Buy as much as possible
                self.crypto_held = self.balance / current_price
                self.entry_price = current_price
                self.balance = 0
                self.position = 1
                
        elif action == 2: # Sell / Close
            if self.position == 1:
                # Sell all
                self.balance = self.crypto_held * current_price
                self.crypto_held = 0
                self.position = 0
        
        # Calculate Net Worth
        if self.position == 1:
            self.net_worth = self.crypto_held * current_price
        else:
            self.net_worth = self.balance
            
        # Step forward
        self.current_step += 1
        
        # Check Done
        terminated = self.current_step >= len(self.df) - 1
        truncated = False
        
        # Calculate Reward
        # Reward is the change in net worth, or percentage change
        # Can also add penalty for inaction or holding too long losing trades
        reward = self.net_worth - self.initial_balance 
        # Better reward: Step-wise change in net worth?
        # Let's stick to simple total profit for now
        
        observation = self._next_observation()
        info = {'net_worth': self.net_worth}
        
        return observation, reward, terminated, truncated, info

    def render(self):
        print(f'Step: {self.current_step}, Net Worth: {self.net_worth}')
