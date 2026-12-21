"""
Modul Operasi Basis Data Lokal Offline (Edge SQLite)
Menyimpan dan mengelola data tandan buah sawit langsung di perangkat edge / pod.
"""

import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from typing import Iterator, List, Optional, Tuple

# Lokasi default database (langsung di root direktori proyek)
DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sawit_traceability.db")
_DB_LOCK = threading.RLock()


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    target_path = db_path or DEFAULT_DB_PATH
    conn = sqlite3.connect(target_path, timeout=30.0, check_same_thread=False)
    conn.execute("PRAGMA busy_timeout = 30000")
    try:
        conn.execute("PRAGMA journal_mode = WAL")
    except sqlite3.OperationalError:
        pass
    return conn


@contextmanager
def db_transaction(db_path: Optional[str] = None) -> Iterator[Tuple[sqlite3.Connection, sqlite3.Cursor]]:
    """
    Context manager transaksi SQLite yang aman untuk multi-thread:
    - Menggunakan lock + busy_timeout 30 detik + WAL mode
    - Otomatis commit jika sukses
    - Otomatis rollback jika terjadi error
    - Selalu menutup koneksi SQLite di blok finally
    """
    with _DB_LOCK:
        conn = _get_connection(db_path)
        cursor = conn.cursor()
        try:
            yield conn, cursor
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except sqlite3.Error:
                pass
            raise
        finally:
            try:
                cursor.close()
            except sqlite3.Error:
                pass
            conn.close()


def init_database(db_path: Optional[str] = None) -> None:
    """Inisialisasi tabel basis data lokal jika belum ada."""
    with db_transaction(db_path) as (_, cursor):
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS fruit_bunches (
            bio_uid TEXT PRIMARY KEY,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            canopy_position TEXT NOT NULL,
            ripeness TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """)


def simpan_buah(
    bio_uid: str,
    lat: float,
    lon: float,
    canopy_pos: str,
    ripeness: str = "MATANG (RIPE)",
    status: str = "TERDATA_DI_POHON",
    db_path: Optional[str] = None
) -> float:
    """
    Menyimpan data TBS ke database offline dan mengukur durasi penulisan.
    
    Returns:
        waktu_simpan_ms: Durasi penulisan dalam milidetik (ms)
    """
    t0 = time.perf_counter()
    safe_ripeness = str(ripeness).strip() if ripeness and str(ripeness).strip() else "UNKNOWN"

    with db_transaction(db_path) as (_, cursor):
        cursor.execute("""
        INSERT OR REPLACE INTO fruit_bunches (bio_uid, latitude, longitude, canopy_position, ripeness, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """, (bio_uid, lat, lon, canopy_pos, safe_ripeness, status))

    waktu_simpan_ms = (time.perf_counter() - t0) * 1000
    return waktu_simpan_ms


def baca_semua_buah(db_path: Optional[str] = None) -> List[Tuple]:
    """Mengambil seluruh data buah yang tersimpan."""
    with db_transaction(db_path) as (_, cursor):
        cursor.execute("SELECT bio_uid, latitude, longitude, canopy_position, ripeness, status FROM fruit_bunches")
        return cursor.fetchall()


if __name__ == "__main__":
    init_database()
    durasi = simpan_buah("test-uid-123", -6.452140, 107.012350, "POHON_01_TEST", "MATANG")
    print(f"[TEST DB] Berhasil simpan dalam {durasi:.3f} ms. Total data: {len(baca_semua_buah())}")
