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

struct __attribute__((packed)) LegacySample {
    uint32_t timeMs;
    float ax, ay, az;
    float gx, gy, gz;
};

static_assert(sizeof(LegacySample) == 28,
              "Invalid legacy sample size");

inline void exportFile(String filename) {

    if (BoxoneStorage::recording) {
        Serial.println("ERROR: Stop recording first");
        return;
    }

    filename.trim();

    if (filename.isEmpty() ||
        filename.indexOf("..") >= 0 ||
        filename.indexOf('/') >= 0 ||
        filename.indexOf('\\') >= 0) {

        Serial.println("ERROR: Invalid filename");
        return;
    }

    File file = LittleFS.open("/" + filename, "r");

    if (!file || file.isDirectory()) {
        Serial.println("ERROR: File not found");
        return;
    }

    bool isModern =
        filename.startsWith("daily_v4_") ||
        filename.startsWith("sport_v4_") ||
        filename.startsWith("daily_v5_") ||
        filename.startsWith("sport_v5_");

    bool isV3 =
        filename.startsWith("daily_v3_") ||
        filename.startsWith("sport_v3_");

    bool isLegacy =
        filename == "daily_1.bin" ||
        filename == "daily_2.bin" ||
        filename == "daily_3.bin" ||
        filename == "daily_4.bin";

    if (!filename.endsWith(".bin") ||
        (!isModern && !isV3 && !isLegacy)) {

        file.close();
        Serial.println("ERROR: Unknown file format");
        return;
    }

    size_t recordSize = isLegacy
        ? sizeof(LegacySample)
        : sizeof(BoxoneStorage::Sample);

    if (isModern) {

        BoxoneStorage::FileHeader header;

        if (file.size() < sizeof(header) ||
            file.readBytes(
                reinterpret_cast<char*>(&header),
                sizeof(header)
            ) != sizeof(header) ||
            memcmp(
                header.magic,
                BoxoneStorage::FILE_MAGIC,
                4
            ) != 0 ||
            header.version != BoxoneStorage::FILE_VERSION ||
            header.sampleSize != sizeof(BoxoneStorage::Sample) ||
            header.mode > 1 ||
            header.intervalUs == 0) {

            file.close();
            Serial.println("ERROR: Invalid file header");
            return;
        }
    }

    size_t remaining = file.size() - file.position();

    if (remaining % recordSize != 0) {
        file.close();
        Serial.println("ERROR: Invalid file size");
        return;
    }

    Serial.println("BEGIN CSV");

    Serial.println(
        isLegacy
            ? "time_ms,ax,ay,az,gx,gy,gz"
            : "time_us,ax,ay,az,gx,gy,gz"
    );

    bool success = true;

    while (file.available() >= recordSize) {

        if (isLegacy) {

            LegacySample sample;

            if (file.readBytes(
                reinterpret_cast<char*>(&sample),
                sizeof(sample)
            ) != sizeof(sample)) {
                success = false;
                break;
            }

            Serial.printf(
                "%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",
                (unsigned long)sample.timeMs,
                sample.ax,
                sample.ay,
                sample.az,
                sample.gx,
                sample.gy,
                sample.gz
            );

        } else {

            BoxoneStorage::Sample sample;

            if (file.readBytes(
                reinterpret_cast<char*>(&sample),
                sizeof(sample)
            ) != sizeof(sample)) {
                success = false;
                break;
            }

            Serial.printf(
                "%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",
                (unsigned long)sample.timeUs,
                sample.ax / BoxoneConfig::ACC_SCALE,
                sample.ay / BoxoneConfig::ACC_SCALE,
                sample.az / BoxoneConfig::ACC_SCALE,
                sample.gx / BoxoneConfig::GYRO_SCALE,
                sample.gy / BoxoneConfig::GYRO_SCALE,
                sample.gz / BoxoneConfig::GYRO_SCALE
            );
        }

        delay(0);
    }

    if (file.available() != 0) {
        success = false;
    }

    file.close();

    if (success) {
        Serial.println("END CSV");
    } else {
        Serial.println("ERROR: Incomplete export");
    }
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
    "sport_v3_3.bin", "sport_v3_4.bin",
    "daily_v4_1.bin", "daily_v4_2.bin",
    "daily_v4_3.bin", "daily_v4_4.bin",
    "daily_v4_5.bin", "daily_v4_6.bin",
    "daily_v4_7.bin", "daily_v4_8.bin",
    "sport_v4_1.bin",
    "daily_v5_1.bin", "daily_v5_2.bin",
    "daily_v5_3.bin", "daily_v5_4.bin",
    "sport_v5_1.bin", "sport_v5_2.bin",
    "sport_v5_3.bin", "sport_v5_4.bin",
    "sport_v5_5.bin", "sport_v5_6.bin"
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
