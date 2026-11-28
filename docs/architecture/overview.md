# BOXONE — System Architecture

## 1. Overview

BOXONE is a modular wearable platform designed for boxing performance tracking and daily activity monitoring.

The system consists of wearable devices, embedded firmware, motion processing algorithms, a mobile application, and backend services.

## 2. Hardware

The planned system uses two wrist-worn devices.

### Primary Wristband
- Inertial measurement unit (IMU).
- Heart rate sensor (planned).
- SpO2 sensor (planned).
- Local data storage.
- Wireless communication.

### Secondary Wristband
- Inertial measurement unit (IMU).
- Local data storage.
- Wireless communication.

Both wristbands capture movement data independently.

## 3. Firmware

The firmware is responsible for:

- Reading sensor measurements.
- Timestamping samples.
- Managing operating modes.
- Recording data locally.
- Synchronizing recorded data.
- Managing device state and battery usage.

### Operating Modes

**Daily Mode**
- General movement monitoring.
- Physiological measurements when supported.
- Offline data collection.

**Sport Mode**
- High-frequency motion sampling.
- Boxing session recording.
- Punch and activity analysis.

## 4. Motion Engine

The motion engine will process IMU measurements to:

- Detect candidate punches.
- Classify boxing movements.
- Estimate movement intensity.
- Analyze wrist orientation.
- Identify relevant activity patterns.

Punch classification and force-related metrics require experimental validation.

## 5. Mobile Application

The mobile application will provide:

- Device management.
- Training session controls.
- Daily activity summaries.
- Boxing performance metrics.
- Training history.
- Progress visualization.
- Data synchronization.

## 6. Backend

The backend is planned to support:

- User accounts.
- Training session storage.
- Historical performance data.
- Device synchronization.
- Analytics services.

The backend technology stack has not yet been finalized.

## 7. Data Science

The data science pipeline will include:

1. Motion data collection.
2. Dataset labeling.
3. Signal preprocessing.
4. Feature extraction.
5. Model training.
6. Model evaluation.
7. Deployment preparation.

## 8. Future Extensibility

BOXONE is designed to support additional sports through modular activity recognition and sport-specific analytics.

## 9. Open Architecture Decisions

The following decisions remain open:

- On-device versus mobile inference.
- BLE synchronization protocol.
- Offline storage format.
- Backend technology stack.
- Mobile application framework.
- Model deployment strategy.
- Impact force measurement and calibration.
