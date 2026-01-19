#!/bin/bash
# Raspberry Pi LED Server Startup Script

echo "========================================"
echo "Raspberry Pi LED Control Server"
echo "========================================"
echo ""

# Check if running on Raspberry Pi
if ! command -v raspi-config &> /dev/null; then
    echo "Warning: This script should run on Raspberry Pi"
fi

# Check if GPIO library is installed
python3 -c "import RPi.GPIO" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing RPi.GPIO library..."
    pip3 install RPi.GPIO
fi

# Check if Flask is installed
python3 -c "import flask" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "Installing requirements..."
    pip3 install -r requirements_rpi.txt
fi

# Get Raspberry Pi IP address
IP_ADDRESS=$(hostname -I | awk '{print $1}')

echo ""
echo "========================================"
echo "Starting LED Control Server..."
echo "========================================"
echo "Server IP: $IP_ADDRESS"
echo "Server Port: 5001"
echo "LED GPIO Pin: 17 (Physical Pin 11)"
echo ""
echo "Server will be accessible at:"
echo "  http://$IP_ADDRESS:5001"
echo ""
echo "Press Ctrl+C to stop the server"
echo "========================================"
echo ""

# Run the server
python3 rpi_led_server.py
