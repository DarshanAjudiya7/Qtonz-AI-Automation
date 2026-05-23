import os
import sys
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(BASE_DIR)

def verify_all():
    logging.info("=== Running QA System Integration Verification ===")
    
    # 1. Paths
    run_id = "verify_run_01"
    apk_path = os.path.join(BASE_DIR, "backend", "uploads", "test_app_mock.apk")
    
    # Create mock APK file for verification if not exists
    os.makedirs(os.path.dirname(apk_path), exist_ok=True)
    with open(apk_path, "w") as f:
        f.write("mock apk file contents")
        
    device_id = "Pixel_6_Verify"
    
    # 2. Run the test_runner in simulation mode
    from automation.test_runner import run_simulated_test
    
    try:
        run_simulated_test(run_id, apk_path, device_id)
        logging.info("Step 1: Test Runner script executed successfully.")
    except Exception as e:
        logging.error(f"Test runner execution failed: {str(e)}")
        sys.exit(1)
        
    # 3. Assertions
    # A. Check screenshots exist
    screens_dir = os.path.join(BASE_DIR, "screenshots", run_id)
    assert os.path.exists(screens_dir), "Screenshots directory not created!"
    
    expected_screens = [
        "baseline_launch_page.png", "actual_launch_page.png",
        "baseline_login_page.png", "actual_login_page.png", "diff_login_page.png",
        "baseline_dashboard.png", "actual_dashboard.png",
        "baseline_settings_page.png", "actual_settings_page.png"
    ]
    for s in expected_screens:
        path = os.path.join(screens_dir, s)
        assert os.path.exists(path), f"Screenshot {s} is missing at {path}!"
    logging.info("Step 2: Visual screenshots and OpenCV diff images verified successfully.")
    
    # B. Check logcat log exists
    logcat_path = os.path.join(BASE_DIR, "logs", f"run_{run_id}_logcat.log")
    assert os.path.exists(logcat_path), "Logcat log file not found!"
    logging.info("Step 3: ADB Logcat dump file verified successfully.")
    
    # C. Check report output exists
    reports_dir = os.path.join(BASE_DIR, "reports")
    json_report = os.path.join(reports_dir, f"report_{run_id}.json")
    html_report = os.path.join(reports_dir, f"report_{run_id}.html")
    
    assert os.path.exists(json_report), "JSON report file not found!"
    assert os.path.exists(html_report), "HTML visual report file not found!"
    logging.info("Step 4: JSON and HTML report files verified successfully.")
    
    # D. Assert on contents of report
    with open(json_report, "r") as jf:
        report = json.load(jf)
        
    assert report["id"] == run_id, "Report run_id mismatch!"
    assert report["apk_name"] == "test_app_mock.apk", "Report APK name mismatch!"
    assert report["device"] == device_id, "Report device ID mismatch!"
    assert report["status"] == "failed", "Report status should be 'failed' due to crash!"
    
    # Summary stats
    summary = report["summary"]
    assert summary["total_tests"] == 4, "Should have 4 test steps!"
    assert summary["crashes"] == 1, "Should have flagged exactly 1 crash!"
    assert summary["ads_detected"] == 1, "Should have flagged exactly 1 ad!"
    
    # Steps detailed check
    steps = report["steps"]
    # Login page step should have layout_anomalies
    login_step = next(s for s in steps if s["step_name"] == "Login Page")
    assert len(login_step["layout_anomalies"]) > 0, "Login page step should have layout anomalies!"
    
    # Dashboard step should have ads
    dashboard_step = next(s for s in steps if s["step_name"] == "Dashboard")
    assert len(dashboard_step["ads_detected"]) > 0, "Dashboard step should have detected ads!"
    
    # Check crashes
    crashes = report["crashes"]
    assert len(crashes) == 1, "Crashes block should contain 1 crash!"
    assert crashes[0]["error_type"] == "java.lang.NullPointerException", "Crash should be NullPointerException!"
    assert len(crashes[0]["stack_trace"]) > 0, "Stack trace should not be empty!"
    
    logging.info("Step 5: Report assertions passed. Visual layout anomalies, ads detection, and crash stack traces are fully verified.")
    
    print("\n" + "="*50)
    print(" INTEGRATION VERIFICATION PASSED SUCCESSFULLY! ")
    print("="*50)
    print(f"Total Steps:   {summary['total_tests']}")
    print(f"Pass Rate:     {summary['pass_rate']}%")
    print(f"Crashes Found: {summary['crashes']}")
    print(f"Ads Flagged:   {summary['ads_detected']}")
    print("="*50 + "\n")

if __name__ == "__main__":
    verify_all()
