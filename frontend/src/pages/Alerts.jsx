import { useEffect, useState, useCallback } from 'react';
import { Bell, RefreshCw, Filter, AlertTriangle, Shield, Zap } from 'lucide-react';
import { getAlerts } from '../services/api';

const SEVERITY_ORDER = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3 };

function severityClass(s) {
  switch ((s ?? '').toUpperCase()) {
    case 'CRITICAL': return 'badge-critical';
    case 'HIGH':     return 'badge-high';
    case 'MEDIUM':   return 'badge-medium';
    default:         return 'badge-low';
  }
}

function severityIcon(s) {
  switch ((s ?? '').toUpperCase()) {
    case 'CRITICAL':
    case 'HIGH':   return <AlertTriangle size={14} className="text-cyber-danger" />;
    case 'MEDIUM': return <Zap size={14} className="text-cyber-warning" />;
    default:       return <Shield size={14} className="text-cyber-success" />;
  }
}

function timeAgo(iso) {
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000);
  if (diff < 60)      return `${diff}s ago`;
  if (diff < 3600)    return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400)   return `${Math.floor(diff / 3600)}h ago`;
  return new Date(iso).toLocaleDateString();
}

export default function Alerts() {
  const [alerts, setAlerts]     = useState([]);
  const [loading, setLoading]   = useState(true);
  const [filter, setFilter]     = useState('ALL');
  const [countdown, setCountdown] = useState(5);

  const load = useCallback(async () => {
    try {
      const data = await getAlerts();
      // Sort by severity then timestamp
      const sorted = [...data].sort((a, b) => {
        const sd = (SEVERITY_ORDER[a.severity] ?? 3) - (SEVERITY_ORDER[b.severity] ?? 3);
        if (sd !== 0) return sd;
        return new Date(b.timestamp) - new Date(a.timestamp);
      });
      setAlerts(sorted);
    } finally {
      setLoading(false);
      setCountdown(5);
    }
  }, []);

  useEffect(() => {
    load();
    const refresh = setInterval(load, 5000);
    const tick    = setInterval(() => setCountdown((c) => (c <= 1 ? 5 : c - 1)), 1000);
    return () => { clearInterval(refresh); clearInterval(tick); };
  }, [load]);

  const LEVELS = ['ALL', 'CRITICAL', 'HIGH', 'MEDIUM', 'LOW'];

  const filtered = filter === 'ALL'
    ? alerts
    : alerts.filter((a) => (a.severity ?? '').toUpperCase() === filter);

  return (
    <div className="space-y-4 animate-fade-in">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Bell size={20} className="text-cyber-accent" />
            Alert Center
          </h1>
          <p className="text-xs text-cyber-muted mt-0.5">
            {alerts.length} total alerts · auto-refreshes in {countdown}s
          </p>
        </div>
        <button
          className="btn-ghost flex items-center gap-2"
          onClick={load}
        >
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      {/* Severity filter pills */}
      <div className="flex items-center gap-2 flex-wrap">
        <Filter size={13} className="text-cyber-muted" />
        {LEVELS.map((l) => (
          <button
            key={l}
            onClick={() => setFilter(l)}
            className={`text-xs px-3 py-1 rounded-full border transition-all duration-200 ${
              filter === l
                ? 'bg-cyber-accent/20 border-cyber-accent text-cyber-accent'
                : 'border-cyber-border text-cyber-muted hover:border-cyber-text'
            }`}
          >
            {l}
            {l !== 'ALL' && (
              <span className="ml-1.5 text-[10px] opacity-60">
                {alerts.filter((a) => (a.severity ?? 'LOW').toUpperCase() === l).length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map((s) => {
          const count = alerts.filter((a) => (a.severity ?? 'LOW').toUpperCase() === s).length;
          const colors = {
            CRITICAL: 'text-red-400 bg-red-900/20 border-red-800/30',
            HIGH:     'text-cyber-danger bg-cyber-danger/10 border-cyber-danger/20',
            MEDIUM:   'text-cyber-warning bg-cyber-warning/10 border-cyber-warning/20',
            LOW:      'text-cyber-success bg-cyber-success/10 border-cyber-success/20',
          };
          return (
            <div key={s} className={`card ${colors[s]} border text-center py-3`}>
              <p className="text-2xl font-bold">{count}</p>
              <p className="text-xs mt-0.5 opacity-80">{s}</p>
            </div>
          );
        })}
      </div>

      {/* Alert list */}
      <div className="space-y-2">
        {loading ? (
          <div className="card flex items-center justify-center py-12">
            <div className="w-6 h-6 border-2 border-cyber-accent border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="card text-center py-12">
            <Shield size={32} className="text-cyber-success mx-auto mb-2" />
            <p className="text-sm text-cyber-muted">No alerts for selected filter</p>
          </div>
        ) : (
          filtered.map((alert) => (
            <div
              key={alert.id || alert.timestamp}
              className={`card border-l-2 transition-all duration-200 hover:shadow-cyber cursor-default animate-fade-in ${
                alert.severity === 'CRITICAL' || alert.severity === 'HIGH'
                  ? 'border-l-cyber-danger'
                  : alert.severity === 'MEDIUM'
                  ? 'border-l-cyber-warning'
                  : 'border-l-cyber-success'
              }`}
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-start gap-3 min-w-0">
                  <div className="mt-0.5 shrink-0">{severityIcon(alert.severity)}</div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <span className="font-semibold text-sm text-white">{alert.attack_type}</span>
                      <span className={severityClass(alert.severity)}>{alert.severity ?? 'LOW'}</span>
                    </div>
                    <p className="text-xs text-cyber-muted mt-1">{alert.message}</p>
                    <div className="flex items-center gap-4 mt-2 text-[11px] text-cyber-muted font-mono flex-wrap">
                      <span>SRC: <span className="text-cyber-text">{alert.src_ip}</span></span>
                      <span>DST: <span className="text-cyber-text">{alert.dst_ip}</span></span>
                      <span>Confidence: <span className="text-cyber-accent">{((alert.confidence ?? 0) * 100).toFixed(1)}%</span></span>
                      <span>Anomaly: <span className="text-cyber-warning">{((alert.anomaly_score ?? 0)).toFixed(3)}</span></span>
                    </div>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-[11px] text-cyber-muted">{timeAgo(alert.timestamp)}</p>
                  <p className="text-[10px] text-cyber-muted/50 font-mono mt-0.5">
                    {new Date(alert.timestamp).toLocaleTimeString('en-US', { hour12: false })}
                  </p>
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
