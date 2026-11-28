# Changelog

All notable changes to SaltWatch are documented here.

## 2.5.0 - 2026-11-28

- Added **Local Web Address** under **Device Maintenance**, with a fixed
  `.local` suffix, a live preview, and automatic save when editing ends.
  The saved address survives firmware updates.
- Added **Web Address Status** for the active address and validation feedback.
  **Diagnostics** shows the device IP for direct access.
- Updated the firmware build and bundled web interface to ESPHome 2026.11.1
  and ESP-IDF 5.5.6.

## 2.4.2 - 2026-10-03

- Added a blue SaltWatch header icon linking to GitHub in a new tab, with
  the same icon as the browser favicon. Both icons are embedded for offline
  display, and the original header spacing is preserved.

## 2.4.1 - 2026-10-03

- Added **Check for Updates** and **Restart Device** to Device Maintenance and
  Home Assistant. A manual check uses the official updater without installing
  firmware; restart uses ESPHome's native restart control.

## 2.4.0 - 2026-10-03

- Added a two-second top-button hold and release to request salt refill
  recording. Close the lid first, then walk away; five fresh valid readings
  are collected in the background before the refill is recorded.
- Routed Home Assistant and web **Record Salt Refill** through the same delayed
  recording flow, with sensor/calibration checks, a five-minute timeout and
  cooldown, and protection against concurrent automatic refill recording.
- Added **Refill Status**, with blue acknowledgement, green success, and amber
  rejection/cancellation feedback.
  Feedback briefly takes priority over the low-salt LED and then restores its
  current state and settings.
- Added automated execution of the firmware's refill/button/forecast/LED actions
  and end-user guidance. Pending requests are cancelled by restarts.

## 2.3.5 - 2026-09-22

- Restored ESPHome's original file picker and **Update** button in a separate
  **Firmware Upload** section directly below **Device Maintenance**, without
  a disclosure or helper sentence.

## 2.3.4 - 2026-09-22

- Moved manual OTA file uploads into a collapsed **Manual update** row under
  **Device Maintenance**, below the installed version and release updater.

## 2.3.3 - 2026-09-22

- Added **Firmware Version** above the update control in **Device Maintenance**
  and as a Home Assistant diagnostic sensor. It shows the installed SaltWatch
  version automatically from the firmware at startup.

## 2.3.2 - 2026-09-22

- Fixed the percent label sitting above the Low Salt LED Brightness slider in
  the device web interface. The unit now lines up with the slider scale. The
  corrected interface is bundled on the device and continues to work offline.
- Improved narrow-screen rows so labels wrap, number controls have their own
  row, and the calibration input's minimum and maximum stay together.

## 2.3.1 - 2026-09-22

- Added **Low Salt LED Brightness** in the device web interface's **Low Salt
  Alert** section and Home Assistant's configuration entities. It adjusts the
  warning LED from 1–100%, defaults to the previous 30%, survives restarts, and
  takes effect during blinking without resetting the two-second cycle.

## 2.3.0 - 2026-09-21

- Added an optional **Low Salt LED Alert** configuration switch for the ATOM
  Lite's onboard LED. It defaults off, remembers the user's preference, and
  blinks red using the existing Low Salt state, configurable threshold, and
  hysteresis, including while Home Assistant or Wi-Fi is offline.
- Added a **Low Salt Alert** web section after Calibration, grouping the
  existing threshold with the LED switch without changing the threshold's
  identity or behavior.
- Added checks that execute the actual state and LED firmware lambdas for
  threshold boundaries, switch changes, faults, calibration, and restarts.

## 2.2.6 - 2026-09-19

- Updated the validated and published firmware toolchain from ESPHome 2026.8.2
  to 2026.9.0 so installing an official SaltWatch release does not immediately
  prompt for a second ESPHome Device Builder firmware update.

## 2.2.5 - 2026-09-18

- Rounded salt percentages and forecast day counts in Home Assistant
  notifications to whole numbers for clearer mobile alerts.
- Added a privacy-safe screenshot of the organized local SaltWatch web
  interface to the README.
- Added a full-width annotated installation gallery ahead of the Home Assistant
  card screenshot, with equal-size panels and a portable image link suitable
  for embedded views.
- Updated the hardware list and mounting instructions for the photographed
  no-drill cable route through the existing lid clearance.

