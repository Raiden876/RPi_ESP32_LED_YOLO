/*
 * ESP32 LED Lightbulb Control Server via Relay (Arduino/C++)
 * Upload this sketch to ESP32 using Arduino IDE
 * Provides same API as Raspberry Pi version for seamless switching
 * 
 * RELAY WIRING (WEMOS D1R32):
 * - VCC → 3.3V or 5V (depending on relay module)
 * - GND → GND
 * - IN → GPIO14 (pin labeled D5 on WEMOS D1R32)
 * - COM → Live wire from power source
 * - NO (Normally Open) → Live wire to LED lightbulb
 * 
 * SAFETY WARNING:
 * - Always disconnect AC power before wiring!
 * - Use appropriate relay rated for your voltage (120V or 240V)
 * - Ensure proper insulation of all AC connections
 * - Never touch AC connections while powered
 */

#include <WiFi.h>
#include <WebServer.h>
#include <ArduinoJson.h>

// Configuration
const char* WIFI_SSID = "AIC_Weather_Station";        // Change this
const char* WIFI_PASSWORD = "@1C_WeatherStation"; // Change this
const int RELAY_PIN = 14;                         // GPIO14 (D5 on WEMOS D1R32) for relay control
const int SERVER_PORT = 5001;

// Relay Configuration
// Set to true if your relay is ACTIVE LOW (common), false if ACTIVE HIGH
const bool RELAY_ACTIVE_LOW = true;  // Most relay modules are active-low

// Create web server
WebServer server(SERVER_PORT);

// Lightbulb state
struct LightbulbState {
  bool status = false;
  unsigned long lastUpdated = 0;
  int pin = RELAY_PIN;
  String device = "ESP32";
  String relayType = RELAY_ACTIVE_LOW ? "active-low" : "active-high";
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
  
  StaticJsonDocument<512> doc;
  doc["message"] = "ESP32 Lightbulb Control Server (Relay)";
  doc["status"] = "running";
  doc["device"] = "ESP32";
  doc["relay_pin"] = RELAY_PIN;
  doc["relay_type"] = RELAY_ACTIVE_LOW ? "active-low" : "active-high";
  
  JsonObject lightbulbStatusObj = doc.createNestedObject("lightbulb_status");
  lightbulbStatusObj["status"] = lightbulbState.status;
  lightbulbStatusObj["last_updated"] = lightbulbState.lastUpdated;
  lightbulbStatusObj["pin"] = lightbulbState.pin;
  lightbulbStatusObj["device"] = lightbulbState.device;
  lightbulbStatusObj["relay_type"] = lightbulbState.relayType;
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

// Turn lightbulb ON via relay
void handleLedOn() {
  setCORSHeaders();
  
  // For active-low relay: LOW = ON, HIGH = OFF
  // For active-high relay: HIGH = ON, LOW = OFF
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, LOW);  // Activate relay (turn ON lightbulb)
    Serial.printf("[DEBUG] digitalWrite(GPIO%d, LOW) - Relay ON\n", RELAY_PIN);
  } else {
    digitalWrite(RELAY_PIN, HIGH); // Activate relay (turn ON lightbulb)
    Serial.printf("[DEBUG] digitalWrite(GPIO%d, HIGH) - Relay ON\n", RELAY_PIN);
  }
  
  lightbulbState.status = true;
  lightbulbState.lastUpdated = millis();
  
  StaticJsonDocument<256> doc;
  doc["success"] = true;
  doc["message"] = "Lightbulb turned ON";
  
  JsonObject dataObj = doc.createNestedObject("data");
  dataObj["status"] = lightbulbState.status;
  dataObj["last_updated"] = lightbulbState.lastUpdated;
  dataObj["pin"] = lightbulbState.pin;
  dataObj["device"] = lightbulbState.device;
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
  
  Serial.println("✓ Lightbulb turned ON");
}

// Turn lightbulb OFF via relay
void handleLedOff() {
  setCORSHeaders();
  
  // For active-low relay: HIGH = OFF, LOW = ON
  // For active-high relay: LOW = OFF, HIGH = ON
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, HIGH);  // Deactivate relay (turn OFF lightbulb)
    Serial.printf("[DEBUG] digitalWrite(GPIO%d, HIGH) - Relay OFF\n", RELAY_PIN);
  } else {
    digitalWrite(RELAY_PIN, LOW);   // Deactivate relay (turn OFF lightbulb)
    Serial.printf("[DEBUG] digitalWrite(GPIO%d, LOW) - Relay OFF\n", RELAY_PIN);
  }
  
  lightbulbState.status = false;
  lightbulbState.lastUpdated = millis();
  
  StaticJsonDocument<256> doc;
  doc["success"] = true;
  doc["message"] = "Lightbulb turned OFF";
  
  JsonObject dataObj = doc.createNestedObject("data");
  dataObj["status"] = lightbulbState.status;
  dataObj["last_updated"] = lightbulbState.lastUpdated;
  dataObj["pin"] = lightbulbState.pin;
  dataObj["device"] = lightbulbState.device;
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
  
  Serial.println("✓ Lightbulb turned OFF");
}

// Get lightbulb status
void handleLedStatus() {
  setCORSHeaders();
  
  StaticJsonDocument<256> doc;
  doc["success"] = true;
  
  JsonObject dataObj = doc.createNestedObject("data");
  dataObj["status"] = lightbulbState.status;
  dataObj["last_updated"] = lightbulbState.lastUpdated;
  dataObj["pin"] = lightbulbState.pin;
  dataObj["device"] = lightbulbState.device;
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
}

