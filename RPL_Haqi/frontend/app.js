/**
 * Sistem Pemeliharaan Kebun & Riwayat Tandan Sawit (Virtual RFID)
 * - Menggabungkan seluruh data pada pohon sawit yang sama menjadi 1 profil pohon (tanpa duplikat)
 * - Menyimpan & menampilkan timeline riwayat log update perkembangan tandan buah per pohon
 * - Memetakan seluruh blok kebun secara 2D (barisan pohon R01..R10 + indikator foto & kematangan)
 */

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('./sw.js?v=21.0').catch(() => {});
  });
}

let activeMainTab = 'PLANTATION'; // 'PLANTATION' | 'MILL'

// State Notifikasi Real-Time & Sorotan Peta 2D untuk Tandan Matang
let hasBaselineLoaded = false;
let knownLogSignatures = new Set();
let knownRipenessByBunch = new Map();
let ripeNotifications = [];        // [{ id, treeId, localId, bioUid, imageUrl, message, time, unread }]
let unreadRipeCount = 0;
let recentlyRipeUntilByTree = new Map(); // treeId -> timestamp ms (animasi radar di Peta 2D)
let pulseAnimFrameId = null;

let mergedTrees = [];       // Seluruh pohon sawit unik hasil penggabungan
let totalRawLogCount = 0;
let totalUniqueBunches = 0;
let totalBunchesWithPhoto = 0;

let viewMode = 'ALL_TREES'; // 'ALL_TREES' | 'WITH_UPDATES'
let plottedTrees = [];      // { x, y, tree }
let selectedTreeId = null;
let hoveredTreeId = null;

let activeModalTreeId = null;
let activeModalTab = 'LOGS'; // 'LOGS' | 'BUNCHES'

document.addEventListener('DOMContentLoaded', async () => {
  setup2DMapEvents();
  document.addEventListener('click', (e) => {
    const wrap = document.getElementById('notif-bell-wrapper');
    const dd = document.getElementById('notif-dropdown');
    if (wrap && dd && !dd.classList.contains('hidden') && !wrap.contains(e.target)) {
      dd.classList.add('hidden');
    }
  });
  await refreshLiveData();
  await refreshMillState();
  setInterval(refreshLiveData, 3000);
  window.addEventListener('resize', () => {
    if (activeMainTab === 'PLANTATION') render2DMap();
  });
});

// Ekstrak ID Pohon Dasar & Sektor Kanopi agar kiriman dari pohon yang sama tergabung rapi
// Contoh: "KMP-TPG-001-R10-P01_S-Z4.0" -> baseTreeId: "KMP-TPG-001-R10-P01", sector: "S-Z4.0", row: "R10", palm: "P01"
function parseTreeIdentity(item) {
  let rawPos = (item.canopy_position || item.tree_id || '').trim();
  if (!rawPos || rawPos === '-') {
    rawPos = (item.local_id || '').trim().replace(/_T\d+$/i, '');
  }

  let sector = '-';
  let baseTreeId = rawPos;

  // Pisahkan akhiran sektor kanopi seperti _S-Z4.0, _NE-Z3.0, _UTARA, _SELATAN, dll.
  const sectorMatch = rawPos.match(/^(.*?)_([NSEW]{1,2}-Z[\d.]+|UTARA|SELATAN|TIMUR|BARAT|ATAS|BAWAH|TENGAH)$/i);
  if (sectorMatch && sectorMatch[1]) {
    baseTreeId = sectorMatch[1];
    sector = sectorMatch[2].toUpperCase();
  }

  if (!baseTreeId || baseTreeId === '-') {
    const lat = Number(item.latitude || 0).toFixed(5);
    const lon = Number(item.longitude || 0).toFixed(5);
    baseTreeId = `POHON_${lat}_${lon}`;
  }

  let rowCode = null;
  let palmCode = null;
  const rpMatch = baseTreeId.match(/-(R\d+)-(P\d+)$/i);
  if (rpMatch) {
    rowCode = rpMatch[1].toUpperCase();
    palmCode = rpMatch[2].toUpperCase();
  }

  return { baseTreeId, sector, rowCode, palmCode };
}

function normalizeRipenessCategory(ripeness) {
  const r = (ripeness || '').toUpperCase().trim();
  if (!r) return 'UNKNOWN';
  // Cek BELUM MATANG dan TERLALU MATANG terlebih dahulu sebelum MATANG
  if (r.includes('TERLALU') || r.includes('OVERRIPE') || r.includes('LEWAT')) return 'OVERRIPE';
  if (r.includes('BELUM') || r.includes('MENTAH') || r.includes('UNDERRIPE')) return 'MENTAH';
  if (r.includes('MENGKAL') || r.includes('SEMI')) return 'MENGKAL';
  if (r.includes('MATANG') || r.includes('RIPE')) return 'MATANG';
  return 'UNKNOWN';
}

function getRipenessStyle(category) {
  switch (category) {
    case 'OVERRIPE':
      return { color: '#e11d48', label: 'Terlalu Matang', badge: 'bg-rose-50 text-rose-700 border-rose-200' };
    case 'MATANG':
      return { color: '#059669', label: 'Matang (Siap Panen)', badge: 'bg-emerald-50 text-emerald-700 border-emerald-200' };
    case 'MENGKAL':
      return { color: '#d97706', label: 'Mengkal', badge: 'bg-amber-50 text-amber-700 border-amber-200' };
    case 'MENTAH':
      return { color: '#0284c7', label: 'Belum Matang', badge: 'bg-sky-50 text-sky-700 border-sky-200' };
    default:
      return { color: '#94a3b8', label: 'Terdata Telemetri', badge: 'bg-slate-100 text-slate-600 border-slate-200' };
  }
}

async function refreshLiveData() {
  try {
    const [logRes, tbsRes] = await Promise.all([
      fetch('/api/ingest/log?limit=1000').then(r => r.json()).catch(() => []),
      fetch('/api/tbs').then(r => r.json()).catch(() => [])
    ]);

    const combined = [];
    const seenLogKey = new Set();

    const pushUniqueLog = (item) => {
      if (!item) return;
      if (!item.image_url && item.bio_uid && /\.(jpe?g|png|webp)$/i.test(item.source_media || '')) {
        const safeUid = String(item.bio_uid).replace(/[^a-zA-Z0-9_-]/g, '');
        item.image_url = `/uploads/${safeUid}.jpg`;
      }
      const key = `${item.id || ''}_${item.bio_uid || ''}_${item.local_id || ''}_${item.ripeness || ''}_${item.scanned_at || ''}`;
      if (!seenLogKey.has(key)) {
        seenLogKey.add(key);
        combined.push(item);
      }
    };

    if (Array.isArray(logRes)) logRes.forEach(pushUniqueLog);
    if (Array.isArray(tbsRes)) tbsRes.forEach(pushUniqueLog);

    const newlyRipeAlerts = checkIncomingRipeUpdates(combined);
    buildMergedTrees(combined);

    const syncEl = document.getElementById('last-sync-text');
    if (syncEl) {
      syncEl.textContent = `Update ${new Date().toLocaleTimeString('id-ID')}`;
    }

    updateStats();
    renderFeed();
    renderNotifDropdownList();

    if (newlyRipeAlerts.length > 0) {
      handleNewRipeAlerts(newlyRipeAlerts);
    }

    // Jika modal detail pohon sedang terbuka, ikut segarkan isinya secara live
    if (activeModalTreeId) {
      renderTreeModalContent();
    }
  } catch (err) {
    console.warn('[LiveSync] Gagal mengambil data:', err);
  }
}

