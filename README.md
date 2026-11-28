# BOXONE 🥊

BOXONE is a smart wearable platform designed to track boxing performance, monitor daily activity, and provide data-driven insights into athletic progress.

The platform is being developed with a modular architecture to support additional sports in the future.

## Project Status

**Current phase:** Research and Development (R&D)

BOXONE is currently in the prototyping, motion data collection, and algorithm development stages.

## Core Features

### Boxing Mode
- Total punch counting.
- Punch classification: jab, cross, hook, and uppercut.
- Left and right hand tracking.
- Shadowboxing and punching bag training.
- Jump rope activity tracking.
- Estimated calories burned throughout training sessions, including rest periods.
- Performance metrics and historical progress.
- Punch intensity estimation, with future research into calibrated impact force measurement.

### Daily Mode
- Daily movement monitoring.
- Heart rate monitoring (planned).
- Blood oxygen saturation monitoring (planned).
- Offline data recording.
- Synchronization with the mobile application.

### Future Development
- Support for additional sports.
- Sport-specific performance metrics.
- Personalized training analytics.

## Current Prototype

The current prototype uses:

- M5StickS3 (ESP32-S3).
- BMI270 inertial measurement unit (IMU).
- Arduino framework.
- M5Unified library.
- LittleFS for local data storage.
- Python tools for data extraction and analysis.

### Operating Modes

| Mode | Purpose | Target Sampling Rate |
|------|---------|----------------------|
| Daily | General movement collection | 25 Hz |
| Sport | High-frequency movement collection | 100 Hz |

Sampling rates are targets and may vary in practice.

## Project Structure

| Directory | Description |
|-----------|-------------|
| firmware/ | Embedded firmware and sensor integration |
| hardware/ | Electronics, PCB, and enclosure development |
| tools/ | Data extraction and development utilities |
| datasets/ | Local motion datasets and metadata |
| data-science/ | Signal processing, feature engineering, and ML |
| motion-engine/ | Orientation estimation and biomechanics |
| backend/ | API and data services |
| mobile/ | BOXONE mobile application |
| docs/ | Technical and product documentation |
| tests/ | Automated and manual testing resources |

## Team

| Member | Primary Focus |
|--------|---------------|
| Ale | Product, software architecture, and mobile development |
| Luis | Data science and machine learning |
| Mau | Embedded systems, hardware, and backend |
| Pablo | Mathematics and biomechanics |
| Ricardo | Quality assurance and backend |

## Development Guidelines

- Use feature branches for new development.
- Open pull requests before merging into `main`.
- Document significant technical decisions.
- Keep credentials and environment files out of Git.
- Do not commit Python virtual environments.
- Do not commit large raw datasets.
- Include tests when applicable.

## Data Collection

BOXONE collects motion data to develop and validate algorithms for sports activity recognition.

Raw datasets are stored locally and are not included in the repository by default.

## Disclaimer

BOXONE is an experimental research and development project.

Performance metrics are subject to algorithm validation. Estimated punch intensity should not be interpreted as a direct measurement of physical impact force.

## License

Proprietary. All rights reserved.
