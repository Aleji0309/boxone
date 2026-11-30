#include <Arduino.h>
#include <M5Unified.h>

#include "BoxoneConfig.h"
#include "BoxoneIMU.h"
#include "BoxoneActivity.h"
#include "BoxoneStorage.h"
#include "BoxoneExport.h"
#include "BoxoneDisplay.h"

// System state

enum BoxoneMode {
    DAILY_MODE,
    SPORT_MODE
};

BoxoneMode currentMode = DAILY_MODE;

bool imuAvailable = false;
bool storageAvailable = false;

String serialLine;
bool discardSerialLine = false;

// Mode helpers

bool isSportMode() {
    return currentMode == SPORT_MODE;
}

const char* modeName() {
    return isSportMode() ? "SPORT" : "DAILY";
}

// Recording control

void startRecording() {

    if (BoxoneStorage::recording) {
        Serial.println("ERROR: Already recording");
        return;
    }

    if (!imuAvailable) {
        Serial.println("ERROR: IMU unavailable");
        return;
    }

    if (!storageAvailable) {
        Serial.println("ERROR: Storage unavailable");
        return;
    }

    uint8_t mode = isSportMode() ? 1 : 0;

    if (!BoxoneStorage::startRecording(mode)) {
        Serial.println("ERROR: Cannot start recording");
        return;
    }

    BoxoneIMU::resetStatistics();
    BoxoneActivity::reset();

    BoxoneDisplay::update(isSportMode(), true);
}

void printStatistics() {

    Serial.printf(
        "CAPTURED: %lu\n",
        (unsigned long)BoxoneIMU::capturedSamples
    );

    Serial.printf(
        "MISSED: %lu\n",
        (unsigned long)BoxoneIMU::missedSamples
    );

    Serial.printf(
        "INVALID: %lu\n",
        (unsigned long)BoxoneIMU::invalidSamples
    );

    Serial.printf(
        "SATURATION: %lu\n",
        (unsigned long)BoxoneIMU::saturationSamples
    );

    Serial.printf(
        "FREQUENCY: %.2f Hz\n",
        BoxoneIMU::effectiveFrequency()
    );
}

void stopRecording() {

    if (!BoxoneStorage::recording) {
        Serial.println("ERROR: Not recording");
        return;
    }

    printStatistics();

    BoxoneStorage::stopRecording();

    BoxoneDisplay::update(isSportMode(), true);
}

void toggleRecording() {

    if (BoxoneStorage::recording) {
        stopRecording();
    } else {
        startRecording();
    }
}

// Mode control

void setMode(BoxoneMode mode) {

    if (BoxoneStorage::recording) {
        Serial.println("ERROR: Stop recording first");
        return;
    }

    currentMode = mode;

    BoxoneIMU::setMode(isSportMode());
    BoxoneActivity::reset();

    Serial.printf("MODE: %s\n", modeName());

    BoxoneDisplay::update(isSportMode(), true);
}

void toggleMode() {

    setMode(
        isSportMode()
            ? DAILY_MODE
            : SPORT_MODE
    );
}

// Serial commands

void printHelp() {

    Serial.println("BOXONE COMMANDS");

    Serial.println("INFO");
    Serial.println("LIST");
    Serial.println("EXPORT <filename>");
    Serial.println("DELETE <filename>");
    Serial.println("START");
    Serial.println("STOP");
    Serial.println("MODE DAILY");
    Serial.println("MODE SPORT");
    Serial.println("STATS");
    Serial.println("HELP");
}

