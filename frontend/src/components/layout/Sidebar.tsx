'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { cn } from '@/lib/utils';
import {
  Store,
  Play,
  Settings,
  LayoutDashboard,
  Code2,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';
import { useState } from 'react';
import { useAuthStore } from '@/store/authStore';
import { OgentiIcon } from '@/components/common/OgentiLogo';

const navigation = [
  { name: 'Marketplace', href: '/marketplace', icon: Store },
  { name: 'Workspace', href: '/workspace', icon: Play },
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Developer', href: '/developer', icon: Code2 },
  { name: 'Settings', href: '/settings', icon: Settings },
];

export function Sidebar() {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const { isAuthenticated, user } = useAuthStore();

  // Hide sidebar on auth pages
  if (pathname?.startsWith('/auth')) return null;

  const filteredNav = navigation.filter((item) => {
    if (item.href === '/developer' && user?.role !== 'DEVELOPER' && user?.role !== 'ADMIN') return false;
    if (['/dashboard', '/workspace', '/settings', '/developer'].includes(item.href) && !isAuthenticated) return false;
    return true;
  });

  return (
    <aside
      className={cn(
        'h-screen bg-bg-secondary border-r border-border-primary flex flex-col transition-all duration-200',
        collapsed ? 'w-16' : 'w-56'
      )}
    >
      {/* Logo */}
      <div className="h-14 flex items-center px-4 border-b border-border-primary">
        <Link href="/" className="flex items-center gap-2">
          <OgentiIcon size={32} variant="light" />
          {!collapsed && (
            <span className="font-semibold text-sm text-text-primary tracking-tight">ogenti</span>
          )}
        </Link>
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-4 px-2">
        <ul className="space-y-1">
          {filteredNav.map((item) => {
            const isActive = pathname === item.href || pathname?.startsWith(item.href + '/');
            return (
              <li key={item.name}>
                <Link
                  href={item.href}
                  className={cn(
                    'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm transition-all duration-150',
                    isActive
                      ? 'bg-white text-black font-medium'
                      : 'text-text-secondary hover:text-text-primary hover:bg-bg-elevated'
                  )}
                  title={collapsed ? item.name : undefined}
                >
                  <item.icon size={18} />
                  {!collapsed && <span>{item.name}</span>}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Collapse toggle */}
      <div className="p-2 border-t border-border-primary">
        <button
          onClick={() => setCollapsed(!collapsed)}
          className="w-full flex items-center justify-center py-2 rounded-lg text-text-tertiary hover:text-text-secondary hover:bg-bg-elevated transition-colors"
        >
          {collapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>
    </aside>
  );
}
