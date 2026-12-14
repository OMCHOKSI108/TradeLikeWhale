'use client';

import { useState } from 'react';
import { Input } from '@/components/ui/input';

import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { TooltipProvider, Tooltip, TooltipTrigger, TooltipContent } from '@/components/ui/tooltip';
import { Info, TrendingUp, Activity, Gauge, Shield, Brain } from 'lucide-react';
import { StrategyParams, Props, PARAMETER_DEFINITIONS } from "./definitions";
export function useStrategyParamsEditorState({ params, onChange, onSave, isLoading }: Props) {
const [selectedCategory, setSelectedCategory] = useState<string>('trend');
const updateParam = (key: keyof StrategyParams, value: string) => {
    onChange({ ...params, [key]: parseFloat(value) || 0 });
  };
const getParamsByCategory = (category: string) => {
    return Object.entries(PARAMETER_DEFINITIONS).filter(([, def]) => def.category === category);
  };
const categories = [
    { id: 'trend', name: 'Trend Analysis', icon: TrendingUp, color: 'bg-blue-500' },
    { id: 'momentum', name: 'Momentum', icon: Activity, color: 'bg-green-500' },
    { id: 'risk', name: 'Risk Management', icon: Shield, color: 'bg-red-500' },
    { id: 'ml', name: 'Machine Learning', icon: Brain, color: 'bg-purple-500' },
    { id: 'filter', name: 'Filters', icon: Gauge, color: 'bg-yellow-500' }
  ];
const renderParameterCard = (paramKey: string, definition: (typeof PARAMETER_DEFINITIONS)[keyof typeof PARAMETER_DEFINITIONS]) => {
    const currentValue = params[paramKey as keyof StrategyParams] || definition.default;

    return (
      <TooltipProvider key={paramKey}>
        <Card className="bg-[var(--muted)]/50 border-[var(--border)]">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <CardTitle className="text-sm font-medium text-white">
                {definition.name}
              </CardTitle>
              <Tooltip>
                <TooltipTrigger>
                  <Info className="w-4 h-4 text-[var(--muted-foreground)] hover:text-cyan-400" />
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
                className="bg-[var(--muted)]/50 border-gray-600 text-white h-8"
              />
              <div className="flex items-center justify-between text-xs">
                <span className="text-[var(--muted-foreground)]">Default: {definition.default}</span>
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
return { params, onChange, onSave, isLoading, selectedCategory, setSelectedCategory, updateParam, getParamsByCategory, categories, renderParameterCard };
}
