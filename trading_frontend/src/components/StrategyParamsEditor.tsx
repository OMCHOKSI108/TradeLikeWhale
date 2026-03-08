'use client';

import { useState } from 'react';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { TooltipProvider, Tooltip, TooltipTrigger, TooltipContent } from '@/components/ui/tooltip';
import { Info, AlertTriangle, TrendingUp, BarChart3, Activity, Gauge, Target, Shield, Clock, Brain, Zap } from 'lucide-react';

interface StrategyParams {
  // Technical Indicator Parameters
  ema_fast?: number;
  ema_slow?: number;
  rsi_period?: number;
  rsi_lower?: number;
  rsi_upper?: number;
  stoch_lower?: number;
  stoch_upper?: number;
  macd_fast?: number;
  macd_slow?: number;
  macd_sig?: number;
  bb_period?: number;
  bb_std?: number;
  adx_threshold?: number;
  
  // Risk Management Parameters
  sl_atr?: number;
  tp_atr?: number;
  max_risk_per_trade?: number;
  max_daily_trades?: number;
  max_concurrent_trades?: number;
  
  // Signal Weights
  w_trend?: number;
  w_rsi?: number;
  w_stoch?: number;
  w_macd?: number;
  w_bb?: number;
  w_momentum?: number;
  w_volume?: number;
  signal_threshold?: number;
  
  // Advanced Parameters
  atr_period?: number;
  volume_sma_period?: number;
  momentum_period?: number;
  correlation_threshold?: number;
  volatility_threshold?: number;
  
  // ML Model Parameters
  model_confidence_threshold?: number;
  ensemble_weight?: number;
  prediction_horizon?: number;
  feature_importance_threshold?: number;
  
  // Time-based Parameters
  trading_start_hour?: number;
  trading_end_hour?: number;
  max_spread?: number;
  min_volume?: number;
}

interface Props {
  params: StrategyParams;
  onChange: (params: StrategyParams) => void;
  onSave: () => void;
  isLoading?: boolean;
}

// Parameter definitions with descriptions and ranges
const PARAMETER_DEFINITIONS = {
  // Technical Indicators
  ema_fast: { 
    name: "EMA Fast Period", 
    description: "Fast Exponential Moving Average period for trend detection",
    category: "trend",
    range: "5-50",
    default: 50,
    impact: "Higher values = smoother trend detection, less noise"
  },
  ema_slow: { 
    name: "EMA Slow Period", 
    description: "Slow Exponential Moving Average period for trend confirmation",
    category: "trend",
    range: "50-200",
    default: 200,
    impact: "Higher values = longer-term trend focus"
  },
  rsi_period: { 
    name: "RSI Period", 
    description: "Relative Strength Index calculation period",
    category: "momentum",
    range: "7-21",
    default: 14,
    impact: "Lower values = more sensitive to price changes"
  },
  rsi_lower: { 
    name: "RSI Oversold", 
    description: "RSI oversold threshold for buy signals",
    category: "momentum",
    range: "20-35",
    default: 30,
    impact: "Lower values = stricter oversold conditions"
  },
  rsi_upper: { 
    name: "RSI Overbought", 
    description: "RSI overbought threshold for sell signals",
    category: "momentum",
    range: "65-80",
    default: 70,
    impact: "Higher values = stricter overbought conditions"
  },
  adx_threshold: { 
    name: "ADX Trend Strength", 
    description: "Average Directional Index minimum for trend validity",
    category: "trend",
    range: "15-35",
    default: 25,
    impact: "Higher values = stronger trend requirement"
  },
  sl_atr: { 
    name: "Stop Loss ATR", 
    description: "Stop loss distance as ATR multiple",
    category: "risk",
    range: "0.5-3.0",
    default: 1.5,
    impact: "Higher values = wider stop losses, less frequent stops"
  },
  tp_atr: { 
    name: "Take Profit ATR", 
    description: "Take profit distance as ATR multiple",
    category: "risk",
    range: "1.0-5.0",
    default: 2.0,
    impact: "Higher values = larger profit targets"
  },
  signal_threshold: { 
    name: "Signal Threshold", 
    description: "Minimum confidence score required for trade execution",
    category: "ml",
    range: "0.3-0.8",
    default: 0.5,
    impact: "Higher values = fewer but higher quality signals"
  },
  max_risk_per_trade: {
    name: "Max Risk Per Trade",
    description: "Maximum percentage of account to risk per trade",
    category: "risk",
    range: "0.5-5.0",
    default: 2.0,
    impact: "Higher values = more aggressive position sizing"
  },
  model_confidence_threshold: {
    name: "ML Confidence",
    description: "Minimum machine learning model confidence required",
    category: "ml",
    range: "0.6-0.9",
    default: 0.75,
    impact: "Higher values = more selective ML predictions"
  },
  volatility_threshold: {
    name: "Volatility Filter",
    description: "Maximum ATR volatility to allow trading",
    category: "filter",
    range: "0.001-0.01",
    default: 0.005,
    impact: "Lower values = avoid high volatility periods"
  }
};

