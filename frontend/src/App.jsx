import { useState, useEffect, useCallback } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import MainLayout from './layouts/MainLayout';
import Dashboard  from './pages/Dashboard';
import LiveTraffic from './pages/LiveTraffic';
import Alerts      from './pages/Alerts';
import Visualizations from './pages/Visualizations';
import BulkAnalyzer from './pages/BulkAnalyzer';
import { getAlerts } from './services/api';

export default function App() {
  const [alertCount, setAlertCount] = useState(0);

  const refreshAlertCount = useCallback(async () => {
    try {
      const data = await getAlerts();
      // Count high/critical alerts
      const unread = data.filter(
        (a) => ['CRITICAL', 'HIGH'].includes((a.severity ?? '').toUpperCase())
      ).length;
      setAlertCount(unread);
    } catch (_) {}
  }, []);

  useEffect(() => {
    refreshAlertCount();
    const t = setInterval(refreshAlertCount, 8000);
    return () => clearInterval(t);
  }, [refreshAlertCount]);

  return (
    <BrowserRouter>
      <Routes>
        <Route element={<MainLayout alertCount={alertCount} />}>
          <Route index element={<Dashboard />} />
          <Route path="traffic"        element={<LiveTraffic />} />
          <Route path="alerts"         element={<Alerts />} />
          <Route path="visualizations" element={<Visualizations />} />
          <Route path="bulk-analyzer"  element={<BulkAnalyzer />} />
          <Route path="*"              element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
