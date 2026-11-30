#include <Arduino.h>
#include <M5Unified.h>
#include <LittleFS.h>
#include "BoxoneStorage.h"
#include "BoxoneExport.h"

#define BOXONE_VERSION "0.4.0"
enum BoxoneMode { DAILY_MODE, SPORT_MODE };
BoxoneMode currentMode = DAILY_MODE;
bool imuAvailable = false;
bool storageAvailable = false;
uint32_t lastSampleUs = 0;
uint32_t lastDisplayMs = 0;
String serialLine;

const char* modeName() { return currentMode == DAILY_MODE ? "DAILY" : "SPORT"; }
uint32_t recordingStartMs = 0;

void startRecording() {
  if (BoxoneStorage::recording) return;
  if (!imuAvailable || !storageAvailable) { Serial.println("ERROR: IMU or storage unavailable"); return; }
  if (!BoxoneStorage::startRecording(currentMode == DAILY_MODE ? 0 : 1))
    Serial.println("ERROR: Cannot start recording (check free space)");
  lastSampleUs = micros();
  recordingStartMs = millis();
}
void stopRecording() { BoxoneStorage::stopRecording(); }
void setMode(BoxoneMode mode) {
  if (BoxoneStorage::recording) { Serial.println("ERROR: Stop before changing mode"); return; }
  currentMode = mode;
  Serial.printf("MODE: %s\n",modeName());
}
void command(String s) {
  s.trim();
  if (s == "INFO") {
    Serial.printf("VERSION: %s\nMODE: %s\nRECORDING: %s\nIMU: %s\n",
      BOXONE_VERSION,modeName(),BoxoneStorage::recording ? "YES":"NO",imuAvailable ? "OK":"ERROR");
    if (storageAvailable) BoxoneExport::info(); else Serial.println("STORAGE: ERROR");
  } else if (s == "LIST") {
    if (storageAvailable) BoxoneExport::listFiles(); else Serial.println("ERROR: Storage unavailable");
  } else if (s.startsWith("EXPORT ")) {
    if (storageAvailable) BoxoneExport::exportFile(s.substring(7));
    else Serial.println("ERROR: Storage unavailable");
  } else if (s.startsWith("DELETE ")) {
    if (storageAvailable) {
      BoxoneExport::deleteFile(s.substring(7));
    } else {
      Serial.println("ERROR: Storage unavailable");
    }
  } else if (s == "START") startRecording();
  else if (s == "STOP") stopRecording();
  else if (s == "MODE DAILY") setMode(DAILY_MODE);
  else if (s == "MODE SPORT") setMode(SPORT_MODE);
  else if (s == "HELP") Serial.println("INFO | LIST | EXPORT filename.bin | MODE DAILY | MODE SPORT | START | STOP");
  else if (!s.isEmpty()) Serial.println("ERROR: Unknown command");
}
void pollSerial() {
  // Non-blocking: do not pause IMU sampling waiting for a newline.
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      if (!serialLine.isEmpty()) { command(serialLine); serialLine = ""; }
    } else if (serialLine.length() < 100) serialLine += c;
    else serialLine = "";
  }
}
void captureIMU() {
  if (!imuAvailable || !BoxoneStorage::recording) return;
  uint32_t now = micros();
  if ((uint32_t)(now - lastSampleUs) < BoxoneStorage::SAMPLE_INTERVAL_US) return;
  lastSampleUs = now;
  float ax,ay,az,gx,gy,gz;
  if (!M5.Imu.getAccel(&ax,&ay,&az) || !M5.Imu.getGyro(&gx,&gy,&gz)) return;
  auto sample = BoxoneStorage::makeSample(now,ax,ay,az,gx,gy,gz);
  BoxoneStorage::writeSample(sample);
}

void displayStatus() {
  static uint32_t lastUpdate = 0;

  if (millis() - lastUpdate < 500) return;
  lastUpdate = millis();

  auto& display = M5.Display;

  const uint16_t PURPLE  = display.color565(170, 65, 255);
  const uint16_t MAGENTA = display.color565(245, 65, 190);
  const uint16_t BLUE    = display.color565(75, 165, 255);
  const uint16_t GREEN   = display.color565(65, 230, 145);
  const uint16_t RED     = display.color565(255, 75, 105);
  const uint16_t GRAY    = display.color565(145, 145, 160);

  bool recording = BoxoneStorage::recording;
  bool sport = currentMode == SPORT_MODE;

  uint32_t elapsedSeconds = recording
  ? (millis() - recordingStartMs) / 1000
  : 0;

uint32_t minutes = elapsedSeconds / 60;
uint32_t seconds = elapsedSeconds % 60;

int battery = M5.Power.getBatteryLevel();
battery = constrain(battery, 0, 100);

  int w = display.width();
  int h = display.height();

  display.fillScreen(TFT_BLACK);
  display.setTextDatum(top_left);

  // BOXONE - encabezado grande
  display.setTextSize(3);
  display.setTextColor(PURPLE);
  display.drawString("BOXONE", 12, 8);

  // Separador
  display.fillRect(12, 38, w - 24, 2, MAGENTA);

  // Modo actual
  display.setTextSize(2);
  display.setTextColor(sport ? MAGENTA : BLUE);
  display.drawString(sport ? "SPORT" : "DAILY", 12, 48);

  // Estado
  display.fillCircle(
    w - 22,
    59,
    7,
    recording ? RED : GREEN
  );

  display.setTextColor(recording ? RED : GREEN);
  display.setTextSize(2);
  display.drawString(
    recording ? "RECORDING" : "READY",
    12,
    77
  );

  // Tiempo de grabación
  display.setTextSize(1);
  display.setTextColor(TFT_WHITE);

  display.drawString(
    "TIME: " + String(minutes) + ":" +
    (seconds < 10 ? "0" : "") + String(seconds),
    12,
    105
  );

  // Batería
  display.setTextColor(battery <= 20 ? RED : GREEN);
  display.drawString(
    "BAT " + String(battery) + "%",
    w - 65,
    105
  );

  // Contador de muestras
  display.setTextColor(GRAY);
  display.drawString(
    "SAMPLES: " + String(BoxoneStorage::sampleCount),
    12,
    119
  );

  // Barra inferior
  display.fillRect(
    0,
    h - 5,
    w,
    5,
    recording ? MAGENTA : PURPLE
  );
}



void setup() {
  Serial.begin(115200);
  auto config = M5.config();
  M5.begin(config);
  M5.Display.setRotation(1);
  imuAvailable = M5.Imu.isEnabled();
  storageAvailable = BoxoneStorage::begin(); // false = no autoformat
  Serial.printf("BOXONE %s IMU:%s STORAGE:%s\n",BOXONE_VERSION,
    imuAvailable?"OK":"ERROR",storageAvailable?"OK":"ERROR");
  Serial.println("HELP for commands");
  lastSampleUs = micros();
  displayStatus();
}
void loop() {
  M5.update();
  pollSerial();
  if (M5.BtnA.wasPressed()) {
    if (BoxoneStorage::recording) stopRecording(); else startRecording();
  }
  if (M5.BtnB.wasPressed()) setMode(currentMode == DAILY_MODE ? SPORT_MODE : DAILY_MODE);
  captureIMU();
  displayStatus();
  delay(1);
}
