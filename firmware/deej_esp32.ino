/*
 * DEEJ Sound Controller - ESP32 WiFi
 * Generado por DEEJ Configurator
 */

#include <WiFi.h>
#include <WiFiUdp.h>

const char* WIFI_SSID     = "BILLIE";
const char* WIFI_PASSWORD = "Fernando06";
const char* HOST_IP       = "192.168.100.26";
const int   UDP_PORT      = 16990;

const int SLIDER_PINS[3] = {34, 35, 32};
const int ENC_CLK        = 25;
const int ENC_DT         = 26;
const int ENC_BTN        = 27;

const int   SEND_INTERVAL_MS  = 50;
const int   ADC_SAMPLES       = 8;
const int   NOISE_THRESHOLD   = 8;
const int   ENC_STEP          = 40;
const int   DEBOUNCE_MS       = 200;

WiFiUDP udp;

int sliderValues[3]     = {0, 0, 0};
int lastSliderValues[3] = {-1, -1, -1};
int  encValue     = 512;
int  lastEncValue = -1;
bool isMuted      = false;
bool lastMuted    = false;
volatile int  encRaw  = 0;
int           lastCLK = HIGH;
unsigned long lastBtnPress = 0;
unsigned long lastSendTime = 0;

void setup() {
  Serial.begin(115200);
  pinMode(ENC_CLK, INPUT_PULLUP);
  pinMode(ENC_DT,  INPUT_PULLUP);
  pinMode(ENC_BTN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(ENC_CLK), handleEncoder, CHANGE);
  Serial.printf("Conectando a %s", WIFI_SSID);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.printf("WiFi conectado. IP: %s\n", WiFi.localIP().toString().c_str());
  udp.begin(UDP_PORT);
}

void IRAM_ATTR handleEncoder() {
  int clk = digitalRead(ENC_CLK);
  int dt  = digitalRead(ENC_DT);
  if (clk != lastCLK) {
    if (dt != clk) encRaw++;
    else encRaw--;
    lastCLK = clk;
  }
}

int readSlider(int pin) {
  long sum = 0;
  for (int i = 0; i < ADC_SAMPLES; i++) sum += analogRead(pin);
  return map(sum / ADC_SAMPLES, 0, 4095, 0, 1023);
}

void loop() {
  if (digitalRead(ENC_BTN) == LOW) {
    unsigned long now = millis();
    if (now - lastBtnPress > DEBOUNCE_MS) {
      isMuted = !isMuted;
      lastBtnPress = now;
    }
  }
  if (encRaw != 0) {
    noInterrupts();
    int ticks = encRaw;
    encRaw = 0;
    interrupts();
    encValue += ticks * ENC_STEP;
    encValue = constrain(encValue, 0, 1023);
  }
  if (millis() - lastSendTime >= SEND_INTERVAL_MS) {
    lastSendTime = millis();
    bool changed = false;
    for (int i = 0; i < 3; i++) {
      int v = readSlider(SLIDER_PINS[i]);
      if (abs(v - lastSliderValues[i]) > NOISE_THRESHOLD) {
        sliderValues[i] = v;
        changed = true;
      }
    }
    if (encValue != lastEncValue) changed = true;
    if (isMuted  != lastMuted)    changed = true;
    if (changed) {
      for (int i = 0; i < 3; i++) lastSliderValues[i] = sliderValues[i];
      lastEncValue = encValue;
      lastMuted    = isMuted;
      int muteVal = isMuted ? 1023 : 0;
      char msg[64];
      snprintf(msg, sizeof(msg), "%d|%d|%d|%d|%d\n",
               sliderValues[0], sliderValues[1], sliderValues[2],
               encValue, muteVal);
      udp.beginPacket(HOST_IP, UDP_PORT);
      udp.print(msg);
      udp.endPacket();
    }
  }
}
