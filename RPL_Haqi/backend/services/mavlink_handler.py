"""
Modul Telemetri MAVLink UART Drone
Menghubungkan Flight Controller Drone ke Raspberry Pi via serial UART (Masalah 1 & Masalah 3).
Mendukung mode perangkat riil (pymavlink) dan mode simulasi offline untuk bench-testing.
"""

import time
import math
import random
from typing import Dict, Any, Optional

class MAVLinkTelemetryHandler:
    def __init__(self, port: str = "/dev/ttyAMA0", baudrate: int = 57600):
        self.port = port
        self.baudrate = baudrate
        self.connection = None
        self.is_connected = False
        self.simulation_mode = True
        
        # Inisialisasi posisi awal (Kebun Percobaan IPB Jonggol)
        self.current_telemetry = {
            "latitude": -6.512345,
            "longitude": 107.034567,
            "altitude_relative_m": 2.15,   # Safe flight range: 1.5 - 3.0 m
            "heading_deg": 142.5,
            "roll_deg": 0.8,
            "pitch_deg": -1.2,
            "yaw_deg": 142.5,
            "battery_percent": 88,
            "gps_satellites": 14,
            "gps_fix_type": "3D_FIX",      # Standard RTK/WGS84 fix
            "uart_status": "ONLINE",
            "connection_mode": "SIMULATION"
        }

    def connect(self):
        """Mencoba koneksi ke port UART riil. Jika tidak tersedia, beralih ke simulasi mandiri."""
        try:
            from pymavlink import mavutil
            self.connection = mavutil.mavlink_connection(self.port, baud=self.baudrate)
            self.connection.wait_heartbeat(timeout=2.0)
            self.is_connected = True
            self.simulation_mode = False
            self.current_telemetry["connection_mode"] = "HARDWARE_UART"
            print(f"[MAVLink] Terhubung ke Flight Controller di {self.port}")
        except Exception as e:
            self.is_connected = False
            self.simulation_mode = True
            self.current_telemetry["connection_mode"] = "SIMULATION"
            print(f"[MAVLink] Perangkat serial fisik tidak terdeteksi ({e}). Mengaktifkan mode simulasi telemetri mandiri.")

    def update(self) -> Dict[str, Any]:
        """Memperbarui dan mengembalikan snapshot telemetri terkini."""
        if self.is_connected and self.connection:
            try:
                # Baca pesan GLOBAL_POSITION_INT
                msg_pos = self.connection.recv_match(type='GLOBAL_POSITION_INT', blocking=False)
                if msg_pos:
                    self.current_telemetry["latitude"] = msg_pos.lat / 1e7
                    self.current_telemetry["longitude"] = msg_pos.lon / 1e7
                    self.current_telemetry["altitude_relative_m"] = msg_pos.relative_alt / 1000.0

                # Baca pesan ATTITUDE
                msg_att = self.connection.recv_match(type='ATTITUDE', blocking=False)
                if msg_att:
                    self.current_telemetry["roll_deg"] = round(math.degrees(msg_att.roll), 2)
                    self.current_telemetry["pitch_deg"] = round(math.degrees(msg_att.pitch), 2)
                    self.current_telemetry["yaw_deg"] = round(math.degrees(msg_att.yaw), 2)
            except Exception:
                pass
        else:
            # Mode simulasi cerdas: dinamika halus drone melayang di ketinggian aman 1.5 - 3.0 m
            t = time.time()
            self.current_telemetry["roll_deg"] = round(math.sin(t * 1.5) * 1.8 + random.uniform(-0.2, 0.2), 2)
            self.current_telemetry["pitch_deg"] = round(math.cos(t * 1.2) * 1.5 + random.uniform(-0.2, 0.2), 2)
            self.current_telemetry["altitude_relative_m"] = round(2.2 + math.sin(t * 0.8) * 0.35, 2)
            # Drift koordinat mikro simulasi hover
            self.current_telemetry["latitude"] = -6.512345 + (math.sin(t * 0.1) * 0.00008)
            self.current_telemetry["longitude"] = 107.034567 + (math.cos(t * 0.1) * 0.00008)

        return self.current_telemetry
