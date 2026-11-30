#include <M5Unified.h>
#include <LittleFS.h>
#include <math.h>

// ==========================================
// BOXONE V0.3
// Dual Mode Data Logger
// ==========================================

// CONFIGURATION

constexpr uint32_t DAILY_INTERVAL_US = 40000;
constexpr uint32_t SPORT_INTERVAL_US = 10000;

constexpr uint32_t WINDOW_INTERVAL = 2000;
constexpr uint32_t DISPLAY_INTERVAL = 1000;
constexpr uint32_t FLUSH_INTERVAL = 5000;
constexpr uint32_t LONG_PRESS_MS = 1500;

constexpr float ACC_SCALE = 2000.0f;
constexpr float GYRO_SCALE = 16.0f;

constexpr size_t MIN_FREE_BYTES = 32768;
constexpr size_t BUFFER_CAPACITY = 128;

// MODES

enum DeviceMode {
    DAILY_MODE,
    SPORT_MODE
};

DeviceMode currentMode = DAILY_MODE;

// STORAGE FORMAT V3: 16 BYTES

struct Sample {
    uint32_t time_us;

    int16_t ax, ay, az;
    int16_t gx, gy, gz;
};

static_assert(sizeof(Sample) == 16,
              "Invalid V3 sample size");

// LEGACY FORMAT: 28 BYTES

struct LegacySample {
    uint32_t time_ms;

    float ax, ay, az;
    float gx, gy, gz;
};

static_assert(sizeof(LegacySample) == 28,
              "Invalid legacy sample size");

// DEVICE STATE

bool recording = false;

uint32_t lastSample = 0;
uint32_t windowStart = 0;
uint32_t recordingStart = 0;
uint32_t recordingStartUs = 0;
uint32_t lastDisplay = 0;
uint32_t lastFlush = 0;

uint32_t totalSamples = 0;
uint32_t savedSamples = 0;
uint32_t missedSamples = 0;
uint32_t saturationSamples = 0;

float accSum = 0;
float gyroSum = 0;

uint32_t samples = 0;

const char* activity = "REST";
uint16_t activityColor = TFT_GREEN;

String filename;
File recordingFile;

// WRITE BUFFER

Sample writeBuffer[BUFFER_CAPACITY];
size_t bufferCount = 0;

// ==========================================
// UTILITIES
// ==========================================

const char* modeName() {
    return currentMode == DAILY_MODE
        ? "DAILY MODE"
        : "SPORT MODE";
}

uint32_t sampleInterval() {
    return currentMode == DAILY_MODE
        ? DAILY_INTERVAL_US
        : SPORT_INTERVAL_US;
}

size_t freeStorage() {
    return LittleFS.totalBytes() -
           LittleFS.usedBytes();
}

int16_t encodeValue(float value, float scale) {

    float scaled = value * scale;

    if (scaled > 32767.0f) {
        scaled = 32767.0f;
    }

    if (scaled < -32768.0f) {
        scaled = -32768.0f;
    }

    return static_cast<int16_t>(roundf(scaled));
}

void resetActivity() {

    accSum = 0;
    gyroSum = 0;
    samples = 0;

    activity = "REST";
    activityColor = TFT_GREEN;

    windowStart = millis();
}

// ==========================================
// STORAGE BUFFER
// ==========================================

bool writePendingSamples() {

    if (bufferCount == 0) {
        return true;
    }

    if (!recordingFile) {
        return false;
    }

    size_t bytes = bufferCount * sizeof(Sample);

    size_t written = recordingFile.write(
        reinterpret_cast<uint8_t*>(writeBuffer),
        bytes
    );

    savedSamples += written / sizeof(Sample);

    bufferCount = 0;

    return written == bytes;
}

// ==========================================
// RECORDING
// ==========================================

void stopRecording() {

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
        (millis() - recordingStart) / 1000.0f;

    float frequency = duration > 0
        ? totalSamples / duration
        : 0;

    Serial.println("RECORDING STOPPED");

    Serial.printf(
        "File: %s\n",
        filename.c_str()
    );

    Serial.printf(
        "Captured samples: %lu\n",
        totalSamples
    );

    Serial.printf(
        "Saved samples: %lu\n",
        savedSamples
    );

    Serial.printf(
        "Missed samples: %lu\n",
        missedSamples
    );

    Serial.printf(
        "Possible saturation: %lu\n",
        saturationSamples
    );

    Serial.printf(
        "Duration: %.2f seconds\n",
        duration
    );

    Serial.printf(
        "Effective frequency: %.2f Hz\n",
        frequency
    );

    Serial.printf(
        "Free storage: %u bytes\n",
        freeStorage()
    );

    if (!success || savedSamples != totalSamples) {
        Serial.println("WARNING: INCOMPLETE RECORDING");
    }
}

