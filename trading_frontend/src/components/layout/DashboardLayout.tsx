'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { motion } from 'framer-motion';
import {
  BarChart3,
  Briefcase,
  History,
  Settings,
  LogOut,
  Menu,
  X,
  Activity,
  Target,
  Bell,
  TrendingUp
} from 'lucide-react';
import { logout } from '@/lib/auth';
import { useRouter } from 'next/navigation';
import TimeDisplay from '@/components/TimeDisplay';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: BarChart3 },
  { name: 'Strategies', href: '/dashboard/strategies', icon: Target },
  { name: 'Active Trades', href: '/dashboard/trades', icon: Briefcase },
  { name: 'Trade History', href: '/dashboard/trades/history', icon: History },
  { name: 'Analytics', href: '/dashboard/analytics', icon: TrendingUp },
  { name: 'Notifications', href: '/dashboard/notifications', icon: Bell },
  { name: 'Configuration', href: '/dashboard/config', icon: Settings },
];

interface DashboardLayoutProps {
  children: React.ReactNode;
}

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [isDesktop, setIsDesktop] = useState(false);
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    const mediaQuery = window.matchMedia('(min-width: 1024px)');

    const sync = () => {
      setIsDesktop(mediaQuery.matches);
      if (mediaQuery.matches) setSidebarOpen(false);
    };

    sync();
    mediaQuery.addEventListener('change', sync);
    return () => mediaQuery.removeEventListener('change', sync);
  }, []);

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <div className="min-h-screen bg-[var(--background)] flex">
      {/* Mobile sidebar overlay */}
      {!isDesktop && sidebarOpen && (
        <div
          className="fixed inset-0 z-40 lg:hidden bg-black/50"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <motion.div
        initial={{ x: -280 }}
        animate={{ x: isDesktop ? 0 : sidebarOpen ? 0 : -280 }}
        transition={{ type: 'tween' }}
        className={
          (isDesktop
            ? 'relative z-50 w-64 flex-shrink-0'
            : 'fixed inset-y-0 left-0 z-50 w-64') +
          ' bg-white border-r border-[var(--aws-gray-200)]'
        }
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between h-16 px-6 border-b border-[var(--aws-gray-200)]">
            <div className="flex items-center space-x-3">
              <Activity className="h-8 w-8 text-[var(--aws-orange)]" />
              <span className="text-xl font-bold text-[var(--aws-gray-900)]">XM AutoTrader</span>
            </div>
            <button
              onClick={() => setSidebarOpen(false)}
              className="lg:hidden text-[var(--aws-gray-400)] hover:text-[var(--aws-gray-600)]"
            >
              <X className="h-6 w-6" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-4 py-6 space-y-2">
            {navigation.map((item) => {
              const isActive = pathname === item.href;
              return (
                <Link
                  key={item.name}
                  href={item.href}
                  className={`flex items-center px-4 py-3 text-sm font-medium rounded-lg transition-colors duration-200 ${
                    isActive
                      ? 'bg-[var(--aws-orange)]/10 text-[var(--aws-orange)] border border-[var(--aws-orange)]/20'
                      : 'text-[var(--aws-gray-600)] hover:bg-[var(--aws-gray-100)] hover:text-[var(--aws-gray-900)]'
                  }`}
                  onClick={() => setSidebarOpen(false)}
                >
                  <item.icon className="h-5 w-5 mr-3" />
                  {item.name}
                </Link>
              );
            })}
          </nav>

          {/* Logout */}
          <div className="p-4 border-t border-[var(--aws-gray-200)]">
            <button
              onClick={handleLogout}
              className="flex items-center w-full px-4 py-3 text-sm font-medium text-[var(--aws-gray-600)] rounded-lg hover:bg-[var(--aws-red)]/10 hover:text-[var(--aws-red)] transition-colors duration-200"
            >
              <LogOut className="h-5 w-5 mr-3" />
              Logout
            </button>
          </div>
        </div>
      </motion.div>

      {/* Main content */}
      <div className="flex-1 min-w-0 overflow-hidden">
        {/* Top navbar */}
        <div className="sticky top-0 z-40 bg-white/80 backdrop-blur-sm border-b border-[var(--aws-gray-200)]">
          <div className="flex items-center justify-between h-16 px-4 sm:px-6 lg:px-8">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden text-[var(--aws-gray-400)] hover:text-[var(--aws-gray-600)]"
            >
              <Menu className="h-6 w-6" />
            </button>

            <div className="flex items-center space-x-4">
              <TimeDisplay />
              <div className="text-sm text-[var(--aws-gray-400)]">
              </div>
            </div>
          </div>
        </div>

        {/* Page content */}
        <main className="w-full h-full overflow-auto bg-[var(--background)]">
          {children}
        </main>
      </div>
    </div>
  );
}