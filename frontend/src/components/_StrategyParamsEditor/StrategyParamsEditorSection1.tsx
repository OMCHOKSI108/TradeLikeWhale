'use client';



import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';


export function StrategyParamsEditorSection1() {
return (<div className="grid grid-cols-1 md:grid-cols-3 gap-4">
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
        </div>);
}