void startRecording() {

    if (freeStorage() < MIN_FREE_BYTES) {
        Serial.println("NOT ENOUGH STORAGE");
        return;
    }

    String prefix = currentMode == DAILY_MODE
        ? "/daily_v3_"
        : "/sport_v3_";

    int session = 1;

    do {

        filename = prefix +
                   String(session) +
                   ".bin";

        session++;

    } while (LittleFS.exists(filename));

    recordingFile = LittleFS.open(filename, "w");

    if (!recordingFile) {
        Serial.println("ERROR OPENING FILE");
        return;
    }

    totalSamples = 0;
    savedSamples = 0;
    missedSamples = 0;
    saturationSamples = 0;
    bufferCount = 0;

    recordingStart = millis();
    recordingStartUs = micros();

    lastSample = recordingStartUs;
    lastFlush = recordingStart;

    recording = true;

    Serial.println("RECORDING STARTED");
    Serial.println(modeName());
    Serial.println(filename);
}

// ==========================================
// MODE CONTROL
// ==========================================

void changeMode() {

    if (recording) {
        return;
    }

    currentMode = currentMode == DAILY_MODE
        ? SPORT_MODE
        : DAILY_MODE;

    lastSample = micros();

    resetActivity();

    Serial.print("MODE CHANGED: ");
    Serial.println(modeName());
}

// ==========================================
// DAILY ACTIVITY
// ==========================================

void processDailyActivity(
    float ax, float ay, float az,
    float gx, float gy, float gz
) {

    float accMagnitude = sqrtf(
        ax * ax +
        ay * ay +
        az * az
    );

    float gyroMagnitude = sqrtf(
        gx * gx +
        gy * gy +
        gz * gz
    );

    accSum += fabsf(accMagnitude - 1.0f);
    gyroSum += gyroMagnitude;

    samples++;
}

void classifyActivity() {

    if (samples == 0) {
        return;
    }

    float avgAcc = accSum / samples;
    float avgGyro = gyroSum / samples;

    if (avgAcc < 0.04f && avgGyro < 5.0f) {

        activity = "REST";
        activityColor = TFT_GREEN;

    } else if (
        avgAcc < 0.15f &&
        avgGyro < 60.0f
    ) {

        activity = "LIGHT ACTIVITY";
        activityColor = TFT_YELLOW;

    } else {

        activity = "ACTIVE MOVEMENT";
        activityColor = TFT_CYAN;
    }

    accSum = 0;
    gyroSum = 0;
    samples = 0;

    windowStart = millis();
}

// ==========================================
// SENSOR CAPTURE
// ==========================================

void captureSample() {

    auto mask = M5.Imu.update();

    // Require new accelerometer and gyro data.
    if ((mask & 0x03) != 0x03) {

        if (recording) {
            missedSamples++;
        }

        return;
    }

    auto data = M5.Imu.getImuData();

    float ax = data.accel.x;
    float ay = data.accel.y;
    float az = data.accel.z;

    float gx = data.gyro.x;
    float gy = data.gyro.y;
    float gz = data.gyro.z;

    if (!isfinite(ax) || !isfinite(ay) ||
        !isfinite(az) || !isfinite(gx) ||
        !isfinite(gy) || !isfinite(gz)) {

        if (recording) {
            missedSamples++;
        }

        return;
    }

    if (currentMode == DAILY_MODE) {

        processDailyActivity(
            ax, ay, az,
            gx, gy, gz
        );
    }

    if (!recording) {
        return;
    }

    // Detect readings close to the expected
    // physical limits of the IMU.

    if (
        fabsf(ax) >= 7.9f ||
        fabsf(ay) >= 7.9f ||
        fabsf(az) >= 7.9f ||
        fabsf(gx) >= 1980.0f ||
        fabsf(gy) >= 1980.0f ||
        fabsf(gz) >= 1980.0f
    ) {
        saturationSamples++;
    }

    Sample sample;

    sample.time_us =
        data.usec - recordingStartUs;

    sample.ax = encodeValue(ax, ACC_SCALE);
    sample.ay = encodeValue(ay, ACC_SCALE);
    sample.az = encodeValue(az, ACC_SCALE);

    sample.gx = encodeValue(gx, GYRO_SCALE);
    sample.gy = encodeValue(gy, GYRO_SCALE);
    sample.gz = encodeValue(gz, GYRO_SCALE);

    writeBuffer[bufferCount++] = sample;

    totalSamples++;

    if (bufferCount >= BUFFER_CAPACITY) {

        if (!writePendingSamples()) {

            Serial.println("STORAGE WRITE ERROR");

            stopRecording();
        }
    }
}

