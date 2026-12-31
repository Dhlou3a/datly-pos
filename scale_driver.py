import time
import random
import re
import threading

# Note: In a real production environment, the user must: pip install pyserial
try:
    import serial
except ImportError:
    serial = None

class ScaleDriver:
    """
    Driver for Electronic Scales communicating via RS232/Serial.
    Never silently fabricates random weights unless allow_mock=True is explicitly requested.
    """
    def __init__(self, port="COM1", baudrate=9600, timeout=1, allow_mock=False):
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
                    print("[SCALE] pyserial not installed. Explicit Mock mode enabled.")
                    self.is_mock = True
                    return True
                print("[SCALE] pyserial not installed. Scale unavailable.")
                self.is_mock = False
                return False
            
            try:
                self.conn = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
                self.is_mock = False
                return True
            except Exception as e:
                if self.allow_mock:
                    print(f"[SCALE] Connection error on {self.port}: {e}. Explicit Mock mode enabled.")
                    self.is_mock = True
                    return True
                print(f"[SCALE] Connection error on {self.port}: {e}.")
                self.is_mock = False
                return False

    def get_weight(self):
        """
        Reads the current stable non-negative weight from the scale in Kg.
        Returns 0.0 if disconnected, unstable, negative, or unreadable.
        """
        with self._lock:
            if self.is_mock and self.allow_mock:
                return round(random.uniform(0.1, 5.0), 3)

            if not self.conn or not self.conn.is_open:
                return 0.0

            try:
                self.conn.reset_input_buffer()
                line = self.conn.readline().decode('ascii', errors='ignore').strip()
                if not line:
                    return 0.0
                # Reject unstable scale readings
                if line.upper().startswith("US"):
                    return 0.0
                weight_match = re.search(r"([-+]?\d*\.\d+|\d+)\s*(kg|g)?", line, re.IGNORECASE)
                if weight_match:
                    val = float(weight_match.group(1))
                    if val < 0:
                        return 0.0
                    unit = (weight_match.group(2) or "kg").lower()
                    if unit == "g":
                        val = val / 1000.0
                    return round(val, 3)
                return 0.0
            except Exception as e:
                print(f"[SCALE] Read error: {e}")
                return 0.0

    def close(self):
        with self._lock:
            if self.conn and self.conn.is_open:
                self.conn.close()

# Global Instance for the App
_global_driver = None

def reset_scale_driver():
    """Close and clear the cached scale driver so new COM port/baud settings apply."""
    global _global_driver
    if _global_driver is not None:
        try:
            _global_driver.close()
        except Exception:
            pass
        _global_driver = None

def get_scale_driver():
    global _global_driver
    if _global_driver is None:
        port = "COM3"
        baud = 9600
        try:
            from database import get_setting
            port = (get_setting("scale_port", "COM3") or "COM3").strip()
            baud = int(get_setting("scale_baudrate", "9600") or 9600)
        except Exception:
            pass
        _global_driver = ScaleDriver(port=port, baudrate=baud)
        _global_driver.connect()
    return _global_driver