function buildMergedTrees(rawLogs) {
  // Urutkan seluruh log dari paling baru ke paling lama
  const sortedLogs = [...rawLogs].sort((a, b) => (b.scanned_at || '').localeCompare(a.scanned_at || ''));
  totalRawLogCount = sortedLogs.length;

  const treeMap = new Map();

  sortedLogs.forEach((item) => {
    const { baseTreeId, sector, rowCode, palmCode } = parseTreeIdentity(item);
    const cat = normalizeRipenessCategory(item.ripeness);

    if (!treeMap.has(baseTreeId)) {
      treeMap.set(baseTreeId, {
        treeId: baseTreeId,
        rowCode,
        palmCode,
        latitude: Number(item.latitude),
        longitude: Number(item.longitude),
        latestAt: item.scanned_at || '-',
        logs: [],
        bunchMap: new Map()
      });
    }

    const tree = treeMap.get(baseTreeId);
    // Gunakan koordinat valid terbaru
    if (!Number.isFinite(tree.latitude) && Number.isFinite(Number(item.latitude))) {
      tree.latitude = Number(item.latitude);
      tree.longitude = Number(item.longitude);
    }
    if ((item.scanned_at || '') > (tree.latestAt || '')) {
      tree.latestAt = item.scanned_at;
    }

    const enrichedLog = {
      ...item,
      baseTreeId,
      sector,
      ripenessCategory: cat
    };
    tree.logs.push(enrichedLog);

    // Gabungkan data tandan yang sama (berdasarkan bio_uid atau local_id) di pohon ini
    const bunchKey = item.bio_uid || item.local_id || `${sector}_${item.scanned_at}`;
    if (!tree.bunchMap.has(bunchKey)) {
      tree.bunchMap.set(bunchKey, {
        ...enrichedLog,
        updateCount: 1
      });
    } else {
      const existingBunch = tree.bunchMap.get(bunchKey);
      existingBunch.updateCount += 1;
      // Pertahankan foto jika kiriman baru tidak membawa ulang image_url
      if (!existingBunch.image_url && enrichedLog.image_url) {
        existingBunch.image_url = enrichedLog.image_url;
      }
      // Jika kematangan terbaru UNKNOWN tapi sebelumnya sudah terklasifikasi, simpan info kematangan validnya
      if (existingBunch.ripenessCategory === 'UNKNOWN' && cat !== 'UNKNOWN') {
        existingBunch.ripeness = enrichedLog.ripeness;
        existingBunch.ripenessCategory = cat;
      }
    }
  });

  let uniqueBunchSum = 0;
  let photoBunchSum = 0;

  mergedTrees = Array.from(treeMap.values()).map((tree) => {
    // Annotasi perubahan/delta kronologis pada timeline log pohon (dari lama ke baru)
    const chrono = [...tree.logs].reverse();
    const prevByBunch = new Map();

    chrono.forEach((logEntry) => {
      const bKey = logEntry.local_id && logEntry.local_id !== '-' ? logEntry.local_id : logEntry.bio_uid;
      const prev = prevByBunch.get(bKey);
      if (!prev) {
        logEntry.changeNote = logEntry.image_url
          ? 'Pendaftaran tandan & unggah citra visual'
          : (logEntry.ripenessCategory === 'UNKNOWN' ? 'Pemindaian koordinat & telemetri pohon' : 'Tandan baru terdeteksi pada kanopi');
      } else {
        const changes = [];
        if ((prev.ripeness || '') !== (logEntry.ripeness || '')) {
          changes.push(`Kematangan: ${prev.ripeness || '-'} → ${logEntry.ripeness || '-'}`);
        }
        if ((prev.status || '') !== (logEntry.status || '')) {
          changes.push(`Status: ${prev.status || '-'} → ${logEntry.status || '-'}`);
        }
        if (!prev.image_url && logEntry.image_url) {
          changes.push('Foto tandan ditambahkan');
        }
        logEntry.changeNote = changes.length > 0
          ? `Update — ${changes.join(' • ')}`
          : 'Sinkronisasi ulang kondisi tandan (stabil)';
      }
      prevByBunch.set(bKey, logEntry);
    });

    const bunches = Array.from(tree.bunchMap.values()).sort((a, b) => {
      if (Boolean(b.image_url) !== Boolean(a.image_url)) return b.image_url ? 1 : -1;
      return (b.scanned_at || '').localeCompare(a.scanned_at || '');
    });

    const counts = { OVERRIPE: 0, MATANG: 0, MENGKAL: 0, MENTAH: 0, UNKNOWN: 0 };
    bunches.forEach(b => { counts[b.ripenessCategory] = (counts[b.ripenessCategory] || 0) + 1; });

    // Tentukan prioritas pemeliharaan pohon
    let dominantCategory = 'UNKNOWN';
    if (counts.OVERRIPE > 0) dominantCategory = 'OVERRIPE';
    else if (counts.MATANG > 0) dominantCategory = 'MATANG';
    else if (counts.MENGKAL > 0) dominantCategory = 'MENGKAL';
    else if (counts.MENTAH > 0) dominantCategory = 'MENTAH';

    const photoBunches = bunches.filter(b => Boolean(b.image_url));
    uniqueBunchSum += bunches.length;
    photoBunchSum += photoBunches.length;

    return {
      ...tree,
      bunches,
      counts,
      dominantCategory,
      photoCount: photoBunches.length,
      coverImage: photoBunches.length > 0 ? photoBunches[0].image_url : null,
      coverBunch: photoBunches[0] || bunches[0] || null
    };
  });

  // Urutkan kartu pohon: Pohon dengan foto -> Siap/Perlu Panen -> Jumlah log update terbanyak -> ID Pohon
  const priorityRank = { OVERRIPE: 4, MATANG: 3, MENGKAL: 2, MENTAH: 1, UNKNOWN: 0 };
  mergedTrees.sort((a, b) => {
    if ((b.photoCount > 0) !== (a.photoCount > 0)) return b.photoCount > 0 ? 1 : -1;
    if (priorityRank[b.dominantCategory] !== priorityRank[a.dominantCategory]) {
      return priorityRank[b.dominantCategory] - priorityRank[a.dominantCategory];
    }
    if (b.logs.length !== a.logs.length) return b.logs.length - a.logs.length;
    return a.treeId.localeCompare(b.treeId);
  });

  totalUniqueBunches = uniqueBunchSum;
  totalBunchesWithPhoto = photoBunchSum;

  const countAllEl = document.getElementById('count-all-trees');
  const countActiveEl = document.getElementById('count-active-trees');
  const activeCount = mergedTrees.filter(t => t.photoCount > 0 || t.logs.length > 1 || t.dominantCategory !== 'UNKNOWN').length;
  if (countAllEl) countAllEl.textContent = mergedTrees.length;
  if (countActiveEl) countActiveEl.textContent = activeCount;
}

function setViewMode(mode) {
  viewMode = mode;
  const btnAll = document.getElementById('btn-mode-all');
  const btnAct = document.getElementById('btn-mode-active');
  if (btnAll && btnAct) {
    if (mode === 'ALL_TREES') {
      btnAll.className = 'px-2.5 py-1 rounded-lg bg-white text-emerald-700 shadow-2xs transition';
      btnAct.className = 'px-2.5 py-1 rounded-lg text-slate-600 hover:text-slate-900 transition';
    } else {
      btnAct.className = 'px-2.5 py-1 rounded-lg bg-white text-emerald-700 shadow-2xs transition';
      btnAll.className = 'px-2.5 py-1 rounded-lg text-slate-600 hover:text-slate-900 transition';
    }
  }
  renderFeed();
}

function getFilteredTrees(ignoreViewModeForMap = false) {
  const query = (document.getElementById('search-input')?.value || '').trim().toLowerCase();
  const ripFilter = document.getElementById('ripeness-filter')?.value || 'ALL';

  let list = mergedTrees;

  if (!ignoreViewModeForMap && viewMode === 'WITH_UPDATES') {
    list = list.filter(t => t.photoCount > 0 || t.logs.length > 1 || t.dominantCategory !== 'UNKNOWN');
  }

  if (ripFilter !== 'ALL') {
    list = list.filter(t => {
      if (ripFilter === 'UNKNOWN') return t.dominantCategory === 'UNKNOWN';
      return (t.counts[ripFilter] || 0) > 0;
    });
  }

  if (query) {
    list = list.filter(t =>
      t.treeId.toLowerCase().includes(query) ||
      t.bunches.some(b =>
        (b.local_id || '').toLowerCase().includes(query) ||
        (b.bio_uid || '').toLowerCase().includes(query) ||
        (b.canopy_position || '').toLowerCase().includes(query)
      )
    );
  }

  return list;
}

function updateStats() {
  const treesEl = document.getElementById('stat-total-trees');
  const subRowsEl = document.getElementById('stat-sub-rows');
  const readyEl = document.getElementById('stat-ready-harvest');
  const bunchesEl = document.getElementById('stat-unique-bunches');
  const subPhotosEl = document.getElementById('stat-sub-photos');
  const logsEl = document.getElementById('stat-total-logs');
  const subLatestEl = document.getElementById('stat-sub-latest');

  const rowsSet = new Set(mergedTrees.map(t => t.rowCode).filter(Boolean));
  const readyTrees = mergedTrees.filter(t => t.counts.MATANG > 0 || t.counts.OVERRIPE > 0).length;

  if (treesEl) treesEl.textContent = mergedTrees.length;
  if (subRowsEl) subRowsEl.textContent = rowsSet.size > 0 ? `${rowsSet.size} barisan blok kebun` : 'Digabung per pohon';
  if (readyEl) readyEl.textContent = readyTrees;
  if (bunchesEl) bunchesEl.textContent = totalUniqueBunches;
  if (subPhotosEl) subPhotosEl.textContent = `${totalBunchesWithPhoto} tandan berfoto`;
  if (logsEl) logsEl.textContent = totalRawLogCount;
  if (subLatestEl && mergedTrees.length > 0) {
    subLatestEl.textContent = `Terbaru: ${mergedTrees[0].treeId}`;
  }
}

// ==================== PETA 2D BLOK KEBUN SAWIT ====================

function setup2DMapEvents() {
  const canvas = document.getElementById('palm-map-2d');
  if (!canvas) return;

  canvas.addEventListener('mousemove', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;

    let closest = null;
    let minDist = 16;
    for (const pt of plottedTrees) {
      const d = Math.hypot(pt.x - mx, pt.y - my);
      if (d < minDist) {
        minDist = d;
        closest = pt;
      }
    }

    const newHover = closest ? closest.tree.treeId : null;
    if (newHover !== hoveredTreeId) {
      hoveredTreeId = newHover;
      render2DMap();
    }
    if (!selectedTreeId) {
      update2DInfoBox(closest ? closest.tree : null);
    }
  });

  canvas.addEventListener('mouseleave', () => {
    hoveredTreeId = null;
    render2DMap();
    if (!selectedTreeId) {
      update2DInfoBox(null);
    }
  });

  canvas.addEventListener('click', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;

    let closest = null;
    let minDist = 20;
    for (const pt of plottedTrees) {
      const d = Math.hypot(pt.x - mx, pt.y - my);
      if (d < minDist) {
        minDist = d;
        closest = pt;
      }
    }

    selectedTreeId = closest ? closest.tree.treeId : null;
    render2DMap();
    update2DInfoBox(closest ? closest.tree : null);
  });
}