## 2.2.4 - 2026-09-04

- Renamed the managed updater to **SaltWatch Firmware Update** so it is clearly
  distinguished from Home Assistant's ESPHome Device Builder **Firmware**
  entity.
- Documented why both firmware entries can appear, how their update paths
  differ, and when to use each one.

## 2.2.3 - 2026-09-04

- Added explicit, task-matched icons to every user-facing entity for a
  consistent local web interface.

## 2.2.2 - 2026-09-04

- Added a Firmware Update entity that checks the official GitHub Pages manifest
  every six hours and installs only after explicit user approval.
- Added verified-HTTPS managed OTA while retaining Device Builder, native OTA,
  and local web uploads.
- Added a versioned OTA binary and checksum metadata to the release manifest.
- Added a Device Maintenance section to the local interface.
- Documented the canonical-firmware and custom-YAML update paths.

## 2.2.1 - 2026-09-04

- Updated the validated ESPHome toolchain from 2026.8.1 to 2026.8.2.
- Reclaimed the ESP32 SRAM1 region as 40 KB of additional instruction RAM on
  the ESP-IDF 5.5.5 factory-bootloader baseline.
- Reorganized the local device page into Status, Calibration, Forecast and
  Refill, and Diagnostics sections with task-oriented entity ordering.

## 2.2.0 - 2026-09-02

- Rebuilt the Home Assistant notification blueprint around the canonical Salt
  Status priority instead of three potentially overlapping problem entities.
- Added automatic device names to notification titles, an optional forecast
  toggle, and one optional reminder for a continuously active low-salt state.
- Grouped required, notification, and advanced inputs for a clearer setup flow.
- Reduced the required SaltWatch selections to Salt Status, Salt Level,
  Calibration Details, and Estimated Days Until Low Salt.
- Documented status transitions, reminder behavior, timer limitations, and the
  clean replacement of the earlier blueprint input model.

## 2.1.0 - 2026-09-02

- Added a persistent Last Recorded Refill timestamp for automatically confirmed
  and manually recorded refills.
- Kept refill recording and forecast-cycle transitions operational while the
  Home Assistant clock is unavailable; the pending timestamp is completed at
  the next successful synchronization.
- Documented refill timestamp semantics, confirmation timing, persistence, and
  failure behavior.

## 2.0.2 - 2026-09-02

- Added a hardware-free ESPHome host emulator for testing SaltWatch and
  SaltWatch Card without a physical sensor.
- Added adjustable emulator controls for salt level, device status, forecast
  days, forecast status, and forecast details, including unavailable-state
  testing.
- Documented local emulator setup and added automated validation and compilation
  to continuous integration.

## 2.0.1 - 2026-09-02

- Removed obsolete fixed entity-ID defaults from the notification blueprint;
  all required entities are now selected explicitly and filtered to ESPHome.
- Updated the notification setup guide and regression checks for MAC-suffixed
  SaltWatch entity IDs.

## 2.0.0 - 2026-09-02

- Added Forecast Details with learning progress and concise explanations for
  blocked forecasts, including insufficient usage, inconsistent readings, and
  refill confirmation.
- Added MAC-suffixed ESPHome node names so multiple SaltWatch devices have
  unique discovery names, hostnames, and Home Assistant device relationships.
- Updated installation, forecast, technical, and development documentation for
  the new diagnostic entity and multi-device naming.

## 1.5.1 - 2026-08-31

- Added a dedicated SaltWatch favicon to the browser installer.
- Added a Home Assistant dashboard preview to the README and identified
  SaltWatch Card as the preferred dashboard card for SaltWatch.

## 1.5.0 - 2026-08-29

- Moved Estimated Days Until Low Salt from a manually installed Home Assistant
  package into the SaltWatch device firmware.
- Added sparse-data gates, six-hour and daily aggregation, a robust 28-day
  Theil–Sen trend, residual-quality checks, and persisted completed-cycle rates.
- Added two-step automatic refill confirmation that recognizes both abrupt and
  gradual refills while excluding unconfirmed surface shifts from the trend.
- Added Record Salt Refill for small or unusual top-ups and retained learned
  prior-cycle consumption so forecasts can resume immediately after a refill.
