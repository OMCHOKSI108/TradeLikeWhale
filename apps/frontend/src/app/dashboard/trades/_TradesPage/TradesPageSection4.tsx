'use client';


import { motion } from 'framer-motion';

import { Button } from '@/components/ui/button';

import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';

import { X } from 'lucide-react';

import type { useTradesPageState } from "./useTradesPageState";

type Context = ReturnType<typeof useTradesPageState>;
export function TradesPageSection4({context}: {context: Context}) {
const { selectedTrade, setModifyMode, newSL, setNewSL, newTP, setNewTP, modifyTradeMutation, submitModifyTrade } = context;
if (!selectedTrade) return null;
return (<motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-[var(--card)] rounded-lg shadow-xl w-full max-w-md p-6"
          >
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg font-bold text-[var(--terminal-gray-900)]">Modify Trade #{selectedTrade.ticket}</h3>
              <button
                onClick={() => setModifyMode(false)}
                className="text-[var(--terminal-gray-500)] hover:text-[var(--terminal-gray-700)]"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <Label htmlFor="sl">Stop Loss</Label>
                <Input
                  id="sl"
                  type="number"
                  step="0.00001"
                  value={newSL}
                  onChange={(e) => setNewSL(e.target.value)}
                  placeholder="0.00000"
                />
              </div>
              <div>
                <Label htmlFor="tp">Take Profit</Label>
                <Input
                  id="tp"
                  type="number"
                  step="0.00001"
                  value={newTP}
                  onChange={(e) => setNewTP(e.target.value)}
                  placeholder="0.00000"
                />
              </div>
            </div>

            <div className="flex justify-end gap-3 mt-6">
              <Button variant="terminal-secondary" onClick={() => setModifyMode(false)}>
                Cancel
              </Button>
              <Button
                variant="terminal-primary"
                onClick={submitModifyTrade}
                disabled={modifyTradeMutation.isPending}
              >
                {modifyTradeMutation.isPending ? 'Saving...' : 'Save Changes'}
              </Button>
            </div>
          </motion.div>);
}
