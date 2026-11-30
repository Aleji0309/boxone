#pragma once

#include <Arduino.h>
#include <M5Unified.h>

#include "BoxoneConfig.h"
#include "BoxoneActivity.h"
#include "BoxoneIMU.h"
#include "BoxoneStorage.h"

namespace BoxoneDisplay {

inline uint32_t lastUpdateMs = 0;

inline void begin() {

    M5.Display.setRotation(1);
    M5.Display.fillScreen(TFT_BLACK);
    M5.Display.setTextDatum(top_left);
}

inline void update(bool sport, bool force = false) {

    uint32_t now = millis();

    if (!force &&
        now - lastUpdateMs <
        BoxoneConfig::DISPLAY_INTERVAL_MS) {
        return;
    }

    lastUpdateMs = now;

    auto& display = M5.Display;

    const uint16_t PURPLE  = display.color565(170, 65, 255);
    const uint16_t MAGENTA = display.color565(245, 65, 190);
    const uint16_t BLUE    = display.color565(75, 165, 255);
    const uint16_t GREEN   = display.color565(65, 230, 145);
    const uint16_t RED     = display.color565(255, 75, 105);
    const uint16_t GRAY    = display.color565(145, 145, 160);
    const uint16_t YELLOW  = display.color565(255, 210, 65);

    bool recording = BoxoneStorage::recording;

    uint32_t elapsed = recording
        ? (now - BoxoneStorage::recordingStartMs) / 1000
        : 0;

    int battery = constrain(
        M5.Power.getBatteryLevel(), 0, 100
    );

    int w = display.width();
    int h = display.height();

    display.fillScreen(TFT_BLACK);
    display.setTextDatum(top_left);

    // Brand

    display.setTextSize(3);
    display.setTextColor(PURPLE);
    display.drawString("BOXONE", 10, 4);

    // Battery

    display.setTextSize(1);
    display.setTextColor(
        battery <= 20 ? RED : GREEN
    );

    display.drawString(
        "BAT " + String(battery) + "%",
        w - 60,
        10
    );

    // Separator

    display.fillRect(
        10, 30, w - 20, 2, MAGENTA
    );

    // Current mode

    display.setTextSize(2);
    display.setTextColor(sport ? MAGENTA : BLUE);

    display.drawString(
        sport ? "SPORT" : "DAILY",
        10,
        38
    );

    // Recording status

    display.setTextSize(1);
    display.setTextColor(recording ? RED : GREEN);

    display.fillCircle(
        w - 85, 45, 4,
        recording ? RED : GREEN
    );

    display.drawString(
        recording ? "RECORDING" : "READY",
        w - 75,
        41
    );

    // Activity or sport frequency

    display.setTextSize(2);

    if (!sport) {

        uint16_t activityColor = GRAY;

        switch (BoxoneActivity::currentState) {

            case BoxoneActivity::REST:
                activityColor = GREEN;
                break;

            case BoxoneActivity::LIGHT_ACTIVITY:
                activityColor = YELLOW;
                break;

            case BoxoneActivity::ACTIVE_MOVEMENT:
                activityColor = BLUE;
                break;

            default:
                break;
        }

        display.setTextColor(activityColor);

        display.drawString(
            BoxoneActivity::stateName(),
            10,
            60
        );

    } else {

        display.setTextColor(MAGENTA);

        display.drawString(
            String(BoxoneIMU::effectiveFrequency(), 1)
            + " Hz",
            10,
            60
        );
    }

    // Recording time

    char timeText[24];

    snprintf(
        timeText,
        sizeof(timeText),
        "TIME: %02lu:%02lu:%02lu",
        (unsigned long)(elapsed / 3600),
        (unsigned long)((elapsed / 60) % 60),
        (unsigned long)(elapsed % 60)
    );

    display.setTextSize(1);
    display.setTextColor(TFT_WHITE);

    display.drawString(timeText, 10, 86);

    // Sample count

    display.setTextColor(GRAY);

    display.drawString(
        "SAMPLES: " +
        String(BoxoneStorage::sampleCount),
        10,
        100
    );

    // Available storage

    float freeMB =
        BoxoneStorage::freeBytes() / 1048576.0f;

    display.drawString(
        "FREE: " + String(freeMB, 2) + " MiB",
        10,
        114
    );

    // Bottom accent

    display.fillRect(
        0,
        h - 4,
        w,
        4,
        recording ? MAGENTA : PURPLE
    );
}

}
