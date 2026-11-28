#pragma once
#include <Arduino.h>
#include <LittleFS.h>
#include <cstring>
#include "BoxoneStorage.h"
namespace BoxoneExport {
inline void info() {
  Serial.printf("TOTAL: %u\nUSED: %u\nFREE: %u\nSAMPLE_SIZE: %u\n",
    (unsigned)LittleFS.totalBytes(),(unsigned)LittleFS.usedBytes(),
    (unsigned)BoxoneStorage::freeBytes(),(unsigned)sizeof(BoxoneStorage::Sample));
}
inline void listFiles() {
  Serial.println("FILES:");
  File root = LittleFS.open("/");
  if (root && root.isDirectory()) {
    File file = root.openNextFile();
    while (file) {
      if (!file.isDirectory()) Serial.printf("%s,%u\n",file.name(),(unsigned)file.size());
      file.close();
      file = root.openNextFile();
    }
  }
  Serial.println("END LIST");
}
inline void exportFile(String filename) {
  if (BoxoneStorage::recording) { Serial.println("ERROR: Stop recording first"); return; }
  filename.trim();
  if (filename.isEmpty() || filename.indexOf("..") >= 0 || filename.indexOf('/') >= 0) {
    Serial.println("ERROR: Invalid filename"); return;
  }
  filename = "/" + filename;
  File file = LittleFS.open(filename,"r");
  if (!file || file.isDirectory()) { Serial.println("ERROR: File not found"); return; }
  BoxoneStorage::FileHeader h;
  if (file.readBytes((char*)&h,sizeof(h)) != sizeof(h) ||
      memcmp(h.magic,BoxoneStorage::FILE_MAGIC,4) != 0 ||
      h.version != BoxoneStorage::FILE_VERSION ||
      h.sampleSize != sizeof(BoxoneStorage::Sample) ||
      (file.size() - sizeof(h)) % sizeof(BoxoneStorage::Sample) != 0) {
    Serial.println("ERROR: Not a valid V0.4 file (legacy files are not changed)");
    file.close(); return;
  }
  Serial.println("BEGIN CSV");
  Serial.println("time_us,ax,ay,az,gx,gy,gz");
  BoxoneStorage::Sample s;
  while (file.available() >= (int)sizeof(s)) {
    if (file.readBytes((char*)&s,sizeof(s)) != sizeof(s)) break;
    Serial.printf("%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",
      (unsigned long)s.timeUs,s.ax/2000.f,s.ay/2000.f,s.az/2000.f,
      s.gx/16.f,s.gy/16.f,s.gz/16.f);
    delay(0);
  }
  file.close();
  Serial.println("END CSV");
}
inline void deleteFile(String filename) {
  if (BoxoneStorage::recording) {
    Serial.println("ERROR: Stop recording before deleting");
    return;
  }

  filename.trim();

  // Evitar rutas y nombres invalidos
  if (filename.isEmpty() ||
      filename.indexOf("..") >= 0 ||
      filename.indexOf('/') >= 0 ||
      filename.indexOf('\\') >= 0) {
    Serial.println("ERROR: Invalid filename");
    return;
  }

  // Solo permitir eliminar grabaciones antiguas conocidas.
  const char* allowedFiles[] = {
    "daily_1.bin", "daily_2.bin", "daily_3.bin", "daily_4.bin",
    "daily_v3_1.bin", "daily_v3_2.bin", "daily_v3_3.bin",
    "daily_v3_4.bin", "daily_v3_5.bin", "daily_v3_6.bin",
    "daily_v3_7.bin",
    "sport_v3_1.bin", "sport_v3_2.bin",
    "sport_v3_3.bin", "sport_v3_4.bin"
  };

  bool allowed = false;

  for (const char* allowedFile : allowedFiles) {
    if (filename == allowedFile) {
      allowed = true;
      break;
    }
  }

  if (!allowed) {
    Serial.println("ERROR: File not in legacy deletion list");
    return;
  }

  String path = "/" + filename;

  File file = LittleFS.open(path, "r");

  if (!file || file.isDirectory()) {
    Serial.println("ERROR: File not found");
    return;
  }

  file.close();

  if (LittleFS.remove(path)) {
    Serial.printf("DELETED: %s\n", filename.c_str());
  } else {
    Serial.println("ERROR: Could not delete file");
  }
}
}
