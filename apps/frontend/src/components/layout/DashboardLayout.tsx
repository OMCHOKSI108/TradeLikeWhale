'use client';


import { useEffect, useState } from 'react';
import Link from 'next/link';
import { usePathname, useRouter } from 'next/navigation';
import { Activity, BarChart3, Bell, Briefcase, Eye, History, LogOut, Menu, PanelLeftClose, PanelLeftOpen, Target, X } from 'lucide-react';
import { logout } from '@/lib/auth';
import { useBotStats } from '@/hooks/useTradeData';
import TimeDisplay from '@/components/TimeDisplay';
import BrokerSwitcher from '@/components/BrokerSwitcher';

const navigation = [
  { name: 'Overview', href: '/dashboard', icon: Activity },
  { name: 'Watchlist', href: '/dashboard/watchlist', icon: Eye },
  { name: 'Strategies', href: '/dashboard/strategies', icon: Target },
  { name: 'Positions', href: '/dashboard/trades', icon: Briefcase },
  { name: 'Trade history', href: '/dashboard/trades/history', icon: History },
  { name: 'Analytics', href: '/dashboard/analytics', icon: BarChart3 },
  { name: 'Notifications', href: '/dashboard/notifications', icon: Bell },
];

// Reached from a strategy's stored runs, so it has no sidebar entry.
const linkedPages: Record<string, string> = {
  '/dashboard/backtests': 'Backtests',
};

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const pathname = usePathname();
  const router = useRouter();
  const { data } = useBotStats();
  useEffect(() => {
    const close = (event: KeyboardEvent) => { if (event.key === 'Escape') setOpen(false); };
    window.addEventListener('keydown', close);
    return () => window.removeEventListener('keydown', close);
  }, []);

  return (
    <div className="terminal-shell">
      {open && <button className="terminal-overlay lg:hidden" aria-label="Close navigation" onClick={() => setOpen(false)} />}
      <aside id="terminal-navigation" className={`terminal-sidebar ${open ? 'is-open' : ''} ${sidebarCollapsed ? 'is-collapsed' : ''}`}>
        <Link href="/dashboard" className="terminal-brand" onClick={() => setOpen(false)}>
          <span className="terminal-brand-mark">W</span>
          <span>TradeLikeWhale<small>TRADING WORKSPACE</small></span>
        </Link>
        <button className="terminal-mobile-close lg:hidden" aria-label="Close navigation" onClick={() => setOpen(false)}><X size={20} /></button>
        <nav aria-label="Workspace">
          <p className="terminal-nav-caption">WORKSPACE</p>
          {navigation.map(({ name, href, icon: Icon }) => (
            <Link key={href} href={href} aria-current={pathname === href ? 'page' : undefined}
              className={`terminal-nav-link ${pathname === href ? 'is-active' : ''}`}
              onClick={() => setOpen(false)}><Icon size={17} /><span>{name}</span></Link>
          ))}
        </nav>
        <div className="terminal-sidebar-footer">
          <p>Rules before reactions.</p>
          <button onClick={() => { logout(); router.push('/login'); }}><LogOut size={16} /> Sign out</button>
        </div>
      </aside>
      <div className="terminal-workspace">
        <header className="terminal-topbar">
          <div className="flex items-center gap-3">
            <button
              className="terminal-sidebar-toggle hidden lg:inline-flex"
              aria-label={sidebarCollapsed ? 'Open sidebar' : 'Close sidebar'}
              aria-controls="terminal-navigation"
              aria-expanded={!sidebarCollapsed}
              onClick={() => setSidebarCollapsed(value => !value)}
            >
              {sidebarCollapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
            </button>
            <button className="lg:hidden" aria-label={open ? 'Close navigation' : 'Open navigation'} aria-controls="terminal-navigation" aria-expanded={open} onClick={() => setOpen(value => !value)}>
              {open ? <X size={21} /> : <Menu size={21} />}
            </button>
            <span className="terminal-breadcrumb">Workspace <span>/</span> {navigation.find(item => item.href === pathname)?.name ?? linkedPages[pathname] ?? 'Trading'}</span>
          </div>
          <div className="min-w-0 flex items-center gap-2 sm:gap-3">
            <BrokerSwitcher />
            <span className={`terminal-mode ${data?.mode === 'live' ? 'is-live' : ''}`}>{data?.mode?.toUpperCase() ?? 'CONNECTING'}</span>
            <TimeDisplay />
          </div>
        </header>
        <main id="main-content" className="terminal-main">{children}</main>
      </div>
    </div>
  );
}
