#pragma once

#include <Arduino.h>
#include <LittleFS.h>
#include <math.h>
#include "BoxoneConfig.h"

namespace BoxoneStorage {

constexpr char FILE_MAGIC[4] = {'B','X','O','4'};
constexpr uint8_t FILE_VERSION = 1;

// Binary file format

struct __attribute__((packed)) FileHeader {
    char magic[4];
    uint8_t version;
    uint8_t mode;
    uint16_t sampleSize;
    uint32_t intervalUs;
};

struct __attribute__((packed)) Sample {
    uint32_t timeUs;
    int16_t ax, ay, az;
    int16_t gx, gy, gz;
};

static_assert(sizeof(FileHeader) == 12,
              "Header must be 12 bytes");

static_assert(sizeof(Sample) == 16,
              "Sample must be 16 bytes");

// Storage state

inline File recordingFile;

inline bool mounted = false;
inline bool recording = false;
inline bool writeError = false;

inline uint32_t sampleCount = 0;
inline uint32_t savedSamples = 0;

inline uint32_t lastFlushMs = 0;
inline uint32_t recordingStartMs = 0;

inline String activeFilename;

// Write buffer

inline Sample writeBuffer[
    BoxoneConfig::BUFFER_CAPACITY
];

inline size_t bufferCount = 0;

// Initialization

inline bool begin() {

    mounted = LittleFS.begin(
        false,
        "/littlefs",
        10,
        "spiffs"
    );

    return mounted;
}

inline size_t freeBytes() {

    if (!mounted) {
        return 0;
    }

    size_t total = LittleFS.totalBytes();
    size_t used = LittleFS.usedBytes();

    return total > used
        ? total - used
        : 0;
}

// Sample encoding

inline int16_t encode(float value, float scale) {

    if (!isfinite(value)) {
        return 0;
    }

    float scaled = value * scale;

    if (scaled > 32767.0f) {
        return 32767;
    }

    if (scaled < -32768.0f) {
        return -32768;
    }

    return static_cast<int16_t>(
        roundf(scaled)
    );
}

inline Sample makeSample(
    uint32_t timeUs,
    float ax, float ay, float az,
    float gx, float gy, float gz
) {

    return {
        timeUs,

        encode(ax, BoxoneConfig::ACC_SCALE),
        encode(ay, BoxoneConfig::ACC_SCALE),
        encode(az, BoxoneConfig::ACC_SCALE),

        encode(gx, BoxoneConfig::GYRO_SCALE),
        encode(gy, BoxoneConfig::GYRO_SCALE),
        encode(gz, BoxoneConfig::GYRO_SCALE)
    };
}

// Buffered storage

inline bool writePendingSamples() {

    if (writeError) {
        return false;
    }

    if (bufferCount == 0) {
        return true;
    }

    if (!recordingFile) {
        writeError = true;
        return false;
    }

    size_t bytes = bufferCount * sizeof(Sample);

    size_t written = recordingFile.write(
        reinterpret_cast<const uint8_t*>(
            writeBuffer
        ),
        bytes
    );

    savedSamples += written / sizeof(Sample);

    bufferCount = 0;

    if (written != bytes) {
        writeError = true;
        return false;
    }

    return true;
}

// Stop recording

inline void stopRecording() {

    if (!recording) {
        return;
    }

    recording = false;

    bool success = writePendingSamples();

    if (recordingFile) {
        recordingFile.flush();
        recordingFile.close();
    }

    float duration =
        (millis() - recordingStartMs) / 1000.0f;

    Serial.printf(
        "STOPPED: %s SAMPLES: %lu\n",
        activeFilename.c_str(),
        (unsigned long)sampleCount
    );

    Serial.printf(
        "SAVED: %lu\n",
        (unsigned long)savedSamples
    );

    Serial.printf(
        "DURATION: %.2f seconds\n",
        duration
    );

    Serial.printf(
        "FREE: %u bytes\n",
        (unsigned)freeBytes()
    );

    if (!success || savedSamples != sampleCount) {
        Serial.println("WARNING: INCOMPLETE RECORDING");
    }
}

// Start recording

inline bool startRecording(uint8_t mode) {

    if (!mounted || recording || mode > 1) {
        return false;
    }

    if (freeBytes() <
        BoxoneConfig::MIN_FREE_BYTES + 4096) {
        return false;
    }

    const char* prefix = mode == 0
        ? "daily_v5"
        : "sport_v5";

    String filename;
    bool found = false;

    for (int i = 1; i <= 999; i++) {

        filename = "/" + String(prefix)
                 + "_" + String(i) + ".bin";

        if (!LittleFS.exists(filename)) {
            found = true;
            break;
        }
    }

    if (!found) {
        return false;
    }

    File file = LittleFS.open(filename, "w");

    if (!file) {
        return false;
    }

    uint32_t interval = mode == 0
        ? BoxoneConfig::DAILY_INTERVAL_US
        : BoxoneConfig::SPORT_INTERVAL_US;

    FileHeader header = {
        {'B','X','O','4'},
        FILE_VERSION,
        mode,
        sizeof(Sample),
        interval
    };

    if (file.write(
        reinterpret_cast<const uint8_t*>(&header),
        sizeof(header)
    ) != sizeof(header)) {

        file.close();
        LittleFS.remove(filename);

        return false;
    }

    recordingFile = file;
    activeFilename = filename;

    sampleCount = 0;
    savedSamples = 0;
    bufferCount = 0;

    writeError = false;

    recordingStartMs = millis();
    lastFlushMs = recordingStartMs;

    recording = true;

    Serial.printf(
        "STARTED: %s\n",
        filename.c_str()
    );

    return true;
}

// Store sample

inline bool writeSample(const Sample& sample) {

    if (!recording) {
        return false;
    }

    writeBuffer[bufferCount++] = sample;
    sampleCount++;

    if (bufferCount >= BoxoneConfig::BUFFER_CAPACITY) {

        if (!writePendingSamples()) {

            Serial.println("ERROR: Storage write failed");

            stopRecording();

            return false;
        }
    }

    return true;
}

// Periodic maintenance

inline void update() {

    if (!recording) {
        return;
    }

    uint32_t now = millis();

    if (now - lastFlushMs <
        BoxoneConfig::STORAGE_FLUSH_MS) {
        return;
    }

    if (!writePendingSamples()) {

        Serial.println("ERROR: Storage write failed");

        stopRecording();

        return;
    }

    recordingFile.flush();

    lastFlushMs = now;

    if (freeBytes() <
        BoxoneConfig::MIN_FREE_BYTES + 4096) {

        Serial.println("ERROR: Low storage");

        stopRecording();
    }
}

}
