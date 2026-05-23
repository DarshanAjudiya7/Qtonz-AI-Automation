import os
import subprocess
import uuid
import json
import threading
from datetime import datetime
from typing import List, Dict, Any
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

app = FastAPI(title="AI Android QA Automation API", version="1.0.0")

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_DIR = os.path.join(BASE_DIR, "backend", "uploads")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
SCREENSHOTS_DIR = os.path.join(BASE_DIR, "screenshots")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")

# Ensure directories exist
for folder in [UPLOAD_DIR, LOGS_DIR, SCREENSHOTS_DIR, REPORTS_DIR]:
    os.makedirs(folder, exist_ok=True)

# Mount static files to access reports and screenshots from the UI
app.mount("/screenshots", StaticFiles(directory=SCREENSHOTS_DIR), name="screenshots")
app.mount("/reports", StaticFiles(directory=REPORTS_DIR), name="reports")
app.mount("/logs", StaticFiles(directory=LOGS_DIR), name="logs")

# In-memory test run status tracker
# In production, this would use a database, but for MVP, an in-memory dictionary is perfect.
test_runs: Dict[str, Dict[str, Any]] = {}

class TestRunRequest(BaseModel):
    apk_path: str = ""
    device_id: str = ""
    simulated: bool = True

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/devices")
def get_devices():
    """
    Returns active ADB devices or a mock list if none are connected.
    """
    try:
        # Run adb devices command
        result = subprocess.run(["adb", "devices"], capture_output=True, text=True, timeout=5)
        lines = result.stdout.strip().split("\n")
        devices = []
        for line in lines[1:]: # Skip the first header line
            if line.strip():
                parts = line.split()
                if len(parts) >= 2:
                    devices.append({
                        "id": parts[0],
                        "status": parts[1],
                        "type": "physical" if not parts[0].startswith("emulator-") else "emulator",
                        "model": get_device_model(parts[0])
                    })
        
        # If no devices are found, add mock devices for UI demonstration
        if not devices:
            devices = [
                {
                    "id": "emulator-5554",
                    "status": "device",
                    "type": "emulator",
                    "model": "Pixel 6 (Simulated - Android 13)"
                },
                {
                    "id": "device_samsung_s22",
                    "status": "offline",
                    "type": "physical",
                    "model": "Samsung Galaxy S22 (Simulated)"
                }
            ]
        return {"devices": devices}
    except Exception as e:
        # Fallback if adb is not installed/working
        return {
            "devices": [
                {
                    "id": "emulator-5554",
                    "status": "device",
                    "type": "emulator",
                    "model": "Pixel 6 (Simulated - Android 13)"
                }
            ],
            "warning": f"ADB error: {str(e)}. Displaying simulated devices."
        }

def get_device_model(device_id: str) -> str:
    try:
        result = subprocess.run(["adb", "-s", device_id, "shell", "getprop", "ro.product.model"], 
                                capture_output=True, text=True, timeout=3)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.strip()
    except:
        pass
    return "Android Device"

