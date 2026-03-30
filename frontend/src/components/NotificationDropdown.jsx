import { AlertTriangle, ShieldAlert, ShieldCheck, Clock, X } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

const SEVERITY_STYLES = {
  CRITICAL: {
    bg: 'bg-cyber-danger/10', border: 'border-cyber-danger/30',
    icon: <ShieldAlert className="text-cyber-danger" size={16} />,
    title: 'text-cyber-danger'
  },
  HIGH: {
    bg: 'bg-cyber-warning/10', border: 'border-cyber-warning/30',
    icon: <AlertTriangle className="text-cyber-warning" size={16} />,
    title: 'text-cyber-warning'
  },
  MEDIUM: {
    bg: 'bg-cyber-primary/10', border: 'border-cyber-primary/30',
    icon: <ShieldCheck className="text-cyber-primary" size={16} />,
    title: 'text-cyber-primary'
  },
  LOW: {
    bg: 'bg-cyber-success/10', border: 'border-cyber-success/30',
    icon: <ShieldCheck className="text-cyber-success" size={16} />,
    title: 'text-cyber-success'
  }
};

export default function NotificationDropdown({ alerts = [], onClose, onClear }) {
  return (
    <div className="absolute top-12 right-0 w-80 max-h-[480px] z-50 flex flex-col
                    bg-cyber-card border border-cyber-border rounded-xl shadow-2xl overflow-hidden
                    animate-in fade-in zoom-in slide-in-from-top-2 duration-200">
      
      {/* Header */}
      <div className="p-4 border-b border-cyber-border flex items-center justify-between bg-cyber-card/50 backdrop-blur-sm">
        <div className="flex items-center gap-2">
          <BellIcon size={14} className="text-cyber-primary" />
          <h3 className="text-sm font-bold text-cyber-text tracking-wider uppercase">Security Alerts</h3>
        </div>
        <button onClick={onClose} className="p-1 hover:bg-white/5 rounded-lg text-cyber-muted transition-colors">
          <X size={14} />
        </button>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto custom-scrollbar">
        {alerts.length === 0 ? (
          <div className="p-10 flex flex-col items-center justify-center text-center">
            <ShieldCheck size={32} className="text-cyber-success/40 mb-3" />
            <p className="text-xs text-cyber-muted">No recent threats detected</p>
            <p className="text-[10px] text-cyber-muted/60 mt-1 italic">Network is currently secured</p>
          </div>
        ) : (
          <div className="divide-y divide-cyber-border/50">
            {alerts.slice(0, 10).map((alert) => {
                const style = SEVERITY_STYLES[alert.severity?.toUpperCase()] || SEVERITY_STYLES.LOW;
                return (
                  <div key={alert.id} className="p-3.5 hover:bg-white/[0.02] transition-colors group cursor-default">
                    <div className="flex gap-3">
                      <div className={`mt-0.5 w-7 h-7 rounded-lg shrink-0 flex items-center justify-center ${style.bg} border ${style.border}`}>
                        {style.icon}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between mb-0.5">
                          <span className={`text-[11px] font-bold uppercase tracking-tight ${style.title}`}>
                            {alert.attack_type || 'Unknown'}
                          </span>
                          <span className="text-[9px] text-cyber-muted flex items-center gap-1 font-mono">
                            <Clock size={9} />
                            {formatDistanceToNow(new Date(alert.timestamp), { addSuffix: true })}
                          </span>
                        </div>
                        <p className="text-[11px] text-cyber-text/80 line-clamp-2 leading-relaxed">
                          {alert.message || `Anomalous pattern from ${alert.src_ip}`}
                        </p>
                        <div className="mt-1.5 flex items-center justify-between">
                            <span className="text-[9px] font-mono text-cyber-muted/70">
                                SRC: <span className="text-cyber-primary/60">{alert.src_ip}</span>
                            </span>
                        </div>
                      </div>
                    </div>
                  </div>
                );
            })}
          </div>
        )}
      </div>

      {/* Footer */}
      {alerts.length > 0 && (
        <div className="p-3 border-t border-cyber-border bg-cyber-card/30 flex items-center justify-center">
          <button 
            onClick={onClear}
            className="text-[10px] font-bold text-cyber-primary hover:text-cyber-primary/80 transition-colors uppercase tracking-widest px-4 py-1.5"
          >
            Clear Notifications
          </button>
        </div>
      )}
    </div>
  );
}

function BellIcon({ size, className }) {
  return (
    <svg 
      width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" 
      strokeLinecap="round" strokeLinejoin="round" className={className}
    >
      <path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9" />
      <path d="M10.3 21a1.94 1.94 0 0 0 3.4 0" />
    </svg>
  );
}
