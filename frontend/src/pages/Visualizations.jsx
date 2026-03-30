import { useEffect, useRef, useState, useCallback } from 'react';
import { BarChart3, Globe, Activity } from 'lucide-react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer,
} from 'recharts';
import * as d3 from 'd3';
import { predict } from '../services/api';
import { startSimulation } from '../utils/trafficSimulator';

// ── Time-series buffer ────────────────────────────────────────────────────────
const MAX_POINTS = 40;

// ── Custom Tooltip ────────────────────────────────────────────────────────────
const CustTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div className="bg-cyber-card border border-cyber-border rounded-lg px-3 py-2 text-xs shadow-xl">
      <p className="text-cyber-muted mb-1">{label}</p>
      {payload.map((p) => (
        <p key={p.name} style={{ color: p.color }}>{p.name}: {p.value}</p>
      ))}
    </div>
  );
};

// ══════════════════════════════════════════════════════════════════════════════
// HEATMAP (D3)
// ══════════════════════════════════════════════════════════════════════════════
function AttackHeatmap({ data }) {
  const svgRef = useRef(null);
  const HOURS  = Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, '0')}:00`);
  const DAYS   = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  useEffect(() => {
    if (!svgRef.current) return;

    const el   = svgRef.current;
    const W    = el.clientWidth  || 700;
    const H    = el.clientHeight || 220;
    const marginLeft = 40;
    const marginTop  = 20;
    const cellW = (W - marginLeft) / HOURS.length;
    const cellH = (H - marginTop) / DAYS.length;

    d3.select(el).selectAll('*').remove();
    const svg = d3.select(el);

    const colorScale = d3.scaleSequential()
      .domain([0, 1])
      .interpolator(d3.interpolate('#0f1629', '#ff3b3b'));

    // Cells
    svg.selectAll('rect.cell')
      .data(data)
      .enter()
      .append('rect')
      .attr('class', 'cell')
      .attr('x',      (d) => marginLeft + d.hour * cellW)
      .attr('y',      (d) => marginTop + d.day * cellH)
      .attr('width',  cellW - 1)
      .attr('height', cellH - 1)
      .attr('rx', 2)
      .attr('fill', (d) => colorScale(d.value))
      .attr('opacity', 0)
      .transition().duration(600)
      .attr('opacity', 1);

    // Y axis labels
    svg.selectAll('text.day')
      .data(DAYS)
      .enter()
      .append('text')
      .attr('class', 'day')
      .attr('x', marginLeft - 6)
      .attr('y', (_, i) => marginTop + i * cellH + cellH / 2 + 4)
      .attr('text-anchor', 'end')
      .attr('font-size', 10)
      .attr('fill', '#4a6080')
      .text((d) => d);

    // X axis labels (every 4h)
    svg.selectAll('text.hour')
      .data(HOURS.filter((_, i) => i % 4 === 0))
      .enter()
      .append('text')
      .attr('class', 'hour')
      .attr('x', (_, i) => marginLeft + i * 4 * cellW)
      .attr('y', marginTop - 6)
      .attr('font-size', 10)
      .attr('fill', '#4a6080')
      .text((d) => d);
  }, [data]);

  return <svg ref={svgRef} width="100%" height="220" />;
}

// ══════════════════════════════════════════════════════════════════════════════
// NETWORK GRAPH (D3 force-directed)
// ══════════════════════════════════════════════════════════════════════════════
function NetworkGraph({ nodes, links }) {
  const svgRef = useRef(null);

  useEffect(() => {
    if (!svgRef.current || nodes.length === 0) return;
    const el = svgRef.current;
    const W  = el.clientWidth  || 500;
    const H  = el.clientHeight || 300;

    d3.select(el).selectAll('*').remove();

    const svg = d3.select(el).append('g');

    // Zoom
    d3.select(el).call(
      d3.zoom().scaleExtent([0.3, 3]).on('zoom', (e) => svg.attr('transform', e.transform))
    );

    const sim = d3.forceSimulation(nodes)
      .force('link',   d3.forceLink(links).id((d) => d.id).distance(80))
      .force('charge', d3.forceManyBody().strength(-120))
      .force('center', d3.forceCenter(W / 2, H / 2))
      .force('collision', d3.forceCollide(24));

    // Links
    const link = svg.append('g').selectAll('line').data(links).enter().append('line')
      .attr('stroke', '#1e2d4a')
      .attr('stroke-width', 1.5)
      .attr('stroke-opacity', 0.8);

    // Nodes
    const node = svg.append('g').selectAll('g').data(nodes).enter().append('g')
      .call(d3.drag()
        .on('start', (e, d) => { if (!e.active) sim.alphaTarget(0.3).restart(); d.fx = d.x; d.fy = d.y; })
        .on('drag',  (e, d) => { d.fx = e.x; d.fy = e.y; })
        .on('end',   (e, d) => { if (!e.active) sim.alphaTarget(0); d.fx = null; d.fy = null; })
      );

    // Glow filter
    const defs = d3.select(el).append('defs');
    const filter = defs.append('filter').attr('id', 'glow');
    filter.append('feGaussianBlur').attr('stdDeviation', '4').attr('result', 'coloredBlur');
    const feMerge = filter.append('feMerge');
    feMerge.append('feMergeNode').attr('in', 'coloredBlur');
    feMerge.append('feMergeNode').attr('in', 'SourceGraphic');

    node.append('circle')
      .attr('r', (d) => d.attacked ? 14 : 10)
      .attr('fill', (d) => d.attacked ? '#ff3b3b' : (d.type === 'src' ? '#00d4ff' : '#7c3aed'))
      .attr('fill-opacity', 0.85)
      .attr('stroke', (d) => d.attacked ? '#ff3b3b' : 'transparent')
      .attr('stroke-width', 2)
      .attr('filter', (d) => d.attacked ? 'url(#glow)' : null);

    node.append('text')
      .attr('dy', '0.35em')
      .attr('font-size', 9)
      .attr('fill', '#c8d8f0')
      .attr('text-anchor', 'middle')
      .text((d) => d.label);

    node.append('title').text((d) => d.id);

    sim.on('tick', () => {
      link
        .attr('x1', (d) => d.source.x)
        .attr('y1', (d) => d.source.y)
        .attr('x2', (d) => d.target.x)
        .attr('y2', (d) => d.target.y);
      node.attr('transform', (d) => `translate(${d.x},${d.y})`);
    });

    return () => sim.stop();
  }, [nodes, links]);

  return <svg ref={svgRef} width="100%" height="100%" />;
}

// ══════════════════════════════════════════════════════════════════════════════
// MAIN PAGE
// ══════════════════════════════════════════════════════════════════════════════
function generateHeatmapData() {
  return Array.from({ length: 7 }, (_, day) =>
    Array.from({ length: 24 }, (_, hour) => ({
      day, hour, value: Math.random() < 0.15 ? Math.random() * 0.9 + 0.1 : Math.random() * 0.25,
    }))
  ).flat();
}

export default function Visualizations() {
  const [timeSeries, setTimeSeries]   = useState([]);
  const [heatData]                    = useState(generateHeatmapData);
  const [netNodes, setNetNodes]       = useState([]);
  const [netLinks, setNetLinks]       = useState([]);

  const tick = useCallback((_result, meta) => {
    const isAttack = _result.alert;
    const src = meta.src_ip ?? '?';
    const dst = meta.dst_ip ?? '?';

    // Update time series
    setTimeSeries((prev) => {
      const label = new Date().toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit', second: '2-digit' });
      const last = prev[prev.length - 1];
      const entry = {
        time:         label,
        'Traffic':    (last?.['Traffic']  ?? 100) + Math.floor(Math.random() * 30 - 5),
        'Attacks':    (last?.['Attacks']  ?? 0)  + (isAttack ? 1 : 0),
        'Anomaly':    parseFloat((_result.anomaly_score * 100).toFixed(1)),
      };
      return [...prev.slice(-MAX_POINTS + 1), entry];
    });

    // Update network graph
    setNetNodes((prev) => {
      const map = Object.fromEntries(prev.map((n) => [n.id, n]));
      if (!map[src]) map[src] = { id: src, label: src.split('.').slice(-1)[0], type: 'src', attacked: false };
      if (!map[dst]) map[dst] = { id: dst, label: dst.split('.').slice(-1)[0], type: 'dst', attacked: false };
      if (isAttack) map[src] = { ...map[src], attacked: true };

      // Limit nodes
      const arr = Object.values(map).slice(-30);
      return arr;
    });

    setNetLinks((prev) => {
      const key = `${src}-${dst}`;
      const exists = prev.find((l) => `${l.source.id ?? l.source}-${l.target.id ?? l.target}` === key || `${l.source}-${l.target}` === key);
      if (exists) return prev;
      return [...prev.slice(-50), { source: src, target: dst }];
    });
  }, []);

  useEffect(() => {
    const stop = startSimulation(tick, predict, 2200);
    return stop;
  }, [tick]);

  return (
    <div className="space-y-5 animate-fade-in">
      <div>
        <h1 className="text-xl font-bold text-white flex items-center gap-2">
          <BarChart3 size={20} className="text-cyber-accent" />
          Threat Visualizations
        </h1>
        <p className="text-xs text-cyber-muted mt-0.5">Live graphs updating in real-time from traffic simulation</p>
      </div>

      {/* Time series */}
      <div className="card">
        <h2 className="section-title mb-4">
          <Activity size={16} className="text-cyber-accent" />
          Traffic vs Anomaly Score (Live)
        </h2>
        {timeSeries.length < 2 ? (
          <div className="flex items-center justify-center h-48 gap-2 text-cyber-muted text-sm">
            <div className="w-5 h-5 border-2 border-cyber-accent border-t-transparent rounded-full animate-spin" />
            Collecting data…
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={timeSeries}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4a" />
              <XAxis dataKey="time" tick={{ fill: '#4a6080', fontSize: 10 }} axisLine={false} tickLine={false} interval="preserveStartEnd" />
              <YAxis tick={{ fill: '#4a6080', fontSize: 10 }} axisLine={false} tickLine={false} />
              <Tooltip content={<CustTooltip />} />
              <Legend formatter={(v) => <span className="text-xs text-cyber-muted">{v}</span>} />
              <Line type="monotone" dataKey="Traffic" stroke="#00d4ff" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="Attacks" stroke="#ff3b3b" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="Anomaly" stroke="#ffb800" strokeWidth={1.5} dot={false} strokeDasharray="4 2" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      {/* Heatmap */}
      <div className="card">
        <h2 className="section-title mb-4">
          <BarChart3 size={16} className="text-cyber-accent" />
          Attack Intensity Heatmap (Hour × Day)
        </h2>
        <div className="flex items-center gap-4 mb-3 text-xs text-cyber-muted">
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded" style={{ background: '#0f1629' }} /> Low
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded" style={{ background: '#7f1d1d' }} /> Medium
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-3 h-3 rounded" style={{ background: '#ff3b3b' }} /> High
          </div>
        </div>
        <AttackHeatmap data={heatData} />
      </div>

      {/* Network Graph */}
      <div className="card" style={{ height: 380 }}>
        <h2 className="section-title mb-2">
          <Globe size={16} className="text-cyber-accent" />
          Network Connection Graph
        </h2>
        <p className="text-xs text-cyber-muted mb-3">
          <span className="inline-block w-2 h-2 rounded-full bg-cyber-accent mr-1" />Source IPs ·
          <span className="inline-block w-2 h-2 rounded-full bg-cyber-accent2 mx-1" />Dest IPs ·
          <span className="inline-block w-2 h-2 rounded-full bg-cyber-danger mx-1" />Under attack · Drag to explore
        </p>
        <div className="relative" style={{ height: 280 }}>
          {netNodes.length === 0 ? (
            <div className="absolute inset-0 flex items-center justify-center text-cyber-muted text-sm gap-2">
              <div className="w-5 h-5 border-2 border-cyber-accent border-t-transparent rounded-full animate-spin" />
              Building network graph…
            </div>
          ) : (
            <NetworkGraph nodes={netNodes} links={netLinks} />
          )}
        </div>
      </div>
    </div>
  );
}
