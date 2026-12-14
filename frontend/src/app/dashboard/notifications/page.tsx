'use client';


import { useNotificationsPageState } from "./_NotificationsPage/useNotificationsPageState";
import { NotificationsPageSection5 } from "./_NotificationsPage/NotificationsPageSection5";
import CenteredLoader from '@/components/CenteredLoader';
export default function NotificationsPage() {
const context = useNotificationsPageState();
const { isLoading }=context;
if (isLoading) {
    return <CenteredLoader label="Loading notifications…" />;
  }
return ((
    <NotificationsPageSection5 context={context} />
  ));
}
