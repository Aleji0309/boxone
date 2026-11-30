#pragma once
#include <Arduino.h>
#include <LittleFS.h>
#include <math.h>

namespace BoxoneStorage {
constexpr uint32_t MIN_FREE_BYTES = 102400;
constexpr uint32_t SAMPLE_INTERVAL_US = 40000;
constexpr char FILE_MAGIC[4] = {'B','X','O','4'};
constexpr uint8_t FILE_VERSION = 1;

struct __attribute__((packed)) FileHeader {
  char magic[4];
  uint8_t version;
  uint8_t mode;
  uint16_t sampleSize;
  uint32_t intervalUs;
};
struct __attribute__((packed)) Sample {
  uint32_t timeUs;
  int16_t ax, ay, az, gx, gy, gz;
};
static_assert(sizeof(FileHeader) == 12, "Header must be 12 bytes");
static_assert(sizeof(Sample) == 16, "Sample must be 16 bytes");

inline File recordingFile;
inline bool recording = false;
inline uint32_t sampleCount = 0;
inline String activeFilename;
inline bool mounted = false;
inline uint32_t lastFlushMs = 0;

inline bool begin() {
  mounted = LittleFS.begin(false, "/littlefs", 10, "spiffs"); // NEVER format
  return mounted;
}
inline size_t freeBytes() {
  if (!mounted) return 0;
  size_t total = LittleFS.totalBytes(), used = LittleFS.usedBytes();
  return total > used ? total - used : 0;
}
inline int16_t encode(float value, float scale) {
  if (!isfinite(value)) return 0;
  float n = value * scale;
  if (n > 32767.f) return 32767;
  if (n < -32768.f) return -32768;
  return static_cast<int16_t>(roundf(n));
}
inline Sample makeSample(uint32_t t, float ax,float ay,float az,float gx,float gy,float gz) {
  return {t,encode(ax,2000),encode(ay,2000),encode(az,2000),
          encode(gx,16),encode(gy,16),encode(gz,16)};
}
inline void stopRecording() {
  if (!recording) return;
  recordingFile.flush();
  recordingFile.close();
  recording = false;
  Serial.printf("STOPPED: %s SAMPLES: %lu\n", activeFilename.c_str(), (unsigned long)sampleCount);
}
inline bool startRecording(uint8_t mode) {
  if (!mounted || recording || mode > 1 || freeBytes() < MIN_FREE_BYTES + 4096) return false;
  const char* prefix = mode == 0 ? "daily_v4" : "sport_v4";
  String filename;
  bool found = false;
  for (int i=1; i<=999; ++i) {
    filename = "/" + String(prefix) + "_" + String(i) + ".bin";
    if (!LittleFS.exists(filename)) { found=true; break; }
  }
  if (!found) return false;
  File f = LittleFS.open(filename, "w");
  if (!f) return false;
  FileHeader h = {{'B','X','O','4'},FILE_VERSION,mode,sizeof(Sample),SAMPLE_INTERVAL_US};
  if (f.write((const uint8_t*)&h,sizeof(h)) != sizeof(h)) {
    f.close();
    LittleFS.remove(filename); // Only newly created file
    return false;
  }
  recordingFile = f;
  activeFilename = filename;
  sampleCount = 0;
  lastFlushMs = millis();
  recording = true;
  Serial.printf("STARTED: %s\n",filename.c_str());
  return true;
}
inline bool writeSample(const Sample& s) {
  if (!recording) return false;
  // Check periodically rather than calling filesystem usage every 40ms.
  if ((sampleCount % 128 == 0) && freeBytes() < MIN_FREE_BYTES + 4096) {
    Serial.println("ERROR: Low storage");
    stopRecording();
    return false;
  }
  if (recordingFile.write((const uint8_t*)&s,sizeof(s)) != sizeof(s)) {
    Serial.println("ERROR: Write failed");
    stopRecording();
    return false;
  }
  ++sampleCount;
  if (millis() - lastFlushMs >= 5000) {
    recordingFile.flush();
    lastFlushMs = millis();
  }
  return true;
}
}
