import { useEffect, useState, useRef, useCallback } from 'react';
import { Activity, Search, Pause, Play, Trash2, Info, Power, Network } from 'lucide-react';
import { getTraffic, getInterfaces, startCapture, stopCapture, getCaptureStatus } from '../services/api';
import ExplainModal from '../components/ExplainModal';

const MAX_ROWS = 150;

function riskClass(level) {
  if (!level) return 'badge-low';
  switch (level.toUpperCase()) {
    case 'HIGH':     return 'badge-high';
    case 'MEDIUM':   return 'badge-medium';
    default:         return 'badge-low';
  }
}

function AnomalyBar({ score }) {
  const pct = Math.min(1, Math.max(0, score ?? 0)) * 100;
  const color =
    pct > 75 ? '#ff3b3b' :
    pct > 45 ? '#ffb800' : '#00ff88';
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-cyber-border rounded-full overflow-hidden shrink-0">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
      <span className="font-mono text-xs" style={{ color }}>{(score ?? 0).toFixed(2)}</span>
    </div>
  );
}

export default function LiveTraffic() {
  const [rows, setRows]           = useState([]);
  const [paused, setPaused]       = useState(false);
  const [filter, setFilter]       = useState('');
  const [selected, setSelected]   = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [stats, setStats]         = useState({ total: 0, attacks: 0 });
  const stopRef   = useRef(null);
  const pausedRef = useRef(false);

  // New state for Capture Control
  const [interfaces, setInterfaces] = useState([]);
  const [selectedInterface, setSelectedInterface] = useState('');
  const [isCapturing, setIsCapturing] = useState(false);

  useEffect(() => {
    getInterfaces().then(ifaces => {
      setInterfaces(ifaces || []);
      if (ifaces && ifaces.length > 0) setSelectedInterface(ifaces[0].name);
    }).catch(console.error);

    getCaptureStatus().then(status => {
      setIsCapturing(status?.is_running || false);
      if (status?.is_running && status?.active_interface) {
        setSelectedInterface(status.active_interface);
      }
    }).catch(console.error);
  }, []);

  const handleStartCapture = async () => {
    if (!selectedInterface) return;
    try {
      await startCapture(selectedInterface);
      setIsCapturing(true);
      setPaused(false);
    } catch (e) {
      console.error(e);
    }
  };

  const handleStopCapture = async () => {
    try {
      await stopCapture();
      setIsCapturing(false);
    } catch (e) {
      console.error(e);
    }
  };

  pausedRef.current = paused;

  const addRow = useCallback((result, meta) => {
    if (pausedRef.current) return;
    const row = {
      id:           `${Date.now()}-${Math.random()}`,
      timestamp:    new Date().toISOString(),
      src_ip:       meta.src_ip ?? '—',
      dst_ip:       meta.dst_ip ?? '—',
      port:         meta.port ?? '—',
      protocol:     meta.protocol ?? 'tcp',
      prediction:   result.prediction ?? 'Unknown',
      confidence:   result.confidence ?? 0,
      anomaly_score: result.anomaly_score ?? 0,
      risk_level:   result.risk_level ?? 'LOW',
      alert:        result.alert ?? false,
      message:      result.message ?? '',
      _features:    result._features,
    };
    setRows((prev) => {
      const next = [row, ...prev].slice(0, MAX_ROWS);
      return next;
    });
    setStats((prev) => ({
      total:   prev.total + 1,
      attacks: prev.attacks + (row.alert ? 1 : 0),
    }));
  }, []);

  useEffect(() => {
    if (paused) return;

    const fetchTraffic = async () => {
      try {
        const data = await getTraffic();
        if (data && data.length > 0) {
          setRows(data);
          
          // Update local stats based on the last 150 items
          const attackCount = data.filter(r => r.alert).length;
          setStats({
            total: data.length,
            attacks: attackCount
          });
        }
      } catch (err) {
        console.error("Traffic poll failed:", err);
      }
    };

    fetchTraffic();
    const interval = setInterval(fetchTraffic, 1000);
    return () => clearInterval(interval);
  }, [paused]);

  const handleRowClick = (row) => {
    setSelected(row);
    setShowModal(true);
  };

  const filtered = filter
    ? rows.filter(
        (r) =>
          r.src_ip.includes(filter) ||
          r.dst_ip.includes(filter) ||
          r.prediction.toLowerCase().includes(filter.toLowerCase())
      )
    : rows;

  const attackRate = stats.total ? ((stats.attacks / stats.total) * 100).toFixed(1) : '0.0';

  return (
    <div className="space-y-4 animate-fade-in">
      {/* Header row */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white flex items-center gap-2">
            <Activity size={20} className="text-cyber-accent" />
            Live Traffic Monitor
          </h1>
          <p className="text-xs text-cyber-muted mt-0.5">
            {stats.total.toLocaleString()} packets analyzed · {attackRate}% attack rate
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-2 mr-2 bg-slate-800/30 rounded-lg p-1 border border-slate-700/50">
            <Network size={14} className="text-cyber-muted ml-2" />
            <select 
              className="bg-transparent text-sm text-cyber-text outline-none px-2 py-1 cursor-pointer w-32 truncate"
              value={selectedInterface}
              onChange={e => setSelectedInterface(e.target.value)}
              disabled={isCapturing || interfaces.length === 0}
            >
              {interfaces.length > 0 
                ? interfaces.map(i => <option key={i.name} value={i.name} className="bg-slate-800">{i.description || i.name}</option>)
                : <option value="">No interfaces found</option>
              }
            </select>
            <button
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                isCapturing 
                  ? 'bg-red-500/10 text-red-400 hover:bg-red-500/20' 
                  : 'bg-green-500/10 text-green-400 hover:bg-green-500/20'
              }`}
              onClick={isCapturing ? handleStopCapture : handleStartCapture}
              disabled={interfaces.length === 0}
            >
              <Power size={13} />
              {isCapturing ? 'Stop' : 'Start'}
            </button>
          </div>
          <div className="relative">
            <Search size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-cyber-muted" />
            <input
              className="input-cyber pl-8 w-40"
              placeholder="Filter IP / type…"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
            />
          </div>
          <button
            className="btn-ghost flex items-center gap-2"
            onClick={() => setPaused((p) => !p)}
          >
            {paused ? <Play size={14} /> : <Pause size={14} />}
            {paused ? 'Resume' : 'Pause'}
          </button>
          <button
            className="btn-ghost flex items-center gap-2"
            onClick={() => { setRows([]); setStats({ total: 0, attacks: 0 }); }}
          >
            <Trash2 size={14} />
            Clear
          </button>
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden p-0">
        <div className="overflow-auto max-h-[calc(100vh-240px)]">
          <table className="w-full text-xs">
            <thead className="sticky top-0 z-10">
              <tr className="bg-cyber-card border-b border-cyber-border">
                {['Time', 'Src IP', 'Dst IP', 'Port', 'Proto', 'Prediction', 'Confidence', 'Anomaly Score', 'Risk Level', ''].map((h) => (
                  <th key={h} className="px-3 py-3 text-left text-cyber-muted font-medium whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-cyber-border/40">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={10} className="text-center py-12 text-cyber-muted">
                    Waiting for traffic data…
                  </td>
                </tr>
              ) : (
                filtered.map((row) => (
                  <tr
                    key={row.id}
                    className={row.alert ? 'table-row-attack cursor-pointer' : 'table-row-normal cursor-pointer'}
                    onClick={() => handleRowClick(row)}
                  >
                    <td className="px-3 py-2.5 font-mono text-cyber-muted whitespace-nowrap">
                      {new Date(row.timestamp).toLocaleTimeString('en-US', { hour12: false })}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-cyber-text">{row.src_ip}</td>
                    <td className="px-3 py-2.5 font-mono text-cyber-text">{row.dst_ip}</td>
                    <td className="px-3 py-2.5 font-mono text-cyber-muted">{row.port}</td>
                    <td className="px-3 py-2.5 uppercase font-mono text-cyber-muted">{row.protocol}</td>
                    <td className="px-3 py-2.5">
                      <span className={row.alert ? 'badge-attack' : 'badge-normal'}>
                        {row.alert && <span className="w-1.5 h-1.5 rounded-full bg-cyber-danger inline-block" />}
                        {row.prediction}
                      </span>
                    </td>
                    <td className="px-3 py-2.5">
                      <span className={`font-mono ${row.confidence > 0.85 ? 'text-cyber-text' : 'text-cyber-muted'}`}>
                        {(row.confidence * 100).toFixed(1)}%
                      </span>
                    </td>
                    <td className="px-3 py-2.5">
                      <AnomalyBar score={row.anomaly_score} />
                    </td>
                    <td className="px-3 py-2.5">
                      <span className={riskClass(row.risk_level)}>{row.risk_level}</span>
                    </td>
                    <td className="px-3 py-2.5">
                      <Info size={13} className="text-cyber-muted hover:text-cyber-accent transition-colors" />
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Explain Modal */}
      {showModal && selected && (
        <ExplainModal row={selected} onClose={() => setShowModal(false)} />
      )}
    </div>
  );
}
