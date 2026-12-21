/**
 * Server Pengujian Lokal (Node.js) - Sistem Ketertelusuran Virtual RFID
 * Memungkinkan pengujian menyeluruh PWA Offline-First & REST API di Windows
 * Proyek Riset BPDPKS 2026 - Universitas Trisakti
 * Dibuat untuk: Nuzurul Haqi Fadillah (RPL)
 */

const http = require('http');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { spawn } = require('child_process');
const readline = require('readline');

const PORT = process.env.PORT || 8000;
const FRONTEND_DIR = path.join(__dirname, 'frontend');
const UPLOADS_DIR = path.join(__dirname, 'backend', 'uploads');
const CACHE_FILE = path.join(__dirname, 'backend', 'tbs_cache.json');
const LOG_CACHE_FILE = path.join(__dirname, 'backend', 'tbs_log_cache.json');
fs.mkdirSync(UPLOADS_DIR, { recursive: true });

// --- In-Memory Database (Mock SpatiaLite) ---
let ESTATE_DATA = {
  id: "EST-JGL-001",
  name: "Kebun Kelompok Tani Jonggol Makmur",
  farmer_name: "Kelompok Tani Jonggol Makmur",
  std_b_number: "STDB-32.01.2026.00891",
  area_hectares: 4.85,
  namespace_uuid: "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
  polygon_geojson: {
    type: "Polygon",
    coordinates: [[
      [107.012, -6.452],
      [107.013, -6.452],
      [107.013, -6.453],
      [107.012, -6.453],
      [107.012, -6.452]
    ]]
  }
};

// Geohash helper
const BASE32 = "0123456789bcdefghjkmnpqrstuvwxyz";
function encodeGeohash(latitude, longitude, precision = 8) {
  let latInterval = [-90.0, 90.0];
  let lonInterval = [-180.0, 180.0];
  let geohash = "";
  let bits = [16, 8, 4, 2, 1];
  let bit = 0;
  let ch = 0;
  let even = true;

  while (geohash.length < precision) {
    if (even) {
      let mid = (lonInterval[0] + lonInterval[1]) / 2;
      if (longitude > mid) {
        ch |= bits[bit];
        lonInterval[0] = mid;
      } else {
        lonInterval[1] = mid;
      }
    } else {
      let mid = (latInterval[0] + latInterval[1]) / 2;
      if (latitude > mid) {
        ch |= bits[bit];
        latInterval[0] = mid;
      } else {
        latInterval[1] = mid;
      }
    }
    even = !even;
    if (bit < 4) {
      bit++;
    } else {
      geohash += BASE32[ch];
      bit = 0;
      ch = 0;
    }
  }
  return geohash;
}

// UUIDv5 implementation RFC 4122
function generateUUIDv5(namespaceUuid, nameString) {
  const nsClean = namespaceUuid.replace(/-/g, '');
  const nsBuffer = Buffer.from(nsClean, 'hex');
  const nameBuffer = Buffer.from(nameString, 'utf8');
  const hash = crypto.createHash('sha1').update(Buffer.concat([nsBuffer, nameBuffer])).digest();
  
  // Set version to 5
  hash[6] = (hash[6] & 0x0f) | 0x50;
  // Set variant to RFC 4122
  hash[8] = (hash[8] & 0x3f) | 0x80;
  
  const hex = hash.toString('hex', 0, 16);
  return [
    hex.substring(0, 8),
    hex.substring(8, 12),
    hex.substring(12, 16),
    hex.substring(16, 20),
    hex.substring(20, 32)
  ].join('-');
}

// Cosine similarity
function cosineSimilarity(vecA, vecB) {
  if (!vecA || !vecB || vecA.length !== vecB.length || vecA.length === 0) return 0.0;
  let dot = 0, normA = 0, normB = 0;
  for (let i = 0; i < vecA.length; i++) {
    dot += vecA[i] * vecB[i];
    normA += vecA[i] * vecA[i];
    normB += vecB[i] * vecB[i];
  }
  if (normA === 0 || normB === 0) return 0.0;
  return Math.max(0.0, Math.min(1.0, dot / (Math.sqrt(normA) * Math.sqrt(normB))));
}

// Seed Trees & TBS Database
const TREES_DB = {};
const TBS_DB = {};
const MANIFESTS_DB = {};
const INGEST_LOG = [];

function findExistingUpload(bioUid) {
  const safeUid = String(bioUid).replace(/[^a-zA-Z0-9_-]/g, '');
  if (!safeUid) return null;
  for (const ext of ['jpg', 'png', 'webp', 'jpeg']) {
    if (fs.existsSync(path.join(UPLOADS_DIR, `${safeUid}.${ext}`))) {
      return `/uploads/${safeUid}.${ext}`;
    }
  }
  return null;
}

