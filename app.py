"""
Flask Web Application for Raspberry Pi / ESP32 LED Control
Supports both manual control and YOLO person detection
Auto-detects available device (RPi or ESP32) with dynamic fallback
"""
from flask import Flask, render_template, jsonify, request, Response
from flask_cors import CORS
import json
import os
from datetime import datetime
import requests
import threading
import time
import cv2
import numpy as np
from ultralytics import YOLO

app = Flask(__name__)
CORS(app)  # Enable CORS for cross-origin requests

# LED state storage
led_state = {
    'status': False,
    'mode': 'manual',  # 'manual' or 'auto'
    'last_updated': None,
    'detection_active': False,
    'active_device': None,  # 'rpi' or 'esp32' or None
    'device_name': 'None',
    'leds': []  # Array of individual LED states
}

# Video streaming variables
camera = None
yolo_model = None
camera_lock = threading.Lock()
PERSON_CLASS_ID = 0
confidence_threshold = 0.5
person_detected_global = False
last_detection_time = None
detection_cooldown = 1.0

# Device Configuration
CONFIG = {
    'devices': [
        {
            'name': 'Raspberry Pi',
            'type': 'rpi',
            'ip': os.environ.get('RPI_IP', '192.168.1.100'),
            'port': int(os.environ.get('RPI_PORT', 5001)),
            'available': False,
            'last_check': None
        },
        {
            'name': 'ESP32',
            'type': 'esp32',
            'ip': os.environ.get('ESP32_IP', '172.20.10.2'),
            'port': int(os.environ.get('ESP32_PORT', 5001)),
            'available': False,
            'last_check': None
        }
    ],
    'active_device_index': None,
    'check_interval': 10,  # Check device availability every 10 seconds
    'auto_switch': True  # Automatically switch to available device
}

