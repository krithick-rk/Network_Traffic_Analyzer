import { useEffect, useState, useCallback } from 'react';
import {
  Shield, AlertTriangle, Activity, Wifi,
  TrendingUp, TrendingDown, Zap, Eye,
} from 'lucide-react';
import {
  PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
} from 'recharts';
import { getStats } from '../services/api';

const COLORS = {
  DoS:      '#ff3b3b',
  Probe:    '#ffb800',
  R2L:      '#ff6b35',
  U2R:      '#c084fc',
  DDoS:     '#f43f5e',
  PortScan: '#fb923c',
  Normal:   '#00ff88',
};

const RISK_COLORS = {
  LOW:    '#00ff88',
  MEDIUM: '#ffb800',
  HIGH:   '#ff3b3b',
};

function StatCard({ icon: Icon, label, value, sub, color, trend }) {
  return (
    <div className="stat-card animate-fade-in">
      <div className="flex items-start justify-between">
        <div className={`p-2.5 rounded-lg bg-opacity-15`} style={{ background: `${color}22` }}>
          <Icon size={20} style={{ color }} />
        </div>
        {trend !== undefined && (
          <div className={`flex items-center gap-1 text-xs font-medium ${trend >= 0 ? 'text-cyber-danger' : 'text-cyber-success'}`}>
            {trend >= 0 ? <TrendingUp size={12} /> : <TrendingDown size={12} />}
            {Math.abs(trend)}%
          </div>
        )}
      </div>
      <div className="mt-2">
        <p className="text-2xl font-bold text-white tracking-tight">{value}</p>
        <p className="text-xs text-cyber-muted mt-0.5">{label}</p>
        {sub && <p className="text-[11px] text-cyber-muted/60 mt-1">{sub}</p>}
      </div>
    </div>
  );
}

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload?.length) {
    return (
      <div className="bg-cyber-card border border-cyber-border rounded-lg px-3 py-2 text-xs shadow-xl">
        <p className="text-cyber-text font-medium">{label || payload[0].name}</p>
        <p className="text-cyber-accent mt-0.5">{payload[0].value?.toLocaleString()}</p>
      </div>
    );
  }
  return null;
};

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const data = await getStats();
      setStats(data);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 10000);
    return () => clearInterval(t);
  }, [load]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="flex flex-col items-center gap-3">
          <div className="w-8 h-8 border-2 border-cyber-accent border-t-transparent rounded-full animate-spin" />
          <p className="text-sm text-cyber-muted">Loading system data…</p>
        </div>
      </div>
    );
  }

  const attackDist = stats?.attack_distribution
    ? Object.entries(stats.attack_distribution).map(([name, value]) => ({ name, value }))
    : [];

  const riskDist = stats?.risk_distribution
    ? Object.entries(stats.risk_distribution).map(([name, value]) => ({ name, value }))
    : [];

  const anomalyPct = stats?.anomaly_rate
    ? `${(stats.anomaly_rate * 100).toFixed(1)}%`
    : 'N/A';

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page title */}
      <div>
        <h1 className="text-xl font-bold text-white">Security Overview</h1>
        <p className="text-xs text-cyber-muted mt-1">Real-time network intrusion detection dashboard</p>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          icon={Activity}
          label="Total Packets Analyzed"
          value={stats?.total_packets?.toLocaleString() ?? '—'}
          sub={`${stats?.packets_per_minute?.toLocaleString() ?? '—'} pkt/min`}
          color="#00d4ff"
          trend={3}
        />
        <StatCard
          icon={AlertTriangle}
          label="Total Attacks Detected"
          value={stats?.total_attacks?.toLocaleString() ?? '—'}
          color="#ff3b3b"
          trend={12}
        />
        <StatCard
          icon={Zap}
          label="Anomaly Rate"
          value={anomalyPct}
          sub="Combined model output"
          color="#ffb800"
          trend={stats?.anomaly_rate ? Math.round(stats.anomaly_rate * 10) : 0}
        />
        <StatCard
          icon={Wifi}
          label="Active Connections"
          value={stats?.active_connections?.toLocaleString() ?? '—'}
          color="#00ff88"
          trend={-4}
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Attack Distribution Pie */}
        <div className="card">
          <h2 className="section-title mb-4">
            <Shield size={16} className="text-cyber-accent" />
            Attack Type Distribution
          </h2>
          {attackDist.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={attackDist}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={90}
                  paddingAngle={3}
                  dataKey="value"
                >
                  {attackDist.map((entry) => (
                    <Cell key={entry.name} fill={COLORS[entry.name] ?? '#4a6080'} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
                <Legend
                  iconType="circle"
                  iconSize={8}
                  formatter={(v) => <span className="text-xs text-cyber-muted">{v}</span>}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-xs text-cyber-muted text-center py-10">No data available</p>
          )}
        </div>

        {/* Risk Distribution Bar */}
        <div className="card">
          <h2 className="section-title mb-4">
            <Eye size={16} className="text-cyber-accent" />
            Risk Level Distribution
          </h2>
          {riskDist.length > 0 ? (
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={riskDist} barSize={48}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: '#4a6080', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fill: '#4a6080', fontSize: 11 }} axisLine={false} tickLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                  {riskDist.map((entry) => (
                    <Cell key={entry.name} fill={RISK_COLORS[entry.name] ?? '#4a6080'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <p className="text-xs text-cyber-muted text-center py-10">No data available</p>
          )}
        </div>
      </div>

      {/* Attack breakdown table */}
      <div className="card">
        <h2 className="section-title mb-4">
          <Activity size={16} className="text-cyber-accent" />
          Attack Breakdown
        </h2>
        <div className="space-y-2">
          {attackDist.map(({ name, value }) => {
            const total = attackDist.reduce((s, c) => s + c.value, 0);
            const pct = total ? ((value / total) * 100).toFixed(1) : 0;
            return (
              <div key={name} className="flex items-center gap-3 text-sm">
                <span className="text-cyber-muted w-20 shrink-0">{name}</span>
                <div className="flex-1 h-2 bg-cyber-border rounded-full overflow-hidden">
                  <div
                    className="h-full rounded-full transition-all duration-700"
                    style={{ width: `${pct}%`, background: COLORS[name] ?? '#4a6080' }}
                  />
                </div>
                <span className="font-mono text-xs text-cyber-text w-16 text-right">
                  {value.toLocaleString()} <span className="text-cyber-muted">({pct}%)</span>
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
