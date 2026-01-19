"""
Raspberry Pi 5 LED Lightbulb Control Server via Relay
Runs on the Raspberry Pi to control GPIO pins connected to relay module

RELAY WIRING:
- VCC → 5V (Pin 2 or 4)
- GND → GND (Pin 6, 9, 14, 20, 25, 30, 34, or 39)
- IN → GPIO17 (Pin 11)
- COM → Live wire from power source
- NO (Normally Open) → Live wire to LED lightbulb

SAFETY WARNING:
- Always disconnect AC power before wiring!
- Use appropriate relay rated for your voltage (120V or 240V)
- Ensure proper insulation of all AC connections
- Never touch AC connections while powered
"""
from flask import Flask, jsonify, request
import RPi.GPIO as GPIO
import os
from datetime import datetime

app = Flask(__name__)

# GPIO Configuration for Relay
RELAY_PIN = 17  # GPIO pin 17 (Physical pin 11) - connected to relay IN pin

# Relay Configuration
# Set to True if your relay is ACTIVE LOW (common), False if ACTIVE HIGH
RELAY_ACTIVE_LOW = True  # Most relay modules are active-low

GPIO.setmode(GPIO.BCM)  # Use BCM pin numbering
GPIO.setwarnings(False)
GPIO.setup(RELAY_PIN, GPIO.OUT)

# Initialize relay to OFF state
if RELAY_ACTIVE_LOW:
    GPIO.output(RELAY_PIN, GPIO.HIGH)  # HIGH = OFF for active-low relay
else:
    GPIO.output(RELAY_PIN, GPIO.LOW)   # LOW = OFF for active-high relay

# Lightbulb State
lightbulb_state = {
    'status': False,
    'last_updated': None,
    'pin': RELAY_PIN,
    'device': 'Raspberry Pi',
    'relay_type': 'active-low' if RELAY_ACTIVE_LOW else 'active-high'
}

@app.route('/')
def index():
    """Health check endpoint"""
    return jsonify({
        'message': 'Raspberry Pi Lightbulb Control Server (Relay)',
        'status': 'running',
        'device': 'Raspberry Pi',
        'relay_pin': RELAY_PIN,
        'relay_type': 'active-low' if RELAY_ACTIVE_LOW else 'active-high',
        'lightbulb_status': lightbulb_state
    })

@app.route('/led/on', methods=['POST'])
def led_on():
    """Turn lightbulb ON via relay"""
    try:
        # For active-low relay: LOW = ON, HIGH = OFF
        # For active-high relay: HIGH = ON, LOW = OFF
        if RELAY_ACTIVE_LOW:
            GPIO.output(RELAY_PIN, GPIO.LOW)  # Activate relay (turn ON lightbulb)
        else:
            GPIO.output(RELAY_PIN, GPIO.HIGH) # Activate relay (turn ON lightbulb)
        
        lightbulb_state['status'] = True
        lightbulb_state['last_updated'] = datetime.now().isoformat()
        
        return jsonify({
            'success': True,
            'message': 'Lightbulb turned ON',
            'data': lightbulb_state
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/led/off', methods=['POST'])
def led_off():
    """Turn lightbulb OFF via relay"""
    try:
        # For active-low relay: HIGH = OFF, LOW = ON
        # For active-high relay: LOW = OFF, HIGH = ON
        if RELAY_ACTIVE_LOW:
            GPIO.output(RELAY_PIN, GPIO.HIGH)  # Deactivate relay (turn OFF lightbulb)
        else:
            GPIO.output(RELAY_PIN, GPIO.LOW)   # Deactivate relay (turn OFF lightbulb)
        
        lightbulb_state['status'] = False
        lightbulb_state['last_updated'] = datetime.now().isoformat()
        
        return jsonify({
            'success': True,
            'message': 'Lightbulb turned OFF',
            'data': lightbulb_state
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/led/status', methods=['GET'])
def get_status():
    """Get current lightbulb status"""
    return jsonify({
        'success': True,
        'data': lightbulb_state
    })

@app.route('/led/toggle', methods=['POST'])
def toggle_led():
    """Toggle lightbulb state"""
    try:
        # Toggle based on current state
        new_status = not lightbulb_state['status']
        
        if new_status:
            # Turn ON
            if RELAY_ACTIVE_LOW:
                GPIO.output(RELAY_PIN, GPIO.LOW)
            else:
                GPIO.output(RELAY_PIN, GPIO.HIGH)
        else:
            # Turn OFF
            if RELAY_ACTIVE_LOW:
                GPIO.output(RELAY_PIN, GPIO.HIGH)
            else:
                GPIO.output(RELAY_PIN, GPIO.LOW)
        
        lightbulb_state['status'] = new_status
        lightbulb_state['last_updated'] = datetime.now().isoformat()
        
        return jsonify({
            'success': True,
            'message': f'Lightbulb toggled {"ON" if new_status else "OFF"}',
            'data': lightbulb_state
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

def cleanup():
    """Cleanup GPIO on exit"""
    GPIO.cleanup()
    print("GPIO cleanup completed")

if __name__ == '__main__':
    try:
        print(f"Starting Raspberry Pi Lightbulb Control Server (Relay) on port 5001")
        print(f"Relay Pin: GPIO {RELAY_PIN}")
        print(f"Relay Type: {'Active-Low' if RELAY_ACTIVE_LOW else 'Active-High'}")
        print(f"Initial lightbulb state: OFF")
        print(f"\n⚠️  SAFETY: Ensure AC wiring is properly insulated!")
        
        # Run on all interfaces
        app.run(host='0.0.0.0', port=5001, debug=False)
    except KeyboardInterrupt:
        print("\nShutting down...")
        cleanup()
    except Exception as e:
        print(f"Error: {e}")
        cleanup()
