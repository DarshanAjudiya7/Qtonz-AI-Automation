import re
import os
from typing import List, Dict, Any
from pydantic import BaseModel

class CrashRecord(BaseModel):
    timestamp: str
    pid: str
    thread: str
    error_type: str
    error_msg: str
    stack_trace: List[str]

def parse_logcat(logcat_path: str) -> List[CrashRecord]:
    """
    Parses a logcat text file, searches for fatal runtime exceptions,
    ANRs, and crashes, and extracts structured crash records including stack traces.
    """
    if not os.path.exists(logcat_path):
        return []

    crashes = []
    
    with open(logcat_path, "r") as f:
        lines = f.readlines()

    i = 0
    while i < len(lines):
        line = lines[i]
        
        # Check for standard FATAL EXCEPTION signature
        # Format: "05-23 16:07:19.015  8432  8432 E AndroidRuntime: FATAL EXCEPTION: main"
        if "FATAL EXCEPTION:" in line or "AndroidRuntime: FATAL EXCEPTION" in line:
            # Extract timestamp, PID, and thread
            timestamp = ""
            pid = ""
            thread = "unknown"
            
            # Simple regex to extract date-time and process details
            # e.g., "05-23 16:07:19.015  8432  8432"
            time_pid_match = re.match(r"^(\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}\.\d{3})\s+(\d+)\s+(\d+)", line)
            if time_pid_match:
                timestamp = time_pid_match.group(1)
                pid = time_pid_match.group(2)
                
            thread_match = re.search(r"FATAL EXCEPTION:\s*(.*)$", line)
            if thread_match:
                thread = thread_match.group(1).strip()
                
            # Next line usually tells the process name
            # "05-23 16:07:19.015  8432  8432 E AndroidRuntime: Process: com.qapilot.app, PID: 8432"
            i += 1
            process_name = ""
            if i < len(lines) and "Process:" in lines[i]:
                proc_match = re.search(r"Process:\s*([^,]+)", lines[i])
                if proc_match:
                    process_name = proc_match.group(1).strip()
                i += 1
                
            # Next line contains the exception type and message
            # "05-23 16:07:19.016  8432  8432 E AndroidRuntime: java.lang.NullPointerException: Attempt to invoke virtual method..."
            error_type = "UnknownError"
            error_msg = ""
            if i < len(lines):
                exc_line = lines[i]
                # Search for Java exception structure
                exc_match = re.search(r"AndroidRuntime:\s*([\w\.]+Exception):\s*(.*)$", exc_line)
                if exc_match:
                    error_type = exc_match.group(1)
                    error_msg = exc_match.group(2).strip()
                else:
                    # Generic fallback if message format varies
                    parts = exc_line.split("AndroidRuntime:")
                    if len(parts) > 1:
                        error_msg = parts[1].strip()
                i += 1
                
            # Gather stack trace
            stack_trace = []
            while i < len(lines):
                trace_line = lines[i]
                # Stack traces are usually tagged with AndroidRuntime: \tat com.example...
                if "AndroidRuntime" in trace_line and ("\tat " in trace_line or "Caused by:" in trace_line):
                    # Clean up prefix
                    clean_trace = trace_line.split("AndroidRuntime:")[-1].strip()
                    stack_trace.append(clean_trace)
                    i += 1
                else:
                    # End of stack trace block
                    break
                    
            crashes.append(CrashRecord(
                timestamp=timestamp,
                pid=pid,
                thread=thread,
                error_type=error_type,
                error_msg=error_msg,
                stack_trace=stack_trace
            ))
            # Continue scanning from current index
            continue
            
        # Check for ANR (Application Not Responding)
        elif "ANR in" in line:
            timestamp = ""
            time_pid_match = re.match(r"^(\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}\.\d{3})\s+(\d+)", line)
            if time_pid_match:
                timestamp = time_pid_match.group(1)
                
            anr_msg = line.split("ANR in")[-1].strip()
            
            crashes.append(CrashRecord(
                timestamp=timestamp,
                pid="unknown",
                thread="main",
                error_type="ANR (Application Not Responding)",
                error_msg=anr_msg,
                stack_trace=[]
            ))
            
        i += 1
        
    return crashes

if __name__ == "__main__":
    # Test script locally
    import sys
    if len(sys.argv) > 1:
        c = parse_logcat(sys.argv[1])
        print(f"Parsed {len(c)} crashes.")
