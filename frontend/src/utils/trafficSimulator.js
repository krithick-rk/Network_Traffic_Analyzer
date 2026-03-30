/**
 * Traffic Simulator
 * Generates realistic KDD Cup 99-style network feature vectors and
 * continuously calls the /predict endpoint to drive the live UI.
 */

const PROTOCOLS = ['tcp', 'udp', 'icmp'];
const SERVICES  = ['http', 'ftp', 'smtp', 'ssh', 'dns', 'telnet', 'https', 'pop3'];
const FLAGS     = ['SF', 'S0', 'REJ', 'RSTO', 'RSTR', 'SH', 'S1', 'S2', 'S3', 'OTH'];

const IP_RANGES = [
  { prefix: '192.168.1.', min: 1,   max: 50  },
  { prefix: '10.0.0.',    min: 1,   max: 30  },
  { prefix: '172.16.0.',  min: 1,   max: 20  },
  { prefix: '203.0.113.', min: 1,   max: 254 },
  { prefix: '198.51.100.',min: 1,   max: 254 },
];

const randInt   = (min, max) => Math.floor(Math.random() * (max - min + 1)) + min;
const randFloat = (min, max) => parseFloat((Math.random() * (max - min) + min).toFixed(4));
const pick      = (arr) => arr[Math.floor(Math.random() * arr.length)];

function randomIP() {
  const range = pick(IP_RANGES);
  return `${range.prefix}${randInt(range.min, range.max)}`;
}

/** Generate a full KDD Cup feature vector */
export function generateFeatures() {
  const isAttack = Math.random() < 0.28; // ~28% attack rate

  return {
    // Connection properties
    duration:            isAttack ? randInt(0, 5000)    : randInt(0, 300),
    protocol_type:       pick(PROTOCOLS),
    service:             pick(SERVICES),
    flag:                isAttack ? pick(['S0', 'REJ', 'RSTO']) : pick(['SF', 'S1']),
    src_bytes:           isAttack ? randInt(0, 500000)  : randInt(100, 8000),
    dst_bytes:           isAttack ? randInt(0, 200000)  : randInt(100, 5000),
    land:                isAttack && Math.random() < 0.1 ? 1 : 0,
    wrong_fragment:      isAttack ? randInt(0, 3)       : 0,
    urgent:              0,
    // Content features
    hot:                 isAttack ? randInt(0, 30)      : randInt(0, 5),
    num_failed_logins:   isAttack ? randInt(0, 5)       : 0,
    logged_in:           isAttack ? 0                   : 1,
    num_compromised:     isAttack ? randInt(0, 20)      : 0,
    root_shell:          isAttack && Math.random() < 0.05 ? 1 : 0,
    su_attempted:        0,
    num_root:            isAttack ? randInt(0, 10)      : 0,
    num_file_creations:  randInt(0, 5),
    num_shells:          0,
    // Traffic features
    count:               randInt(1, 512),
    srv_count:           randInt(1, 512),
    serror_rate:         isAttack ? randFloat(0.0, 1.0) : randFloat(0.0, 0.1),
    rerror_rate:         isAttack ? randFloat(0.0, 1.0) : 0.0,
    same_srv_rate:       isAttack ? randFloat(0.0, 0.5) : randFloat(0.5, 1.0),
    diff_srv_rate:       isAttack ? randFloat(0.5, 1.0) : randFloat(0.0, 0.2),
    dst_host_count:      randInt(1, 255),
    dst_host_srv_count:  randInt(1, 255),
    // Metadata (not sent to model, used for display)
    _meta: {
      src_ip:   randomIP(),
      dst_ip:   randomIP(),
      port:     pick([80, 443, 22, 21, 25, 53, 110, 3306, 8080]),
      _isAttackSeed: isAttack,
    },
  };
}

/** Extract display metadata from features */
export function extractMeta(features) {
  const { _meta, ...modelFeatures } = features;
  return { meta: _meta ?? {}, modelFeatures };
}

/**
 * Start the simulation loop.
 * @param {Function} onResult - called with (result, meta) on each tick
 * @param {Function} predictFn - the API predict function
 * @param {number}   intervalMs - ms between ticks (default 2000)
 * @returns {Function} stop - call to stop the simulation
 */
export function startSimulation(onResult, predictFn, intervalMs = 2000) {
  let running = true;
  let timerId = null;

  const tick = async () => {
    if (!running) return;
    const features = generateFeatures();
    const { meta, modelFeatures } = extractMeta(features);

    try {
      const result = await predictFn(modelFeatures);
      if (running) onResult(result, meta);
    } catch (_err) {
      // silently skip failed ticks
    }

    if (running) {
      timerId = setTimeout(tick, intervalMs);
    }
  };

  // Start with a small initial delay
  timerId = setTimeout(tick, 300);

  return () => {
    running = false;
    if (timerId) clearTimeout(timerId);
  };
}
