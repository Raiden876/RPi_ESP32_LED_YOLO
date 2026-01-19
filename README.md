# Raspberry Pi 5 LED Control with YOLO Person Detection

A compact IoT setup to control an LED on a Raspberry Pi via a Flask web UI and optional YOLOv8 person detection.

## What it does
- Manual LED control from a web interface (Flask).
- Auto LED control when YOLO detects a person (camera + laptop).
- Simple HTTP API between laptop and Raspberry Pi.

## Hardware
- Raspberry Pi 5, LED, 220Ω resistor, jumper wires.
- Wiring: LED anode → 220Ω → GPIO17 (BCM 17, physical pin 11). LED cathode → GND.

## Quick setup

Raspberry Pi (server)
1. Update and install Python + GPIO:
   ```bash
   sudo apt update && sudo apt upgrade -y
   sudo apt install python3 python3-pip python3-rpi.gpio -y
   ```
2. Copy `rpi_led_server.py` and `requirements_rpi.txt` to Pi.
3. Install dependencies and run:
   ```bash
   pip3 install -r requirements_rpi.txt
   python3 rpi_led_server.py
   ```

Laptop (Flask web UI)
1. Create and activate venv, then install:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements_server.txt
   ```
2. Set `RPI_IP` and `RPI_PORT` env vars or configure UI.
3. Run: `python app.py` → open `http://localhost:5000`

YOLO detection (optional)
1. In activated venv: `pip install -r requirements_yolo.txt`
2. Run detection: `python yolo_detection.py --server http://<server-ip>:5000`
3. Toggle "Auto Detection" in the web UI.

## Usage
- Manual mode: use web UI controls to turn LED ON/OFF.
- Auto mode: YOLO script controls LED when person is detected.

## Troubleshooting (brief)
- Can't reach Pi: ping `<rpi-ip>`, check ufw and server process.
- GPIO issues: add user to gpio group or run with sudo for testing.
- Camera: test with OpenCV (`cv2.VideoCapture(0).isOpened()`).

## Project files
- `app.py` — Flask web UI
- `rpi_led_server.py` — Raspberry Pi LED server
- `yolo_detection.py` — YOLOv8 detection script
- `requirements_*.txt`, `templates/index.html`

License: for educational use.
