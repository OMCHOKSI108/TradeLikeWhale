'use client';


import { useNotificationsPageState } from "./_NotificationsPage/useNotificationsPageState";
import { NotificationsPageSection5 } from "./_NotificationsPage/NotificationsPageSection5";
export default function NotificationsPage() {
const context = useNotificationsPageState();
const { isLoading }=context;
if (isLoading) {
    return (
      <div className="flex items-center justify-center w-full h-full bg-[var(--terminal-gray-50)] overflow-x-hidden">
        <div className="animate-spin rounded-full h-12 w-12 border-2 border-[var(--terminal-orange)] border-t-transparent" />
      </div>
    );
  }
return ((
    <NotificationsPageSection5 context={context} />
  ));
}
