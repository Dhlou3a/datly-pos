"""
Hardware Fingerprinting Module
Generates unique ID for each computer to tie license to specific hardware
"""

import uuid
import hashlib
import platform
import subprocess
import json


def get_mac_address():
    """Get MAC address of the computer"""
    mac = uuid.getnode()
    mac_str = ':'.join(('%012X' % mac)[i:i+2] for i in range(0, 12, 2))
    return mac_str


def get_cpu_id():
    """Get CPU ID (Windows-specific)"""
    try:
        if platform.system() == "Windows":
            CREATE_NO_WINDOW = 0x08000000
            result = subprocess.check_output("wmic cpu get ProcessorId", shell=True, creationflags=CREATE_NO_WINDOW)
            cpu_id = result.decode().split('\n')[1].strip()
            return cpu_id
        else:
            # For Linux/Mac - use different method
            return "GENERIC_CPU"
    except:
        return "UNKNOWN_CPU"


def get_motherboard_serial():
    """Get motherboard serial number (Windows-specific)"""
    try:
        if platform.system() == "Windows":
            CREATE_NO_WINDOW = 0x08000000
            result = subprocess.check_output("wmic baseboard get serialnumber", shell=True, creationflags=CREATE_NO_WINDOW)
            serial = result.decode().split('\n')[1].strip()
            return serial
        else:
            return "GENERIC_MB"
    except:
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
