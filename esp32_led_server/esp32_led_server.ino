/*
 * ESP32 Multi-LED Control Server
 * Upload this sketch to ESP32 using Arduino IDE
 * Provides same API as Raspberry Pi version for seamless switching
 * 
 * LED WIRING:
 * - Connect LEDs to GPIO pins as specified in LED_PINS array
 * - Use appropriate current-limiting resistors for LEDs
 * - Ensure correct polarity for LEDs (anode/cathode)
 * 
 * SAFETY WARNING:
 * - Always disconnect power before wiring!
 * - Use appropriate resistors for your LEDs
 * - Ensure proper insulation of all connections
 * - Never touch connections while powered
 */

#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>

// Configuration
//const char* WIFI_SSID = "AIC_Weather_Station";        
//const char* WIFI_PASSWORD = "@1C_WeatherStation";     
const char* WIFI_SSID = "Raiden";        
const char* WIFI_PASSWORD = "HY6nb69.?B";     
const int SERVER_PORT = 5001;

// Multiple LED Configuration
const int LED_PINS[] = {4, 5, 17, 18, 19, 21, 22, 23, 26};
const int NUM_LEDS = sizeof(LED_PINS) / sizeof(LED_PINS[0]);

// LED states (true = ON, false = OFF)
bool ledStates[9] = {false, false, false, false, false, false, false, false, false};

// Create web server
WebServer server(SERVER_PORT);

// Lightbulb state
struct LightbulbState {
  bool status = false;
  unsigned long lastUpdated = 0;
  String device = "ESP32";
  int numLeds = NUM_LEDS;
} lightbulbState;

// CORS headers
void setCORSHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "Content-Type");
}

// Handle CORS preflight
void handleOptions() {
  setCORSHeaders();
  server.send(200, "text/plain", "");
}