void handleCommand(String command) {

    command.trim();

    if (command.isEmpty()) {
        return;
    }

    if (command == "INFO") {

        BoxoneExport::info();

        Serial.printf(
            "VERSION: %s\n",
            BoxoneConfig::VERSION
        );

        Serial.printf("MODE: %s\n", modeName());

    } else if (command == "LIST") {

        if (BoxoneStorage::recording) {
            Serial.println("ERROR: Stop recording first");
        } else {
            BoxoneExport::listFiles();
        }

    } else if (command.startsWith("EXPORT ")) {

        BoxoneExport::exportFile(
            command.substring(7)
        );

    } else if (command.startsWith("DELETE ")) {

        BoxoneExport::deleteFile(
            command.substring(7)
        );

    } else if (command == "START") {

        startRecording();

    } else if (command == "STOP") {

        stopRecording();

    } else if (command == "MODE DAILY") {

        setMode(DAILY_MODE);

    } else if (command == "MODE SPORT") {

        setMode(SPORT_MODE);

    } else if (command == "STATS") {

        printStatistics();

    } else if (command == "HELP") {

        printHelp();

    } else {

        Serial.println("ERROR: Unknown command");
    }
}

void pollSerial() {

    // Limit serial processing per loop.

    for (int i = 0;
         i < 64 && Serial.available();
         i++) {

        char c = Serial.read();

        if (c == '\r') {
            continue;
        }

        if (c == '\n') {

            if (!discardSerialLine) {
                handleCommand(serialLine);
            }

            serialLine = "";
            discardSerialLine = false;

        } else if (!discardSerialLine) {

            if (serialLine.length() < 128) {
                serialLine += c;
            } else {
                serialLine = "";
                discardSerialLine = true;

                Serial.println(
                    "ERROR: Command too long"
                );
            }
        }
    }
}

// Motion processing

void processMotion() {

    BoxoneIMU::MotionSample motion;

    if (!BoxoneIMU::capture(motion)) {
        return;
    }

    // Daily activity works without recording.

    if (!isSportMode()) {

        BoxoneActivity::processSample(
            motion.ax,
            motion.ay,
            motion.az,
            motion.gx,
            motion.gy,
            motion.gz
        );
    }

    // Save raw motion only during recording.

    if (BoxoneStorage::recording) {

        auto sample = BoxoneStorage::makeSample(
            motion.timeUs,
            motion.ax,
            motion.ay,
            motion.az,
            motion.gx,
            motion.gy,
            motion.gz
        );

        BoxoneStorage::writeSample(sample);
    }
}

// Initialization

void setup() {

    Serial.begin(115200);

    auto cfg = M5.config();

    M5.begin(cfg);

    BoxoneDisplay::begin();

    imuAvailable = BoxoneIMU::begin();
    storageAvailable = BoxoneStorage::begin();

    BoxoneActivity::reset();

    BoxoneIMU::setMode(false);

    serialLine.reserve(128);

    Serial.println();
    Serial.println("====================");
    Serial.println("BOXONE V0.5");
    Serial.println("====================");

    Serial.printf(
        "IMU: %s\n",
        imuAvailable ? "OK" : "ERROR"
    );

    Serial.printf(
        "STORAGE: %s\n",
        storageAvailable ? "OK" : "ERROR"
    );

    Serial.printf(
        "FREE: %u bytes\n",
        (unsigned)BoxoneStorage::freeBytes()
    );

    printHelp();

    BoxoneDisplay::update(false, true);
}

// Main loop

void loop() {

    M5.update();

    bool wasRecording = BoxoneStorage::recording;

    if (M5.BtnA.wasPressed()) {
        toggleRecording();
    }

    if (M5.BtnB.wasPressed()) {
        toggleMode();
    }

    processMotion();

    if (!isSportMode()) {
        BoxoneActivity::update();
    }

    BoxoneStorage::update();

    // Detect automatic recording stop.

    if (wasRecording &&
        !BoxoneStorage::recording) {

        BoxoneDisplay::update(
            isSportMode(),
            true
        );
    }

    pollSerial();

    // Avoid expensive display redraws
    // during sport recording.

    if (!(isSportMode() &&
          BoxoneStorage::recording)) {

        BoxoneDisplay::update(
            isSportMode()
        );
    }

    delay(1);
}
