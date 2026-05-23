import subprocess
import sys
import time
import os
import signal

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def start_services():
    print("="*60)
    print(" 🚀 STARTING AI ANDROID QA AUTOMATION SYSTEM 🚀 ")
    print("="*60)
    
    # 1. Start backend (FastAPI)
    print("[System] Launching FastAPI backend on http://localhost:8000...")
    backend_cmd = [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000"]
    backend_process = subprocess.Popen(
        backend_cmd,
        cwd=BASE_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    # 2. Wait for backend to boot up
    time.sleep(2)
    
    # 3. Start frontend (Vite React App)
    print("[System] Launching React Dashboard on http://localhost:5173...")
    frontend_dir = os.path.join(BASE_DIR, "frontend")
    # Use npm.cmd on Windows, npm on Unix
    npm_cmd = "npm.cmd" if os.name == 'nt' else "npm"
    frontend_process = subprocess.Popen(
        [npm_cmd, "run", "dev"],
        cwd=frontend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1
    )
    
    print("\n" + "="*60)
    print(" SERVICES RUNNING ")
    print("="*60)
    print("  ● Backend REST API:    http://localhost:8000")
    print("  ● API Swagger Docs:    http://localhost:8000/docs")
    print("  ● Frontend Dashboard:  http://localhost:5173")
    print("="*60)
    print("Press Ctrl+C to terminate both servers cleanly.\n")

    # Helper function to stream process output in background or print
    try:
        while True:
            # We just sleep and check if processes are alive
            if backend_process.poll() is not None:
                print("[Error] Backend process terminated unexpectedly!")
                break
            if frontend_process.poll() is not None:
                print("[Error] Frontend process terminated unexpectedly!")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[System] Shutting down services...")
    finally:
        # Terminate processes
        backend_process.terminate()
        frontend_process.terminate()
        try:
            backend_process.wait(timeout=3)
            frontend_process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            backend_process.kill()
            frontend_process.kill()
        print("[System] Servers closed cleanly.")

if __name__ == "__main__":
    start_services()