// ==========================================
// DISPLAY
// ==========================================

void updateDisplay() {

    M5.Display.fillScreen(TFT_BLACK);
    M5.Display.setCursor(5, 5);

    M5.Display.setTextSize(3);

    M5.Display.setTextColor(
        currentMode == DAILY_MODE
            ? TFT_MAGENTA
            : TFT_ORANGE
    );

    M5.Display.println("BOXONE");

    M5.Display.setTextSize(2);
    M5.Display.setTextColor(TFT_WHITE);

    M5.Display.println(modeName());

    if (currentMode == DAILY_MODE) {

        M5.Display.setTextColor(activityColor);
        M5.Display.println(activity);

    } else {

        M5.Display.setTextColor(TFT_ORANGE);
        M5.Display.println("100 Hz TARGET");
    }

    if (recording) {

        uint32_t seconds =
            (millis() - recordingStart) / 1000;

        M5.Display.setTextColor(TFT_RED);

        M5.Display.printf(
            "REC %02lu:%02lu:%02lu\n",
            seconds / 3600,
            (seconds / 60) % 60,
            seconds % 60
        );

    } else {

        M5.Display.setTextColor(TFT_WHITE);
        M5.Display.println("STANDBY");
    }

    M5.Display.setTextColor(TFT_WHITE);

    M5.Display.printf(
        "BAT: %d%%\n",
        M5.Power.getBatteryLevel()
    );

    M5.Display.printf(
        "FREE: %.2f MB\n",
        freeStorage() / 1048576.0f
    );
}

// ==========================================
// CSV EXPORT
// ==========================================

void exportFile(String path) {

    path.trim();

    if (!path.startsWith("/")) {
        path = "/" + path;
    }

    File file = LittleFS.open(path, "r");

    if (!file || file.isDirectory()) {

        Serial.println("FILE NOT FOUND");
        return;
    }

    bool isV3 =
        path.startsWith("/daily_v3_") ||
        path.startsWith("/sport_v3_");

    bool isLegacy =
        path.startsWith("/daily_") && !isV3;

    if (!isV3 && !isLegacy) {

        file.close();
        Serial.println("UNKNOWN FILE FORMAT");
        return;
    }

    size_t recordSize = isV3
        ? sizeof(Sample)
        : sizeof(LegacySample);

    if (file.size() % recordSize != 0) {

        file.close();
        Serial.println("INVALID FILE SIZE");
        return;
    }

    Serial.println("BEGIN CSV");

    if (isV3) {

        Serial.println(
            "time_us,ax,ay,az,gx,gy,gz"
        );

        Sample data;

        while (file.available() >= sizeof(data)) {

            if (file.read(
                reinterpret_cast<uint8_t*>(&data),
                sizeof(data)
            ) != sizeof(data)) {
                break;
            }

            Serial.printf(
                "%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",
                data.time_us,
                data.ax / ACC_SCALE,
                data.ay / ACC_SCALE,
                data.az / ACC_SCALE,
                data.gx / GYRO_SCALE,
                data.gy / GYRO_SCALE,
                data.gz / GYRO_SCALE
            );
        }

    } else {

        Serial.println(
            "time_ms,ax,ay,az,gx,gy,gz"
        );

        LegacySample data;

        while (file.available() >= sizeof(data)) {

            if (file.read(
                reinterpret_cast<uint8_t*>(&data),
                sizeof(data)
            ) != sizeof(data)) {
                break;
            }

            Serial.printf(
                "%lu,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f\n",
                data.time_ms,
                data.ax,
                data.ay,
                data.az,
                data.gx,
                data.gy,
                data.gz
            );
        }
    }

    file.close();

    Serial.println("END CSV");
}

