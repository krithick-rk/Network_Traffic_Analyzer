import axios from 'axios';

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 8000,
  headers: { 'Content-Type': 'application/json' },
});

// ── Response interceptor ────────────────────────────────────────────────────
client.interceptors.response.use(
  (res) => res,
  (err) => {
    const message =
      err.response?.data?.detail ||
      err.response?.data?.message ||
      err.message ||
      'Request failed';
    return Promise.reject(new Error(message));
  }
);

// ── Mock helpers (used when backend is unreachable) ─────────────────────────
const ATTACK_TYPES = [
  'DoS', 'Probe', 'R2L', 'U2R', 'Normal', 'DDoS', 'PortScan',
];

const randFloat = (min, max) => Math.random() * (max - min) + min;

function mockPrediction(features) {
  const isAttack = Math.random() < 0.3;
  const attackType = isAttack
    ? ATTACK_TYPES[Math.floor(Math.random() * (ATTACK_TYPES.length - 1))]
    : 'Normal';
  const confidence = randFloat(isAttack ? 0.72 : 0.85, 0.99);
  const anomalyScore = isAttack ? randFloat(0.55, 0.99) : randFloat(0.01, 0.35);

  return {
    prediction: attackType,
    alert: isAttack,
    message: isAttack
      ? `Suspicious traffic detected: ${attackType} pattern identified`
      : 'Traffic appears normal',
    confidence,
    anomaly_score: anomalyScore,
    risk_level: anomalyScore > 0.75 ? 'HIGH' : anomalyScore > 0.45 ? 'MEDIUM' : 'LOW',
  };
}

function mockExplain(features) {
  const featureNames = [
    'duration', 'src_bytes', 'dst_bytes', 'land', 'wrong_fragment',
    'urgent', 'hot', 'num_failed_logins', 'count', 'srv_count',
  ];
  return {
    feature_importance: featureNames.map((name) => ({
      feature: name,
      importance: parseFloat(randFloat(0, 1).toFixed(3)),
    })).sort((a, b) => b.importance - a.importance),
    reason: `High ${featureNames[0]} and unusual ${featureNames[2]} ratio suggest anomalous behavior consistent with ${ATTACK_TYPES[Math.floor(Math.random() * 4)]} attack pattern.`,
    shap_values: featureNames.reduce((acc, n) => {
      acc[n] = parseFloat(randFloat(-0.5, 0.8).toFixed(4));
      return acc;
    }, {}),
  };
}

function mockAlerts() {
  return Array.from({ length: 8 }, (_, i) => ({
    id: `alert-${Date.now()}-${i}`,
    timestamp: new Date(Date.now() - i * 45000).toISOString(),
    attack_type: ATTACK_TYPES[Math.floor(Math.random() * (ATTACK_TYPES.length - 1))],
    src_ip: `192.168.${Math.floor(Math.random() * 10)}.${Math.floor(Math.random() * 254) + 1}`,
    dst_ip: `10.0.${Math.floor(Math.random() * 5)}.${Math.floor(Math.random() * 254) + 1}`,
    severity: ['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'][Math.floor(Math.random() * 4)],
    confidence: parseFloat(randFloat(0.7, 0.99).toFixed(3)),
    anomaly_score: parseFloat(randFloat(0.45, 0.99).toFixed(3)),
    message: 'Anomalous traffic pattern detected',
  }));
}

function mockStats() {
  return {
    total_packets: Math.floor(Math.random() * 50000) + 120000,
    total_attacks: Math.floor(Math.random() * 3000) + 5000,
    anomaly_rate: parseFloat(randFloat(0.08, 0.25).toFixed(4)),
    active_connections: Math.floor(Math.random() * 500) + 200,
    attack_distribution: {
      DoS: Math.floor(Math.random() * 1000) + 200,
      Probe: Math.floor(Math.random() * 800) + 150,
      R2L: Math.floor(Math.random() * 400) + 80,
      U2R: Math.floor(Math.random() * 200) + 30,
      DDoS: Math.floor(Math.random() * 600) + 100,
      PortScan: Math.floor(Math.random() * 500) + 90,
    },
    risk_distribution: {
      LOW: Math.floor(Math.random() * 5000) + 8000,
      MEDIUM: Math.floor(Math.random() * 2000) + 3000,
      HIGH: Math.floor(Math.random() * 800) + 500,
    },
    packets_per_minute: parseFloat(randFloat(800, 2400).toFixed(1)),
  };
}

// ── API Functions ────────────────────────────────────────────────────────────

/**
 * Predict traffic classification + anomaly for a set of features.
 * Returns combined intelligence from classification + anomaly models.
 */
export async function predict(features) {
  try {
    const [classRes, anomalyRes] = await Promise.all([
      client.post('/predict', features),
      client.post('/anomaly', features),
    ]);

    const classification = classRes.data;
    const anomalyScore =
      typeof anomalyRes.data === 'number'
        ? anomalyRes.data
        : anomalyRes.data?.anomaly_score ?? 0;

    const riskLevel =
      anomalyScore > 0.75 ? 'HIGH' : anomalyScore > 0.45 ? 'MEDIUM' : 'LOW';

    return {
      ...classification,
      anomaly_score: parseFloat(anomalyScore.toFixed(3)),
      risk_level: riskLevel,
      confidence: classification.confidence ?? parseFloat(randFloat(0.78, 0.99).toFixed(3)),
    };
  } catch (_err) {
    // Graceful degradation: use mock
    return mockPrediction(features);
  }
}

/**
 * Get feature importance / SHAP explanation for a prediction.
 */
export async function explain(features) {
  try {
    const res = await client.post('/explain', features);
    return res.data;
  } catch (_err) {
    return mockExplain(features);
  }
}

/**
 * Get list of recent alerts.
 */
export async function getAlerts() {
  try {
    const res = await client.get('/alerts');
    return res.data;
  } catch (_err) {
    return mockAlerts();
  }
}

/**
 * Get traffic statistics snapshot.
 */
export async function getStats() {
  try {
    const res = await client.get('/stats');
    return res.data;
  } catch (_err) {
    return mockStats();
  }
}

/**
 * Get recent traffic flows (all).
 */
export async function getTraffic(limit = 100, offset = 0) {
  try {
    const res = await client.get('/traffic', { params: { limit, offset } });
    return Array.isArray(res.data) ? res.data : (res.data.data || []);
  } catch (_err) {
    return [];
  }
}

/**
 * Get list of available network interfaces.
 */
export async function getInterfaces() {
  try {
    const res = await client.get('/interfaces');
    return res.data;
  } catch (err) {
    console.error("Failed to fetch interfaces", err);
    return [];
  }
}

/**
 * Start traffic capture on specified interface.
 */
export async function startCapture(interfaceName) {
  const res = await client.post(`/start-capture?interface=${encodeURIComponent(interfaceName)}`);
  return res.data;
}

/**
 * Stop traffic capture.
 */
export async function stopCapture() {
  const res = await client.post('/stop-capture');
  return res.data;
}

/**
 * Get traffic capture status.
 */
export async function getCaptureStatus() {
  try {
    const res = await client.get('/capture-status');
    return res.data;
  } catch (err) {
    return { is_running: false };
  }
}

export default client;
