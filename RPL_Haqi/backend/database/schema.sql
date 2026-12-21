-- ============================================================================
-- Pangkalan Data Ketertelusuran Kelapa Sawit Berbasis Virtual RFID (SpatiaLite / SQLite)
-- Proyek Riset BPDPKS 2026 - Universitas Trisakti
-- Arsitektur Data: Nuzurul Haqi Fadillah (RPL) & Rafael Gala Herlambang (RD)
-- ============================================================================

PRAGMA foreign_keys = ON;

-- 1. Tabel Kebun & Legalitas Petani (Kepatuhan EUDR & ISPO)
CREATE TABLE IF NOT EXISTS estates (
    id TEXT PRIMARY KEY,                       -- e.g. 'EST-JGL-001'
    name TEXT NOT NULL,                        -- e.g. 'Kebun Percobaan IPB Jonggol'
    farmer_name TEXT NOT NULL,                 -- e.g. 'Kelompok Tani Sawit Makmur'
    std_b_number TEXT NOT NULL UNIQUE,         -- Surat Tanda Daftar Budidaya
    area_hectares REAL NOT NULL,
    polygon_geojson TEXT NOT NULL,             -- Batas poligon lahan WGS84
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Tabel Pohon Sawit Terdata
CREATE TABLE IF NOT EXISTS trees (
    id TEXT PRIMARY KEY,                       -- e.g. 'TREE-JGL-001-042'
    estate_id TEXT NOT NULL,
    tree_number INTEGER NOT NULL,
    latitude REAL NOT NULL,                    -- WGS84 Decimal Degrees (min 6 desimal)
    longitude REAL NOT NULL,
    elevation REAL DEFAULT 0.0,
    geohash TEXT NOT NULL,                     -- Presisi 8 karakter (e.g. 'qqy0abc8')
    status TEXT DEFAULT 'ACTIVE',              -- ACTIVE, MONITORED
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (estate_id) REFERENCES estates(id)
);

-- 3. Tabel Rekam Biometrik Tandan Buah Segar (TBS) & Bio-UID (Virtual RFID)
CREATE TABLE IF NOT EXISTS tbs_records (
    bio_uid TEXT PRIMARY KEY,                  -- UUIDv5 Deterministic Hash RFC 4122
    tree_id TEXT NOT NULL,
    estate_id TEXT NOT NULL,
    ripeness TEXT NOT NULL,                    -- 'MENTAH', 'MATANG', 'LEWAT_MATANG'
    confidence REAL NOT NULL,                  -- mAP / Bounding Box Confidence (0.0 - 1.0)
    
    -- Fusi Jarak & Koordinat Cartesian Kanopi Lokal
    tof_distance_m REAL NOT NULL,              -- Pembacaan Sensor Laser VL53L1X
    visual_distance_m REAL NOT NULL,           -- Estimasi Optik Pinhole Camera
    fused_distance_m REAL NOT NULL,            -- Hasil Kalman Filter
    cartesian_x REAL NOT NULL,                 -- Relatif terhadap pusat kanopi (meter)
    cartesian_y REAL NOT NULL,
    cartesian_z REAL NOT NULL,
    
    -- Ekstraksi Fitur Biometrik Multi-Titik (RoI 10 cm: Apikal, Median, Basal)
    density_ratio REAL NOT NULL,               -- Kerapatan brondolan
    shape_ratio REAL NOT NULL,                 -- Rasio geometri kontur buah
    glcm_contrast REAL NOT NULL,               -- Tekstur GLCM Kontras
    glcm_homogeneity REAL NOT NULL,            -- Tekstur GLCM Homogenitas
    glcm_energy REAL NOT NULL,                 -- Tekstur GLCM Energi
    composite_feature_hash TEXT NOT NULL,      -- SHA-256 dari vektor komposit
    feature_vector_json TEXT NOT NULL,         -- Array angka vektor normalisasi triplet-loss
    
    -- Status Rantai Pasok
    supply_status TEXT DEFAULT 'REGISTERED',   -- 'REGISTERED', 'HARVESTED_TPH', 'IN_TRANSIT', 'VERIFIED_MILL', 'REJECTED'
    captured_image_path TEXT,
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tree_id) REFERENCES trees(id),
    FOREIGN KEY (estate_id) REFERENCES estates(id)
);

-- 4. Tabel Manifes Truk Logistik (TPH ke Pabrik Kelapa Sawit)
CREATE TABLE IF NOT EXISTS harvest_manifests (
    id TEXT PRIMARY KEY,                       -- e.g. 'MNF-20261028-001'
    manifest_number TEXT NOT NULL UNIQUE,
    estate_id TEXT NOT NULL,
    truck_plate TEXT NOT NULL,                 -- e.g. 'F 8234 AA'
    driver_name TEXT NOT NULL,
    destination_mill TEXT NOT NULL,            -- e.g. 'PKS Sawit Lestari Sentosa'
    bunch_count INTEGER NOT NULL DEFAULT 0,
    status TEXT DEFAULT 'IN_TRANSIT',          -- 'PREPARED', 'IN_TRANSIT', 'RECEIVED', 'AUDITED'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    departure_time TIMESTAMP,
    FOREIGN KEY (estate_id) REFERENCES estates(id)
);

-- 5. Tabel Item Manifes (Daftar Bio-UID Tandan yang Dimuat Truk)
CREATE TABLE IF NOT EXISTS manifest_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    manifest_id TEXT NOT NULL,
    bio_uid TEXT NOT NULL,
    scanned_at_tph TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (manifest_id) REFERENCES harvest_manifests(id),
    FOREIGN KEY (bio_uid) REFERENCES tbs_records(bio_uid)
);

-- 6. Tabel Riwayat Verifikasi Sortasi Pabrik (Re-ID / Set-to-Set Matching)
CREATE TABLE IF NOT EXISTS factory_verifications (
    id TEXT PRIMARY KEY,
    manifest_id TEXT NOT NULL,
    bio_uid TEXT NOT NULL,
    similarity_score REAL NOT NULL,            -- Cosine Similarity (0.00 - 1.00)
    decision TEXT NOT NULL,                    -- 'VERIFIED' (>= 0.85) atau 'UNRECOGNIZED' (< 0.85)
    verification_duration_ms INTEGER NOT NULL, -- Target: < 2000 ms
    clahe_normalized INTEGER DEFAULT 1,        -- 1 = True (kebal lampu sortasi 200-500 lux)
    verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (manifest_id) REFERENCES harvest_manifests(id),
    FOREIGN KEY (bio_uid) REFERENCES tbs_records(bio_uid)
);

-- Indeks Kueri Cepat Spasial & Biometrik
CREATE INDEX IF NOT EXISTS idx_trees_geohash ON trees(geohash);
CREATE INDEX IF NOT EXISTS idx_tbs_status ON tbs_records(supply_status);
CREATE INDEX IF NOT EXISTS idx_manifest_status ON harvest_manifests(status);
