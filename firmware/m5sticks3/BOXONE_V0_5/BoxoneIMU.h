#pragma once

#include <Arduino.h>
#include <M5Unified.h>
#include <math.h>
#include "BoxoneConfig.h"

namespace BoxoneIMU {

struct MotionSample {
    uint32_t timeUs;

    float ax, ay, az;
    float gx, gy, gz;
};

inline bool available = false;
inline bool sportMode = false;

inline uint32_t lastSampleUs = 0;
inline uint32_t sessionStartUs = 0;

inline uint32_t capturedSamples = 0;
inline uint32_t missedSamples = 0;
inline uint32_t invalidSamples = 0;
inline uint32_t saturationSamples = 0;

inline uint32_t intervalUs() {
    return sportMode
        ? BoxoneConfig::SPORT_INTERVAL_US
        : BoxoneConfig::DAILY_INTERVAL_US;
}

inline void resetStatistics() {
    capturedSamples = 0;
    missedSamples = 0;
    invalidSamples = 0;
    saturationSamples = 0;

    sessionStartUs = micros();
    lastSampleUs = sessionStartUs;
}

inline bool begin() {
    available = M5.Imu.isEnabled();

    resetStatistics();

    return available;
}

inline void setMode(bool sport) {
    sportMode = sport;
    resetStatistics();
}

inline bool isValid(const MotionSample& sample) {
    return
        isfinite(sample.ax) &&
        isfinite(sample.ay) &&
        isfinite(sample.az) &&
        isfinite(sample.gx) &&
        isfinite(sample.gy) &&
        isfinite(sample.gz);
}

inline bool isSaturated(const MotionSample& sample) {

    return
        fabsf(sample.ax) >= BoxoneConfig::ACC_SATURATION_THRESHOLD ||
        fabsf(sample.ay) >= BoxoneConfig::ACC_SATURATION_THRESHOLD ||
        fabsf(sample.az) >= BoxoneConfig::ACC_SATURATION_THRESHOLD ||

        fabsf(sample.gx) >= BoxoneConfig::GYRO_SATURATION_THRESHOLD ||
        fabsf(sample.gy) >= BoxoneConfig::GYRO_SATURATION_THRESHOLD ||
        fabsf(sample.gz) >= BoxoneConfig::GYRO_SATURATION_THRESHOLD;
}

inline bool capture(MotionSample& sample) {

    if (!available) {
        return false;
    }

    uint32_t now = micros();
    uint32_t interval = intervalUs();
    uint32_t elapsed = now - lastSampleUs;

    if (elapsed < interval) {
        return false;
    }

    uint32_t periods = elapsed / interval;

    if (periods > 1) {
        missedSamples += periods - 1;
    }

    lastSampleUs += periods * interval;

    auto mask = M5.Imu.update();

    if ((mask & 0x03) != 0x03) {
        missedSamples++;
        return false;
    }

    auto data = M5.Imu.getImuData();

    sample.timeUs = micros() - sessionStartUs;

    sample.ax = data.accel.x;
    sample.ay = data.accel.y;
    sample.az = data.accel.z;

    sample.gx = data.gyro.x;
    sample.gy = data.gyro.y;
    sample.gz = data.gyro.z;

    if (!isValid(sample)) {
        invalidSamples++;
        return false;
    }

    if (isSaturated(sample)) {
        saturationSamples++;
    }

    capturedSamples++;

    return true;
}

inline float effectiveFrequency() {

    float duration =
        (micros() - sessionStartUs) / 1000000.0f;

    return duration > 0
        ? capturedSamples / duration
        : 0.0f;
}

}