- Added Forecast Status and an optional Forecast Confidence diagnostic.
- Made forecasting fail safe during sensor faults, invalid calibration, stale
  levels, missing time, restored-data inconsistency, and pending refill checks.
- Split forecast and notification guidance into focused documentation pages;
  notification setup remains a one-click Home Assistant blueprint import.
- Expanded regression coverage for noisy/outlier trends, refill spikes and
  confirmation, restored state, minimum evidence, and threshold boundaries.
- Added post-refill operating guidance and forecast items to the hardware
  acceptance checklist.
- Hardened forecast notifications with a stable delayed warning window and
  explicit measurement, low-salt, sensor, and calibration health checks.

## 1.4.0 - 2026-08-29

- Fixed recovery when the VL53L0X is disconnected and reconnected before the
  fault timeout by allowing one guarded recovery reboot for a present but
  stalled sensor.
- Added a persistent reboot-loop guard that is cleared by a valid measurement
  or a newly observed physical sensor disconnection.
- Normalized calibration comparisons to 0.1 cm units so an exact displayed
  10.0 cm span is always accepted.
- Normalized low-salt and hysteresis comparisons to the displayed 0.1% value so
  equality behaves consistently.
- Replaced the 32-bit startup timer with ESP-IDF's 64-bit monotonic timer.
- Added Calibration Details and Last Valid Measurement Age diagnostics.
- Added an optional Recorder-backed Home Assistant estimate for days until the
  configured low-salt threshold.
- Added an optional Home Assistant notification blueprint for low salt, sensor
  faults, calibration problems, forecast warnings, and recovery.
- Added table-driven regression checks for calibration, percentage, threshold,
  hysteresis, status priority, forecast availability, and timer behavior.

## 1.3.0 - 2026-08-29

- Removed the web-interface username and password at the owner's request.
- Removed the native ESPHome OTA password at the owner's request.
- Moved the local web UI and both OTA platforms into the shared configuration,
  so they are present immediately after web installation and remain present
  after Device Builder adoption without additional YAML edits.
- Reduced required secrets to Wi-Fi credentials and the encrypted native API
  key, and added explicit trusted-LAN warnings for the open control/update paths.
- Reworked the README into a concise, outcome-focused beginner guide and moved
  installation, hardware, calibration, technical, and development detail into
  dedicated documentation pages.
- Consolidated installer troubleshooting and network notes into one collapsed
  Help section so the primary install path stays visually clean.
- Reduced that disclosure to a subtle **Security and additional help** link,
  relying on ESP Web Tools for generic serial-port troubleshooting and keeping
  only SaltWatch-specific security and documentation guidance.
- Added a flat Contents section to the README for faster navigation.
- Reworked the README introduction around the Home Assistant outcome and
  removed release metadata from the opening section.
- Clarified that the installation cable may be USB-C-to-USB-C or
  USB-A-to-USB-C; only the ATOM Lite end and data capability are fixed.

## 1.2.0 - 2026-08-29

- Added a Digest-authenticated local ESPHome web interface.
- Added authenticated manual firmware upload through the web interface while
  retaining password-protected native ESPHome OTA.
- Embedded the web UI assets so the local interface does not depend on internet
  access, and disabled browser log streaming to reduce exposure and overhead.
- Added C008 programming-mode and USB serial troubleshooting instructions to
  the hosted installer and README.
- Kept automatic HTTP update checks and remote firmware downloads disabled.

## 1.1.0 - 2026-08-29

- Added an ESP Web Tools bootstrap installer hosted with GitHub Pages.
- Added USB-serial Wi-Fi provisioning and ESPHome dashboard adoption metadata
  to the public bootstrap build.
- Kept the normal production configuration encrypted and password-protected;
  public bootstrap credentials are never embedded in the firmware.
- Added GitHub Actions validation and compile checks for both firmware entry points.

## 1.0.0 - 2026-08-29

- Initial SaltWatch release for M5Stack ATOM Lite C008 and ToF Unit U010.
- Added validated, five-sample median-filtered VL53L0X distance measurement.
- Added independent startup/measurement watchdogs and stale-state invalidation.
- Added persistent full/empty calibration, capture buttons, percentage calculation,
  low-salt hysteresis, fault/calibration indicators, and combined status.
- Added encrypted native API, password-protected OTA, and
  disabled API/Wi-Fi reboot timeouts.
