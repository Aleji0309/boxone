#pragma once

#include <Arduino.h>

namespace BoxoneConfig {

// Firmware version
constexpr char VERSION[] = "0.5.0";

// Sampling configuration
constexpr uint32_t DAILY_INTERVAL_US = 40000;
constexpr uint32_t SPORT_INTERVAL_US = 10000;

// Timing configuration
constexpr uint32_t ACTIVITY_WINDOW_MS = 2000;
constexpr uint32_t DISPLAY_INTERVAL_MS = 500;
constexpr uint32_t STORAGE_FLUSH_MS = 5000;

// Storage configuration
constexpr size_t MIN_FREE_BYTES = 102400;
constexpr size_t BUFFER_CAPACITY = 128;

// Sensor encoding
constexpr float ACC_SCALE = 2000.0f;
constexpr float GYRO_SCALE = 16.0f;

// Daily activity thresholds
constexpr float REST_ACC_THRESHOLD = 0.04f;
constexpr float REST_GYRO_THRESHOLD = 5.0f;

constexpr float LIGHT_ACC_THRESHOLD = 0.15f;
constexpr float LIGHT_GYRO_THRESHOLD = 60.0f;

// Possible sensor saturation thresholds
constexpr float ACC_SATURATION_THRESHOLD = 7.9f;
constexpr float GYRO_SATURATION_THRESHOLD = 1980.0f;

}
