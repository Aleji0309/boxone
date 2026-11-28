# BOXONE — Data Flow

## 1. Overview

BOXONE is designed to collect motion data independently from two wrist-worn devices.

The system must support offline recording and subsequent synchronization with the mobile application.

## 2. Motion Data Collection

Each wristband collects measurements from its inertial measurement unit (IMU).

Typical measurements include:

- Timestamp
- Accelerometer X, Y, Z
- Gyroscope X, Y, Z
- Device identifier
- Operating mode

Additional metadata may include sampling rate, sensor configuration, and firmware version.

## 3. Operating Modes

### Daily Mode

The device records general movement data.

The primary wristband may additionally collect physiological measurements when the required sensors are integrated.

### Sport Mode

The device records motion data for training analysis.

Boxing sessions may include:

- Punching bag training
- Shadowboxing
- Jump rope
- Rest intervals

Session boundaries should be explicitly recorded.

## 4. Offline Storage

Each device should support local data recording without requiring a continuous mobile connection.

The storage format and retention policy remain open design decisions.

## 5. Synchronization

The proposed synchronization process is:

1. The mobile application connects to the wearable.
2. The application identifies available recordings.
3. The wearable transfers recorded data.
4. The application verifies transfer integrity.
5. Successfully transferred data is stored.
6. Local recordings are retained or deleted according to the retention policy.

Bluetooth Low Energy (BLE) is the proposed communication technology.

## 6. Motion Processing

Collected motion data will be processed to identify:

- Candidate punches
- Punch types
- Movement intensity
- Training activity
- Session statistics

The inference execution environment has not yet been selected.

## 7. Backend Synchronization

The mobile application may synchronize processed sessions and historical metrics with backend services.

The backend should support retrieval of training history and longitudinal performance analysis.

## 8. Data Integrity

The system should account for:

- Missing samples
- Duplicate recordings
- Interrupted transfers
- Clock synchronization
- Different sampling rates
- Firmware and sensor versions

## 9. Open Decisions

- BLE data transfer protocol
- Binary versus text storage
- Session identifier format
- Clock synchronization strategy
- Data retention policy
- On-device versus mobile inference
- Backend synchronization strategy
