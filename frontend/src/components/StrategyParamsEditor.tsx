'use client';


import { TooltipProvider } from '@/components/ui/tooltip';

import { Props } from "./_StrategyParamsEditor/definitions";
import { useStrategyParamsEditorState } from "./_StrategyParamsEditor/useStrategyParamsEditorState";
import { StrategyParamsEditorSection2 } from "./_StrategyParamsEditor/StrategyParamsEditorSection2";
export function StrategyParamsEditor({ params, onChange, onSave, isLoading }: Props) {
const context = useStrategyParamsEditorState({ params, onChange, onSave, isLoading });

return ((
    <TooltipProvider>
      <StrategyParamsEditorSection2 context={context} />
    </TooltipProvider>
  ));
}
