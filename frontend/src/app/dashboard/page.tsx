'use client';


import { useDashboardPageState } from "./_DashboardPage/useDashboardPageState";
import { DashboardPageSection4 } from "./_DashboardPage/DashboardPageSection4";
import CenteredLoader from '@/components/CenteredLoader';
export default function DashboardPage() {
const context = useDashboardPageState();
const { statsLoading }=context;
if (statsLoading) {
    return <CenteredLoader label="Loading dashboard…" />;
  }
return ((
    <div className="w-full h-full overflow-x-hidden">
      <DashboardPageSection4 context={context} />
    </div>
  ));
}