export function StrategyParamsEditor({ params, onChange, onSave, isLoading }: Props) {
  const [selectedCategory, setSelectedCategory] = useState<string>('trend');

  const updateParam = (key: keyof StrategyParams, value: string) => {
    onChange({ ...params, [key]: parseFloat(value) || 0 });
  };

  const getParamsByCategory = (category: string) => {
    return Object.entries(PARAMETER_DEFINITIONS).filter(([_, def]) => def.category === category);
  };

  const categories = [
    { id: 'trend', name: 'Trend Analysis', icon: TrendingUp, color: 'bg-blue-500' },
    { id: 'momentum', name: 'Momentum', icon: Activity, color: 'bg-green-500' },
    { id: 'risk', name: 'Risk Management', icon: Shield, color: 'bg-red-500' },
    { id: 'ml', name: 'Machine Learning', icon: Brain, color: 'bg-purple-500' },
    { id: 'filter', name: 'Filters', icon: Gauge, color: 'bg-yellow-500' }
  ];

  const renderParameterCard = (paramKey: string, definition: any) => {
    const currentValue = params[paramKey as keyof StrategyParams] || definition.default;
    
    return (
      <TooltipProvider key={paramKey}>
        <Card className="bg-gray-800/50 border-gray-700">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-medium text-white">
                {definition.name}
              </CardTitle>
              <Tooltip>
                <TooltipTrigger>
                  <Info className="w-4 h-4 text-gray-400 hover:text-cyan-400" />
                </TooltipTrigger>
                <TooltipContent className="max-w-xs">
                  <div className="space-y-1">
                    <p className="font-medium">{definition.description}</p>
                    <p className="text-xs text-gray-300">Range: {definition.range}</p>
                    <p className="text-xs text-gray-300">Impact: {definition.impact}</p>
                  </div>
                </TooltipContent>
              </Tooltip>
            </div>
          </CardHeader>
          <CardContent className="pt-0">
            <div className="space-y-2">
              <Input
                type="number"
                step="0.1"
                value={currentValue}
                onChange={(e) => updateParam(paramKey as keyof StrategyParams, e.target.value)}
                className="bg-gray-900/50 border-gray-600 text-white h-8"
              />
              <div className="flex items-center justify-between text-xs">
                <span className="text-gray-500">Default: {definition.default}</span>
                <Badge className="text-xs border border-gray-600 text-gray-300">
                  {definition.range}
                </Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      </TooltipProvider>
    );
  };

  return (
    <TooltipProvider>
      <div className="space-y-6">
        {/* Header with Stats */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-white">Strategy Hyperparameters</h2>
            <p className="text-gray-400">Fine-tune your trading algorithm's behavior</p>
          </div>
          <div className="glass-card p-4">
            <div className="text-xs text-gray-400">Total Parameters</div>
            <div className="text-xl font-bold text-cyan-400">
              {Object.keys(PARAMETER_DEFINITIONS).length}
            </div>
          </div>
        </div>

        {/* Category Navigation */}
        <div className="flex flex-wrap gap-2">
          {categories.map((category) => {
            const Icon = category.icon;
            const isActive = selectedCategory === category.id;
            const paramCount = getParamsByCategory(category.id).length;
            
            return (
              <button
                key={category.id}
                onClick={() => setSelectedCategory(category.id)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg transition-all ${
                  isActive 
                    ? `${category.color} text-white shadow-lg` 
                    : 'bg-gray-800/50 text-gray-300 hover:bg-gray-700/50'
                }`}
              >
                <Icon className="w-4 h-4" />
                <span>{category.name}</span>
                <Badge className="ml-1 text-xs bg-gray-700 text-gray-300">
                  {paramCount}
                </Badge>
              </button>
            );
          })}
        </div>

        {/* Parameters Grid */}
        <div className="space-y-6">
          {categories.map((category) => {
            if (selectedCategory !== category.id) return null;
            
            const categoryParams = getParamsByCategory(category.id);
            const Icon = category.icon;
            
            return (
              <Card key={category.id} className="glass-card border-0">
                <CardHeader>
                  <CardTitle className="flex items-center gap-3 text-white">
                    <Icon className="w-6 h-6 text-cyan-400" />
                    {category.name} Parameters
                    <Badge className="bg-cyan-500 text-white">
                      {categoryParams.length} parameters
                    </Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {categoryParams.map(([paramKey, definition]) => 
                      renderParameterCard(paramKey, definition)
                    )}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="bg-green-500/10 border-green-500/20">
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-green-400">Conservative Profile</p>
                  <p className="text-xs text-green-300">Lower risk, stable returns</p>
                </div>
                <Button 
                  className="px-3 py-1 text-sm border border-green-500 bg-transparent text-green-400 hover:bg-green-500/20"
                >
                  Apply
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-yellow-500/10 border-yellow-500/20">
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-yellow-400">Balanced Profile</p>
                  <p className="text-xs text-yellow-300">Moderate risk and reward</p>
                </div>
                <Button 
                  className="px-3 py-1 text-sm border border-yellow-500 bg-transparent text-yellow-400 hover:bg-yellow-500/20"
                >
                  Apply
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card className="bg-red-500/10 border-red-500/20">
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium text-red-400">Aggressive Profile</p>
                  <p className="text-xs text-red-300">Higher risk, maximum returns</p>
                </div>
                <Button 
                  className="px-3 py-1 text-sm border border-red-500 bg-transparent text-red-400 hover:bg-red-500/20"
                >
                  Apply
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Save Button */}
        <div className="sticky bottom-4">
          <Button
            onClick={onSave}
            disabled={isLoading}
            className="w-full bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-600 hover:to-blue-600 text-white py-3 text-lg font-semibold shadow-lg"
          >
            {isLoading ? (
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Optimizing Strategy...
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Target className="w-5 h-5" />
                Deploy Optimized Strategy
              </div>
            )}
          </Button>
        </div>
      </div>
    </TooltipProvider>
  );
}
