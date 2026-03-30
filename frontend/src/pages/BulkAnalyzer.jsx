import React, { useState } from 'react';
import { 
  Upload, 
  Shield, 
  AlertTriangle, 
  BarChart3, 
  FileText, 
  CheckCircle2, 
  Loader2,
  XCircle
} from 'lucide-react';
import { PieChart, Pie, Cell, Tooltip as RechartsTooltip, ResponsiveContainer, Legend } from 'recharts';

const COLORS = ['#ef4444', '#f97316', '#3b82f6', '#a855f7', '#eab308', '#22c55e'];
const API_BASE = 'http://localhost:8000';

export default function BulkAnalyzer() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [report, setReport] = useState(null);

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError(null);
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    
    setLoading(true);
    setError(null);
    
    const formData = new FormData();
    formData.append("file", file);
    
    try {
      const response = await fetch(`${API_BASE}/analyze-csv`, {
        method: 'POST',
        body: formData,
      });
      
      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Analysis failed");
      }
      
      const data = await response.json();
      setReport(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const formatChartData = (dist) => {
    return Object.keys(dist).map(key => ({
      name: key,
      value: dist[key]
    }));
  };

  return (
    <div className="max-w-6xl mx-auto space-y-8 animate-in fade-in duration-500">
      <header className="flex items-center gap-4 mb-2">
        <div className="p-3 bg-blue-500/20 rounded-xl">
          <FileText className="w-8 h-8 text-blue-400" />
        </div>
        <div>
          <h1 className="text-3xl font-bold text-white">Bulk CSV Analyzer</h1>
          <p className="text-slate-400">Process historical network traces against the AI detection engine</p>
        </div>
      </header>

      {/* Upload Section */}
      <div className={`p-8 border-2 border-dashed rounded-3xl text-center transition-all ${
        file ? 'border-blue-500/50 bg-blue-500/5' : 'border-slate-700 bg-slate-800/50'
      }`}>
        <input
          accept=".csv"
          className="hidden"
          id="csv-upload"
          type="file"
          onChange={handleFileChange}
        />
        <label htmlFor="csv-upload" className="cursor-pointer">
          <div className="flex flex-col items-center gap-4">
            <div className="p-4 bg-slate-700 rounded-full text-slate-400">
              <Upload className="w-10 h-10" />
            </div>
            <div>
              <p className="text-lg font-medium text-white">
                {file ? file.name : "Select PCAP CSV File"}
              </p>
              <p className="text-sm text-slate-500 mt-1">
                {file ? `(${(file.size / 1024 / 1024).toFixed(2)} MB)` : "Drag and drop or click to browse"}
              </p>
            </div>
          </div>
        </label>
        
        <div className="mt-8">
          <button 
            onClick={handleUpload} 
            disabled={!file || loading}
            className={`px-8 py-3 rounded-xl font-bold transition-all flex items-center gap-2 mx-auto ${
              !file || loading 
                ? 'bg-slate-700 text-slate-500 cursor-not-allowed' 
                : 'bg-blue-600 hover:bg-blue-500 text-white shadow-xl shadow-blue-500/20'
            }`}
          >
            {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : <BarChart3 className="w-5 h-5" />}
            {loading ? 'Analyzing...' : 'Start AI Analysis'}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-red-500/10 border border-red-500/20 rounded-2xl flex items-center gap-3 text-red-400">
          <XCircle className="w-5 h-5 flex-shrink-0" />
          <p>{error}</p>
        </div>
      )}

      {report && !loading && (
        <div className="space-y-8">
          {/* Stats Grid */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-3xl">
              <p className="text-slate-400 text-sm mb-1 uppercase tracking-wider font-semibold">Total Analyzed</p>
              <h3 className="text-4xl font-bold text-white">{report.total_processed.toLocaleString()}</h3>
            </div>
            <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-3xl">
              <p className="text-slate-400 text-sm mb-1 uppercase tracking-wider font-semibold">Threats Detected</p>
              <h3 className="text-4xl font-bold text-red-500">{report.total_attacks.toLocaleString()}</h3>
            </div>
            <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-3xl">
              <p className="text-slate-400 text-sm mb-1 uppercase tracking-wider font-semibold">Anomaly Rate</p>
              <h3 className="text-4xl font-bold text-orange-400">{(report.anomaly_rate * 100).toFixed(1)}%</h3>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* Chart */}
            <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-3xl h-[450px] flex flex-col">
              <h2 className="text-xl font-bold text-white mb-6">Attack Distribution</h2>
              {report.total_attacks > 0 ? (
                <div className="flex-1 min-h-0">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={formatChartData(report.attack_distribution)}
                        cx="50%"
                        cy="50%"
                        innerRadius={80}
                        outerRadius={120}
                        paddingAngle={5}
                        dataKey="value"
                        stroke="#1e293b"
                      >
                        {formatChartData(report.attack_distribution).map((entry, index) => (
                          <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                        ))}
                      </Pie>
                      <RechartsTooltip 
                        contentStyle={{ backgroundColor: '#1e293b', border: 'none', borderRadius: '8px' }}
                        itemStyle={{ color: '#fff' }}
                      />
                      <Legend verticalAlign="bottom" height={36}/>
                    </PieChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="flex-1 flex flex-col items-center justify-center gap-4 text-green-500">
                  <CheckCircle2 className="w-16 h-16 opacity-20" />
                  <p className="text-xl font-medium">No threats detected in this trace!</p>
                </div>
              )}
            </div>

            {/* Threat Table */}
            <div className="p-6 bg-slate-800/50 border border-slate-700 rounded-3xl flex flex-col h-[450px]">
              <h2 className="text-xl font-bold text-white mb-6">Critical Threat Logs</h2>
              {report.top_threats.length > 0 ? (
                <div className="flex-1 overflow-auto custom-scrollbar">
                  <table className="w-full text-left">
                    <thead className="sticky top-0 bg-slate-800 z-10">
                      <tr className="text-slate-500 text-sm border-b border-slate-700">
                        <th className="pb-3 pr-4">Row</th>
                        <th className="pb-3 pr-4">Target</th>
                        <th className="pb-3 pr-4">Risk</th>
                        <th className="pb-3">Conf.</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-700/50">
                      {report.top_threats.map((threat, idx) => (
                        <tr key={idx} className="hover:bg-slate-700/20 transition-colors">
                          <td className="py-3 text-slate-400 text-sm indent-1">#{threat.row_index}</td>
                          <td className="py-3 font-semibold text-red-400">{threat.prediction}</td>
                          <td className="py-3">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold tracking-wider ${
                              threat.risk_level === 'HIGH' ? 'bg-red-500/20 text-red-500' : 'bg-orange-500/20 text-orange-500'
                            }`}>
                              {threat.risk_level}
                            </span>
                          </td>
                          <td className="py-3 text-white text-sm">{(threat.confidence * 100).toFixed(0)}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <div className="flex-1 flex items-center justify-center text-slate-500 italic">
                  No significant threats to display.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
