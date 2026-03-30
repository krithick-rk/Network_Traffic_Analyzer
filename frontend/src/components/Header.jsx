import { useEffect, useState, useRef } from 'react';
import { Bell, AlertTriangle, Clock } from 'lucide-react';
import NotificationDropdown from './NotificationDropdown';
import { getAlerts } from '../services/api';

export default function Header({ alertCount = 0 }) {
  const [time, setTime] = useState(new Date());
  const [showNotifications, setShowNotifications] = useState(false);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(false);
  const dropdownRef = useRef(null);

  useEffect(() => {
    const t = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  // Handle clicking outside to close
  useEffect(() => {
    const handleClick = (e) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target)) {
        setShowNotifications(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  const handleToggleNotifications = async () => {
    if (!showNotifications) {
      setLoading(true);
      try {
        const data = await getAlerts();
        setAlerts(data);
      } catch (err) {
        console.error("Failed to fetch alerts", err);
      } finally {
        setLoading(false);
      }
    }
    setShowNotifications(!showNotifications);
  };

  const formatted = time.toLocaleTimeString('en-US', {
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  });
  const dateStr = time.toLocaleDateString('en-US', {
    weekday: 'short', month: 'short', day: 'numeric',
  });

  return (
    <header className="h-14 flex items-center justify-between px-6 bg-cyber-card border-b border-cyber-border shrink-0 z-40">
      {/* Left */}
      <div className="flex items-center gap-3">
        <div className="flex items-center gap-2">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyber-success opacity-60" />
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-cyber-success" />
          </span>
          <span className="text-xs font-medium text-cyber-success underline decoration-cyber-success/30 underline-offset-4">LIVE</span>
        </div>
        <div className="h-4 w-px bg-cyber-border/50" />
        <span className="text-xs text-cyber-muted font-mono tracking-tight uppercase opacity-70">NIDS Core Active</span>
      </div>

      {/* Right */}
      <div className="flex items-center gap-5">
        {/* Time */}
        <div className="flex items-center gap-2 text-xs text-cyber-muted bg-white/5 px-3 py-1 rounded-full border border-white/5">
          <Clock size={12} className="opacity-50" />
          <span className="font-mono text-cyber-text tracking-wider">{formatted}</span>
          <span className="opacity-30">|</span>
          <span className="font-medium text-[10px] uppercase opacity-80">{dateStr}</span>
        </div>

        {/* Alert bell */}
        <div className="relative" ref={dropdownRef}>
          <button 
            onClick={handleToggleNotifications}
            className={`p-2 rounded-lg transition-all duration-300 relative group
                        ${showNotifications ? 'bg-cyber-primary/20 text-cyber-primary' : 'hover:bg-white/5 text-cyber-muted'}`}
          >
            <Bell size={18} className={alertCount > 0 ? 'animate-pulse text-cyber-warning' : ''} />
            {alertCount > 0 && (
              <span className="absolute top-1 right-1 min-w-[14px] h-3.5 px-1 rounded-full bg-cyber-danger
                               text-[9px] font-black text-white flex items-center justify-center leading-none
                               shadow-[0_0_10px_rgba(239,68,68,0.5)] border border-cyber-card">
                {alertCount > 99 ? '99+' : alertCount}
              </span>
            )}
          </button>

          {showNotifications && (
            <NotificationDropdown 
              alerts={alerts} 
              onClose={() => setShowNotifications(false)}
              onClear={() => setAlerts([])}
            />
          )}
        </div>

        {/* Threat level */}
        <div className="flex items-center gap-1.5 px-3 py-1 rounded-lg bg-cyber-warning/10 border border-cyber-warning/30 shadow-[0_0_10px_rgba(245,158,11,0.1)]">
          <AlertTriangle size={12} className="text-cyber-warning" />
          <span className="text-[10px] font-black text-cyber-warning tracking-widest uppercase">Elevated Risk</span>
        </div>
      </div>
    </header>
  );
}