function resolveImageUrl(bioUid, payload) {
  const direct = payload.image_url || payload.media_url;
  if (typeof direct === 'string' && (direct.startsWith('http://') || direct.startsWith('https://') || direct.startsWith('/') || direct.startsWith('data:image/'))) {
    return direct;
  }

  let rawB64 = payload.image_base64 || payload.image || payload.photo || payload.foto || payload.frame_base64 || direct;
  if (!rawB64) {
    for (const [k, v] of Object.entries(payload)) {
      if (typeof v !== 'string' || v.length < 20) continue;
      const kl = k.toLowerCase();
      if ((v.startsWith('http://') || v.startsWith('https://')) && /(img|image|foto|photo|gambar|pic|media|thumb|url)/.test(kl)) {
        return v;
      }
      if (v.startsWith('data:image/') || /(img|image|foto|photo|gambar|pic|frame|crop|thumb)/.test(kl)) {
        rawB64 = v;
        break;
      }
    }
  }

  if (typeof rawB64 !== 'string' || !rawB64) {
    return (TBS_DB[bioUid] && TBS_DB[bioUid].image_url) || findExistingUpload(bioUid);
  }

  let ext = 'jpg';
  let b64Data = rawB64.trim();
  if (b64Data.startsWith('data:image/')) {
    const commaIdx = b64Data.indexOf(',');
    if (commaIdx !== -1) {
      const header = b64Data.slice(0, commaIdx).toLowerCase();
      if (header.includes('png')) ext = 'png';
      else if (header.includes('webp')) ext = 'webp';
      b64Data = b64Data.slice(commaIdx + 1);
    }
  }

  try {
    const buf = Buffer.from(b64Data, 'base64');
    if (buf.length < 16) return null;
    const safeUid = String(bioUid).replace(/[^a-zA-Z0-9_-]/g, '');
    const filename = `${safeUid}.${ext}`;
    fs.writeFileSync(path.join(UPLOADS_DIR, filename), buf);
    return `/uploads/${filename}`;
  } catch (e) {
    return null;
  }
}

// Load Data Riil dari Rafael (data/eudr_declaration.geojson & data/tbs_records.json)
function loadRealDataFromRafael() {
  const geojsonPath = path.join(__dirname, 'data', 'eudr_declaration.geojson');
  const tbsPath = path.join(__dirname, 'data', 'tbs_records.json');

  // 1. Baca GeoJSON EUDR Lahan
  if (fs.existsSync(geojsonPath)) {
    try {
      const geojson = JSON.parse(fs.readFileSync(geojsonPath, 'utf8'));
      const polygonFeature = (geojson.features || []).find(f => f.geometry && f.geometry.type === 'Polygon');
      if (polygonFeature) {
        ESTATE_DATA.name = polygonFeature.properties?.nama_petani ? `Kebun ${polygonFeature.properties.nama_petani}` : ESTATE_DATA.name;
        ESTATE_DATA.farmer_name = polygonFeature.properties?.nama_petani || ESTATE_DATA.farmer_name;
        ESTATE_DATA.std_b_number = polygonFeature.properties?.no_stdb || ESTATE_DATA.std_b_number;
        ESTATE_DATA.polygon_geojson = polygonFeature.geometry;
      }
    } catch (e) {
      console.error('Error membaca geojson:', e);
    }
  }

  // 2. Baca Rekam Tandan & Posisi Pohon
  if (fs.existsSync(tbsPath)) {
    try {
      const records = JSON.parse(fs.readFileSync(tbsPath, 'utf8'));
      records.forEach((rec, idx) => {
        if (rec.mode === 'REGISTRATION') {
          const treeId = rec.canopy_position || rec.tree_id || `POHON_${String(idx + 1).padStart(2, '0')}`;
          const lat = rec.gps?.latitude || -6.452140;
          const lon = rec.gps?.longitude || 107.012350;

          // Daftarkan Pohon
          if (!TREES_DB[treeId]) {
            TREES_DB[treeId] = {
              id: treeId,
              estate_id: ESTATE_DATA.id,
              tree_number: Object.keys(TREES_DB).length + 1,
              latitude: lat,
              longitude: lon,
              elevation: 142.5,
              geohash: encodeGeohash(lat, lon, 8),
              status: "ACTIVE"
            };
          }

          // Daftarkan Tandan Buah Sawit (Virtual RFID)
          const bioUid = rec.bio_uid || generateUUIDv5(ESTATE_DATA.namespace_uuid, `${rec.local_id}_${treeId}`);
          TBS_DB[bioUid] = {
            bio_uid: bioUid,
            tree_id: treeId,
            estate_id: ESTATE_DATA.id,
            local_id: rec.local_id,
            ripeness: rec.ripeness,
            confidence: 0.94,
            tof_distance_m: 2.15,
            visual_distance_m: 2.20,
            fused_distance_m: 2.17,
            cartesian: { x: 0.15 * (idx + 1), y: -0.20, z: 1.85 },
            biometric_features: {
              fingerprint: rec.fingerprint,
              density_ratio: rec.fingerprint ? rec.fingerprint[0] : 0.854,
              shape_ratio: rec.fingerprint ? parseFloat((rec.fingerprint[1] * 2 + 1).toFixed(3)) : 1.25,
              glcm_contrast: rec.fingerprint ? parseFloat((rec.fingerprint[2] * 20).toFixed(2)) : 18.9,
              glcm_homogeneity: rec.fingerprint ? rec.fingerprint[3] : 0.432,
              glcm_energy: rec.fingerprint ? rec.fingerprint[4] : 0.678
            },
            feature_vector: rec.fingerprint || [0.854, 0.123, 0.945, 0.432, 0.678],
            composite_hash: crypto.createHash('sha256').update(JSON.stringify(rec.fingerprint || {})).digest('hex'),
            source_media: rec.source_media,
            supply_status: rec.status || "TERDATA_DI_POHON",
            scanned_at: new Date().toISOString().replace('T', ' ').substring(0, 19)
          };
        }
      });
    } catch (e) {
      console.error('Error membaca data tbs:', e);
    }
  }
}
// Muat cache data TBS & riwayat log dari disk jika ada agar tidak hilang saat restart server.js
function loadTbsCache() {
  if (fs.existsSync(CACHE_FILE)) {
    try {
      const rawCache = fs.readFileSync(CACHE_FILE, 'utf8').replace(/^\uFEFF/, '');
      const cached = JSON.parse(rawCache);
      if (Array.isArray(cached)) {
        cached.forEach(rec => {
          if (!rec || !rec.bio_uid) return;
          if (!rec.image_url) rec.image_url = findExistingUpload(rec.bio_uid);
          TBS_DB[rec.bio_uid] = rec;
        });
      }
    } catch (e) {
      console.error('Gagal membaca tbs_cache.json:', e.message);
    }
  }

  if (fs.existsSync(LOG_CACHE_FILE)) {
    try {
      const rawLogs = fs.readFileSync(LOG_CACHE_FILE, 'utf8').replace(/^\uFEFF/, '');
      const cachedLogs = JSON.parse(rawLogs);
      if (Array.isArray(cachedLogs)) {
        cachedLogs.forEach(rec => {
          if (!rec) return;
          if (!rec.image_url && rec.bio_uid) rec.image_url = findExistingUpload(rec.bio_uid);
          INGEST_LOG.push(rec);
        });
      }
    } catch (e) {
      console.error('Gagal membaca tbs_log_cache.json:', e.message);
    }
  } else {
    Object.values(TBS_DB).forEach(rec => INGEST_LOG.push(rec));
  }
}

