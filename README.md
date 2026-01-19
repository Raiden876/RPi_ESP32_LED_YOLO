# ESP32 LED Control with YOLO Person Detection

Compact IoT setup: control an LED on an ESP32 via a Flask web UI and optional YOLOv8 person detection.

## What it does
- Manual LED control from a web interface (Flask).
- Auto LED control when YOLO detects a person (camera + laptop).
- ESP32 runs a lightweight HTTP LED server.

## Hardware
- ESP32 dev board, LED, 220Ω resistor, jumper wires.
- Wiring: LED anode → 220Ω → GPIO2 (or another free GPIO). LED cathode → GND.

## Quick setup

ESP32 (LED server)
1. Flash MicroPython or Arduino firmware and deploy a small HTTP endpoint that toggles the LED.
2. Example: expose POST /api/led with JSON {"state":"on"/"off"} on port 5001.
3. Ensure ESP32 is on the same network as the laptop.

Laptop (Flask web UI)
1. Create and activate venv, then install:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements_server.txt
   ```
2. Set `RPI_IP` (ESP32_IP) and `RPI_PORT` env vars or configure UI.
3. Run: `python app.py` → open `http://localhost:5000`

YOLO detection (optional)
1. In activated venv: `pip install -r requirements_yolo.txt`
2. Run detection: `python yolo_detection.py --server http://<laptop-ip>:5000`
3. Toggle "Auto Detection" in the web UI.

## Usage
- Manual: use web UI to turn LED ON/OFF.
- Auto: YOLO script controls LED when person detected.

## Troubleshooting (brief)
- Can't reach ESP32: ping its IP, check AP/network, verify server running.
- GPIO issues: use a different GPIO or test with simple blink sketch.
- Camera: test with OpenCV (`cv2.VideoCapture(0).isOpened()`).

## Project files
- `app.py` — Flask web UI
- `esp32_led_server.*` — ESP32 server (MicroPython/Arduino sketch)
- `yolo_detection.py` — YOLOv8 detection script
- `requirements_*.txt`, `templates/index.html`

License: for educational use.