@app.post("/api/upload-apk")
async def upload_apk(file: UploadFile = File(...)):
    """
    Uploads an APK file to the backend storage.
    """
    if not file.filename.endswith(".apk") and not file.filename.endswith(".zip"):
        # For testing, we also allow zip or other files if users upload mock assets
        pass
    
    file_id = f"{uuid.uuid4().hex[:8]}_{file.filename}"
    file_path = os.path.join(UPLOAD_DIR, file_id)
    
    try:
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        return {
            "filename": file.filename,
            "filepath": file_path,
            "size": len(content),
            "status": "uploaded"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

def run_test_background(run_id: str, apk_path: str, device_id: str, simulated: bool):
    """
    Executes the Python automation run and logs output to a file.
    """
    test_runs[run_id]["status"] = "running"
    test_runs[run_id]["started_at"] = datetime.now().isoformat()
    
    log_file_path = os.path.join(LOGS_DIR, f"run_{run_id}.log")
    
    # Path to python automation script
    script_path = os.path.join(BASE_DIR, "automation", "test_runner.py")
    
    cmd = [
        "python", script_path,
        "--run-id", run_id,
        "--apk-path", apk_path,
        "--device-id", device_id
    ]
    if simulated:
        cmd.append("--simulated")
        
    try:
        with open(log_file_path, "w") as log_file:
            log_file.write(f"=== Starting QA Automation Run: {run_id} ===\n")
            log_file.write(f"Timestamp: {datetime.now().isoformat()}\n")
            log_file.write(f"Command: {' '.join(cmd)}\n\n")
            log_file.flush()
            
            # Start process
            process = subprocess.Popen(
                cmd,
                stdout=log_file,
                stderr=subprocess.STDOUT,
                cwd=BASE_DIR,
                text=True
            )
            
            # Wait for execution to finish
            process.wait()
            
            if process.returncode == 0:
                test_runs[run_id]["status"] = "completed"
            else:
                test_runs[run_id]["status"] = "failed"
                test_runs[run_id]["error"] = f"Exit code {process.returncode}"
                
    except Exception as e:
        test_runs[run_id]["status"] = "failed"
        test_runs[run_id]["error"] = str(e)
        with open(log_file_path, "a") as log_file:
            log_file.write(f"\nCRITICAL ERROR: Exception during execution: {str(e)}\n")
            
    test_runs[run_id]["completed_at"] = datetime.now().isoformat()

@app.post("/api/run-test")
def start_test_run(request: TestRunRequest, background_tasks: BackgroundTasks):
    """
    Triggers the test runner in the background.
    """
    run_id = f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}"
    
    test_runs[run_id] = {
        "id": run_id,
        "status": "queued",
        "apk_path": request.apk_path,
        "device_id": request.device_id,
        "simulated": request.simulated,
        "started_at": None,
        "completed_at": None
    }
    
    background_tasks.add_task(
        run_test_background,
        run_id,
        request.apk_path,
        request.device_id,
        request.simulated
    )
    
    return {"run_id": run_id, "status": "queued"}

@app.get("/api/status/{run_id}")
def get_run_status(run_id: str):
    """
    Retrieves the status of a specific run and returns recent log lines.
    """
    if run_id not in test_runs:
        # Check if logs directory has a historical run log
        log_file = os.path.join(LOGS_DIR, f"run_{run_id}.log")
        if os.path.exists(log_file):
            return {
                "id": run_id,
                "status": "completed", # Or unknown
                "log_preview": read_recent_logs(log_file)
            }
        raise HTTPException(status_code=404, detail="Test run not found")
        
    status_info = test_runs[run_id].copy()
    log_file = os.path.join(LOGS_DIR, f"run_{run_id}.log")
    
    status_info["log_preview"] = read_recent_logs(log_file)
    
    # Try to load full report details if completed
    report_file = os.path.join(REPORTS_DIR, f"report_{run_id}.json")
    if os.path.exists(report_file):
        try:
            with open(report_file, "r") as rf:
                status_info["report"] = json.load(rf)
        except Exception:
            pass
            
    return status_info

def read_recent_logs(filepath: str, max_lines: int = 150) -> List[str]:
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, "r") as f:
            lines = f.readlines()
            return [line.rstrip() for line in lines[-max_lines:]]
    except Exception:
        return []

@app.get("/api/reports")
def list_reports():
    """
    Lists all generated test reports.
    """
    reports = []
    if os.path.exists(REPORTS_DIR):
        for f in os.listdir(REPORTS_DIR):
            if f.startswith("report_") and f.endswith(".json"):
                path = os.path.join(REPORTS_DIR, f)
                try:
                    with open(path, "r") as rf:
                        data = json.load(rf)
                        # Extract quick details
                        reports.append({
                            "id": data.get("id"),
                            "apk_name": data.get("apk_name", "Unknown APK"),
                            "device": data.get("device", "Unknown"),
                            "status": data.get("status", "completed"),
                            "pass_rate": data.get("summary", {}).get("pass_rate", 0),
                            "total_tests": data.get("summary", {}).get("total_tests", 0),
                            "crashes": data.get("summary", {}).get("crashes", 0),
                            "ads_detected": data.get("summary", {}).get("ads_detected", 0),
                            "timestamp": data.get("timestamp"),
                            "html_report_path": f"/reports/report_{data.get('id')}.html"
                        })
                except Exception:
                    pass
    # Sort by timestamp descending
    reports.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return {"reports": reports}

@app.get("/api/reports/{report_id}")
def get_report(report_id: str):
    """
    Fetches the full JSON content of a specific report.
    """
    report_file = os.path.join(REPORTS_DIR, f"report_{report_id}.json")
    if not os.path.exists(report_file):
        raise HTTPException(status_code=404, detail="Report not found")
    try:
        with open(report_file, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read report: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
