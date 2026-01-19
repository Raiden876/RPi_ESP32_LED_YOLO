"""
YOLO Person Detection Script
Detects persons using laptop camera and controls LED via Flask API
Supports both same network and different network configurations
"""
import cv2
import numpy as np
from ultralytics import YOLO
import requests
import time
import os
from datetime import datetime
import argparse

class PersonDetector:
    def __init__(self, flask_server_url='http://localhost:5000', confidence_threshold=0.5):
        """
        Initialize the person detector
        
        Args:
            flask_server_url: URL of the Flask control server
            confidence_threshold: Minimum confidence for person detection (0-1)
        """
        self.flask_server_url = flask_server_url
        self.confidence_threshold = confidence_threshold
        self.person_detected = False
        self.last_detection_time = None
        self.detection_cooldown = 1.0  # Seconds between API calls
        
        # Load YOLO model
        print("Loading YOLO model...")
        try:
            # Try YOLOv8n (nano) for faster performance
            self.model = YOLO('yolo11n.pt')
            print("✓ YOLO model loaded successfully")
        except Exception as e:
            print(f"✗ Error loading YOLO model: {e}")
            print("The model will be downloaded on first run if not available")
            raise
        
        # Person class ID in COCO dataset
        self.PERSON_CLASS_ID = 0
        
        # Initialize video capture
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            raise Exception("Cannot open camera")
        
        print(f"✓ Camera initialized")
        print(f"✓ Flask server: {self.flask_server_url}")
        print(f"✓ Confidence threshold: {self.confidence_threshold}")
    
    def check_detection_enabled(self):
        """Check if detection mode is enabled on the server"""
        try:
            response = requests.get(
                f"{self.flask_server_url}/api/led/status",
                timeout=5
            )
            if response.status_code == 200:
                data = response.json()
                return data.get('data', {}).get('detection_active', False)
        except Exception as e:
            print(f"Warning: Cannot check detection status: {e}")
        return False
    
    def send_detection_status(self, person_detected):
        """Send detection status to Flask server"""
        try:
            response = requests.post(
                f"{self.flask_server_url}/api/detection/status",
                json={'person_detected': person_detected},
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    print(f"✓ LED updated: {'ON' if person_detected else 'OFF'}")
                    return True
                else:
                    print(f"✗ Server error: {data.get('message')}")
            else:
                print(f"✗ HTTP Error {response.status_code}")
                
        except requests.exceptions.Timeout:
            print("✗ Connection timeout")
        except requests.exceptions.ConnectionError:
            print("✗ Cannot connect to server")
        except Exception as e:
            print(f"✗ Error: {e}")
        
        return False
    
    def detect_person(self, frame):
        """
        Detect person in frame using YOLO
        
        Returns:
            tuple: (person_detected: bool, annotated_frame: np.array)
        """
        # Run YOLO inference
        results = self.model(frame, verbose=False)
        
        # Check if person is detected
        person_detected = False
        annotated_frame = frame.copy()
        
        for result in results:
            boxes = result.boxes
            for box in boxes:
                # Get class ID and confidence
                cls = int(box.cls[0])
                conf = float(box.conf[0])
                
                # Check if it's a person with sufficient confidence
                if cls == self.PERSON_CLASS_ID and conf >= self.confidence_threshold:
                    person_detected = True
                    
                    # Draw bounding box
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    
                    # Add label
                    label = f"Person {conf:.2f}"
                    cv2.putText(annotated_frame, label, (x1, y1 - 10),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        return person_detected, annotated_frame
    
    def run(self, show_video=True):
        """
        Main detection loop
        
        Args:
            show_video: Whether to display video window
        """
        print("\n" + "="*60)
        print("YOLO Person Detection Started")
        print("="*60)
        print("Press 'q' to quit")
        print("Press 's' to take a screenshot")
        print("="*60 + "\n")
        
        frame_count = 0
        fps_start_time = time.time()
        fps = 0
        
        try:
            while True:
                # Read frame
                ret, frame = self.cap.read()
                if not ret:
                    print("Failed to grab frame")
                    break
                
                # Calculate FPS
                frame_count += 1
                if frame_count % 30 == 0:
                    fps = 30 / (time.time() - fps_start_time)
                    fps_start_time = time.time()
                
                # Check if detection is enabled
                detection_enabled = self.check_detection_enabled()
                
                # Detect person
                person_detected, annotated_frame = self.detect_person(frame)
                
                # Update LED if detection status changed and enough time has passed
                current_time = time.time()
                if (detection_enabled and 
                    person_detected != self.person_detected and
                    (self.last_detection_time is None or 
                     current_time - self.last_detection_time >= self.detection_cooldown)):
                    
                    self.person_detected = person_detected
                    self.last_detection_time = current_time
                    self.send_detection_status(person_detected)
                
                # Add status overlay
                status_color = (0, 255, 0) if person_detected else (0, 0, 255)
                status_text = "PERSON DETECTED" if person_detected else "NO PERSON"
                cv2.putText(annotated_frame, status_text, (10, 30),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
                
                # Add detection mode status
                mode_text = f"Detection: {'ENABLED' if detection_enabled else 'DISABLED'}"
                mode_color = (0, 255, 0) if detection_enabled else (128, 128, 128)
                cv2.putText(annotated_frame, mode_text, (10, 60),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, mode_color, 2)
                
                # Add FPS
                cv2.putText(annotated_frame, f"FPS: {fps:.1f}", (10, 90),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                
                # Add timestamp
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cv2.putText(annotated_frame, timestamp, (10, annotated_frame.shape[0] - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                
                # Show frame
                if show_video:
                    cv2.imshow('YOLO Person Detection', annotated_frame)
                
                # Handle keyboard input
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    print("\nQuitting...")
                    break
                elif key == ord('s'):
                    filename = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
                    cv2.imwrite(filename, annotated_frame)
                    print(f"Screenshot saved: {filename}")
                
        except KeyboardInterrupt:
            print("\nInterrupted by user")
        finally:
            # Cleanup
            self.cap.release()
            cv2.destroyAllWindows()
            print("Detection stopped")

def main():
    parser = argparse.ArgumentParser(description='YOLO Person Detection for LED Control')
    parser.add_argument('--server', type=str, default='http://localhost:5000',
                       help='Flask server URL (default: http://localhost:5000)')
    parser.add_argument('--confidence', type=float, default=0.5,
                       help='Confidence threshold for detection (0-1, default: 0.5)')
    parser.add_argument('--no-video', action='store_true',
                       help='Run without video window (headless mode)')
    
    args = parser.parse_args()
    
    try:
        detector = PersonDetector(
            flask_server_url=args.server,
            confidence_threshold=args.confidence
        )
        detector.run(show_video=not args.no_video)
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0

if __name__ == '__main__':
    exit(main())
