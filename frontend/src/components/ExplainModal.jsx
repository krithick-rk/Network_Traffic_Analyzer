import { useEffect, useState } from 'react';
import { X, Brain, BarChart2, AlertCircle, Loader2 } from 'lucide-react';
import { explain } from '../services/api';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  Cell, ResponsiveContainer,
} from 'recharts';

function severityColor(level) {
  switch ((level ?? '').toUpperCase()) {
    case 'HIGH':   return '#ff3b3b';
    case 'MEDIUM': return '#ffb800';
    default:       return '#00ff88';
  }
}

const CustTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-cyber-card border border-cyber-border rounded-lg px-3 py-2 text-xs shadow-xl">
      <p className="text-cyber-text font-medium">{payload[0].payload.feature}</p>
      <p className="text-cyber-accent mt-0.5">Importance: {payload[0].value?.toFixed(4)}</p>
    </div>
  );
};

export default function ExplainModal({ row, onClose }) {
  const [data, setData]     = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]   = useState(null);

  useEffect(() => {
    (async () => {
      try {
        const result = await explain(row._features ?? {});
        setData(result);
      } catch (e) {
        setError(e.message ?? 'Failed to load explanation');
      } finally {
        setLoading(false);
      }
    })();
  }, [row]);

  // Close on backdrop click
  const onBackdrop = (e) => { if (e.target === e.currentTarget) onClose(); };

  const topFeatures = data?.feature_importance?.slice(0, 10) ?? [];
  const scalerValue = severityColor(row.risk_level);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
      onClick={onBackdrop}
    >
      <div className="bg-cyber-card border border-cyber-border rounded-2xl w-full max-w-2xl shadow-cyber-lg animate-fade-in overflow-hidden">
        {/* Header */}
        <div className="flex items-start justify-between px-6 py-4 border-b border-cyber-border">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyber-accent/10 border border-cyber-accent/20">
              <Brain size={18} className="text-cyber-accent" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-white">Model Explanation</h2>
              <p className="text-xs text-cyber-muted mt-0.5">
                SHAP feature importance · {row.src_ip} → {row.dst_ip}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg text-cyber-muted hover:text-cyber-text hover:bg-white/5 transition-colors"
          >
            <X size={16} />
          </button>
        </div>

        {/* Classification summary row */}
        <div className="grid grid-cols-4 gap-px bg-cyber-border">
          {[
            { label: 'Classification', value: row.prediction, color: row.alert ? '#ff3b3b' : '#00ff88' },
            { label: 'Confidence',     value: `${((row.confidence ?? 0) * 100).toFixed(1)}%`, color: '#00d4ff' },
            { label: 'Anomaly Score',  value: (row.anomaly_score ?? 0).toFixed(3), color: '#ffb800' },
            { label: 'Risk Level',     value: row.risk_level ?? 'LOW', color: scalerValue },
          ].map(({ label, value, color }) => (
            <div key={label} className="bg-cyber-card px-4 py-3">
              <p className="text-[10px] text-cyber-muted">{label}</p>
              <p className="text-sm font-semibold mt-0.5" style={{ color }}>{value}</p>
            </div>
          ))}
        </div>

        {/* Body */}
        <div className="px-6 py-5 space-y-5 max-h-[60vh] overflow-auto">
          {loading ? (
            <div className="flex items-center justify-center py-12 gap-3 text-cyber-muted">
              <Loader2 size={20} className="animate-spin text-cyber-accent" />
              <span className="text-sm">Querying explanation model…</span>
            </div>
          ) : error ? (
            <div className="flex items-center gap-2 text-cyber-danger text-sm py-8 justify-center">
              <AlertCircle size={16} />
              {error}
            </div>
          ) : (
            <>
              {/* Reason string */}
              {data?.reason && (
                <div className="bg-cyber-bg border border-cyber-border rounded-xl p-4">
                  <div className="flex items-start gap-2">
                    <AlertCircle size={14} className="text-cyber-warning mt-0.5 shrink-0" />
                    <div>
                      <p className="text-xs font-semibold text-cyber-warning mb-1">Why this was classified as an attack:</p>
                      <p className="text-sm text-cyber-text leading-relaxed">{data.reason}</p>
                    </div>
                  </div>
                </div>
              )}

              {/* Feature importance chart */}
              {topFeatures.length > 0 && (
                <div>
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
                    <BarChart2 size={14} className="text-cyber-accent" />
                    Top Feature Importances
                  </h3>
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart
                      data={topFeatures}
                      layout="vertical"
                      margin={{ left: 10, right: 20, top: 0, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" horizontal={false} />
                      <XAxis
                        type="number"
                        domain={[0, 1]}
                        tick={{ fill: '#4a6080', fontSize: 10 }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <YAxis
                        type="category"
                        dataKey="feature"
                        width={110}
                        tick={{ fill: '#c8d8f0', fontSize: 11 }}
                        axisLine={false}
                        tickLine={false}
                      />
                      <Tooltip content={<CustTooltip />} />
                      <Bar dataKey="importance" radius={[0, 4, 4, 0]} barSize={14}>
                        {topFeatures.map((entry, i) => (
                          <Cell
                            key={i}
                            fill={entry.importance > 0.7 ? '#ff3b3b' : entry.importance > 0.4 ? '#ffb800' : '#00d4ff'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                  <p className="text-[10px] text-cyber-muted mt-1 text-center">
                    Red = high impact · Yellow = medium · Cyan = low impact on this prediction
                  </p>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