def initialize_camera():
    """Initialize camera and YOLO model"""
    global camera, yolo_model
    try:
        if camera is None:
            print("Initializing camera...")
            camera = cv2.VideoCapture(0)
            if not camera.isOpened():
                print("✗ Failed to open camera")
                return False
            print("✓ Camera initialized")
        
        if yolo_model is None:
            print("Loading YOLO model (yolo11n.pt)...")
            try:
                yolo_model = YOLO('yolo11n.pt')
                print("✓ YOLO model loaded successfully")
                print(f"✓ Model type: {type(yolo_model)}")
            except Exception as model_error:
                print(f"✗ Error loading YOLO model: {model_error}")
                print("Trying alternative model (yolov8n.pt)...")
                yolo_model = YOLO('yolov8n.pt')
                print("✓ YOLOv8 model loaded")
        
        return True
    except Exception as e:
        print(f"✗ Error initializing camera/YOLO: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_frames():
    """Generate video frames with YOLO detection"""
    global camera, yolo_model, person_detected_global, last_detection_time
    
    if not initialize_camera():
        # Return a black frame with error message
        while True:
            frame = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(frame, "Camera not available", (150, 240),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            ret, buffer = cv2.imencode('.jpg', frame)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            time.sleep(0.1)
    
    fps_start_time = time.time()
    frame_count = 0
    fps = 0
    
    while True:
        with camera_lock:
            success, frame = camera.read()
        
        if not success:
            break
        
        # Calculate FPS
        frame_count += 1
        if frame_count % 30 == 0:
            fps = 30 / (time.time() - fps_start_time)
            fps_start_time = time.time()
        
        try:
            # Run YOLO detection (ALWAYS - to show boxes)
            person_detected = False
            person_count = 0
            
            if yolo_model is not None:
                results = yolo_model(frame, verbose=False)
                
                for result in results:
                    boxes = result.boxes
                    if len(boxes) > 0:
                        print(f"[DEBUG] YOLO found {len(boxes)} objects")
                    
                    for box in boxes:
                        cls = int(box.cls[0])
                        conf = float(box.conf[0])
                        
                        print(f"[DEBUG] Detected class {cls} with confidence {conf:.2f}")
                        
                        if cls == PERSON_CLASS_ID and conf >= confidence_threshold:
                            person_detected = True
                            person_count += 1
                            print(f"[DEBUG] ✓ PERSON #{person_count} detected! Confidence: {conf:.2f}")
                            
                            # Draw bounding box
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
                            
                            # Add label
                            label = f"Person {conf:.2f}"
                            cv2.putText(frame, label, (x1, y1 - 10),
                                      cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Control LED ONLY if detection mode is enabled
                if led_state['detection_active']:
                    current_time = time.time()
                    if (person_detected != person_detected_global and
                        (last_detection_time is None or 
                         current_time - last_detection_time >= detection_cooldown)):
                        
                        person_detected_global = person_detected
                        last_detection_time = current_time
                        
                        # Control LED based on detection
                        if person_detected:
                            print(f"[DETECTION] ✓ Person DETECTED - Turning LED ON ({person_count} person(s))")
                            send_led_command('on')
                        else:
                            print(f"[DETECTION] ✗ No person - Turning LED OFF")
                            send_led_command('off')
            else:
                # Show warning if YOLO not loaded
                cv2.putText(frame, "YOLO MODEL NOT LOADED", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                print("[WARNING] YOLO model is None!")
            
            # Add status overlay
            status_color = (0, 255, 0) if person_detected else (0, 0, 255)
            status_text = "PERSON DETECTED" if person_detected else "NO PERSON"
            cv2.putText(frame, status_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
            
            # Add YOLO status
            yolo_status = "YOLO: ACTIVE" if yolo_model is not None else "YOLO: NOT LOADED"
            yolo_color = (0, 255, 0) if yolo_model is not None else (0, 0, 255)
            cv2.putText(frame, yolo_status, (frame.shape[1] - 250, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, yolo_color, 2)
            
            # Add detection mode status
            mode_text = f"Detection: {'ENABLED' if led_state['detection_active'] else 'DISABLED'}"
            mode_color = (0, 255, 0) if led_state['detection_active'] else (128, 128, 128)
            cv2.putText(frame, mode_text, (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, mode_color, 2)
            
            # Add FPS
            cv2.putText(frame, f"FPS: {fps:.1f}", (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            
            # Add timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cv2.putText(frame, timestamp, (10, frame.shape[0] - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
        except Exception as e:
            print(f"Error in frame processing: {e}")
        
        # Encode frame as JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        frame = buffer.tobytes()
        
        # Yield frame in MJPEG format
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

def check_device_availability(device):
    """Check if a device is available and responding"""
    try:
        url = f"http://{device['ip']}:{device['port']}/"
        response = requests.get(url, timeout=2)
        if response.status_code == 200:
            data = response.json()
            # Check if response indicates ESP32 or RPi
            device_type = data.get('device', '').lower()
            
            # Get LED info if available
            leds = data.get('leds', [])
            led_pins = data.get('led_pins', [])
            num_leds = data.get('num_leds', 1)
            
            return True, device_type, {'leds': leds, 'led_pins': led_pins, 'num_leds': num_leds}
        return False, None, {}
    except:
        return False, None, {}

def get_active_device():
    """Get currently active device configuration"""
    if CONFIG['active_device_index'] is not None:
        return CONFIG['devices'][CONFIG['active_device_index']]
    return None

def send_led_command(action):
    """
    Internal function to send LED command to active device
    Args:
        action: 'on' or 'off'
    Returns:
        bool: True if successful, False otherwise
    """
    # Get active device
    device = get_active_device()
    if not device:
        print(f"[LED] No device available")
        return False
    
    # Update local state
    led_state['status'] = (action == 'on')
    led_state['last_updated'] = datetime.now().isoformat()
    
    # Try to send command to active device
    try:
        device_url = f"http://{device['ip']}:{device['port']}/led/{action}"
        print(f"[LED] Sending {action.upper()} command to {device['name']} at {device_url}")
        response = requests.post(device_url, timeout=5)
        
        if response.status_code == 200:
            print(f"[LED] ✓ Success - {device['name']} responded OK")
            
            # Update LED states from response
            try:
                data = response.json()
                if 'data' in data and isinstance(data['data'], list):
                    led_state['leds'] = data['data']
                    print(f"[LED] Updated {len(data['data'])} LED states")
            except:
                pass
            
            return True
        else:
            print(f"[LED] ✗ Error - {device['name']} returned status {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print(f"[LED] ✗ Timeout connecting to {device['name']}")
        device['available'] = False
        return False
        
    except requests.exceptions.ConnectionError:
        print(f"[LED] ✗ Connection error to {device['name']}")
        device['available'] = False
        return False
    
    except Exception as e:
        print(f"[LED] ✗ Unexpected error: {e}")
        return False

def find_available_device():
    """Find first available device (RPi preferred, ESP32 as fallback)"""
    for idx, device in enumerate(CONFIG['devices']):
        available, device_type, device_info = check_device_availability(device)
        device['available'] = available
        device['last_check'] = datetime.now().isoformat()
        
        if available:
            CONFIG['active_device_index'] = idx
            led_state['active_device'] = device['type']
            led_state['device_name'] = device['name']
            
            # Update LED states from device
            if 'leds' in device_info and device_info['leds']:
                led_state['leds'] = device_info['leds']
                print(f"  - Loaded {len(device_info['leds'])} LED states")
            
            print(f"✓ Active device: {device['name']} at {device['ip']}:{device['port']}")
            if device_info.get('num_leds', 1) > 1:
                print(f"  - Multiple LEDs: {device_info.get('num_leds')} LEDs on GPIO {device_info.get('led_pins', [])}")
            return device
    
    CONFIG['active_device_index'] = None
    led_state['active_device'] = None
    led_state['device_name'] = 'None'
    led_state['leds'] = []
    print("✗ No devices available")
    return None

def device_monitor_thread():
    """Background thread to monitor device availability"""
    while True:
        time.sleep(CONFIG['check_interval'])
        if CONFIG['auto_switch']:
            current_device = get_active_device()
            
            # Check if current device is still available
            if current_device:
                available, _, _ = check_device_availability(current_device)  # Fix: unpack 3 values
                if not available:
                    print(f"✗ {current_device['name']} disconnected, searching for alternative...")
                    find_available_device()
            else:
                # No active device, try to find one
                find_available_device()

# Start device monitoring in background
monitor = threading.Thread(target=device_monitor_thread, daemon=True)
monitor.start()

# Initial device discovery
print("\n" + "="*60)
print("Starting Device Discovery...")
print("="*60)
find_available_device()
print("="*60 + "\n")

@app.route('/')
def index():
    """Render the main control interface"""
    return render_template('index.html')

@app.route('/api/led/status', methods=['GET'])
def get_led_status():
    """Get current LED status"""
    return jsonify({
        'success': True,
        'data': led_state
    })

@app.route('/api/led/control', methods=['POST'])
def control_led():
    """
    Manual LED control endpoint - controls ALL LEDs
    Expected JSON: {'action': 'on'|'off'}
    """
    try:
        data = request.get_json()
        action = data.get('action', '').lower()
        
        if action not in ['on', 'off']:
            return jsonify({
                'success': False,
                'message': 'Invalid action. Use "on" or "off"'
            }), 400
        
        # Get active device
        device = get_active_device()
        if not device:
            return jsonify({
                'success': False,
                'message': 'No device available. Please check RPi/ESP32 connection.',
                'data': led_state
            }), 503
        
        # Update local state
        led_state['status'] = (action == 'on')
        led_state['mode'] = 'manual'
        led_state['last_updated'] = datetime.now().isoformat()
        
        # Try to send command to active device
        try:
            device_url = f"http://{device['ip']}:{device['port']}/led/{action}"
            print(f"[ALL LEDs] Sending {action.upper()} to all LEDs on {device['name']}")
            response = requests.post(device_url, timeout=5)
            
            if response.status_code == 200:
                response_data = response.json()
                
                # Update LED states from device response
                if 'data' in response_data:
                    if isinstance(response_data['data'], list):
                        led_state['leds'] = response_data['data']
                        print(f"[ALL LEDs] ✓ Updated {len(response_data['data'])} LED states")
                
                return jsonify({
                    'success': True,
                    'message': f'All LEDs turned {action.upper()} on {device["name"]}',
                    'data': led_state
                })
            else:
                return jsonify({
                    'success': False,
                    'message': f'{device["name"]} returned error: {response.status_code}',
                    'data': led_state
                }), 500
                
        except requests.exceptions.Timeout:
            device['available'] = False
            find_available_device()
            return jsonify({
                'success': False,
                'message': f'Connection to {device["name"]} timed out.',
                'data': led_state
            }), 504
            
        except requests.exceptions.ConnectionError:
            device['available'] = False
            find_available_device()
            return jsonify({
                'success': False,
                'message': f'Cannot connect to {device["name"]}.',
                'data': led_state
            }), 503
            
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'Error communicating with {device["name"]}: {str(e)}',
                'data': led_state
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500

@app.route('/api/led/individual', methods=['POST'])
def control_individual_led():
    """
    Control individual LED endpoint
    Expected JSON: {'pin': 4, 'state': true/false}
    """
    try:
        data = request.get_json()
        pin = data.get('pin')
        state = data.get('state')
        
        if pin is None or state is None:
            return jsonify({
                'success': False,
                'message': 'Missing pin or state parameter'
            }), 400
        
        # Get active device
        device = get_active_device()
        if not device:
            return jsonify({
                'success': False,
                'message': 'No device available'
            }), 503
        
        # Update local state
        led_state['mode'] = 'manual'
        led_state['last_updated'] = datetime.now().isoformat()
        
        # Try to send command to active device
        try:
            device_url = f"http://{device['ip']}:{device['port']}/led/individual"
            print(f"[LED] Sending individual LED command (GPIO{pin}: {state}) to {device['name']}")
            response = requests.post(device_url, json={'pin': pin, 'state': state}, timeout=5)
            
            if response.status_code == 200:
                print(f"[LED] ✓ Success - GPIO{pin} set to {'ON' if state else 'OFF'}")
                response_data = response.json()
                
                # Update specific LED state in local storage
                if 'data' in response_data:
                    led_data = response_data['data']
                    # Find and update the LED in our state
                    found = False
                    for i, led in enumerate(led_state['leds']):
                        if led.get('pin') == pin:
                            led_state['leds'][i] = led_data
                            found = True
                            break
                    if not found and led_state['leds']:
                        led_state['leds'].append(led_data)
                
                return jsonify({
                    'success': True,
                    'message': f'LED GPIO{pin} turned {"ON" if state else "OFF"}',
                    'data': led_state
                })
            else:
                print(f"[LED] ✗ Error - {device['name']} returned status {response.status_code}")
                return jsonify({
                    'success': False,
                    'message': f'Device returned error: {response.status_code}'
                }), 500
                
        except requests.exceptions.Timeout:
            print(f"[LED] ✗ Timeout connecting to {device['name']}")
            device['available'] = False
            return jsonify({
                'success': False,
                'message': 'Connection timeout'
            }), 504
            
        except requests.exceptions.ConnectionError:
            print(f"[LED] ✗ Connection error to {device['name']}")
            device['available'] = False
            return jsonify({
                'success': False,
                'message': 'Cannot connect to device'
            }), 503
            
        except Exception as e:
            print(f"[LED] ✗ Unexpected error: {e}")
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500

@app.route('/api/detection/toggle', methods=['POST'])
def toggle_detection():
    """Toggle YOLO person detection mode"""
    global person_detected_global, last_detection_time
    
    try:
        data = request.get_json()
        enable = data.get('enable', False)
        
        led_state['detection_active'] = enable
        led_state['mode'] = 'auto' if enable else 'manual'
        led_state['last_updated'] = datetime.now().isoformat()
        
        # Reset detection state when toggling
        if enable:
            # Enabling detection - reset state to allow fresh detection
            person_detected_global = False
            last_detection_time = None
            print("[DETECTION] AI detection ENABLED - State reset")
        else:
            # Disabling detection - reset state
            person_detected_global = False
            last_detection_time = None
            print("[DETECTION] AI detection DISABLED - State reset")
        
        return jsonify({
            'success': True,
            'message': f'Detection mode {"enabled" if enable else "disabled"}',
            'data': led_state
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/detection/status', methods=['POST'])
def update_detection_status():
    """
    Endpoint for YOLO detection script to update LED status
    Expected JSON: {'person_detected': true|false}
    """
    try:
        if not led_state['detection_active']:
            return jsonify({
                'success': False,
                'message': 'Detection mode is not active'
            }), 400
        
        # Get active device
        device = get_active_device()
        if not device:
            return jsonify({
                'success': False,
                'message': 'No device available'
            }), 503
        
        data = request.get_json()
        person_detected = data.get('person_detected', False)
        
        # Update LED based on detection
        action = 'on' if person_detected else 'off'
        led_state['status'] = person_detected
        led_state['last_updated'] = datetime.now().isoformat()
        
        # Send command to active device
        try:
            device_url = f"http://{device['ip']}:{device['port']}/led/{action}"
            response = requests.post(device_url, timeout=5)
            
            return jsonify({
                'success': True,
                'message': f'LED turned {action} on {device["name"]} based on detection',
                'data': led_state
            })
            
        except Exception as e:
            device['available'] = False
            find_available_device()
            return jsonify({
                'success': False,
                'message': f'Error communicating with {device["name"]}: {str(e)}',
                'data': led_state
            }), 500
            
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/config', methods=['GET', 'POST'])
def configure():
    """Get or update device configuration"""
    if request.method == 'GET':
        return jsonify({
            'success': True,
            'data': {
                'devices': CONFIG['devices'],
                'active_device': get_active_device(),
                'auto_switch': CONFIG['auto_switch']
            }
        })
    else:
        try:
            data = request.get_json()
            
            # Update Raspberry Pi config
            if 'raspberry_pi_ip' in data:
                CONFIG['devices'][0]['ip'] = data['raspberry_pi_ip']
            if 'raspberry_pi_port' in data:
                CONFIG['devices'][0]['port'] = int(data['raspberry_pi_port'])
            
            # Update ESP32 config
            if 'esp32_ip' in data:
                CONFIG['devices'][1]['ip'] = data['esp32_ip']
            if 'esp32_port' in data:
                CONFIG['devices'][1]['port'] = int(data['esp32_port'])
            
            # Update auto-switch setting
            if 'auto_switch' in data:
                CONFIG['auto_switch'] = bool(data['auto_switch'])
            
            # Re-check device availability after config change
            find_available_device()
            
            return jsonify({
                'success': True,
                'message': 'Configuration updated',
                'data': {
                    'devices': CONFIG['devices'],
                    'active_device': get_active_device()
                }
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'Error: {str(e)}'
            }), 500

@app.route('/api/devices/scan', methods=['POST'])
def scan_devices():
    """Manually trigger device scan"""
    try:
        device = find_available_device()
        return jsonify({
            'success': True,
            'message': f'Scan complete. Active device: {device["name"] if device else "None"}',
            'data': {
                'devices': CONFIG['devices'],
                'active_device': device
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/devices/switch', methods=['POST'])
def switch_device():
    """Manually switch to specific device"""
    try:
        data = request.get_json()
        device_type = data.get('device_type', '').lower()
        
        # Find device by type
        for idx, device in enumerate(CONFIG['devices']):
            if device['type'] == device_type:
                available, _ = check_device_availability(device)
                if available:
                    CONFIG['active_device_index'] = idx
                    device['available'] = True
                    led_state['active_device'] = device['type']
                    led_state['device_name'] = device['name']
                    return jsonify({
                        'success': True,
                        'message': f'Switched to {device["name"]}',
                        'data': {
                            'active_device': device
                        }
                    })
                else:
                    return jsonify({
                        'success': False,
                        'message': f'{device["name"]} is not available'
                    }), 404
        
        return jsonify({
            'success': False,
            'message': f'Device type "{device_type}" not found'
        }), 404
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/video_feed')
def video_feed():
    """Video streaming route with YOLO detection"""
    return Response(generate_frames(),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Run on all interfaces to be accessible from network
    print("="*60)
    print("Flask Server with Live Camera Feed")
    print("="*60)
    print("Initializing camera and YOLO...")
    initialize_camera()
    print("Starting device monitor thread...")
    print("="*60)
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