function saveTbsCache() {
  try {
    fs.writeFileSync(CACHE_FILE, JSON.stringify(Object.values(TBS_DB), null, 2), 'utf8');
    fs.writeFileSync(LOG_CACHE_FILE, JSON.stringify(INGEST_LOG.slice(0, 2000), null, 2), 'utf8');
  } catch (e) {}
}

loadTbsCache();

// --- Persistent Python OpenCV SIFT Worker Bridge ---
const PYTHON_EXE = fs.existsSync('C:\\Users\\araakie\\miniconda3\\python.exe')
  ? 'C:\\Users\\araakie\\miniconda3\\python.exe'
  : 'python';
const MILL_WORKER_SCRIPT = path.join(__dirname, 'backend', 'services', 'mill_worker.py');
let millWorker = null;
let millReqCounter = 0;
const millPending = new Map();

function ensureMillWorker() {
  if (millWorker && !millWorker.killed) return millWorker;
  millWorker = spawn(PYTHON_EXE, [MILL_WORKER_SCRIPT], {
    cwd: path.join(__dirname, 'backend'),
    stdio: ['pipe', 'pipe', 'pipe']
  });
  const rl = readline.createInterface({ input: millWorker.stdout });
  rl.on('line', (line) => {
    try {
      const msg = JSON.parse(line);
      const pending = millPending.get(msg.id);
      if (pending) {
        millPending.delete(msg.id);
        if (msg.ok) pending.resolve(msg.result);
        else pending.reject(new Error(msg.error || 'Mill worker error'));
      }
    } catch (e) {}
  });
  millWorker.stderr.on('data', (d) => {
    console.error('[MillWorker]', d.toString().trim());
  });
  millWorker.on('exit', () => {
    millWorker = null;
    for (const [, p] of millPending.entries()) {
      p.reject(new Error('Mill worker exited'));
    }
    millPending.clear();
  });
  return millWorker;
}

function callMillWorker(action, params = {}) {
  return new Promise((resolve, reject) => {
    try {
      const proc = ensureMillWorker();
      const id = ++millReqCounter;
      const timer = setTimeout(() => {
        if (millPending.has(id)) {
          millPending.delete(id);
          reject(new Error('Timeout memproses SIFT OpenCV'));
        }
      }, 30000);
      millPending.set(id, {
        resolve: (val) => { clearTimeout(timer); resolve(val); },
        reject: (err) => { clearTimeout(timer); reject(err); }
      });
      proc.stdin.write(JSON.stringify({ id, action, params }) + '\n');
    } catch (err) {
      reject(err);
    }
  });
}

