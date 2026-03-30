import { useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  LayoutDashboard, Activity, Bell, BarChart3,
  Shield, ChevronLeft, ChevronRight, Wifi, FileText,
} from 'lucide-react';

const NAV_ITEMS = [
  { to: '/',                icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/traffic',         icon: Activity,         label: 'Live Traffic' },
  { to: '/alerts',          icon: Bell,             label: 'Alerts' },
  { to: '/visualizations',  icon: BarChart3,        label: 'Visualizations' },
  { to: '/bulk-analyzer',   icon: FileText,         label: 'Bulk Analyzer' },
];

export default function Sidebar({ collapsed, onToggle }) {
  return (
    <aside
      className={`
        relative flex flex-col bg-cyber-card border-r border-cyber-border
        transition-all duration-300 ease-in-out shrink-0
        ${collapsed ? 'w-16' : 'w-56'}
      `}
    >
      {/* Logo */}
      <div className="flex items-center gap-3 px-4 py-5 border-b border-cyber-border">
        <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-cyber-accent/20 border border-cyber-accent/30 flex items-center justify-center">
          <Shield size={16} className="text-cyber-accent" />
        </div>
        {!collapsed && (
          <div className="overflow-hidden">
            <p className="text-xs font-bold text-cyber-accent tracking-widest uppercase leading-none">NIDS</p>
            <p className="text-[10px] text-cyber-muted mt-0.5 whitespace-nowrap">Intrusion Detection</p>
          </div>
        )}
      </div>

      {/* Nav */}
      <nav className="flex-1 px-2 py-4 space-y-1">
        {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              isActive ? 'nav-item-active' : 'nav-item'
            }
            title={collapsed ? label : undefined}
          >
            <Icon size={18} className="shrink-0" />
            {!collapsed && <span className="whitespace-nowrap">{label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* System status */}
      {!collapsed && (
        <div className="px-4 py-3 border-t border-cyber-border">
          <div className="flex items-center gap-2 text-xs text-cyber-muted">
            <Wifi size={12} className="text-cyber-success" />
            <span className="text-cyber-success font-medium">System Online</span>
          </div>
          <p className="text-[10px] text-cyber-muted/60 mt-0.5 font-mono">v1.0.0 · NIDS Core</p>
        </div>
      )}

      {/* Collapse toggle */}
      <button
        onClick={onToggle}
        className="absolute -right-3 top-[72px] w-6 h-6 rounded-full bg-cyber-card border border-cyber-border
                   flex items-center justify-center text-cyber-muted hover:text-cyber-accent hover:border-cyber-accent
                   transition-all duration-200 z-10"
      >
        {collapsed ? <ChevronRight size={12} /> : <ChevronLeft size={12} />}
      </button>
    </aside>
  );
}
