import cv2
import numpy as np
import os
import logging

def compare_ui(baseline_path: str, actual_path: str, output_diff_path: str) -> tuple:
    """
    Compares two screenshots using OpenCV.
    Draws red bounding boxes around differences and saves the result to output_diff_path.
    Returns (similarity_score, list_of_anomalies).
    """
    if not os.path.exists(baseline_path) or not os.path.exists(actual_path):
        logging.error(f"Cannot compare: missing files. Baseline: {baseline_path}, Actual: {actual_path}")
        return 0.0, []

    # Read images
    img1 = cv2.imread(baseline_path)
    img2 = cv2.imread(actual_path)
    
    if img1 is None or img2 is None:
        logging.error("Failed to read images with OpenCV.")
        return 0.0, []

    # Ensure they have the same size (resize if necessary)
    if img1.shape != img2.shape:
        logging.warning("Baseline and actual image sizes mismatch. Resizing actual to baseline size.")
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]))

    # Convert to grayscale
    gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
    gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

    # Compute absolute difference
    diff = cv2.absdiff(gray1, gray2)

    # Threshold the diff image to get a binary mask of differences
    _, thresh = cv2.threshold(diff, 15, 255, cv2.THRESH_BINARY)

    # Dilate the thresholded image to fill in gaps and group close changes
    kernel = np.ones((5, 5), np.uint8)
    dilated = cv2.dilate(thresh, kernel, iterations=2)

    # Find contours of differences
    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    anomalies = []
    annotated_img = img2.copy()
    
    # Calculate similarity score: fraction of matching pixels
    total_pixels = gray1.shape[0] * gray1.shape[1]
    non_zero_diff_pixels = cv2.countNonZero(thresh)
    similarity_score = 1.0 - (non_zero_diff_pixels / total_pixels)

    for i, contour in enumerate(contours):
        area = cv2.contourArea(contour)
        # Filter out minor pixel variations (noise threshold)
        if area > 100:
            x, y, w, h = cv2.boundingRect(contour)
            
            # Record coordinates
            anomalies.append({
                "anomaly_id": f"anomaly_{i}",
                "x": int(x),
                "y": int(y),
                "width": int(w),
                "height": int(h),
                "area": float(area),
                "severity": "high" if area > 2000 else "medium"
            })
            
            # Draw red bounding box and label
            cv2.rectangle(annotated_img, (x, y), (x + w, y + h), (0, 0, 255), 2)
            cv2.putText(
                annotated_img, 
                f"Diff #{i}", 
                (x, max(y - 5, 15)), 
                cv2.FONT_HERSHEY_SIMPLEX, 
                0.4, 
                (0, 0, 255), 
                1
            )

    # Save the annotated diff image if there are anomalies
    if anomalies:
        os.makedirs(os.path.dirname(output_diff_path), exist_ok=True)
        cv2.imwrite(output_diff_path, annotated_img)
        logging.info(f"UI comparison completed. Generated diff with {len(anomalies)} anomalies at: {output_diff_path}")
    else:
        logging.info("UI comparison completed. No significant differences detected.")

    return float(similarity_score), anomalies

if __name__ == "__main__":
    # Test stub
    print("UI Comparator Loaded successfully.")