function applyVerifiedFactoryUpdate(vu) {
  if (!vu || !vu.bio_uid) return;
  const uid = vu.bio_uid;
  const existing = TBS_DB[uid] || {};
  const updatedRec = {
    ...existing,
    bio_uid: uid,
    local_id: existing.local_id || vu.local_id || '-',
    tree_id: existing.tree_id || vu.canopy_position || 'POHON_01',
    canopy_position: existing.canopy_position || vu.canopy_position || 'POHON_01',
    latitude: existing.latitude !== undefined ? existing.latitude : vu.latitude,
    longitude: existing.longitude !== undefined ? existing.longitude : vu.longitude,
    estate_id: ESTATE_DATA.id,
    ripeness: existing.ripeness || vu.ripeness || 'MATANG',
    status: vu.new_status || 'TERVERIFIKASI_PABRIK',
    supply_status: vu.new_status || 'TERVERIFIKASI_PABRIK',
    image_url: existing.image_url || vu.image_url || findExistingUpload(uid),
    scanned_at: vu.scanned_at || new Date().toISOString().replace('T', ' ').substring(0, 19)
  };
  TBS_DB[uid] = updatedRec;
  INGEST_LOG.unshift({ ...updatedRec });
  if (INGEST_LOG.length > 2000) INGEST_LOG.pop();
  saveTbsCache();
}

// Telemetry state simulation (mengikuti koordinat kebun riil)
function getTelemetry() {
  const t = Date.now() / 1000;
  return {
    latitude: -6.452140 + (Math.sin(t * 0.1) * 0.00005),
    longitude: 107.012350 + (Math.cos(t * 0.1) * 0.00005),
    altitude_relative_m: parseFloat((2.2 + Math.sin(t * 0.8) * 0.35).toFixed(2)),
    heading_deg: 142.5,
    roll_deg: parseFloat((Math.sin(t * 1.5) * 1.8).toFixed(2)),
    pitch_deg: parseFloat((Math.cos(t * 1.2) * 1.5).toFixed(2)),
    yaw_deg: 142.5,
    battery_percent: Math.max(20, Math.round(92 - ((t % 1200) / 30))),
    gps_satellites: 14,
    gps_fix_type: "3D_FIX (RTK)",
    uart_status: "ONLINE (57600 baud)",
    connection_mode: "DATA_RIIL_PIPELINE"
  };
}

// MIME types
const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon'
};

