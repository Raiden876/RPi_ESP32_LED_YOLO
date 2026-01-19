"""
ESP32 LED Control Server (MicroPython)
Upload this file to ESP32 as main.py
Provides same API as Raspberry Pi version for seamless switching
"""

import sys
import socket
import json
import time

# Platform-specific imports
if sys.platform == "esp32":
    import network
    from machine import Pin
    import gc
else:
    print("Error: This script requires MicroPython on ESP32")
    print(f"Current platform: {sys.platform}")
    print("If you're on regular Python, use rpi_led_server.py instead")
    exit(1)

# Configuration
LED_PIN = 2  # Built-in LED on most ESP32 boards (GPIO2)
PORT = 5001
WIFI_SSID = "AIC_Weather_Station"  # Change this
WIFI_PASSWORD = "@1C_WeatherStation"  # Change this

# Initialize LED
led = Pin(LED_PIN, Pin.OUT)
led.value(0)  # Start with LED off

# LED state
led_state = {
    'status': False,
    'last_updated': None,
    'pin': LED_PIN,
    'device': 'ESP32'
}

def connect_wifi():
    """Connect to WiFi network"""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    if not wlan.isconnected():
        print('Connecting to WiFi...')
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        
        # Wait for connection
        max_wait = 20
        while max_wait > 0:
            if wlan.isconnected():
                break
            max_wait -= 1
            print('.', end='')
            time.sleep(1)
    
    if wlan.isconnected():
        print('\nWiFi connected!')
        config = wlan.ifconfig()
        print(f'IP address: {config[0]}')
        print(f'Subnet mask: {config[1]}')
        print(f'Gateway: {config[2]}')
        print(f'DNS: {config[3]}')
        return config[0]
    else:
        print('\nFailed to connect to WiFi')
        return None

def send_response(conn, status_code, body, content_type='application/json'):
    """Send HTTP response"""
    if content_type == 'application/json':
        body_str = json.dumps(body)
    else:
        body_str = body
    
    response = f'HTTP/1.1 {status_code}\r\n'
    response += f'Content-Type: {content_type}\r\n'
    response += 'Access-Control-Allow-Origin: *\r\n'
    response += 'Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n'
    response += f'Content-Length: {len(body_str)}\r\n'
    response += 'Connection: close\r\n'
    response += '\r\n'
    response += body_str
    
    conn.send(response.encode())

def handle_request(request):
    """Parse and handle HTTP request"""
    try:
        lines = request.split(b'\r\n')
        if not lines:
            return None, None
        
        request_line = lines[0].decode()
        parts = request_line.split(' ')
        if len(parts) < 2:
            return None, None
        
        method = parts[0]
        path = parts[1]
        
        return method, path
    except:
        return None, None

def led_on():
    """Turn LED on"""
    led.value(1)
    led_state['status'] = True
    led_state['last_updated'] = time.time()
    return {
        'success': True,
        'message': 'LED turned ON',
        'data': led_state.copy()
    }

def led_off():
    """Turn LED off"""
    led.value(0)
    led_state['status'] = False
    led_state['last_updated'] = time.time()
    return {
        'success': True,
        'message': 'LED turned OFF',
        'data': led_state.copy()
    }

def get_status():
    """Get current LED status"""
    return {
        'success': True,
        'data': led_state.copy()
    }

def toggle_led():
    """Toggle LED state"""
    if led.value():
        return led_off()
    else:
        return led_on()

def handle_options(conn):
    """Handle CORS preflight request"""
    response = 'HTTP/1.1 200 OK\r\n'
    response += 'Access-Control-Allow-Origin: *\r\n'
    response += 'Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n'
    response += 'Access-Control-Allow-Headers: Content-Type\r\n'
    response += 'Content-Length: 0\r\n'
    response += '\r\n'
    conn.send(response.encode())

def run_server(ip_address):
    """Main server loop"""
    addr = socket.getaddrinfo('0.0.0.0', PORT)[0][-1]
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(addr)
    s.listen(5)
    
    print('=' * 60)
    print('ESP32 LED Control Server Running')
    print('=' * 60)
    print(f'IP Address: {ip_address}')
    print(f'Port: {PORT}')
    print(f'LED Pin: GPIO {LED_PIN}')
    print(f'Access at: http://{ip_address}:{PORT}')
    print('=' * 60)
    print('Waiting for connections...\n')
    
    while True:
        try:
            conn, addr = s.accept()
            print(f'Connection from {addr}')
            
            request = conn.recv(1024)
            method, path = handle_request(request)
            
            # Handle CORS preflight
            if method == 'OPTIONS':
                handle_options(conn)
                conn.close()
                continue
            
            # Route handling
            if path == '/':
                # Health check
                response_data = {
                    'message': 'ESP32 LED Control Server',
                    'status': 'running',
                    'device': 'ESP32',
                    'led_pin': LED_PIN,
                    'led_status': led_state
                }
                send_response(conn, '200 OK', response_data)
                
            elif path == '/led/on' and method == 'POST':
                response_data = led_on()
                send_response(conn, '200 OK', response_data)
                print('✓ LED turned ON')
                
            elif path == '/led/off' and method == 'POST':
                response_data = led_off()
                send_response(conn, '200 OK', response_data)
                print('✓ LED turned OFF')
                
            elif path == '/led/status' and method == 'GET':
                response_data = get_status()
                send_response(conn, '200 OK', response_data)
                
            elif path == '/led/toggle' and method == 'POST':
                response_data = toggle_led()
                send_response(conn, '200 OK', response_data)
                print(f'✓ LED toggled {"ON" if led_state["status"] else "OFF"}')
                
            else:
                # 404 Not Found
                response_data = {
                    'success': False,
                    'message': 'Not Found'
                }
                send_response(conn, '404 Not Found', response_data)
            
            conn.close()
            gc.collect()  # Free memory
            
        except OSError as e:
            print(f'Connection error: {e}')
            if conn:
                conn.close()
        except Exception as e:
            print(f'Error: {e}')
            if conn:
                conn.close()

def main():
    """Main entry point"""
    print('\n' + '=' * 60)
    print('ESP32 LED Control Server')
    print('=' * 60)
    print(f'Device: ESP32')
    print(f'LED Pin: GPIO {LED_PIN}')
    print(f'WiFi SSID: {WIFI_SSID}')
    print('=' * 60 + '\n')
    
    # Connect to WiFi
    ip_address = connect_wifi()
    
    if ip_address:
        print('\n✓ Ready to accept connections')
        print(f'Configure your web interface to use: http://{ip_address}:{PORT}\n')
        
        # Run server
        try:
            run_server(ip_address)
        except KeyboardInterrupt:
            print('\n\nShutting down...')
            led.value(0)  # Turn off LED
            print('LED turned off')
            print('Server stopped')
    else:
        print('\n✗ Cannot start server without WiFi connection')
        print('Please check your WiFi credentials in the script')

if __name__ == '__main__':
    main()