// Root endpoint - Health check
void handleRoot() {
  setCORSHeaders();
  
  StaticJsonDocument<1024> doc;
  doc["message"] = "ESP32 Multi-LED Control Server";
  doc["status"] = "running";
  doc["device"] = "ESP32";
  doc["num_leds"] = NUM_LEDS;
  
  JsonArray ledPinsArray = doc.createNestedArray("led_pins");
  for (int i = 0; i < NUM_LEDS; i++) {
    ledPinsArray.add(LED_PINS[i]);
  }
  
  JsonArray ledsArray = doc.createNestedArray("leds");
  for (int i = 0; i < NUM_LEDS; i++) {
    JsonObject ledObj = ledsArray.createNestedObject();
    ledObj["pin"] = LED_PINS[i];
    ledObj["status"] = ledStates[i];
    ledObj["index"] = i;
  }
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

// Turn all LEDs ON
void handleLedOn() {
  setCORSHeaders();
  
  Serial.println("[ALL LEDs] Turning ON all LEDs...");
  for (int i = 0; i < NUM_LEDS; i++) {
    digitalWrite(LED_PINS[i], HIGH);
    ledStates[i] = true;
    Serial.printf("  GPIO%d: ON\n", LED_PINS[i]);
  }
  
  lightbulbState.status = true;
  lightbulbState.lastUpdated = millis();
  
  StaticJsonDocument<1024> doc;
  doc["success"] = true;
  doc["message"] = "All LEDs turned ON";
  
  JsonArray dataArray = doc.createNestedArray("data");
  for (int i = 0; i < NUM_LEDS; i++) {
    JsonObject ledObj = dataArray.createNestedObject();
    ledObj["pin"] = LED_PINS[i];
    ledObj["status"] = ledStates[i];
    ledObj["index"] = i;
  }
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
  
  Serial.println("✓ All LEDs turned ON");
}

// Turn all LEDs OFF
void handleLedOff() {
  setCORSHeaders();
  
  Serial.println("[ALL LEDs] Turning OFF all LEDs...");
  for (int i = 0; i < NUM_LEDS; i++) {
    digitalWrite(LED_PINS[i], LOW);
    ledStates[i] = false;
    Serial.printf("  GPIO%d: OFF\n", LED_PINS[i]);
  }
  
  lightbulbState.status = false;
  lightbulbState.lastUpdated = millis();
  
  StaticJsonDocument<1024> doc;
  doc["success"] = true;
  doc["message"] = "All LEDs turned OFF";
  
  JsonArray dataArray = doc.createNestedArray("data");
  for (int i = 0; i < NUM_LEDS; i++) {
    JsonObject ledObj = dataArray.createNestedObject();
    ledObj["pin"] = LED_PINS[i];
    ledObj["status"] = ledStates[i];
    ledObj["index"] = i;
  }
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
  
  Serial.println("✓ All LEDs turned OFF");
}

// Get all LED status
void handleLedStatus() {
  setCORSHeaders();
  
  StaticJsonDocument<1024> doc;
  doc["success"] = true;
  
  JsonArray dataArray = doc.createNestedArray("data");
  for (int i = 0; i < NUM_LEDS; i++) {
    JsonObject ledObj = dataArray.createNestedObject();
    ledObj["pin"] = LED_PINS[i];
    ledObj["status"] = ledStates[i];
    ledObj["index"] = i;
  }
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

// Toggle all LEDs
void handleLedToggle() {
  setCORSHeaders();
  
  // Toggle global state
  lightbulbState.status = !lightbulbState.status;
  
  Serial.printf("[ALL LEDs] Toggle: New state = %s\n", lightbulbState.status ? "ON" : "OFF");
  
  for (int i = 0; i < NUM_LEDS; i++) {
    digitalWrite(LED_PINS[i], lightbulbState.status ? HIGH : LOW);
    ledStates[i] = lightbulbState.status;
    Serial.printf("  GPIO%d: %s\n", LED_PINS[i], lightbulbState.status ? "ON" : "OFF");
  }
  
  lightbulbState.lastUpdated = millis();
  
  StaticJsonDocument<1024> doc;
  doc["success"] = true;
  doc["message"] = String("All LEDs toggled ") + (lightbulbState.status ? "ON" : "OFF");
  
  JsonArray dataArray = doc.createNestedArray("data");
  for (int i = 0; i < NUM_LEDS; i++) {
    JsonObject ledObj = dataArray.createNestedObject();
    ledObj["pin"] = LED_PINS[i];
    ledObj["status"] = ledStates[i];
    ledObj["index"] = i;
  }
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
  
  Serial.printf("✓ All LEDs toggled %s\n", lightbulbState.status ? "ON" : "OFF");
}

// Control individual LED
void handleIndividualLed() {
  setCORSHeaders();
  
  if (!server.hasArg("plain")) {
    StaticJsonDocument<128> doc;
    doc["success"] = false;
    doc["message"] = "No body received";
    
    String response;
    serializeJson(doc, response);
    server.send(400, "application/json", response);
    return;
  }
  
  String body = server.arg("plain");
  StaticJsonDocument<256> reqDoc;
  DeserializationError error = deserializeJson(reqDoc, body);
  
  if (error) {
    StaticJsonDocument<128> doc;
    doc["success"] = false;
    doc["message"] = "Invalid JSON";
    
    String response;
    serializeJson(doc, response);
    server.send(400, "application/json", response);
    return;
  }
  
  int pin = reqDoc["pin"];
  bool state = reqDoc["state"];
  
  // Find LED index
  int ledIndex = -1;
  for (int i = 0; i < NUM_LEDS; i++) {
    if (LED_PINS[i] == pin) {
      ledIndex = i;
      break;
    }
  }
  
  if (ledIndex == -1) {
    StaticJsonDocument<128> doc;
    doc["success"] = false;
    doc["message"] = "Invalid GPIO pin";
    
    String response;
    serializeJson(doc, response);
    server.send(400, "application/json", response);
    return;
  }
  
  // Control LED
  digitalWrite(pin, state ? HIGH : LOW);
  ledStates[ledIndex] = state;
  
  Serial.printf("[Individual LED] GPIO%d set to %s\n", pin, state ? "ON" : "OFF");
  
  StaticJsonDocument<256> doc;
  doc["success"] = true;
  doc["message"] = String("LED GPIO") + String(pin) + " turned " + (state ? "ON" : "OFF");
  
  JsonObject dataObj = doc.createNestedObject("data");
  dataObj["pin"] = pin;
  dataObj["status"] = state;
  dataObj["index"] = ledIndex;
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

// Handle 404
void handleNotFound() {
  setCORSHeaders();
  
  StaticJsonDocument<128> doc;
  doc["success"] = false;
  doc["message"] = "Not Found";
  
  String response;
  serializeJson(doc, response);
  server.send(404, "application/json", response);
}

void setup() {
  // Initialize Serial
  Serial.begin(115200);
  delay(1000);
  
  Serial.println();
  Serial.println("============================================================");
  Serial.println("ESP32 Multi-LED Control Server");
  Serial.println("============================================================");
  Serial.printf("Device: ESP32\n");
  Serial.printf("Number of LEDs: %d\n", NUM_LEDS);
  Serial.print("LED Pins: ");
  for (int i = 0; i < NUM_LEDS; i++) {
    Serial.printf("GPIO%d", LED_PINS[i]);
    if (i < NUM_LEDS - 1) Serial.print(", ");
  }
  Serial.println();
  Serial.printf("WiFi SSID: %s\n", WIFI_SSID);
  Serial.printf("WiFi Password: %s\n", WIFI_PASSWORD); // ⚠️ Remove after debugging
  Serial.println("============================================================");
  Serial.println();
  
  // Initialize all LED pins
  Serial.println("Initializing LED pins...");
  for (int i = 0; i < NUM_LEDS; i++) {
    pinMode(LED_PINS[i], OUTPUT);
    digitalWrite(LED_PINS[i], LOW);
    ledStates[i] = false;
    Serial.printf("  GPIO%d: OUTPUT, Initial state: OFF\n", LED_PINS[i]);
  }
  Serial.println("✓ All LED pins initialized");
  Serial.println();
  
  // Connect to WiFi with improved error handling
  Serial.println("Connecting to WiFi...");
  Serial.printf("SSID: '%s'\n", WIFI_SSID);
  Serial.printf("Password length: %d characters\n", strlen(WIFI_PASSWORD));
  
  // Disconnect any previous connection
  WiFi.disconnect(true);
  delay(1000);
  
  // Set WiFi mode
  WiFi.mode(WIFI_STA);
  delay(100);
  
  // Start connection
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  int maxAttempts = 40; // 20 seconds total
  
  while (WiFi.status() != WL_CONNECTED && attempts < maxAttempts) {
    delay(500);
    Serial.print(".");
    attempts++;
    
    // Print detailed status every 10 attempts (5 seconds)
    if (attempts % 10 == 0) {
      Serial.println();
      Serial.printf("Status: %d | Attempt: %d/%d\n", WiFi.status(), attempts, maxAttempts);
      
      // WiFi.status() codes:
      // 0 = WL_IDLE_STATUS
      // 1 = WL_NO_SSID_AVAIL (SSID not found)
      // 3 = WL_CONNECTED
      // 4 = WL_CONNECT_FAILED (Wrong password)
      // 6 = WL_DISCONNECTED
      
      if (WiFi.status() == 1) {
        Serial.println("⚠️  ERROR: SSID not found! Check if WiFi network name is correct.");
      } else if (WiFi.status() == 4) {
        Serial.println("⚠️  ERROR: Connection failed! Check if password is correct.");
      }
    }
  }
  Serial.println();
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("✓ WiFi connected!");
    Serial.printf("IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("Subnet Mask: %s\n", WiFi.subnetMask().toString().c_str());
    Serial.printf("Gateway: %s\n", WiFi.gatewayIP().toString().c_str());
    Serial.printf("DNS: %s\n", WiFi.dnsIP().toString().c_str());
    Serial.printf("RSSI: %d dBm\n", WiFi.RSSI());
    Serial.println();
    
    // Setup server routes
    server.on("/", HTTP_GET, handleRoot);
    server.on("/led/on", HTTP_POST, handleLedOn);
    server.on("/led/off", HTTP_POST, handleLedOff);
    server.on("/led/status", HTTP_GET, handleLedStatus);
    server.on("/led/toggle", HTTP_POST, handleLedToggle);
    server.on("/led/individual", HTTP_POST, handleIndividualLed);
    
    // Handle CORS preflight for all routes
    server.on("/", HTTP_OPTIONS, handleOptions);
    server.on("/led/on", HTTP_OPTIONS, handleOptions);
    server.on("/led/off", HTTP_OPTIONS, handleOptions);
    server.on("/led/status", HTTP_OPTIONS, handleOptions);
    server.on("/led/toggle", HTTP_OPTIONS, handleOptions);
    server.on("/led/individual", HTTP_OPTIONS, handleOptions);
    
    server.onNotFound(handleNotFound);
    
    // Start server
    server.begin();
    
    Serial.println("============================================================");
    Serial.println("ESP32 Multi-LED Control Server Running");
    Serial.println("============================================================");
    Serial.printf("IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("Port: %d\n", SERVER_PORT);
    Serial.printf("Number of LEDs: %d\n", NUM_LEDS);
    Serial.printf("Access at: http://%s:%d\n", WiFi.localIP().toString().c_str(), SERVER_PORT);
    Serial.println("============================================================");
    Serial.println("Waiting for connections...");
    Serial.println();
    
  } else {
    Serial.println("============================================================");
    Serial.println("✗ FAILED TO CONNECT TO WiFi");
    Serial.println("============================================================");
    Serial.println("Troubleshooting steps:");
    Serial.println("1. Verify WiFi SSID is correct (case-sensitive)");
    Serial.println("2. Verify WiFi password is correct (case-sensitive)");
    Serial.println("3. Check if WiFi network is 2.4GHz (ESP32 doesn't support 5GHz)");
    Serial.println("4. Move ESP32 closer to WiFi router");
    Serial.println("5. Check if WiFi network has MAC address filtering enabled");
    Serial.println("6. Try restarting WiFi router");
    Serial.println();
    Serial.printf("Current SSID: '%s'\n", WIFI_SSID);
    Serial.printf("Current Password: '%s'\n", WIFI_PASSWORD);
    Serial.printf("WiFi Status Code: %d\n", WiFi.status());
    Serial.println("============================================================");
    Serial.println("Server NOT started - Fix WiFi credentials and restart ESP32");
    Serial.println("============================================================");
  }
}

void loop() {
  // Only handle client requests if WiFi is connected
  if (WiFi.status() == WL_CONNECTED) {
    server.handleClient();
  } else {
    // WiFi disconnected - try to reconnect
    static unsigned long lastReconnectAttempt = 0;
    unsigned long currentMillis = millis();
    
    // Attempt reconnection every 10 seconds
    if (currentMillis - lastReconnectAttempt >= 10000) {
      lastReconnectAttempt = currentMillis;
      Serial.println("WiFi connection lost. Attempting to reconnect...");
      
      WiFi.disconnect();
      delay(100);
      WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
      
      // Wait up to 5 seconds for connection
      int attempts = 0;
      while (WiFi.status() != WL_CONNECTED && attempts < 10) {
        delay(500);
        Serial.print(".");
        attempts++;
      }
      Serial.println();
      
      if (WiFi.status() == WL_CONNECTED) {
        Serial.println("✓ WiFi reconnected!");
        Serial.printf("IP Address: %s\n", WiFi.localIP().toString().c_str());
      } else {
        Serial.printf("✗ Reconnection failed. Status: %d\n", WiFi.status());
      }
    }
  }
  
  delay(10); // Small delay to prevent watchdog issues
}
