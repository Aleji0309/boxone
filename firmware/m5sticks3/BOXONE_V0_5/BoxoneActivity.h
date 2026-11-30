#pragma once

#include <Arduino.h>
#include <math.h>
#include "BoxoneConfig.h"

namespace BoxoneActivity {

enum ActivityState {
    UNKNOWN,
    REST,
    LIGHT_ACTIVITY,
    ACTIVE_MOVEMENT
};

inline ActivityState currentState = UNKNOWN;

inline float accSum = 0.0f;
inline float gyroSum = 0.0f;

inline float avgAcc = 0.0f;
inline float avgGyro = 0.0f;

inline uint32_t sampleCount = 0;
inline uint32_t windowStartMs = 0;

inline void reset() {
    currentState = UNKNOWN;

    accSum = 0.0f;
    gyroSum = 0.0f;

    avgAcc = 0.0f;
    avgGyro = 0.0f;

    sampleCount = 0;
    windowStartMs = millis();
}

inline void processSample(
    float ax, float ay, float az,
    float gx, float gy, float gz
) {
    if (!isfinite(ax) || !isfinite(ay) ||
        !isfinite(az) || !isfinite(gx) ||
        !isfinite(gy) || !isfinite(gz)) {
        return;
    }

    float accMagnitude = sqrtf(
        ax * ax + ay * ay + az * az
    );

    float gyroMagnitude = sqrtf(
        gx * gx + gy * gy + gz * gz
    );

    accSum += fabsf(accMagnitude - 1.0f);
    gyroSum += gyroMagnitude;

    sampleCount++;
}

inline bool update() {

    uint32_t now = millis();

    if (now - windowStartMs <
        BoxoneConfig::ACTIVITY_WINDOW_MS) {
        return false;
    }

    if (sampleCount == 0) {
        currentState = UNKNOWN;
    } else {

        avgAcc = accSum / sampleCount;
        avgGyro = gyroSum / sampleCount;

        if (
            avgAcc < BoxoneConfig::REST_ACC_THRESHOLD &&
            avgGyro < BoxoneConfig::REST_GYRO_THRESHOLD
        ) {
            currentState = REST;

        } else if (
            avgAcc < BoxoneConfig::LIGHT_ACC_THRESHOLD &&
            avgGyro < BoxoneConfig::LIGHT_GYRO_THRESHOLD
        ) {
            currentState = LIGHT_ACTIVITY;

        } else {
            currentState = ACTIVE_MOVEMENT;
        }
    }

    accSum = 0.0f;
    gyroSum = 0.0f;
    sampleCount = 0;

    windowStartMs = now;

    return true;
}

inline const char* stateName() {

    switch (currentState) {

        case REST:
            return "REST";

        case LIGHT_ACTIVITY:
            return "LIGHT ACTIVITY";

        case ACTIVE_MOVEMENT:
            return "ACTIVE MOVEMENT";

        default:
            return "ANALYZING";
    }
}

}
