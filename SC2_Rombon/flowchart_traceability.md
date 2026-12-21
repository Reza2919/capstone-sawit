# Alur Ketertelusuran (Traceability) - Biometrik Alamiah

Berikut adalah visualisasi alur sistem pelacakan buah sawit dari udara (kebun) hingga ke pabrik, murni menggunakan *Computer Vision* dan algoritma *Triplet-Loss* tanpa penanda fisik.

```mermaid
flowchart TD
    classDef drone fill:#0284c7,stroke:#bae6fd,stroke-width:2px,color:#fff;
    classDef farmer fill:#16a34a,stroke:#bbf7d0,stroke-width:2px,color:#fff;
    classDef truck fill:#d97706,stroke:#fef08a,stroke-width:2px,color:#fff;
    classDef mill fill:#7c3aed,stroke:#e9d5ff,stroke-width:2px,color:#fff;
    classDef db fill:#475569,stroke:#e2e8f0,stroke-width:2px,color:#fff;
    classDef ai fill:#be185d,stroke:#fbcfe8,stroke-width:2px,color:#fff;
    classDef result fill:#059669,stroke:#a7f3d0,stroke-width:3px,color:#fff;

    subgraph Fase1 [1. UDARA - Inisiasi]
        A[Kamera Drone<br>Sorot Buah]:::drone --> B{AI: Crop<br>RoI 10cm}:::ai
        B --> C[Ekstraksi Biometrik<br>Triplet-Loss]:::ai
        C --> D[(Simpan Bio-UID<br>+ GPS WGS84)]:::db
    end

    subgraph Fase2 [2. TANAH - Verifikasi Panen]
        D --> E[Pemanen<br>Potong Buah]:::farmer
        E --> F[Foto Ulang<br>Pakai PWA]:::farmer
        F --> G{AI: Ekstrak<br>Ulang 10cm}:::ai
        G -- Cocok > 85% --> H[Status: Sah]:::result
    end

    subgraph Fase3 [3. JALAN - Pengangkutan]
        H --> I[Muat Tandan Buah<br>ke Bak Truk]:::truck
        I --> J[Asosiasi Data Batch<br>di PWA Kelompok Tani]:::truck
    end

    subgraph Fase4 [4. PABRIK - Penerimaan]
        J --> K[Pabrik Pilih ID Kebun<br>di Aplikasi PWA]:::mill
        K --> L[Kamera Sortasi Rekam<br>Putaran Tandan]:::mill
        L --> M{Set-to-Set Matching:<br>Cosine Sim >= 85%}:::ai
        M -- Valid --> N(((DITERIMA:<br>100% Legal))):::result
    end

    linkStyle default stroke:#94a3b8,stroke-width:2px;
```