// Toggle lightbulb
void handleLedToggle() {
  setCORSHeaders();
  
  lightbulbState.status = !lightbulbState.status;
  
  Serial.printf("[DEBUG] Toggle: New state = %s\n", lightbulbState.status ? "ON" : "OFF");
  
  // Apply relay logic based on new status
  if (lightbulbState.status) {
    // Turn ON
    if (RELAY_ACTIVE_LOW) {
      digitalWrite(RELAY_PIN, LOW);
      Serial.printf("[DEBUG] digitalWrite(GPIO%d, LOW) - Relay ON\n", RELAY_PIN);
    } else {
      digitalWrite(RELAY_PIN, HIGH);
      Serial.printf("[DEBUG] digitalWrite(GPIO%d, HIGH) - Relay ON\n", RELAY_PIN);
    }
  } else {
    // Turn OFF
    if (RELAY_ACTIVE_LOW) {
      digitalWrite(RELAY_PIN, HIGH);
      Serial.printf("[DEBUG] digitalWrite(GPIO%d, HIGH) - Relay OFF\n", RELAY_PIN);
    } else {
      digitalWrite(RELAY_PIN, LOW);
      Serial.printf("[DEBUG] digitalWrite(GPIO%d, LOW) - Relay OFF\n", RELAY_PIN);
    }
  }
  
  lightbulbState.lastUpdated = millis();
  
  StaticJsonDocument<256> doc;
  doc["success"] = true;
  doc["message"] = String("Lightbulb toggled ") + (lightbulbState.status ? "ON" : "OFF");
  
  JsonObject dataObj = doc.createNestedObject("data");
  dataObj["status"] = lightbulbState.status;
  dataObj["last_updated"] = lightbulbState.lastUpdated;
  dataObj["pin"] = lightbulbState.pin;
  dataObj["device"] = lightbulbState.device;
  
  String response;
  serializeJson(doc, response);
  server.send(200, "application/json", response);
  
  Serial.printf("✓ Lightbulb toggled %s\n", lightbulbState.status ? "ON" : "OFF");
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
  Serial.println("ESP32 Lightbulb Control Server (Relay)");
  Serial.println("============================================================");
  Serial.printf("Device: ESP32\n");
  Serial.printf("Relay Pin: GPIO %d\n", RELAY_PIN);
  Serial.printf("Relay Type: %s\n", RELAY_ACTIVE_LOW ? "Active-Low" : "Active-High");
  Serial.printf("WiFi SSID: %s\n", WIFI_SSID);
  Serial.println("============================================================");
  Serial.println();
  Serial.println("⚠️  SAFETY: Ensure AC wiring is properly insulated!");
  Serial.println();
  
  // Initialize Relay
  pinMode(RELAY_PIN, OUTPUT);
  Serial.printf("[DEBUG] GPIO%d set as OUTPUT\n", RELAY_PIN);
  
  // Start with relay OFF
  if (RELAY_ACTIVE_LOW) {
    digitalWrite(RELAY_PIN, HIGH);  // HIGH = OFF for active-low relay
    Serial.printf("[DEBUG] Initial state: digitalWrite(GPIO%d, HIGH) - Relay OFF\n", RELAY_PIN);
  } else {
    digitalWrite(RELAY_PIN, LOW);   // LOW = OFF for active-high relay
    Serial.printf("[DEBUG] Initial state: digitalWrite(GPIO%d, LOW) - Relay OFF\n", RELAY_PIN);
  }
  
  // Connect to WiFi
  Serial.println("Connecting to WiFi...");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  Serial.println();
  
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("✓ WiFi connected!");
    Serial.printf("IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("Subnet Mask: %s\n", WiFi.subnetMask().toString().c_str());
    Serial.printf("Gateway: %s\n", WiFi.gatewayIP().toString().c_str());
    Serial.printf("DNS: %s\n", WiFi.dnsIP().toString().c_str());
    Serial.println();
    
    // Setup server routes
    server.on("/", HTTP_GET, handleRoot);
    server.on("/led/on", HTTP_POST, handleLedOn);
    server.on("/led/off", HTTP_POST, handleLedOff);
    server.on("/led/status", HTTP_GET, handleLedStatus);
    server.on("/led/toggle", HTTP_POST, handleLedToggle);
    
    // Handle CORS preflight for all routes
    server.on("/", HTTP_OPTIONS, handleOptions);
    server.on("/led/on", HTTP_OPTIONS, handleOptions);
    server.on("/led/off", HTTP_OPTIONS, handleOptions);
    server.on("/led/status", HTTP_OPTIONS, handleOptions);
    server.on("/led/toggle", HTTP_OPTIONS, handleOptions);
    
    server.onNotFound(handleNotFound);
    
    // Start server
    server.begin();
    
    Serial.println("============================================================");
    Serial.println("ESP32 Lightbulb Control Server Running (Relay)");
    Serial.println("============================================================");
    Serial.printf("IP Address: %s\n", WiFi.localIP().toString().c_str());
    Serial.printf("Port: %d\n", SERVER_PORT);
    Serial.printf("Relay Pin: GPIO %d\n", RELAY_PIN);
    Serial.printf("Relay Type: %s\n", RELAY_ACTIVE_LOW ? "Active-Low" : "Active-High");
    Serial.printf("Access at: http://%s:%d\n", WiFi.localIP().toString().c_str(), SERVER_PORT);
    Serial.println("============================================================");
    Serial.println("Waiting for connections...");
    Serial.println();
    
  } else {
    Serial.println("✗ Failed to connect to WiFi");
    Serial.println("Please check your WiFi credentials");
    Serial.println("Server not started");
  }
}

void loop() {
  // Handle client requests
  server.handleClient();
  
  // Optional: Add WiFi reconnection logic
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi connection lost. Reconnecting...");
    WiFi.reconnect();
    delay(5000);
  }
}

