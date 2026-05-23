import subprocess
import shutil
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def check_adb_available() -> bool:
    """Checks if adb executable is available in system PATH."""
    return shutil.which("adb") is not None

def list_connected_devices():
    """
    Executes 'adb devices' and returns a list of connected device IDs.
    Returns a mock emulator device if ADB is not installed or no devices are connected.
    """
    if not check_adb_available():
        logging.warning("ADB is not installed or not in PATH. Returning mock device.")
        return [{"id": "emulator-5554 (Simulated)", "status": "device", "simulated": True}]

    try:
        result = subprocess.run(["adb", "devices"], capture_output=True, text=True, timeout=5)
        if result.returncode != 0:
            logging.warning("ADB devices call failed. Returning mock device.")
            return [{"id": "emulator-5554 (Simulated)", "status": "device", "simulated": True}]
        
        lines = result.stdout.strip().split("\n")
        devices = []
        for line in lines[1:]:  # skip 'List of devices attached'
            if line.strip():
                parts = line.split()
                if len(parts) >= 2:
                    devices.append({
                        "id": parts[0],
                        "status": parts[1],
                        "simulated": False
                    })
        
        if not devices:
            logging.info("No real devices connected. Fallback to mock device.")
            return [{"id": "emulator-5554 (Simulated)", "status": "device", "simulated": True}]
            
        return devices
    except Exception as e:
        logging.error(f"Error checking adb devices: {str(e)}")
        return [{"id": "emulator-5554 (Simulated)", "status": "device", "simulated": True}]

if __name__ == "__main__":
    devices = list_connected_devices()
    print("Found Devices:")
    for d in devices:
        print(f" - {d['id']} [{d['status']}] (Simulated: {d['simulated']})")