// ==========================================
// SERIAL COMMANDS
// ==========================================

void handleSerialCommands() {

    if (recording || !Serial.available()) {
        return;
    }

    String command = Serial.readStringUntil('\n');

    command.trim();

    if (command == "INFO") {

        Serial.printf(
            "Total: %u bytes\n",
            LittleFS.totalBytes()
        );

        Serial.printf(
            "Used: %u bytes\n",
            LittleFS.usedBytes()
        );

        Serial.printf(
            "Free: %u bytes\n",
            freeStorage()
        );

        Serial.printf(
            "Mode: %s\n",
            modeName()
        );

        Serial.printf(
            "V3 sample size: %u bytes\n",
            sizeof(Sample)
        );

    } else if (command == "LIST") {

        File root = LittleFS.open("/");
        File file = root.openNextFile();

        Serial.println("FILES:");

        while (file) {

            Serial.printf(
                "%s | %u bytes\n",
                file.name(),
                file.size()
            );

            file.close();

            file = root.openNextFile();
        }

        root.close();

        Serial.println("END LIST");

    } else if (command.startsWith("EXPORT ")) {

        exportFile(command.substring(7));

    } else {

        Serial.println("UNKNOWN COMMAND");
    }
}

// ==========================================
// SETUP
// ==========================================

void setup() {

    auto cfg = M5.config();

    M5.begin(cfg);

    Serial.begin(115200);
    Serial.setTimeout(100);

    M5.Display.setRotation(1);
    M5.Display.fillScreen(TFT_BLACK);

    if (!M5.Imu.isEnabled()) {

        M5.Display.println("IMU ERROR");

        while (true) {
            delay(1000);
        }
    }

    // Never automatically format storage.

    if (!LittleFS.begin(false)) {

        M5.Display.println("STORAGE ERROR");

        Serial.println("LittleFS mount failed");

        while (true) {
            delay(1000);
        }
    }

    Serial.println("BOXONE V0.3 READY");

    Serial.printf(
        "IMU type: %d\n",
        M5.Imu.getType()
    );

    Serial.printf(
        "Sample size: %u bytes\n",
        sizeof(Sample)
    );

    Serial.printf(
        "Total storage: %u bytes\n",
        LittleFS.totalBytes()
    );

    Serial.printf(
        "Free storage: %u bytes\n",
        freeStorage()
    );

    resetActivity();

    lastSample = micros();

    updateDisplay();
}

// ==========================================
// MAIN LOOP
// ==========================================

void loop() {

    M5.update();

    // LONG PRESS: CHANGE MODE

    if (M5.BtnA.wasReleasefor(LONG_PRESS_MS)) {

        if (!recording) {

            changeMode();

            updateDisplay();
        }

    // SHORT PRESS: START / STOP

    } else if (M5.BtnA.wasReleased()) {

        if (recording) {

            stopRecording();

        } else {

            startRecording();
        }

        updateDisplay();
    }

    // SENSOR SAMPLING

    uint32_t nowUs = micros();

    uint32_t interval = sampleInterval();

    uint32_t elapsed = nowUs - lastSample;

    if (elapsed >= interval) {

        uint32_t periods = elapsed / interval;

        if (recording && periods > 1) {

            missedSamples += periods - 1;
        }

        lastSample += periods * interval;

        captureSample();
    }

    uint32_t now = millis();

    // DAILY CLASSIFICATION

    if (
        currentMode == DAILY_MODE &&
        now - windowStart >= WINDOW_INTERVAL
    ) {

        classifyActivity();
    }

    // PERIODIC STORAGE FLUSH

    if (
        recording &&
        now - lastFlush >= FLUSH_INTERVAL
    ) {

        if (!writePendingSamples()) {

            Serial.println("STORAGE WRITE ERROR");

            stopRecording();

        } else {

            recordingFile.flush();

            lastFlush = now;

            if (freeStorage() < MIN_FREE_BYTES) {

                Serial.println("STORAGE ALMOST FULL");

                stopRecording();
            }
        }
    }

    // DISPLAY REFRESH

    if (
    now - lastDisplay >= DISPLAY_INTERVAL &&
    !(recording && currentMode == SPORT_MODE)
) {
    lastDisplay = now;

    updateDisplay();
}

    handleSerialCommands();

    delay(1);
}