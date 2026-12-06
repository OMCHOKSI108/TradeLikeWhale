'use client';


import { useDashboardPageState } from "./_DashboardPage/useDashboardPageState";
import { DashboardPageSection4 } from "./_DashboardPage/DashboardPageSection4";
export default function DashboardPage() {
const context = useDashboardPageState();
const { statsLoading }=context;
if (statsLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--terminal-orange)] border-t-transparent"></div>
      </div>
    );
  }
return ((
    <div className="w-full h-full overflow-x-hidden">
      <DashboardPageSection4 context={context} />
    </div>
  ));
}