function update2DInfoBox(tree) {
  const box = document.getElementById('map-2d-info');
  if (!box) return;
  if (!tree) {
    box.classList.add('hidden');
    return;
  }

  const style = getRipenessStyle(tree.dominantCategory);
  const lat = Number(tree.latitude).toFixed(6);
  const lon = Number(tree.longitude).toFixed(6);
  const imgHtml = tree.coverImage
    ? `
      <div onclick="openTreeLogModal('${tree.treeId}', 'BUNCHES')" class="relative h-32 bg-slate-100 rounded-xl overflow-hidden mb-2.5 border border-slate-200 cursor-pointer group">
        <img src="${tree.coverImage}" alt="${tree.treeId}" class="w-full h-full object-cover group-hover:scale-105 transition duration-300">
        <span class="absolute bottom-2 right-2 px-2 py-0.5 rounded-md bg-slate-900/75 text-white text-[10px] font-medium">
          ${tree.photoCount} Foto Tandan
        </span>
      </div>
    `
    : '';

  box.innerHTML = `
    <div class="flex items-center justify-between gap-2 mb-2">
      <div class="min-w-0">
        <span class="font-bold text-slate-900 font-mono block truncate">${tree.treeId}</span>
        <span class="text-[10px] text-slate-500">${tree.rowCode ? `Baris ${tree.rowCode} • Pohon ${tree.palmCode}` : 'Titik Pohon Sawit'}</span>
      </div>
      <button onclick="reset2DSelection()" class="p-1 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition shrink-0" title="Tutup">
        <i data-lucide="x" class="w-3.5 h-3.5"></i>
      </button>
    </div>
    ${imgHtml}
    <div class="space-y-1.5 text-[11px]">
      <div class="flex items-center justify-between">
        <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border ${style.badge}">${style.label}</span>
        <span class="font-mono text-slate-600 font-semibold">${tree.bunches.length} Tandan • ${tree.logs.length} Log</span>
      </div>
      <div class="text-slate-600 font-mono text-[10px]">GPS: ${lat}, ${lon}</div>
      <button onclick="openTreeLogModal('${tree.treeId}', 'LOGS')" class="w-full mt-1 py-1.5 px-3 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs transition">
        Buka Riwayat Log &amp; Tandan (${tree.logs.length})
      </button>
    </div>
  `;
  box.classList.remove('hidden');
  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function reset2DSelection() {
  selectedTreeId = null;
  hoveredTreeId = null;
  update2DInfoBox(null);
  render2DMap();
}

function focusTreeOnMap(treeId) {
  const tree = mergedTrees.find(t => t.treeId === treeId);
  if (!tree) return;
  selectedTreeId = treeId;
  render2DMap();
  update2DInfoBox(tree);
  document.getElementById('palm-map-2d')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
}

function computeConvexHull(pts) {
  if (pts.length < 3) return pts;
  const sorted = [...pts].sort((a, b) => a.x === b.x ? a.y - b.y : a.x - b.x);
  const cross = (o, a, b) => (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);

  const lower = [];
  for (const p of sorted) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper = [];
  for (let i = sorted.length - 1; i >= 0; i--) {
    const p = sorted[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  upper.pop();
  lower.pop();
  return lower.concat(upper);
}

function render2DMap() {
  const canvas = document.getElementById('palm-map-2d');
  if (!canvas) return;

  const dpr = window.devicePixelRatio || 1;
  const width = canvas.clientWidth || 800;
  const height = canvas.clientHeight || 410;
  canvas.width = width * dpr;
  canvas.height = height * dpr;

  const ctx = canvas.getContext('2d');
  ctx.scale(dpr, dpr);

  ctx.fillStyle = '#f8fafc';
  ctx.fillRect(0, 0, width, height);

  // Grid halus
  ctx.strokeStyle = '#e2e8f0';
  ctx.lineWidth = 1;
  for (let x = 0; x < width; x += 40) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke();
  }
  for (let y = 0; y < height; y += 40) {
    ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke();
  }

  // Peta 2D selalu menampilkan seluruh pohon yang cocok dengan pencarian/filter kondisi agar gambaran kebun utuh
  let validTrees = getFilteredTrees(true).filter(t => Number.isFinite(t.latitude) && Number.isFinite(t.longitude));

  if (validTrees.length === 0) {
    plottedTrees = [];
    ctx.fillStyle = '#64748b';
    ctx.font = '13px "Plus Jakarta Sans", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Belum ada titik pohon untuk dipetakan.', width / 2, height / 2);
    return;
  }

  // Fokus ke klaster blok kebun utama (abaikan outlier daerah lain > 5 km jika ada)
  if (validTrees.length >= 4) {
    const sLats = [...validTrees].map(t => t.latitude).sort((a, b) => a - b);
    const sLons = [...validTrees].map(t => t.longitude).sort((a, b) => a - b);
    const medLat = sLats[Math.floor(sLats.length / 2)];
    const medLon = sLons[Math.floor(sLons.length / 2)];
    const cluster = validTrees.filter(t => Math.abs(t.latitude - medLat) < 0.05 && Math.abs(t.longitude - medLon) < 0.05);
    if (cluster.length > 0) validTrees = cluster;
  }

  const lats = validTrees.map(t => t.latitude);
  const lons = validTrees.map(t => t.longitude);
  const minLat = Math.min(...lats), maxLat = Math.max(...lats);
  const minLon = Math.min(...lons), maxLon = Math.max(...lons);

  const avgLatRad = ((minLat + maxLat) / 2) * (Math.PI / 180);
  const cosLat = Math.cos(avgLatRad) || 1;
  const spanLonMeters = Math.max((maxLon - minLon) * 111320 * cosLat, 12);
  const spanLatMeters = Math.max((maxLat - minLat) * 110540, 12);

  const pad = 56;
  const scale = Math.min((width - pad * 2) / spanLonMeters, (height - pad * 2) / spanLatMeters);
  const midLon = (minLon + maxLon) / 2;
  const midLat = (minLat + maxLat) / 2;

  plottedTrees = validTrees.map(tree => ({
    x: width / 2 + (tree.longitude - midLon) * 111320 * cosLat * scale,
    y: height / 2 - (tree.latitude - midLat) * 110540 * scale,
    tree
  }));

  // 1. Gambar poligon batas area blok kebun (Convex Hull)
  if (plottedTrees.length >= 3) {
    const hull = computeConvexHull(plottedTrees);
    if (hull.length >= 3) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(hull[0].x, hull[0].y);
      for (let i = 1; i < hull.length; i++) ctx.lineTo(hull[i].x, hull[i].y);
      ctx.closePath();
      ctx.fillStyle = 'rgba(16, 185, 129, 0.07)';
      ctx.fill();
      ctx.setLineDash([6, 4]);
      ctx.strokeStyle = 'rgba(5, 150, 105, 0.40)';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }
  }

  // 2. Gambar garis barisan pohon (R01, R02, ... R10) agar struktur kebun jelas
  const byRow = new Map();
  plottedTrees.forEach(pt => {
    const r = pt.tree.rowCode;
    if (!r) return;
    if (!byRow.has(r)) byRow.set(r, []);
    byRow.get(r).push(pt);
  });

  byRow.forEach((pts, rowCode) => {
    pts.sort((a, b) => (a.tree.palmCode || '').localeCompare(b.tree.palmCode || ''));
    if (pts.length >= 2) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(pts[0].x, pts[0].y);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
      ctx.strokeStyle = 'rgba(16, 185, 129, 0.22)';
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }
    // Label kode baris di ujung kiri baris
    const leftmost = [...pts].sort((a, b) => a.x - b.x)[0];
    if (leftmost) {
      ctx.font = '600 9px "JetBrains Mono", monospace';
      ctx.fillStyle = '#059669';
      ctx.textAlign = 'right';
      ctx.fillText(rowCode, leftmost.x - 14, leftmost.y + 3);
    }
  });

  // 3. Gambar setiap titik Pohon Sawit Terpadu
  const nowMs = Date.now();
  let hasActivePulse = false;

  plottedTrees.forEach(pt => {
    const t = pt.tree;
    const isSelected = t.treeId === selectedTreeId;
    const isHovered = t.treeId === hoveredTreeId;
    const style = getRipenessStyle(t.dominantCategory);
    const hasPhoto = t.photoCount > 0;
    const hasRipeBunch = (t.counts.MATANG || 0) > 0;
    const pulseUntil = recentlyRipeUntilByTree.get(t.treeId) || 0;
    const isPulsingRipe = pulseUntil > nowMs;

    if (isPulsingRipe) {
      hasActivePulse = true;
      // Gelombang radar hijau animasi saat data MATANG baru masuk dari Rafael
      const phase = ((nowMs % 1400) / 1400);
      const pulseRadius = 12 + phase * 26;
      const alpha = (1 - phase) * 0.75;
      ctx.save();
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, pulseRadius, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(5, 150, 105, ${alpha.toFixed(3)})`;
      ctx.lineWidth = 2.5;
      ctx.stroke();
      ctx.restore();
    } else if (pulseUntil > 0) {
      recentlyRipeUntilByTree.delete(t.treeId);
    }

    // Halo khusus untuk setiap pohon yang memiliki tandan MATANG (Siap Panen)
    if (hasRipeBunch) {
      ctx.save();
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, isSelected ? 21 : 16, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(16, 185, 129, 0.14)';
      ctx.fill();
      ctx.setLineDash([3, 3]);
      ctx.strokeStyle = '#059669';
      ctx.lineWidth = 1.4;
      ctx.stroke();
      ctx.restore();
    }

    // Ring kanopi pohon
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, isSelected ? 17 : (hasPhoto || hasRipeBunch ? 13 : 10), 0, Math.PI * 2);
    ctx.fillStyle = isSelected
      ? 'rgba(2, 132, 199, 0.16)'
      : (hasRipeBunch ? 'rgba(16, 185, 129, 0.22)' : (hasPhoto ? 'rgba(16, 185, 129, 0.14)' : 'rgba(148, 163, 184, 0.10)'));
    ctx.fill();
    ctx.strokeStyle = isSelected ? '#0284c7' : (hasRipeBunch || hasPhoto ? '#059669' : 'rgba(100, 116, 139, 0.28)');
    ctx.lineWidth = isSelected ? 2 : (hasRipeBunch || hasPhoto ? 1.6 : 1);
    ctx.stroke();

    // Titik inti pohon
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, isSelected || isHovered || isPulsingRipe ? 7.5 : (hasPhoto || hasRipeBunch ? 6 : 4.5), 0, Math.PI * 2);
    ctx.fillStyle = style.color;
    ctx.fill();
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1.75;
    ctx.stroke();

    // Badge jumlah tandan jika pohon punya > 1 tandan terdata
    if (t.bunches.length > 1) {
      ctx.beginPath();
      ctx.arc(pt.x + 9, pt.y - 9, 7, 0, Math.PI * 2);
      ctx.fillStyle = hasRipeBunch ? '#059669' : '#0f172a';
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.font = 'bold 8px "JetBrains Mono", monospace';
      ctx.textAlign = 'center';
      ctx.fillText(String(t.bunches.length), pt.x + 9, pt.y - 6.5);
    }

    // Tampilkan label pada Peta 2D untuk pohon yang baru update MATANG, memiliki buah MATANG, atau sedang dipilih
    if (isPulsingRipe || hasRipeBunch || isSelected || isHovered) {
      const shortCode = t.rowCode && t.palmCode ? `${t.rowCode}-${t.palmCode}` : t.treeId.slice(-10);
      const tagText = isPulsingRipe
        ? `★ MATANG BARU (${shortCode})`
        : (hasRipeBunch ? `${shortCode} • MATANG (${t.counts.MATANG})` : shortCode);

      ctx.font = '600 9.5px "JetBrains Mono", monospace';
      const tw = ctx.measureText(tagText).width + 10;
      const bx = pt.x - tw / 2;
      const by = pt.y - 29;

      ctx.fillStyle = isPulsingRipe ? '#059669' : (hasRipeBunch ? 'rgba(236, 253, 245, 0.96)' : 'rgba(255, 255, 255, 0.94)');
      ctx.strokeStyle = hasRipeBunch || isPulsingRipe ? '#059669' : '#94a3b8';
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect ? ctx.roundRect(bx, by, tw, 15, 4) : ctx.rect(bx, by, tw, 15);
      ctx.fill();
      ctx.stroke();

      ctx.fillStyle = isPulsingRipe ? '#ffffff' : (hasRipeBunch ? '#065f46' : '#0f172a');
      ctx.textAlign = 'center';
      ctx.fillText(tagText, pt.x, by + 10.5);
    }
  });

  if (hasActivePulse) {
    scheduleMapPulseAnimation();
  }

  // Kompas & informasi area kebun
  ctx.fillStyle = 'rgba(255, 255, 255, 0.94)';
  ctx.fillRect(12, 12, 195, 44);
  ctx.strokeStyle = '#cbd5e1';
  ctx.lineWidth = 1;
  ctx.strokeRect(12, 12, 195, 44);

  ctx.fillStyle = '#059669';
  ctx.font = 'bold 11px "Plus Jakarta Sans", sans-serif';
  ctx.textAlign = 'left';
  ctx.fillText(`N ↑  ${plottedTrees.length} Pohon Terpetakan`, 20, 29);
  ctx.fillStyle = '#64748b';
  ctx.font = '10px "JetBrains Mono", monospace';
  ctx.fillText(`Luas Blok: ~${Math.round(spanLonMeters)}m × ${Math.round(spanLatMeters)}m`, 20, 45);
}

// ==================== GRID KARTU POHON TERPADU ====================

function renderFeed() {
  const container = document.getElementById('tree-cards-grid');
  if (!container) return;

  render2DMap();
  const filtered = getFilteredTrees(false);

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="col-span-full bg-white border border-dashed border-slate-300 rounded-2xl p-10 text-center text-slate-500 text-xs space-y-1">
        <p class="text-sm font-semibold text-slate-700">Tidak ada pohon yang cocok dengan filter</p>
        <p>Coba ubah filter kondisi atau kata kunci pencarian.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map((tree) => {
    const style = getRipenessStyle(tree.dominantCategory);
    const lat = Number.isFinite(tree.latitude) ? tree.latitude.toFixed(6) : '-';
    const lon = Number.isFinite(tree.longitude) ? tree.longitude.toFixed(6) : '-';
    const subTitle = tree.rowCode && tree.palmCode
      ? `Baris ${tree.rowCode} &bull; Pohon ${tree.palmCode}`
      : 'Unit Pohon Sawit';

    // Ringkasan pil jumlah tandan per kematangan di pohon ini
    const summaryPills = [];
    if (tree.counts.MATANG > 0) summaryPills.push(`<span class="px-2 py-0.5 rounded-md bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold">${tree.counts.MATANG} Matang</span>`);
    if (tree.counts.OVERRIPE > 0) summaryPills.push(`<span class="px-2 py-0.5 rounded-md bg-rose-50 text-rose-700 border border-rose-200 text-[10px] font-semibold">${tree.counts.OVERRIPE} Terlalu Matang</span>`);
    if (tree.counts.MENGKAL > 0) summaryPills.push(`<span class="px-2 py-0.5 rounded-md bg-amber-50 text-amber-700 border border-amber-200 text-[10px] font-semibold">${tree.counts.MENGKAL} Mengkal</span>`);
    if (tree.counts.MENTAH > 0) summaryPills.push(`<span class="px-2 py-0.5 rounded-md bg-sky-50 text-sky-700 border border-sky-200 text-[10px] font-semibold">${tree.counts.MENTAH} Belum Matang</span>`);
    if (summaryPills.length === 0) summaryPills.push(`<span class="px-2 py-0.5 rounded-md bg-slate-100 text-slate-600 border border-slate-200 text-[10px] font-medium">${tree.bunches.length} Titik Telemetri</span>`);

    const latestLog = tree.logs[0] || {};
    const coverHtml = tree.coverImage
      ? `
        <div onclick="openTreeLogModal('${tree.treeId}', 'BUNCHES')" class="relative h-44 bg-slate-100 overflow-hidden cursor-pointer group border-b border-slate-100">
          <img src="${tree.coverImage}" alt="${tree.treeId}" loading="lazy" class="w-full h-full object-cover group-hover:scale-105 transition duration-300">
          <div class="absolute inset-0 bg-gradient-to-t from-slate-900/65 via-transparent to-transparent"></div>
          <span class="absolute top-2.5 right-2.5 px-2.5 py-0.5 rounded-full text-[10px] font-bold border shadow-xs backdrop-blur-xs ${style.badge}">
            ${style.label}
          </span>
          <div class="absolute bottom-2.5 left-3 right-3 flex items-center justify-between gap-2 text-white">
            <span class="text-xs font-bold font-mono truncate">${tree.treeId}</span>
            <span class="px-2 py-0.5 rounded-md bg-slate-900/75 text-[10px] font-medium shrink-0">
              ${tree.photoCount} Foto &bull; ${tree.logs.length} Log
            </span>
          </div>
        </div>
      `
      : `
        <div onclick="openTreeLogModal('${tree.treeId}', 'LOGS')" class="relative h-28 bg-gradient-to-br from-slate-50 to-emerald-50/40 border-b border-slate-100 p-3.5 flex flex-col justify-between cursor-pointer hover:to-emerald-50/80 transition">
          <div class="flex items-center justify-between gap-2">
            <span class="px-2 py-0.5 rounded-md bg-white border border-slate-200 text-slate-700 font-mono text-[10px] font-semibold">
              ${tree.logs.length} Log Riwayat
            </span>
            <span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${style.badge}">
              ${style.label}
            </span>
          </div>
          <div>
            <p class="text-sm font-bold text-slate-900 font-mono truncate">${tree.treeId}</p>
            <p class="text-[11px] text-slate-500">${subTitle}</p>
          </div>
        </div>
      `;

    return `
      <article class="bg-white border border-slate-200/90 hover:border-emerald-400 hover:shadow-md rounded-2xl overflow-hidden transition shadow-xs flex flex-col">
        ${coverHtml}

        <div class="p-4 space-y-3 flex-1 flex flex-col justify-between">
          <div class="space-y-2.5">
            ${tree.coverImage ? `<p class="text-[11px] font-semibold text-slate-500">${subTitle} &bull; ${tree.bunches.length} Tandan Terdata</p>` : ''}

            <div class="flex flex-wrap gap-1.5">
              ${summaryPills.join('')}
            </div>

            <div class="bg-slate-50 rounded-xl p-2.5 border border-slate-200/80 space-y-1">
              <div class="flex items-center justify-between text-[10px] text-slate-500">
                <span class="font-semibold uppercase tracking-wide">Log Update Terakhir</span>
                <span class="font-mono">${latestLog.scanned_at || '-'}</span>
              </div>
              <p class="text-[11px] text-slate-800 font-medium truncate">
                <span class="font-mono font-semibold text-emerald-700">${latestLog.local_id || '-'}</span>
                &bull; ${latestLog.changeNote || 'Terdata di pohon'}
              </p>
            </div>

            <div class="flex items-center justify-between text-[11px] font-mono text-slate-600 px-1">
              <span class="font-sans text-[10px] text-slate-400">Koordinat Pohon</span>
              <span>${lat}, ${lon}</span>
            </div>
          </div>

          <div class="flex items-center justify-between gap-2 pt-2 border-t border-slate-100">
            <button onclick="focusTreeOnMap('${tree.treeId}')" class="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold transition text-[11px]">
              Lihat di Peta
            </button>
            <button onclick="openTreeLogModal('${tree.treeId}', 'LOGS')" class="flex-1 py-1.5 px-3 rounded-xl bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200/80 font-semibold transition text-[11px] text-center">
              Riwayat Log &amp; Tandan (${tree.logs.length})
            </button>
          </div>
        </div>
      </article>
    `;
  }).join('');

  if (typeof lucide !== 'undefined') lucide.createIcons();
}

// ==================== MODAL DETAIL POHON & TIMELINE LOG ====================

function openTreeLogModal(treeId, defaultTab = 'LOGS') {
  const tree = mergedTrees.find(t => t.treeId === treeId);
  if (!tree) return;

  activeModalTreeId = treeId;
  activeModalTab = defaultTab;

  const modal = document.getElementById('tree-log-modal');
  if (modal) modal.classList.remove('hidden');

  switchTreeModalTab(defaultTab);
}

function closeTreeLogModal() {
  activeModalTreeId = null;
  const modal = document.getElementById('tree-log-modal');
  if (modal) modal.classList.add('hidden');
}

function switchTreeModalTab(tab) {
  activeModalTab = tab;
  const btnLogs = document.getElementById('tab-btn-logs');
  const btnBunches = document.getElementById('tab-btn-bunches');
  if (btnLogs && btnBunches) {
    if (tab === 'LOGS') {
      btnLogs.className = 'pb-2.5 border-b-2 border-emerald-600 text-emerald-700 transition';
      btnBunches.className = 'pb-2.5 border-b-2 border-transparent text-slate-500 hover:text-slate-800 transition';
    } else {
      btnBunches.className = 'pb-2.5 border-b-2 border-emerald-600 text-emerald-700 transition';
      btnLogs.className = 'pb-2.5 border-b-2 border-transparent text-slate-500 hover:text-slate-800 transition';
    }
  }
  renderTreeModalContent();
}

function renderTreeModalContent() {
  const tree = mergedTrees.find(t => t.treeId === activeModalTreeId);
  if (!tree) return;

  const style = getRipenessStyle(tree.dominantCategory);
  const idEl = document.getElementById('tmodal-tree-id');
  const badgeEl = document.getElementById('tmodal-badge');
  const subEl = document.getElementById('tmodal-sub');
  const logCountEl = document.getElementById('tmodal-log-count');
  const bunchCountEl = document.getElementById('tmodal-bunch-count');
  const bodyEl = document.getElementById('tmodal-body');

  if (idEl) idEl.textContent = tree.treeId;
  if (badgeEl) {
    badgeEl.textContent = style.label;
    badgeEl.className = `px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${style.badge}`;
  }
  if (subEl) {
    const rp = tree.rowCode && tree.palmCode ? `Baris ${tree.rowCode} • Pohon ${tree.palmCode} • ` : '';
    subEl.textContent = `${rp}GPS: ${Number(tree.latitude).toFixed(6)}, ${Number(tree.longitude).toFixed(6)} • Update Terakhir: ${tree.latestAt}`;
  }
  if (logCountEl) logCountEl.textContent = tree.logs.length;
  if (bunchCountEl) bunchCountEl.textContent = tree.bunches.length;
  if (!bodyEl) return;

  if (activeModalTab === 'LOGS') {
    bodyEl.innerHTML = `
      <div class="relative pl-5 border-l-2 border-emerald-200 space-y-3">
        ${tree.logs.map((log, i) => {
          const lStyle = getRipenessStyle(log.ripenessCategory);
          const thumb = log.image_url
            ? `<img onclick="openRawImageModal('${log.bio_uid}', '${log.local_id || '-'}', '${log.canopy_position || tree.treeId}', '${log.ripeness || '-'}', '${log.status || '-'}', '${log.latitude}', '${log.longitude}', '${log.image_url}')" src="${log.image_url}" alt="${log.local_id}" class="w-16 h-16 rounded-xl object-cover border border-slate-200 cursor-pointer hover:opacity-90 shrink-0">`
            : '';
          return `
            <div class="relative bg-white border border-slate-200 rounded-xl p-3.5 shadow-2xs flex items-start justify-between gap-3">
              <span class="absolute -left-[27px] top-4 w-3 h-3 rounded-full ${i === 0 ? 'bg-emerald-600 ring-4 ring-emerald-100' : 'bg-slate-300'}"></span>
              <div class="space-y-1 min-w-0 flex-1">
                <div class="flex flex-wrap items-center gap-2">
                  <span class="font-mono text-xs font-bold text-slate-900">${log.local_id || '-'}</span>
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border ${lStyle.badge}">${log.ripeness || '-'}</span>
                  <span class="text-[10px] font-mono text-slate-500">Kanopi: ${log.sector || '-'}</span>
                  <span class="text-[10px] font-mono text-slate-400 ml-auto">${log.scanned_at || '-'}</span>
                </div>
                <p class="text-xs text-emerald-800 font-medium">${log.changeNote || 'Pembaruan data tandan'}</p>
                <p class="text-[10px] font-mono text-slate-500 break-all">Bio-UID: ${log.bio_uid} &bull; Status: ${log.status || 'TERDATA_DI_POHON'}</p>
              </div>
              ${thumb}
            </div>
          `;
        }).join('')}
      </div>
    `;
  } else {
    bodyEl.innerHTML = `
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        ${tree.bunches.map((b) => {
          const bStyle = getRipenessStyle(b.ripenessCategory);
          const photo = b.image_url
            ? `
              <div onclick="openRawImageModal('${b.bio_uid}', '${b.local_id || '-'}', '${b.canopy_position || tree.treeId}', '${b.ripeness || '-'}', '${b.status || '-'}', '${b.latitude}', '${b.longitude}', '${b.image_url}')" class="relative h-36 bg-slate-100 overflow-hidden cursor-pointer group border-b border-slate-100">
                <img src="${b.image_url}" alt="${b.local_id}" class="w-full h-full object-cover group-hover:scale-105 transition duration-300">
                <span class="absolute bottom-2 right-2 px-2 py-0.5 rounded-md bg-slate-900/75 text-white text-[10px]">Perbesar</span>
              </div>
            `
            : '';
          return `
            <div class="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-2xs flex flex-col">
              ${photo}
              <div class="p-3.5 space-y-2 text-xs">
                <div class="flex items-center justify-between gap-2">
                  <span class="font-mono font-bold text-slate-900">${b.local_id || '-'}</span>
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold border ${bStyle.badge}">${b.ripeness || '-'}</span>
                </div>
                <div class="text-[11px] text-slate-600 flex items-center justify-between">
                  <span>Sektor Kanopi: <strong class="font-mono">${b.sector || '-'}</strong></span>
                  <span class="text-[10px] font-mono text-slate-500">${b.updateCount}x tercatat</span>
                </div>
                <div class="bg-slate-50 p-2 rounded-lg border border-slate-200/70 space-y-0.5">
                  <div class="flex items-center justify-between text-[10px] text-slate-500">
                    <span>Bio-UID</span>
                    <button onclick="copyBioUid('${b.bio_uid}', this)" class="text-emerald-700 font-semibold">Salin</button>
                  </div>
                  <p class="font-mono text-[10px] text-slate-800 break-all">${b.bio_uid}</p>
                </div>
                <div class="flex items-center justify-between gap-2 pt-1">
                  <span class="text-[10px] font-semibold ${b.status === 'TERVERIFIKASI_PABRIK' ? 'text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-md' : 'text-slate-500'}">${b.status || 'TERDATA_DI_POHON'}</span>
                  ${b.image_url ? `<button onclick="scanSavedBunchInMill('${b.bio_uid}')" class="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-[11px] transition">Scan Ulang di Pabrik</button>` : ''}
                </div>
              </div>
            </div>
          `;
        }).join('')}
      </div>
    `;
  }

  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function copyBioUid(uid, btn) {
  if (!navigator.clipboard) return;
  navigator.clipboard.writeText(uid).then(() => {
    const prev = btn.textContent;
    btn.textContent = 'Tersalin!';
    setTimeout(() => { btn.textContent = prev; }, 1200);
  });
}

function openRawImageModal(bioUid, localId, canopy, ripeness, status, lat, lon, imageUrl) {
  if (!imageUrl) return;
  const modal = document.getElementById('image-modal');
  const img = document.getElementById('modal-img');
  const localIdEl = document.getElementById('modal-local-id');
  const canopyEl = document.getElementById('modal-canopy');
  const metaEl = document.getElementById('modal-meta');
  if (!modal || !img || !metaEl) return;

  img.src = imageUrl;
  if (localIdEl) localIdEl.textContent = localId;
  if (canopyEl) canopyEl.textContent = canopy;

  const fLat = Number.isFinite(Number(lat)) ? Number(lat).toFixed(6) : '-';
  const fLon = Number.isFinite(Number(lon)) ? Number(lon).toFixed(6) : '-';

  metaEl.innerHTML = `
    <div class="flex flex-wrap items-center justify-between gap-2">
      <span class="text-slate-500">Bio-UID: <span class="font-mono text-slate-800 font-medium break-all">${bioUid}</span></span>
      <span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">${ripeness}</span>
    </div>
    <div class="flex flex-wrap items-center justify-between gap-2 text-slate-600 pt-1 border-t border-slate-100">
      <span class="font-mono">GPS: ${fLat}, ${fLon}</span>
      <span>Status: <strong class="text-emerald-700">${status}</strong></span>
    </div>
  `;

  modal.classList.remove('hidden');
  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function closeImageModal() {
  const modal = document.getElementById('image-modal');
  if (modal) modal.classList.add('hidden');
}

// ==================== NOTIFIKASI REAL-TIME TANDAN MATANG & ANIMASI PETA 2D ====================

function makeLogSignature(item) {
  return `${item.bio_uid || ''}|${item.local_id || ''}|${item.ripeness || ''}|${item.status || ''}|${item.scanned_at || ''}`;
}

function checkIncomingRipeUpdates(combinedLogs) {
  // Urutkan dari lama ke baru agar transisi status terbaca urut
  const asc = [...combinedLogs].sort((a, b) => (a.scanned_at || '').localeCompare(b.scanned_at || ''));
  const alerts = [];

  if (!hasBaselineLoaded) {
    asc.forEach((item) => {
      knownLogSignatures.add(makeLogSignature(item));
      const bKey = item.bio_uid || item.local_id;
      if (bKey) knownRipenessByBunch.set(bKey, normalizeRipenessCategory(item.ripeness));
    });
    hasBaselineLoaded = true;
    return alerts;
  }

  asc.forEach((item) => {
    const sig = makeLogSignature(item);
    if (knownLogSignatures.has(sig)) return;
    knownLogSignatures.add(sig);

    const cat = normalizeRipenessCategory(item.ripeness);
    const bKey = item.bio_uid || item.local_id || sig;
    const prevCat = knownRipenessByBunch.get(bKey);
    knownRipenessByBunch.set(bKey, cat);

    // Abaikan update yang hanya mengubah status ke TERVERIFIKASI_PABRIK tanpa upload baru dari lapangan
    if (item.status === 'TERVERIFIKASI_PABRIK') return;

    if (cat === 'MATANG') {
      const { baseTreeId } = parseTreeIdentity(item);
      const isTransition = prevCat && prevCat !== 'MATANG';
      const msg = isTransition
        ? `Update kematangan ${prevCat} → MATANG (Siap Panen)`
        : `Upload data tandan MATANG baru terdeteksi di kebun`;
      alerts.push({
        id: 'notif_' + Date.now() + '_' + Math.random().toString(36).slice(2, 6),
        treeId: baseTreeId,
        localId: item.local_id || '-',
        bioUid: item.bio_uid || '-',
        imageUrl: item.image_url || null,
        message: msg,
        time: item.scanned_at || new Date().toLocaleTimeString('id-ID'),
        unread: true
      });
    }
  });

  return alerts;
}

function playRipeNotificationSound() {
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const playTone = (freq, start, dur) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, ctx.currentTime + start);
      gain.gain.setValueAtTime(0.08, ctx.currentTime + start);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + start + dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + start);
      osc.stop(ctx.currentTime + start + dur);
    };
    playTone(587.33, 0, 0.14);    // D5
    playTone(880.00, 0.15, 0.24); // A5
  } catch (e) {}
}

function scheduleMapPulseAnimation() {
  if (pulseAnimFrameId) return;
  pulseAnimFrameId = setTimeout(() => {
    pulseAnimFrameId = null;
    if (activeMainTab === 'PLANTATION' && recentlyRipeUntilByTree.size > 0) {
      render2DMap();
    }
  }, 55);
}

function handleNewRipeAlerts(alerts) {
  playRipeNotificationSound();

  alerts.forEach((al) => {
    ripeNotifications.unshift(al);
    unreadRipeCount += 1;
    recentlyRipeUntilByTree.set(al.treeId, Date.now() + 25000);
    showRipeToast(al);
  });

  if (ripeNotifications.length > 40) {
    ripeNotifications = ripeNotifications.slice(0, 40);
  }

  updateUnreadNotifBadge();
  renderNotifDropdownList();

  // Tampilkan & sorot otomatis pohon yang baru matang di Peta 2D
  const latestAlert = alerts[alerts.length - 1];
  if (latestAlert && activeMainTab === 'PLANTATION' && !activeModalTreeId) {
    const targetTree = mergedTrees.find(t => t.treeId === latestAlert.treeId);
    if (targetTree) {
      selectedTreeId = targetTree.treeId;
      render2DMap();
      update2DInfoBox(targetTree);
    }
  } else {
    render2DMap();
  }

  if ('Notification' in window && Notification.permission === 'granted' && latestAlert) {
    try {
      new Notification(`Tandan Matang — ${latestAlert.treeId}`, {
        body: `${latestAlert.localId}: ${latestAlert.message}`
      });
    } catch (e) {}
  }
}

function showRipeToast(al) {
  const container = document.getElementById('ripe-toast-container');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = 'pointer-events-auto bg-white border-l-4 border-l-emerald-600 border border-slate-200 rounded-2xl p-3.5 shadow-xl flex items-start gap-3 transition-all duration-300';
  const thumb = al.imageUrl
    ? `<img src="${al.imageUrl}" alt="${al.localId}" class="w-12 h-12 rounded-xl object-cover border border-slate-200 shrink-0">`
    : `<div class="w-10 h-10 rounded-xl bg-emerald-100 text-emerald-700 flex items-center justify-center font-bold text-sm shrink-0">★</div>`;

  toast.innerHTML = `
    ${thumb}
    <div class="min-w-0 flex-1 space-y-1">
      <div class="flex items-center justify-between gap-2">
        <span class="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-bold">SIAP PANEN (MATANG)</span>
        <button onclick="this.closest('div.pointer-events-auto').remove()" class="text-slate-400 hover:text-slate-700 text-sm leading-none">&times;</button>
      </div>
      <p class="text-xs font-bold text-slate-900 font-mono truncate">${al.treeId} &bull; ${al.localId}</p>
      <p class="text-[11px] text-slate-600 leading-snug">${al.message}</p>
      <div class="pt-1 flex items-center justify-between">
        <span class="text-[10px] font-mono text-slate-400">${al.time}</span>
        <button onclick="jumpToRipeTreeOnMap('${al.treeId}'); this.closest('div.pointer-events-auto').remove();" class="text-[11px] font-semibold text-emerald-700 hover:underline">
          Lihat di Peta 2D &rarr;
        </button>
      </div>
    </div>
  `;

  container.prepend(toast);
  setTimeout(() => {
    if (toast.parentElement) toast.remove();
  }, 10000);
}

function jumpToRipeTreeOnMap(treeId) {
  document.getElementById('notif-dropdown')?.classList.add('hidden');
  if (activeMainTab !== 'PLANTATION') {
    switchMainTab('PLANTATION');
  }
  recentlyRipeUntilByTree.set(treeId, Date.now() + 20000);
  focusTreeOnMap(treeId);
}

function toggleNotifDropdown() {
  const dd = document.getElementById('notif-dropdown');
  if (!dd) return;
  const willOpen = dd.classList.contains('hidden');
  dd.classList.toggle('hidden');
  if (willOpen) {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission().catch(() => {});
    }
    clearUnreadNotifs();
    renderNotifDropdownList();
  }
}

function clearUnreadNotifs() {
  unreadRipeCount = 0;
  ripeNotifications.forEach(n => { n.unread = false; });
  updateUnreadNotifBadge();
}

function updateUnreadNotifBadge() {
  const badge = document.getElementById('notif-unread-badge');
  if (!badge) return;
  const ripeTreeCount = mergedTrees.filter(t => (t.counts.MATANG || 0) > 0).length;
  const countToShow = unreadRipeCount > 0 ? unreadRipeCount : ripeTreeCount;

  if (countToShow > 0) {
    badge.textContent = countToShow;
    badge.className = `absolute -top-1.5 -right-1.5 min-w-[18px] h-[18px] px-1 rounded-full text-white text-[10px] font-bold font-mono flex items-center justify-center shadow-xs ${unreadRipeCount > 0 ? 'bg-rose-500 animate-bounce' : 'bg-emerald-600'}`;
  } else {
    badge.classList.add('hidden');
  }
}

function renderNotifDropdownList() {
  updateUnreadNotifBadge();
  const body = document.getElementById('notif-list-body');
  if (!body) return;

  const ripeTrees = mergedTrees.filter(t => (t.counts.MATANG || 0) > 0);

  if (ripeNotifications.length === 0 && ripeTrees.length === 0) {
    body.innerHTML = `<div class="p-6 text-center text-xs text-slate-400">Belum ada tandan matang terdeteksi.</div>`;
    return;
  }

  let html = '';

  if (ripeNotifications.length > 0) {
    html += ripeNotifications.map(n => `
      <div onclick="jumpToRipeTreeOnMap('${n.treeId}')" class="p-3 hover:bg-emerald-50/60 cursor-pointer transition flex items-start gap-2.5">
        <span class="w-2 h-2 rounded-full bg-emerald-500 mt-1.5 shrink-0"></span>
        <div class="min-w-0 flex-1">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-bold text-slate-900 font-mono truncate">${n.treeId} (${n.localId})</span>
            <span class="text-[10px] font-mono text-slate-400 shrink-0">${n.time.slice(-8)}</span>
          </div>
          <p class="text-[11px] text-emerald-700 font-medium">${n.message}</p>
        </div>
      </div>
    `).join('');
  }

  if (ripeTrees.length > 0) {
    html += `<div class="px-3 py-1.5 bg-slate-50 text-[10px] font-bold uppercase tracking-wider text-slate-500">Pohon Matang Saat Ini di Peta 2D (${ripeTrees.length})</div>`;
    html += ripeTrees.map(t => `
      <div onclick="jumpToRipeTreeOnMap('${t.treeId}')" class="p-3 hover:bg-emerald-50/50 cursor-pointer transition flex items-center justify-between gap-2">
        <div class="min-w-0">
          <p class="text-xs font-bold text-slate-800 font-mono truncate">${t.treeId}</p>
          <p class="text-[11px] text-slate-500">${t.counts.MATANG} tandan matang &bull; Update ${t.latestAt}</p>
        </div>
        <span class="px-2 py-0.5 rounded-lg bg-emerald-50 text-emerald-700 border border-emerald-200 text-[10px] font-semibold shrink-0">
          Sorot Peta
        </span>
      </div>
    `).join('');
  }

  body.innerHTML = html;
}

// =========================================================================
// TAB 2: MODUL SCAN VERIFIKASI PABRIK & PENCATATAN (OPENCV ROOTSIFT + RANSAC)
// =========================================================================

let millWebcamStream = null;
let millAutoProbeTimer = null;
let millIsScanning = false;
let millSessionId = 'mill_' + Math.random().toString(36).slice(2, 9);
let demoCapturedSides = []; // [{ sisi, image_base64, preview_uri, keypoints }]

function switchMainTab(tab) {
  activeMainTab = tab;
  const viewPlant = document.getElementById('view-plantation');
  const viewMill = document.getElementById('view-mill-scan');
  const btnPlant = document.getElementById('nav-tab-plantation');
  const btnMill = document.getElementById('nav-tab-mill');

  if (tab === 'PLANTATION') {
    viewPlant?.classList.remove('hidden');
    viewMill?.classList.add('hidden');
    if (btnPlant) btnPlant.className = 'flex-1 sm:flex-initial px-3.5 py-1.5 rounded-lg bg-white text-emerald-700 shadow-xs flex items-center justify-center gap-1.5 transition';
    if (btnMill) btnMill.className = 'flex-1 sm:flex-initial px-3.5 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 flex items-center justify-center gap-1.5 transition';
    setTimeout(render2DMap, 30);
  } else {
    viewMill?.classList.remove('hidden');
    viewPlant?.classList.add('hidden');
    if (btnMill) btnMill.className = 'flex-1 sm:flex-initial px-3.5 py-1.5 rounded-lg bg-white text-emerald-700 shadow-xs flex items-center justify-center gap-1.5 transition';
    if (btnPlant) btnPlant.className = 'flex-1 sm:flex-initial px-3.5 py-1.5 rounded-lg text-slate-600 hover:text-slate-900 flex items-center justify-center gap-1.5 transition';
    populateDemoRegisterTrees();
    refreshMillState();
  }
  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function populateDemoRegisterTrees() {
  const sel = document.getElementById('reg-tree-select');
  if (!sel) return;
  const prev = sel.value;
  if (mergedTrees.length === 0) {
    sel.innerHTML = `<option value="KMP-TPG-001-R10-P01">KMP-TPG-001-R10-P01</option>`;
    return;
  }
  sel.innerHTML = mergedTrees.map(t => `<option value="${t.treeId}">${t.treeId}</option>`).join('');
  if (prev && mergedTrees.some(t => t.treeId === prev)) {
    sel.value = prev;
  }
}

async function refreshMillState() {
  try {
    const [samplesRes, histRes] = await Promise.all([
      fetch('/api/mill/samples').then(r => r.json()).catch(() => ({ samples: [] })),
      fetch('/api/mill/history').then(r => r.json()).catch(() => ({ scans: [], summary: {} }))
    ]);

    const samples = samplesRes.samples || [];
    const sel = document.getElementById('mill-sample-select');
    if (sel) {
      const currentVal = sel.value;
      if (samples.length === 0) {
        sel.innerHTML = `<option value="">Belum ada tandan berfoto di database</option>`;
      } else {
        sel.innerHTML = samples.map(s => `<option value="${s.bio_uid}">${s.label}</option>`).join('');
        if (currentVal && samples.some(s => s.bio_uid === currentVal)) {
          sel.value = currentVal;
        }
      }
    }

    const candEl = document.getElementById('mstat-candidates');
    if (candEl) candEl.textContent = `${samples.length} acuan tandan berfoto`;

    const summary = histRes.summary || {};
    const scans = histRes.scans || [];

    const totEl = document.getElementById('mstat-total');
    const verEl = document.getElementById('mstat-verified');
    const manEl = document.getElementById('mstat-manual');
    const rejEl = document.getElementById('mstat-rejected');
    const navBadge = document.getElementById('nav-mill-badge');

    if (totEl) totEl.textContent = summary.total || 0;
    if (verEl) verEl.textContent = summary.verified || 0;
    if (manEl) manEl.textContent = summary.manual || 0;
    if (rejEl) rejEl.textContent = summary.rejected || 0;
    if (navBadge) navBadge.textContent = summary.verified || 0;

    renderMillHistoryTable(scans);
  } catch (err) {
    console.warn('[MillScan] Gagal memuat status scan pabrik:', err);
  }
}

async function toggleMillWebcam() {
  const video = document.getElementById('mill-webcam-video');
  const placeholder = document.getElementById('mill-webcam-placeholder');
  const reticle = document.getElementById('mill-reticle');
  const hintBox = document.getElementById('mill-webcam-hint');
  const btnLabel = document.getElementById('btn-webcam-label');
  const btnScan = document.getElementById('btn-scan-webcam');

  if (millWebcamStream) {
    stopMillWebcam();
    return;
  }

  try {
    millWebcamStream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'environment' },
      audio: false
    });
    if (video) {
      video.srcObject = millWebcamStream;
      video.classList.remove('hidden');
    }
    placeholder?.classList.add('hidden');
    reticle?.classList.remove('hidden');
    hintBox?.classList.remove('hidden');
    if (btnLabel) btnLabel.textContent = 'Matikan Webcam';
    if (btnScan) btnScan.disabled = false;

    if (millAutoProbeTimer) clearInterval(millAutoProbeTimer);
    millAutoProbeTimer = setInterval(probeMillWebcamLoop, 850);
  } catch (err) {
    alert('Tidak dapat mengakses webcam: pastikan dibuka melalui localhost/127.0.0.1 dan izin kamera diberikan.\nDetail: ' + err.message);
  }
}

function stopMillWebcam() {
  if (millAutoProbeTimer) {
    clearInterval(millAutoProbeTimer);
    millAutoProbeTimer = null;
  }
  if (millWebcamStream) {
    millWebcamStream.getTracks().forEach(tr => tr.stop());
    millWebcamStream = null;
  }
  const video = document.getElementById('mill-webcam-video');
  if (video) {
    video.srcObject = null;
    video.classList.add('hidden');
  }
  document.getElementById('mill-webcam-placeholder')?.classList.remove('hidden');
  document.getElementById('mill-reticle')?.classList.add('hidden');
  document.getElementById('mill-webcam-hint')?.classList.add('hidden');
  const btnLabel = document.getElementById('btn-webcam-label');
  const btnScan = document.getElementById('btn-scan-webcam');
  if (btnLabel) btnLabel.textContent = 'Nyalakan Webcam';
  if (btnScan) btnScan.disabled = true;
}

function grabWebcamFrameDataUri(quality = 0.88) {
  const video = document.getElementById('mill-webcam-video');
  const canvas = document.getElementById('mill-capture-canvas');
  if (!video || !canvas || !millWebcamStream || video.videoWidth === 0) return null;
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  const ctx = canvas.getContext('2d');
  ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL('image/jpeg', quality);
}

async function probeMillWebcamLoop() {
  if (!millWebcamStream || millIsScanning) return;
  const frameUri = grabWebcamFrameDataUri(0.75);
  if (!frameUri) return;

  try {
    const res = await fetch('/api/mill/webcam-probe', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: millSessionId, frame_base64: frameUri })
    });
    const status = await res.json();
    const hintText = document.getElementById('mill-hint-text');
    const sharpBadge = document.getElementById('mill-sharpness-badge');
    if (hintText && status.hint) hintText.textContent = status.hint;
    if (sharpBadge && status.sharpness !== undefined) sharpBadge.textContent = `Sharp: ${status.sharpness}`;

    const autoScanOn = document.getElementById('mill-autoscan-toggle')?.checked;
    if (autoScanOn && status.ready_to_capture && !millIsScanning) {
      await captureAndScanWebcam();
    }
  } catch (e) {}
}

async function captureAndScanWebcam() {
  if (!millWebcamStream || millIsScanning) return;
  const frames = [];
  for (let i = 0; i < 3; i++) {
    const f = grabWebcamFrameDataUri(0.90);
    if (f) frames.push(f);
    await new Promise(r => setTimeout(r, 90));
  }
  if (frames.length === 0) return;
  await executeMillScanRequest({ frames_base64: frames });
}

function handleMillFileUpload(event) {
  const file = event.target?.files?.[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = async () => {
    await executeMillScanRequest({ image_base64: reader.result });
    event.target.value = '';
  };
  reader.readAsDataURL(file);
}

async function runSampleQuickScan(isNegative) {
  if (isNegative) {
    await executeMillScanRequest({ negative_test: true });
    return;
  }
  const uid = document.getElementById('mill-sample-select')?.value;
  if (!uid) {
    alert('Pilih salah satu tandan terdaftar terlebih dahulu.');
    return;
  }
  await executeMillScanRequest({ sample_bio_uid: uid });
}

async function executeMillScanRequest(payload) {
  if (millIsScanning) return;
  millIsScanning = true;

  const pill = document.getElementById('mill-scan-status-pill');
  const box = document.getElementById('mill-result-container');
  if (pill) {
    pill.textContent = 'MEMINDAI SIFT...';
    pill.className = 'px-2.5 py-1 rounded-full text-[10px] font-bold bg-sky-50 text-sky-700 border border-sky-200 animate-pulse';
  }
  if (box) {
    box.innerHTML = `
      <div class="py-12 text-center space-y-2 text-xs text-slate-500">
        <div class="w-10 h-10 rounded-full border-2 border-emerald-600 border-t-transparent animate-spin mx-auto"></div>
        <p class="font-semibold text-slate-700">Mengekstrak Titik Unik RootSIFT &amp; Mencocokkan Geometri RANSAC...</p>
      </div>
    `;
  }

  try {
    const res = await fetch('/api/mill/scan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (!res.ok || data.error) {
      throw new Error(data.error || data.detail || 'Gagal menjalankan scan');
    }

    renderMillScanResult(data);
    await refreshMillState();
    await refreshLiveData();
  } catch (err) {
    if (pill) {
      pill.textContent = 'GAGAL SCAN';
      pill.className = 'px-2.5 py-1 rounded-full text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200';
    }
    if (box) {
      box.innerHTML = `<div class="p-6 text-center text-rose-600 text-xs font-semibold">Gagal memproses scan: ${err.message}</div>`;
    }
  } finally {
    millIsScanning = false;
  }
}

function renderMillScanResult(res) {
  const pill = document.getElementById('mill-scan-status-pill');
  const box = document.getElementById('mill-result-container');
  if (!box) return;

  const isVer = res.keputusan === 'TERVERIFIKASI';
  const isMan = res.keputusan === 'PERLU_CEK_MANUAL';

  const bannerCls = isVer
    ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
    : isMan
    ? 'bg-amber-50 border-amber-200 text-amber-900'
    : 'bg-rose-50 border-rose-200 text-rose-900';

  const pillCls = isVer
    ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
    : isMan
    ? 'bg-amber-50 text-amber-700 border-amber-200'
    : 'bg-rose-50 text-rose-700 border-rose-200';

  if (pill) {
    pill.textContent = res.keputusan;
    pill.className = `px-2.5 py-1 rounded-full text-[10px] font-bold border ${pillCls}`;
  }

  const w = res.winner;
  const dims = res.dimensions_pct || {};
  const proofs = res.visual_proofs || {};

  const originCardHtml = w && res.keputusan !== 'TIDAK_TERVERIFIKASI'
    ? `
      <div class="bg-slate-50 border border-slate-200 rounded-xl p-3.5 space-y-2 text-left">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div>
            <span class="text-[10px] font-semibold uppercase tracking-wide text-slate-400 block">Teridentifikasi Berasal Dari Pohon Kebun</span>
            <span class="text-sm font-bold text-slate-900 font-mono">${w.kode_pohon} &bull; Tandan ${w.kode_tandan}</span>
          </div>
          ${isVer ? `<span class="px-2.5 py-0.5 rounded-full bg-emerald-600 text-white text-[10px] font-bold">TERCATAT: TERVERIFIKASI_PABRIK</span>` : ''}
        </div>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-[11px] font-mono text-slate-600">
          <div>Bio-UID: <span class="text-slate-800 break-all">${w.bio_uid || '-'}</span></div>
          <div>GPS Pohon: <span class="text-slate-800">${Number(w.gps_lat || 0).toFixed(6)}, ${Number(w.gps_lng || 0).toFixed(6)}</span></div>
        </div>
        <div class="pt-1 flex justify-end">
          <button onclick="inspectTreeFromMill('${w.kode_pohon}')" class="px-3 py-1.5 rounded-lg bg-white hover:bg-emerald-50 text-emerald-700 border border-emerald-200 font-sans font-semibold text-[11px] transition">
            Lihat Log Update pada Pohon ${w.kode_pohon} &rarr;
          </button>
        </div>
      </div>
    `
    : `
      <div class="bg-rose-50/60 border border-rose-200 rounded-xl p-3.5 text-left text-xs text-rose-800">
        <strong>Tandan Tidak Dikenali di Database Kebun:</strong> Pola titik unik SIFT dan tekstur tandan ini tidak cocok dengan tandan mana pun yang terdaftar pada blok kebun.
      </div>
    `;

  const dimRows = [
    { label: 'Titik Unik RootSIFT (RANSAC)', val: dims.titik_unik_sift || 0 },
    { label: 'Tekstur Duri Spikelet', val: dims.tekstur_spikelet || 0 },
    { label: 'Morfologi Siluet Tandan', val: dims.bentuk_siluet || 0 },
    { label: 'Distribusi Pola Warna', val: dims.pola_warna || 0 }
  ].map(d => `
    <div class="space-y-1">
      <div class="flex justify-between text-[11px]">
        <span class="text-slate-600 font-medium">${d.label}</span>
        <span class="font-mono font-semibold text-slate-800">${d.val}%</span>
      </div>
      <div class="h-1.5 bg-slate-100 rounded-full overflow-hidden">
        <div class="h-full bg-emerald-500 rounded-full" style="width: ${Math.min(100, d.val)}%"></div>
      </div>
    </div>
  `).join('');

  const topCands = (res.all_candidates_chart || []).slice(0, 5).map((c, idx) => `
    <div class="flex items-center justify-between gap-2 text-[11px] py-1 border-b border-slate-100 last:border-0">
      <span class="font-mono ${idx === 0 ? 'font-bold text-slate-900' : 'text-slate-600'} truncate">
        #${idx + 1} ${c.kode_tandan} (${c.kode_pohon})
      </span>
      <span class="font-mono text-slate-700 shrink-0">${c.skor_akhir}% &bull; ${c.inlier_count} titik</span>
    </div>
  `).join('');

  box.className = 'space-y-4 text-left';
  box.innerHTML = `
    <!-- Banner Keputusan & Skor Utama -->
    <div class="border rounded-2xl p-4 ${bannerCls} flex flex-wrap items-center justify-between gap-3">
      <div class="space-y-0.5">
        <p class="text-xs font-bold tracking-wide uppercase">${res.keputusan_label}</p>
        <p class="text-[11px] opacity-80 font-mono">Sumber: ${res.sumber_scan} &bull; Dievaluasi terhadap ${res.candidates_evaluated} tandan kebun</p>
      </div>
      <div class="flex items-center gap-4 font-mono">
        <div class="text-right">
          <span class="text-[10px] block opacity-75 font-sans">Skor Kemiripan</span>
          <span class="text-2xl font-bold">${res.skor_akhir}%</span>
        </div>
        <div class="text-right border-l border-current/20 pl-3">
          <span class="text-[10px] block opacity-75 font-sans">Titik SIFT Cocok</span>
          <span class="text-lg font-bold">${res.inlier_count} titik</span>
        </div>
        <div class="text-right border-l border-current/20 pl-3 hidden sm:block">
          <span class="text-[10px] block opacity-75 font-sans">Rotasi</span>
          <span class="text-sm font-bold">${res.rotasi_deg}&deg;</span>
        </div>
      </div>
    </div>

    ${originCardHtml}

    <!-- Bukti Visual Garis SIFT & Heatmap -->
    <div class="grid grid-cols-1 sm:grid-cols-12 gap-3">
      <div class="sm:col-span-8 bg-slate-50 border border-slate-200 rounded-xl p-2.5 space-y-1.5">
        <div class="flex items-center justify-between text-[11px]">
          <span class="font-semibold text-slate-700">Bukti Garis Pencocokan Titik Unik SIFT (Pohon vs Pabrik)</span>
          <span class="text-[10px] text-emerald-700">Klik gambar untuk perbesar</span>
        </div>
        <img
          onclick="openRawImageModal('${w ? (w.bio_uid || '-') : '-'}', '${w ? w.kode_tandan : 'SCAN'}', '${w ? w.kode_pohon : '-'}', '${res.keputusan}', 'Skor ${res.skor_akhir}%', '${w ? w.gps_lat : 0}', '${w ? w.gps_lng : 0}', '${proofs.match_pair_data_uri || ''}')"
          src="${proofs.match_pair_data_uri || ''}"
          alt="Bukti Garis SIFT"
          class="w-full rounded-lg border border-slate-200 cursor-pointer hover:opacity-95 transition"
        >
      </div>

      <div class="sm:col-span-4 bg-slate-50 border border-slate-200 rounded-xl p-2.5 space-y-1.5">
        <span class="text-[11px] font-semibold text-slate-700 block">Heatmap Zona Keunikan</span>
        <img
          onclick="openRawImageModal('${w ? (w.bio_uid || '-') : '-'}', '${w ? w.kode_tandan : 'HEATMAP'}', '${w ? w.kode_pohon : '-'}', '${res.keputusan}', 'Inliers ${res.inlier_count}', '${w ? w.gps_lat : 0}', '${w ? w.gps_lng : 0}', '${proofs.heatmap_data_uri || ''}')"
          src="${proofs.heatmap_data_uri || ''}"
          alt="Heatmap Keunikan"
          class="w-full rounded-lg border border-slate-200 cursor-pointer hover:opacity-95 transition"
        >
      </div>
    </div>

    <!-- Rincian 4 Dimensi & Top Kandidat -->
    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
      <div class="bg-slate-50 border border-slate-200/80 rounded-xl p-3.5 space-y-2">
        <span class="text-[11px] font-bold text-slate-700 block">Rincian 4 Dimensi Biometrik</span>
        ${dimRows}
      </div>
      <div class="bg-slate-50 border border-slate-200/80 rounded-xl p-3.5 space-y-1.5">
        <span class="text-[11px] font-bold text-slate-700 block">Peringkat Kecocokan Tandan Kebun</span>
        ${topCands || '<p class="text-xs text-slate-400">Tidak ada kandidat.</p>'}
      </div>
    </div>
  `;
}

function inspectTreeFromMill(treeCode) {
  switchMainTab('PLANTATION');
  const found = mergedTrees.find(t => t.treeId === treeCode || treeCode.startsWith(t.treeId));
  if (found) {
    focusTreeOnMap(found.treeId);
    openTreeLogModal(found.treeId, 'LOGS');
  }
}

async function scanSavedBunchInMill(bioUid) {
  closeTreeLogModal();
  switchMainTab('MILL');
  await refreshMillState();
  const sel = document.getElementById('mill-sample-select');
  if (sel && bioUid) {
    sel.value = bioUid;
  }
  await executeMillScanRequest({ sample_bio_uid: bioUid });
}

function renderMillHistoryTable(scans) {
  const tbody = document.getElementById('mill-history-tbody');
  if (!tbody) return;

  if (!scans || scans.length === 0) {
    tbody.innerHTML = `<tr><td colspan="6" class="py-8 text-center text-slate-400">Belum ada catatan verifikasi scan pabrik.</td></tr>`;
    return;
  }

  tbody.innerHTML = scans.map(s => {
    const isVer = s.keputusan === 'TERVERIFIKASI';
    const isMan = s.keputusan === 'PERLU_CEK_MANUAL';
    const badge = isVer
      ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
      : isMan
      ? 'bg-amber-50 text-amber-700 border-amber-200'
      : 'bg-rose-50 text-rose-700 border-rose-200';

    const actionHtml = s.status_review === 'PENDING_MANUAL'
      ? `
        <div class="inline-flex gap-1.5">
          <button onclick="reviewMillScan(${s.scan_id}, true)" class="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-[11px]">Setujui</button>
          <button onclick="reviewMillScan(${s.scan_id}, false)" class="px-2.5 py-1 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-semibold text-[11px]">Tolak</button>
        </div>
      `
      : `<span class="text-[11px] text-slate-400 font-mono">${s.status_review || '-'}</span>`;

    return `
      <tr class="hover:bg-slate-50/80 transition">
        <td class="py-2.5 px-3 font-mono text-[11px]">
          <span class="font-bold text-slate-800">#${s.scan_id}</span>
          <span class="block text-slate-400 text-[10px]">${s.waktu_scan || '-'}</span>
        </td>
        <td class="py-2.5 px-3">
          <img onclick="openRawImageModal('${s.matched_bio_uid || '-'}', '${s.matched_kode_tandan || 'SCAN'}', '${s.matched_kode_pohon || '-'}', '${s.keputusan}', 'Skor ${s.skor_akhir}%', '${s.gps_lat || 0}', '${s.gps_lng || 0}', '${s.scan_image_url}')" src="${s.scan_image_url}" alt="scan" class="w-12 h-12 rounded-lg object-cover border border-slate-200 cursor-pointer">
        </td>
        <td class="py-2.5 px-3">
          <span class="px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${badge}">${s.keputusan}</span>
          <span class="block text-[10px] text-slate-400 mt-0.5">${s.sumber_scan || ''}</span>
        </td>
        <td class="py-2.5 px-3 font-mono text-[11px]">
          <strong class="text-slate-900">${s.skor_akhir}%</strong>
          <span class="block text-[10px] text-slate-500">${s.inlier_count} titik SIFT &bull; ${s.rotasi_deg}&deg;</span>
        </td>
        <td class="py-2.5 px-3 text-[11px]">
          ${s.matched_kode_pohon
            ? `<button onclick="inspectTreeFromMill('${s.matched_kode_pohon}')" class="font-mono font-semibold text-emerald-700 hover:underline text-left">${s.matched_kode_tandan} &bull; ${s.matched_kode_pohon}</button>
               <span class="block font-mono text-[10px] text-slate-400 truncate max-w-[180px]">${s.matched_bio_uid || ''}</span>`
            : `<span class="text-slate-400">Tidak cocok dengan kebun</span>`}
        </td>
        <td class="py-2.5 px-3 text-right">
          ${actionHtml}
        </td>
      </tr>
    `;
  }).join('');
}

async function reviewMillScan(scanId, approve) {
  try {
    const res = await fetch('/api/mill/review', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scan_id: scanId, approve })
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || 'Gagal menyimpan review');
    await refreshMillState();
    await refreshLiveData();
  } catch (err) {
    alert('Gagal menyimpan keputusan manual: ' + err.message);
  }
}

// --- Opsional: Pendaftaran Objek Fisik Demo via Webcam ke Pohon Kebun ---
async function captureDemoSidePhoto(sisi) {
  if (!millWebcamStream) {
    alert('Nyalakan Webcam terlebih dahulu di bagian atas untuk memotret objek demo.');
    return;
  }
  const frameUri = grabWebcamFrameDataUri(0.90);
  if (!frameUri) return;

  try {
    const res = await fetch('/api/mill/preview-sift', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ image_base64: frameUri })
    });
    const prev = await res.json();
    demoCapturedSides.push({
      sisi,
      image_base64: frameUri,
      preview_uri: prev.preview_data_uri || frameUri,
      keypoints: prev.num_keypoints || 0
    });
    renderDemoCapturedSides();
  } catch (err) {
    alert('Gagal mengekstrak SIFT foto webcam: ' + err.message);
  }
}

function removeDemoSidePhoto(idx) {
  demoCapturedSides.splice(idx, 1);
  renderDemoCapturedSides();
}

function renderDemoCapturedSides() {
  const listEl = document.getElementById('reg-captured-list');
  const btnSave = document.getElementById('btn-save-demo-bunch');
  if (btnSave) btnSave.disabled = demoCapturedSides.length === 0;
  if (!listEl) return;

  listEl.innerHTML = demoCapturedSides.map((p, idx) => `
    <div class="relative w-20 bg-white border border-slate-200 rounded-lg overflow-hidden text-[9px] font-mono">
      <img src="${p.preview_uri}" alt="${p.sisi}" class="w-20 h-14 object-cover">
      <div class="px-1 py-0.5 truncate text-slate-700">${p.sisi} (${p.keypoints})</div>
      <button onclick="removeDemoSidePhoto(${idx})" class="absolute top-0.5 right-0.5 w-4 h-4 rounded-full bg-slate-900/75 text-white flex items-center justify-center">&times;</button>
    </div>
  `).join('');
}

async function submitWebcamDemoBunch() {
  if (demoCapturedSides.length === 0) return;
  const treeId = document.getElementById('reg-tree-select')?.value || 'KMP-TPG-001-R10-P01';
  const localId = document.getElementById('reg-local-id')?.value || '';
  const treeObj = mergedTrees.find(t => t.treeId === treeId);

  const btnSave = document.getElementById('btn-save-demo-bunch');
  if (btnSave) btnSave.disabled = true;

  try {
    const res = await fetch('/api/mill/register-webcam', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        tree_id: treeId,
        local_id: localId,
        ripeness: 'MATANG',
        latitude: treeObj ? treeObj.latitude : 0.6017801,
        longitude: treeObj ? treeObj.longitude : 101.0746311,
        photos: demoCapturedSides.map(p => ({ sisi: p.sisi, image_base64: p.image_base64 }))
      })
    });
    const data = await res.json();
    if (!res.ok || data.error) throw new Error(data.error || 'Gagal mendaftarkan tandan');

    demoCapturedSides = [];
    renderDemoCapturedSides();
    const inputId = document.getElementById('reg-local-id');
    if (inputId) inputId.value = '';
    await refreshLiveData();
    await refreshMillState();
    alert(data.message || 'Objek demo berhasil didaftarkan ke pohon kebun! Sekarang silakan arahkan objek tersebut ke Webcam dan klik Scan.');
  } catch (err) {
    alert('Gagal menyimpan objek demo: ' + err.message);
    if (btnSave) btnSave.disabled = false;
  }
}
