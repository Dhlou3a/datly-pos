import time
import random
import re
import threading
import os
import platform

try:
    import serial
except ImportError:
    serial = None

class ScaleDriver:
    """
    Driver for Electronic Scales communicating via RS232/Serial/USB-OTG.
    Never silently fabricates random weights unless allow_mock=True is explicitly requested.
    """
    def __init__(self, port="/dev/ttyUSB0", baudrate=9600, timeout=1, allow_mock=False):
        if platform.system() == "Windows":
            self.port = "COM3"
        else:
            self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.allow_mock = allow_mock
        self.conn = None
        self.is_mock = False
        self._lock = threading.Lock()

    def connect(self):
        with self._lock:
            if serial is None:
                if self.allow_mock:
                    self.is_mock = True
                    return True
                self.is_mock = False
                return False
            try:
                self.conn = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
                self.is_mock = False
                return True
            except Exception:
                if self.allow_mock:
                    self.is_mock = True
                    return True
                self.is_mock = False
                return False

    def get_weight(self):
        """Reads the current stable non-negative weight in Kg."""
        with self._lock:
            if self.is_mock and self.allow_mock:
                return round(random.uniform(0.1, 5.0), 3)
            if not self.conn or not self.conn.is_open:
                return 0.0
            try:
                self.conn.reset_input_buffer()
                line = self.conn.readline().decode('ascii', errors='ignore').strip()
                if not line or line.upper().startswith("US"):
                    return 0.0
                weight_match = re.search(r"([-+]?\d*\.\d+|\d+)\s*(kg|g)?", line, re.IGNORECASE)
                if weight_match:
                    val = float(weight_match.group(1))
                    if val < 0:
                        return 0.0
                    if (weight_match.group(2) or "kg").lower() == "g":
                        val = val / 1000.0
                    return round(val, 3)
                return 0.0
            except Exception:
                return 0.0

    def close(self):
        with self._lock:
            if self.conn and self.conn.is_open:
                self.conn.close()

# Global Instance for the App
_global_driver = None

def get_scale_driver():
    global _global_driver
    if _global_driver is None:
        _global_driver = ScaleDriver()
        _global_driver.connect()
    return _global_driver
