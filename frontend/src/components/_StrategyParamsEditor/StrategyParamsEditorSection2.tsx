'use client';


import { Button } from '@/components/ui/button';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';

import { Target } from 'lucide-react';
import { PARAMETER_DEFINITIONS } from "./definitions";
import type { useStrategyParamsEditorState } from "./useStrategyParamsEditorState";
import { StrategyParamsEditorSection1 } from "./StrategyParamsEditorSection1";
type Context = ReturnType<typeof useStrategyParamsEditorState>;
export function StrategyParamsEditorSection2({context}: {context: Context}) {
const { onSave, isLoading, selectedCategory, setSelectedCategory, getParamsByCategory, categories, renderParameterCard } = context;
return (<div className="space-y-6">
        {/* Header with Stats */}
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-white">Strategy Hyperparameters</h2>
            <p className="text-[var(--muted-foreground)]">Fine-tune your trading algorithm&apos;s behavior</p>
          </div>
          <div className="glass-card p-4">
            <div className="text-xs text-[var(--muted-foreground)]">Total Parameters</div>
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
                    : 'bg-[var(--muted)]/50 text-gray-300 hover:bg-gray-700/50'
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
        <StrategyParamsEditorSection1 />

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
      </div>);
}