const server = http.createServer((req, res) => {
  // Enable CORS
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

  if (req.method === 'OPTIONS') {
    res.writeHead(204);
    res.end();
    return;
  }

  const url = new URL(req.url, `http://${req.headers.host}`);
  const pathname = url.pathname;

  // JSON helper
  const sendJSON = (data, statusCode = 200) => {
    res.writeHead(statusCode, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify(data));
  };

  // Parse Body Helper
  const parseBody = (cb) => {
    let body = '';
    req.on('data', chunk => { body += chunk.toString(); });
    req.on('end', () => {
      try {
        const parsed = body ? JSON.parse(body) : {};
        cb(parsed);
      } catch (err) {
        sendJSON({ error: "Invalid JSON format" }, 400);
      }
    });
  };

  // --- API Routes ---
  if (pathname === '/api/auth/login' && req.method === 'POST') {
    return parseBody((payload) => {
      const username = (payload.username || '').toLowerCase().trim();
      const password = payload.password || '';
      
      const accounts = {
        'admin': { role: 'ADMIN', name: 'Administrator Sistem', badgeText: 'SUPERUSER (FULL ACCESS)' },
        'operator': { role: 'OPERATOR', name: 'Operator Lapangan', badgeText: 'OPERATOR (VIEWER MODE)' },
        'user': { role: 'OPERATOR', name: 'Operator Lapangan', badgeText: 'OPERATOR (VIEWER MODE)' }
      };

      const validPasswords = {
        'admin': 'admin123',
        'operator': 'operator123',
        'user': 'user123'
      };

      if (accounts[username] && validPasswords[username] === password) {
        return sendJSON({
          status: "SUCCESS",
          user: {
            username: username,
            name: accounts[username].name,
            role: accounts[username].role,
            badgeText: accounts[username].badgeText,
            token: "virtual-rfid-jwt-token-local"
          }
        });
      } else {
        return sendJSON({ status: "ERROR", message: "Kredensial tidak valid" }, 401);
      }
    });
  }

  // --- Ingestion Endpoints (Menerima Data dari 3 Subsistem Lapangan) ---

  // 1. Ingestion Data Pohon & Koordinat Spasial
  if (pathname === '/api/ingest/tree' && req.method === 'POST') {
    return parseBody((payload) => {
      const treeId = payload.id || `TREE-JGL-${String(Object.keys(TREES_DB).length + 1).padStart(3, '0')}`;
      const lat = parseFloat(payload.latitude) || -6.512600;
      const lon = parseFloat(payload.longitude) || 107.034600;
      const geohash = payload.geohash || encodeGeohash(lat, lon, 8);

      TREES_DB[treeId] = {
        id: treeId,
        estate_id: "EST-JGL-001",
        tree_number: Object.keys(TREES_DB).length + 1,
        latitude: lat,
        longitude: lon,
        elevation: parseFloat(payload.elevation) || 142.5,
        geohash: geohash,
        status: "ACTIVE"
      };

      return sendJSON({
        status: "SUCCESS",
        message: "Data pohon berhasil diterima dari instrumen spasial.",
        tree: TREES_DB[treeId]
      });
    });
  }

  // 2. Ingestion Data Tandan Buah Sawit (Virtual RFID)
  if (pathname === '/api/ingest/tbs' && req.method === 'POST') {
    return parseBody((payload) => {
      const bioUid = payload.bio_uid;
      if (!bioUid) return sendJSON({ error: "Bio-UID wajib diisi." }, 400);

      const treeId = payload.tree_id || payload.canopy_position || "POHON_01";
      const lat = payload.latitude !== undefined ? parseFloat(payload.latitude) : -6.452140;
      const lon = payload.longitude !== undefined ? parseFloat(payload.longitude) : 107.012350;
      const supplyStatus = payload.status || payload.supply_status || "TERDATA_DI_POHON";
      const resolvedImg = resolveImageUrl(bioUid, payload);
      const scannedAt = payload.scanned_at || new Date().toISOString().replace('T', ' ').substring(0, 19);

      if (!TREES_DB[treeId]) {
        TREES_DB[treeId] = {
          id: treeId,
          estate_id: ESTATE_DATA.id,
          tree_number: Object.keys(TREES_DB).length + 1,
          latitude: lat,
          longitude: lon,
          elevation: 142.5,
          geohash: encodeGeohash(lat, lon, 8),
          status: "ACTIVE"
        };
      }

      const cleanRecord = {
        bio_uid: bioUid,
        local_id: payload.local_id || "-",
        tree_id: treeId,
        canopy_position: treeId,
        latitude: lat,
        longitude: lon,
        estate_id: ESTATE_DATA.id,
        ripeness: payload.ripeness,
        status: supplyStatus,
        supply_status: supplyStatus,
        image_url: resolvedImg,
        source_media: payload.source_media || null,
        scanned_at: scannedAt
      };
      TBS_DB[bioUid] = cleanRecord;
      INGEST_LOG.unshift(cleanRecord);
      if (INGEST_LOG.length > 2000) INGEST_LOG.pop();
      saveTbsCache();

      console.log(`[MASUK DARI RAFAEL] ${cleanRecord.local_id} -> Bio-UID: ${bioUid} | img=${resolvedImg || 'none'} | keys=[${Object.keys(payload).join(',')}]`);
      return sendJSON({
        status: "OK",
        message: "Bio-UID berhasil disimpan",
        bio_uid: bioUid,
        record: cleanRecord
      });
    });
  }

  if (pathname === '/api/status') {
    return sendJSON({
      status: "HEALTHY",
      edge_device: "Raspberry Pi 4 / 5 (8GB RAM)",
      os_daemon: "ACTIVE (systemd: virtual-rfid.service)",
      cpu_temp_c: parseFloat((48.2 + (Math.sin(Date.now() / 5000) * 1.5)).toFixed(1)),
      target_max_temp_c: 80.0,
      ram_used_mb: 1420,
      ram_total_mb: 8192,
      inference_fps: parseFloat((12.4 + (Math.cos(Date.now() / 4000) * 0.6)).toFixed(1)),
      target_min_fps: 10.0,
      offline_first: true,
      boot_to_service_sec: 38.4
    });
  }

  if (pathname === '/api/telemetry') {
    return sendJSON(getTelemetry());
  }

  if (pathname === '/api/estate') {
    return sendJSON(ESTATE_DATA);
  }

  if (pathname === '/api/trees') {
    return sendJSON(Object.values(TREES_DB));
  }

  if (pathname === '/api/tbs') {
    const status = url.searchParams.get('status');
    let items = Object.values(TBS_DB);
    if (status) items = items.filter(x => x.supply_status === status);
    return sendJSON(items);
  }

  if (pathname === '/api/ingest/log') {
    const limit = parseInt(url.searchParams.get('limit') || '1000', 10);
    return sendJSON(INGEST_LOG.slice(0, limit));
  }

  if (pathname === '/api/tbs/scan' && req.method === 'POST') {
    return parseBody((payload) => {
      const treeId = payload.tree_id;
      const tree = TREES_DB[treeId];
      if (!tree) return sendJSON({ error: "ID Pohon tidak ditemukan." }, 404);

      const tStart = Date.now();
      const tofM = payload.tof_distance_m || parseFloat((1.8 + Math.random() * 0.9).toFixed(2));
      const visM = parseFloat((tofM + (Math.random() * 0.08 - 0.04)).toFixed(2));
      const fusedM = parseFloat(((tofM * 0.6) + (visM * 0.4)).toFixed(2));
      const cartX = parseFloat((Math.random() * 0.8 - 0.4).toFixed(2));
      const cartY = parseFloat((Math.random() * 0.8 - 0.4).toFixed(2));
      const cartZ = fusedM;
      const cartId = `CANOPY_X${cartX}_Y${cartY}_Z${cartZ}`;

      const features = {
        density_ratio: parseFloat((0.82 + Math.random() * 0.12).toFixed(3)),
        shape_ratio: parseFloat((1.25 + Math.random() * 0.20).toFixed(3)),
        glcm_contrast: parseFloat((12.0 + Math.random() * 6.5).toFixed(2)),
        glcm_homogeneity: parseFloat((0.68 + Math.random() * 0.14).toFixed(3)),
        glcm_energy: parseFloat((0.18 + Math.random() * 0.10).toFixed(3)),
        multi_roi_count: 3
      };

      const featSha = crypto.createHash('sha256').update(JSON.stringify(features)).digest('hex');
      const combined = `${tree.geohash}_${cartId}_${featSha}`;
      const bioUid = generateUUIDv5(ESTATE_DATA.namespace_uuid, combined);

      const vector = [
        features.density_ratio,
        features.shape_ratio / 2.0,
        features.glcm_contrast / 20.0,
        features.glcm_homogeneity,
        features.glcm_energy * 2.0,
        parseFloat((0.65 + Math.random() * 0.20).toFixed(3)),
        parseFloat((0.70 + Math.random() * 0.20).toFixed(3))
      ];

      const record = {
        bio_uid: bioUid,
        tree_id: treeId,
        estate_id: ESTATE_DATA.id,
        ripeness: payload.ripeness || "MATANG",
        confidence: parseFloat((0.88 + Math.random() * 0.08).toFixed(2)),
        tof_distance_m: tofM,
        visual_distance_m: visM,
        fused_distance_m: fusedM,
        cartesian: { x: cartX, y: cartY, z: cartZ },
        biometric_features: features,
        feature_vector: vector,
        composite_hash: featSha,
        supply_status: "REGISTERED",
        scanned_at: new Date().toISOString().replace('T', ' ').substring(0, 19)
      };

      TBS_DB[bioUid] = record;
      const durationMs = Date.now() - tStart;

      return sendJSON({
        status: "SUCCESS",
        message: "TBS berhasil dipindai dan didaftarkan sebagai Virtual RFID.",
        record: record,
        metadata: {
          bio_uid: bioUid,
          geohash: tree.geohash,
          cartesian_id: cartId,
          biometric_sha256: featSha,
          generation_time_ms: durationMs
        }
      });
    });
  }

  if (pathname === '/api/manifests') {
    if (req.method === 'GET') {
      return sendJSON(Object.values(MANIFESTS_DB));
    }
    if (req.method === 'POST') {
      return parseBody((payload) => {
        const mnfId = `MNF-${Date.now().toString().slice(-6)}`;
        const manifest = {
          id: mnfId,
          manifest_number: `MNF/JGL/2026/XI/${Math.floor(100 + Math.random() * 900)}`,
          estate_id: ESTATE_DATA.id,
          truck_plate: payload.truck_plate || "F 8123 AB",
          driver_name: payload.driver_name || "Petugas TPH",
          destination_mill: payload.destination_mill || "PKS Sawit Sentosa",
          bunch_count: (payload.bio_uids || []).length,
          items: payload.bio_uids || [],
          status: "IN_TRANSIT",
          departure_time: new Date().toISOString().replace('T', ' ').substring(0, 19)
        };

        (payload.bio_uids || []).forEach(uid => {
          if (TBS_DB[uid]) TBS_DB[uid].supply_status = "IN_TRANSIT";
        });

        MANIFESTS_DB[mnfId] = manifest;
        return sendJSON(manifest);
      });
    }
  }

  if (pathname === '/api/verify' && req.method === 'POST') {
    return parseBody((payload) => {
      const tStart = Date.now();
      const manifest = MANIFESTS_DB[payload.manifest_id];
      if (!manifest) return sendJSON({ error: "Manifes truk tidak ditemukan." }, 404);

      const manifestUids = new Set(manifest.items || []);
      const references = Object.values(TBS_DB).filter(tbs => manifestUids.has(tbs.bio_uid));

      if (references.length === 0) {
        return sendJSON({ error: "Tidak ada data tandan pada manifes ini." }, 400);
      }

      let candVec = payload.candidate_vector;
      if (!candVec) {
        if (payload.target_bio_uid && TBS_DB[payload.target_bio_uid]) {
          // Buah asli kebun dengan sedikit deviasi pencahayaan lampu sortasi
          const base = TBS_DB[payload.target_bio_uid].feature_vector;
          candVec = base.map(v => v * (0.98 + Math.random() * 0.04));
        } else {
          // Buah luar / tidak terdaftar
          candVec = [0.35, 0.42, 0.51, 0.29, 0.48, 0.31, 0.44];
        }
      }

      let bestMatch = null;
      let highestScore = 0.0;

      references.forEach(ref => {
        const score = cosineSimilarity(candVec, ref.feature_vector);
        if (score > highestScore) {
          highestScore = score;
          bestMatch = ref;
        }
      });

      const threshold = 0.85;
      const isVerified = highestScore >= threshold;
      const durationMs = Date.now() - tStart;

      if (isVerified && bestMatch) {
        TBS_DB[bestMatch.bio_uid].supply_status = "VERIFIED_MILL";
      }

      return sendJSON({
        decision: isVerified ? "VERIFIED" : "UNRECOGNIZED",
        is_verified: isVerified,
        similarity_score: parseFloat(highestScore.toFixed(4)),
        similarity_percent: parseFloat((highestScore * 100).toFixed(2)),
        threshold: threshold,
        duration_ms: durationMs,
        matched_bio_uid: isVerified && bestMatch ? bestMatch.bio_uid : null,
        tree_id: isVerified && bestMatch ? bestMatch.tree_id : null,
        clahe_applied: payload.enable_clahe !== false
      });
    });
  }

  if (pathname === '/api/export/geojson') {
    const geojsonPath = path.join(__dirname, 'data', 'eudr_declaration.geojson');
    if (fs.existsSync(geojsonPath)) {
      const content = fs.readFileSync(geojsonPath, 'utf8');
      res.writeHead(200, {
        'Content-Type': 'application/geo+json',
        'Content-Disposition': 'attachment; filename=eudr_declaration.geojson'
      });
      return res.end(content);
    }
    const features = [
      {
        type: "Feature",
        geometry: ESTATE_DATA.polygon_geojson,
        properties: {
          feature_type: "ESTATE_BOUNDARY",
          estate_id: ESTATE_DATA.id,
          estate_name: ESTATE_DATA.name,
          farmer: ESTATE_DATA.farmer_name,
          std_b_number: ESTATE_DATA.std_b_number,
          compliance: "EUDR_COMPLIANT_POST_2020",
          area_ha: ESTATE_DATA.area_hectares
        }
      }
    ];

    Object.values(TREES_DB).forEach(tree => {
      const bunches = Object.values(TBS_DB).filter(b => b.tree_id === tree.id);
      features.push({
        type: "Feature",
        geometry: {
          type: "Point",
          coordinates: [tree.longitude, tree.latitude, tree.elevation]
        },
        properties: {
          feature_type: "OIL_PALM_TREE",
          tree_id: tree.id,
          tree_number: tree.tree_number,
          geohash: tree.geohash,
          tbs_count: bunches.length,
          bio_uids: bunches.map(b => b.bio_uid)
        }
      });
    });

    const geojsonDoc = {
      type: "FeatureCollection",
      metadata: {
        title: "Virtual RFID Traceability Geodatabase",
        standard: "EUDR Traceability to Plantation (TTP)",
        timestamp: new Date().toISOString(),
        generator: "BPDPKS Virtual RFID Edge-AI System"
      },
      features: features
    };

    res.writeHead(200, {
      'Content-Type': 'application/geo+json',
      'Content-Disposition': 'attachment; filename=eudr_traceability_jonggol.geojson'
    });
    return res.end(JSON.stringify(geojsonDoc, null, 2));
  }

  // --- Endpoints Modul Scan Verifikasi Pabrik (OpenCV RootSIFT + RANSAC) ---
  if (pathname === '/api/mill/samples' && req.method === 'GET') {
    callMillWorker('samples', { tbs_records: Object.values(TBS_DB) })
      .then(data => sendJSON(data))
      .catch(err => sendJSON({ error: err.message }, 500));
    return;
  }

  if (pathname === '/api/mill/history' && req.method === 'GET') {
    callMillWorker('history', {})
      .then(data => sendJSON(data))
      .catch(err => sendJSON({ error: err.message }, 500));
    return;
  }

  if (pathname === '/api/mill/webcam-probe' && req.method === 'POST') {
    return parseBody((payload) => {
      callMillWorker('probe', payload)
        .then(data => sendJSON(data))
        .catch(err => sendJSON({ error: err.message }, 500));
    });
  }

  if (pathname === '/api/mill/preview-sift' && req.method === 'POST') {
    return parseBody((payload) => {
      callMillWorker('preview_sift', payload)
        .then(data => sendJSON(data))
        .catch(err => sendJSON({ error: err.message }, 500));
    });
  }

  if (pathname === '/api/mill/register-webcam' && req.method === 'POST') {
    return parseBody((payload) => {
      const treeId = payload.tree_id || 'KMP-TPG-001-R10-P01';
      const localId = (payload.local_id && payload.local_id.trim()) || `TBS-WC-${Date.now().toString().slice(-5)}`;
      const bioUid = payload.bio_uid || generateUUIDv5(ESTATE_DATA.namespace_uuid, `${localId}_${treeId}_${Date.now()}`);
      const lat = payload.latitude !== undefined ? parseFloat(payload.latitude) : 0.6017801;
      const lon = payload.longitude !== undefined ? parseFloat(payload.longitude) : 101.0746311;
      const ripeness = payload.ripeness || 'MATANG';

      callMillWorker('register_webcam', { bio_uid: bioUid, photos: payload.photos || [] })
        .then(saved => {
          const nowStr = new Date().toISOString().replace('T', ' ').substring(0, 19);
          const newRec = {
            bio_uid: bioUid,
            local_id: localId,
            tree_id: treeId,
            canopy_position: treeId,
            latitude: lat,
            longitude: lon,
            estate_id: ESTATE_DATA.id,
            ripeness: ripeness,
            status: 'TERDATA_DI_POHON',
            supply_status: 'TERDATA_DI_POHON',
            image_url: saved.cover_url,
            extra_photos: saved.extra_photos,
            source_media: 'webcam_demo',
            scanned_at: nowStr
          };
          TBS_DB[bioUid] = newRec;
          INGEST_LOG.unshift(newRec);
          saveTbsCache();
          sendJSON({
            status: 'OK',
            message: `Tandan ${localId} berhasil didaftarkan (${(saved.extra_photos || []).length} foto acuan) pada pohon ${treeId}`,
            record: newRec
          });
        })
        .catch(err => sendJSON({ error: err.message }, 500));
    });
  }

  if (pathname === '/api/mill/scan' && req.method === 'POST') {
    return parseBody((payload) => {
      callMillWorker('scan', {
        tbs_records: Object.values(TBS_DB),
        frames_base64: payload.frames_base64,
        image_base64: payload.image_base64,
        sample_bio_uid: payload.sample_bio_uid,
        negative_test: Boolean(payload.negative_test)
      })
        .then(result => {
          if (result.verified_update) {
            applyVerifiedFactoryUpdate(result.verified_update);
          }
          sendJSON(result);
        })
        .catch(err => sendJSON({ error: err.message }, 500));
    });
  }

  if (pathname === '/api/mill/review' && req.method === 'POST') {
    return parseBody((payload) => {
      callMillWorker('review', payload)
        .then(result => {
          if (result.verified_update) {
            applyVerifiedFactoryUpdate(result.verified_update);
          }
          sendJSON(result);
        })
        .catch(err => sendJSON({ error: err.message }, 500));
    });
  }

  // Log jika ada POST ke endpoint /api/ lain yang belum terdaftar (misalnya endpoint upload gambar terpisah dari Rafael)
  if (req.method !== 'GET' && pathname.startsWith('/api/')) {
    console.log(`[API LAIN] ${req.method} ${pathname} (Content-Type: ${req.headers['content-type'] || '-'})`);
    return sendJSON({ error: `Endpoint ${req.method} ${pathname} tidak ditemukan` }, 404);
  }

  // --- Static File Serving (Uploaded Images & Mill Scans) ---
  if (pathname.startsWith('/uploads/')) {
    const rel = pathname.slice('/uploads/'.length).replace(/^[/\\]+/, '');
    const resolvedUploads = path.resolve(UPLOADS_DIR);
    const uploadPath = path.resolve(UPLOADS_DIR, rel);
    if (!uploadPath.startsWith(resolvedUploads)) {
      res.writeHead(403);
      return res.end("Forbidden");
    }
    const uExt = path.extname(uploadPath).toLowerCase();
    const uType = MIME_TYPES[uExt] || 'application/octet-stream';
    return fs.readFile(uploadPath, (err, content) => {
      if (err) {
        res.writeHead(404);
        return res.end("Not Found");
      }
      res.writeHead(200, { 'Content-Type': uType });
      res.end(content);
    });
  }

  // --- Static File Serving (Frontend PWA) ---
  let filePath = path.join(FRONTEND_DIR, pathname === '/' ? 'index.html' : pathname);
  const ext = path.extname(filePath).toLowerCase();
  const contentType = MIME_TYPES[ext] || 'application/octet-stream';

  fs.readFile(filePath, (err, content) => {
    if (err) {
      if (err.code === 'ENOENT') {
        // Fallback to index.html for SPA/PWA routing
        fs.readFile(path.join(FRONTEND_DIR, 'index.html'), (err2, fallbackContent) => {
          if (err2) {
            res.writeHead(404);
            res.end("404 Not Found");
          } else {
            res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
            res.end(fallbackContent);
          }
        });
      } else {
        res.writeHead(500);
        res.end(`Server Error: ${err.code}`);
      }
    } else {
      res.writeHead(200, { 'Content-Type': contentType });
      res.end(content);
    }
  });
});

server.on('error', (err) => {
  if (err && err.code === 'EADDRINUSE') {
    console.error(`================================================================`);
    console.error(`[INFO] Port ${PORT} sedang digunakan oleh proses server yang sudah berjalan.`);
    console.error(`Aplikasi Anda kemungkinan SUDAH AKTIF di: http://localhost:${PORT}`);
    console.error(`Jika ingin mematikan proses lama di PowerShell, jalankan:`);
    console.error(`  Stop-Process -Id (Get-NetTCPConnection -LocalPort ${PORT} -State Listen).OwningProcess -Force`);
    console.error(`================================================================`);
    process.exit(1);
  }
  throw err;
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`================================================================`);
  console.log(`[Virtual RFID PWA Server] Berjalan pada port ${PORT}`);
  console.log(`Akses Lokal:   http://localhost:${PORT}`);
  console.log(`Akses Jaringan: http://0.0.0.0:${PORT}`);
  console.log(`PWA Offline-First & REST API Siap Digunakan!`);
  console.log(`================================================================`);
});
