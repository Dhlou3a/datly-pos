"""
Hardware Fingerprinting Module
Generates unique ID for each computer to tie license to specific hardware
"""

import os
import uuid
import hashlib
import platform
import subprocess
import json


def get_mac_address():
    """Get MAC address of the computer.

    uuid.getnode() silently returns a RANDOM number (with the multicast bit set) when it
    cannot read a real MAC (common on macOS). A random value would change the fingerprint
    on every launch and invalidate the license, so in that case return a fixed marker.
    """
    mac = uuid.getnode()
    if (mac >> 40) & 1:  # multicast bit set => randomly generated, not a real hardware MAC
        return "NO_MAC"
    mac_str = ':'.join(('%012X' % mac)[i:i+2] for i in range(0, 12, 2))
    return mac_str


def get_cpu_id():
    """Get CPU ID (cross-platform without shell=True)"""
    try:
        system = platform.system()
        if system == "Windows":
            CREATE_NO_WINDOW = 0x08000000
            wmic_path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wbem", "wmic.exe")
            cmd = [wmic_path, "cpu", "get", "ProcessorId"] if os.path.exists(wmic_path) else [
                "powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor).ProcessorId"
            ]
            result = subprocess.check_output(cmd, shell=False, creationflags=CREATE_NO_WINDOW, timeout=5)
            lines = [line.strip() for line in result.decode(errors="ignore").splitlines() if line.strip() and line.strip().lower() != "processorid"]
            return lines[0] if lines else "UNKNOWN_CPU"
        elif system == "Darwin":
            result = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], shell=False, timeout=5)
            cpu_info = result.decode(errors="ignore").strip()
            if cpu_info:
                return hashlib.sha256(cpu_info.encode()).hexdigest()[:16]
            return "UNKNOWN_CPU"
        elif system == "Linux":
            if os.path.exists("/proc/cpuinfo"):
                with open("/proc/cpuinfo", "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        if line.lower().startswith(("serial", "model name")) and ":" in line:
                            val = line.split(":", 1)[1].strip()
                            if val:
                                return hashlib.sha256(val.encode()).hexdigest()[:16]
            return "UNKNOWN_CPU"
        else:
            return platform.processor() or "UNKNOWN_CPU"
    except Exception:
        return "UNKNOWN_CPU"


def get_motherboard_serial():
    """Get motherboard/machine serial number (cross-platform without shell=True)"""
    try:
        system = platform.system()
        if system == "Windows":
            CREATE_NO_WINDOW = 0x08000000
            wmic_path = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "wbem", "wmic.exe")
            cmd = [wmic_path, "baseboard", "get", "serialnumber"] if os.path.exists(wmic_path) else [
                "powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_BaseBoard).SerialNumber"
            ]
            result = subprocess.check_output(cmd, shell=False, creationflags=CREATE_NO_WINDOW, timeout=5)
            lines = [line.strip() for line in result.decode(errors="ignore").splitlines() if line.strip() and line.strip().lower() != "serialnumber"]
            return lines[0] if lines else "UNKNOWN_MB"
        elif system == "Darwin":
            result = subprocess.check_output(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], shell=False, timeout=5)
            for line in result.decode(errors="ignore").splitlines():
                if "IOPlatformUUID" in line or "IOPlatformSerialNumber" in line:
                    parts = line.split('"')
                    if len(parts) >= 4 and parts[-2]:
                        return parts[-2]
            return "UNKNOWN_MB"
        elif system == "Linux":
            for path in ("/etc/machine-id", "/var/lib/dbus/machine-id", "/sys/class/dmi/id/board_serial"):
                if os.path.exists(path):
                    try:
                        with open(path, "r", encoding="utf-8", errors="ignore") as f:
                            val = f.read().strip()
                            if val:
                                return val
                    except OSError:
                        continue
            return "UNKNOWN_MB"
        else:
            return "UNKNOWN_MB"
    except Exception:
        return "UNKNOWN_MB"


def get_hardware_fingerprint():
    """
    Generate unique hardware fingerprint
    Combines MAC address, CPU ID, and motherboard serial
    Returns SHA256 hash
    """
    mac = get_mac_address()
    cpu = get_cpu_id()
    mb = get_motherboard_serial()
    
    # Combine all hardware identifiers
    fingerprint_data = f"{mac}|{cpu}|{mb}"
    
    # Create SHA256 hash
    fingerprint_hash = hashlib.sha256(fingerprint_data.encode()).hexdigest()
    
    return fingerprint_hash


def get_hardware_info():
    """Get detailed hardware info for debugging"""
    return {
        'mac_address': get_mac_address(),
        'cpu_id': get_cpu_id(),
        'motherboard_serial': get_motherboard_serial(),
        'fingerprint': get_hardware_fingerprint(),
        'platform': platform.system(),
        'machine': platform.machine()
    }


if __name__ == "__main__":
    # Test the fingerprinting
    print("Hardware Fingerprinting Test")
    print("=" * 50)
    
    info = get_hardware_info()
    for key, value in info.items():
        print(f"{key}: {value}")
    
    print("\nHardware Fingerprint:", get_hardware_fingerprint())
