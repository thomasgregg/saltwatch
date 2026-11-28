# Technical reference

[← Back to SaltWatch](../README.md)

This document describes the firmware behavior behind the public SaltWatch
entities. The implementation uses standard ESPHome components plus small YAML
lambdas and watchdog scripts; it does not use a custom C++ component.

## Project identity

| Property | Value |
| --- | --- |
| Project | SaltWatch |
| Node name | `saltwatch-<MAC suffix>`; for example, `saltwatch-a1b2c3` |
| Friendly name | `SaltWatch` |
| ESPHome project | `saltwatch.salt-monitor` |
| Release | 2.5.0 |
| Board | `m5stack-atom` |
| Framework | ESP-IDF |
| I²C | SDA GPIO26, SCL GPIO32 |
| Sensor | VL53L0X at `0x29`, long-range mode |
| Onboard LED | One SK6812 RGB LED on GPIO27, GRB channel order |

Entity names are intentionally stable so updates preserve Home Assistant entity
registry entries.

## Measurement pipeline

1. The VL53L0X polls every 30 seconds in long-range mode.
2. Each raw value is converted from metres to centimetres and inspected before
   entering the median.
3. Non-finite values, values below 5 cm, and values above 120 cm are rejected.
4. Rejected readings increment an independent consecutive-invalid counter.
5. Only valid readings enter a five-value moving median with `send_every: 1`.
6. A timeout filter is last in the filtered path and publishes `NaN` after 180
   seconds without a valid input.
7. The filtered distance is exposed in centimetres with one decimal place.

Keeping the timeout last ensures its generated `NaN` cannot be swallowed by a
later filter. An independent startup watchdog covers the special case where the
filter has never received its first valid value.

The first valid reading is published immediately. The median becomes fully
representative after five valid samples, which takes approximately two to three
minutes at the 30-second interval.

## Sensor-fault detection

Sensor Fault activates for any of these conditions:

- no valid measurement within 180 seconds of startup;
- no new valid measurement for 180 seconds during normal operation;
- three consecutive invalid raw readings after initialization. Invalid means
  non-finite (including `NaN`), below 5 cm, or above 120 cm.

Missing or stalled hardware reaches a fault through the same startup or
measurement timeout. A single rejected reading does not immediately raise a
fault; health is reevaluated every five seconds and on filtered output.

Fault evaluation does not depend solely on the public filtered sensor. Raw
invalid readings update health state before they are discarded.

When a fault activates:

- Distance to Salt publishes `NaN`;
- Salt Level publishes `NaN`;
- Low Salt turns off;
- Sensor Fault turns on; and
- Salt Status becomes `Sensor Fault`.

A valid reading clears the fault and recalculates all dependent entities. While
faulted, SaltWatch probes the VL53L0X identity register. It permits one
controlled recovery reboot both when a previously absent sensor reappears and
when the sensor is already present but the standard driver has stalled. A
persistent one-shot guard prevents a blocked or malfunctioning sensor from
causing a reboot loop. The guard clears after a valid measurement or a newly
observed physical disconnection. Calibration persists across recovery.

## Calibration persistence and validation

Full Distance and Empty Distance are persistent ESPHome template numbers.
SaltWatch stores two additional persistent boolean flags:

- full calibration completed;
- empty calibration completed.

This prevents numeric defaults from being treated as real calibration.

Manual number edits and successful capture-button actions set the corresponding
flag. Button captures use the current filtered distance and reject the request
during Sensor Fault or when distance is unavailable.

Values are normalized to the displayed 0.1 cm resolution before comparison, so
binary floating-point representation cannot reject a displayed 10.0 cm span.
Calibration is valid only when:

- both completion flags are true;
- both values are within 5–120 cm;
- Full Distance is strictly less than Empty Distance; and
- the span is at least 10 cm.

An invalid relationship is never silently corrected or swapped.

## Salt-level calculation

```text
(Empty Distance - Current Distance)
----------------------------------- × 100
 (Empty Distance - Full Distance)
```

The result is clamped and rounded to its displayed 0.1% resolution. Salt Level
publishes `NaN` whenever Sensor Fault is active, calibration is
incomplete/invalid, or current distance is unavailable. Division is never
attempted for a zero or invalid span.

## Low-salt logic

Low Salt activates at or below Low Salt Threshold; equality counts as low.
After activation it clears only above threshold plus five percentage points.
Threshold comparisons use the same displayed tenth-percent value published to
Home Assistant. Equality therefore behaves consistently despite binary
floating-point representation. This hysteresis prevents warning chatter near
the threshold.

Low Salt is forced off whenever:

- Sensor Fault is active;
- Calibration Required is active; or
- Salt Level is unavailable.

## Onboard low-salt LED

The ATOM Lite C008 LED uses ESPHome's `esp32_rmt_led_strip` driver. It is an
internal light, initialized with `ALWAYS_OFF` and no transition. The public
**Low Salt LED Alert** configuration switch uses `RESTORE_DEFAULT_OFF`.
The user's enable/disable preference and the separate **Low Salt LED Brightness**
number (1–100%, default 30%) are persistent.

The LED controller reads that preference and the existing **Low Salt** binary
sensor after each state evaluation and whenever the switch changes. It does
not calculate another threshold or modify measurement, hysteresis, calibration,
forecasting, or fault state. Unknown Low Salt state suppresses blinking.

An enabled low-salt warning starts a lambda effect: red at the selected
brightness for 250 ms, then dark for 1750 ms. It checks the brightness every
50 ms, so adjustments apply during the lit phase or on the next flash if
currently dark, without restarting the cycle. The effect keeps the logical
light on during its dark phase. The controller checks that logical state to
avoid restarting the effect on repeated evaluations. Light commands disable
persistence and target only the internal light; blink steps do not write flash
or generate Home Assistant state changes. Disabling the preference or clearing
Low Salt stops the effect and turns the LED off without a fade.

The switch, brightness slider, and threshold appear together in **Low Salt
Alert** in the web interface. The switch and brightness number are
configuration entities in Home Assistant; the RGB light itself is not exposed.
The host emulator does not include this physical LED driver.

## Status priority

Salt Status is derived from the underlying entities in exactly this order:

1. `Initializing`
2. `Sensor Fault`
3. `Calibration Required`
4. `Low Salt`
5. `Good`

It does not keep an independent state machine. Sensor Fault therefore always
overrides calibration and low-salt conditions, and Good cannot appear while any
higher-priority problem is active.

## Entity reference

| Entity | Type | Important behavior |
| --- | --- | --- |
| Distance to Salt | Sensor, cm | One decimal, measurement state class, five-valid-sample median, unavailable after timeout. |
| Salt Level | Sensor, % | One decimal, measurement state class, clamped 0–100%, unavailable outside valid operating conditions. |
| Estimated Days Until Low Salt | Sensor, days | Device-native threshold forecast; unavailable unless its inputs and learned rate are trustworthy. |
| Last Recorded Refill | Timestamp sensor | Most recent automatically confirmed or manually recorded refill; persistent and unavailable before the first recorded event. |
| Full Distance | Number, cm | 5–120 cm, 0.1 cm steps, persistent; editing completes full calibration. |
| Empty Distance | Number, cm | 5–120 cm, 0.1 cm steps, persistent; editing completes empty calibration. |
| Low Salt Threshold | Number, % | 5–50%, whole-percent steps, persistent, default 20%. |
| Low Salt LED Alert | Configuration switch | Opt-in persistent preference; onboard LED follows Low Salt while enabled. |
| Low Salt LED Brightness | Configuration number | Persistent warning brightness from 1–100%, default 30%; also available as a web slider. |
| Set Current Distance as Full | Button | Captures only a valid filtered distance. |
| Set Current Distance as Empty | Button | Captures only a valid filtered distance. |
| Check for Updates | Configuration button | Runs the official updater check immediately; does not install firmware. |
| Restart Device | Configuration button | Native safe reboot, preserving stored settings and cancelling pending refill collection. |
| Record Salt Refill | Button | Requests recording after five fresh valid readings; preserves learned rates. |
| Refill Status | Text sensor | Manual collection, completion, or rejection/cancellation reason. |
| Low Salt | Problem binary sensor | Inclusive threshold with five-point clearing hysteresis. |
| Sensor Fault | Problem binary sensor | Raw-invalid, repeated-invalid, startup, timeout, range, and hardware checks. |
| Calibration Required | Problem binary sensor | Persistent completion, range, order, and minimum-span checks. |
| Salt Status | Text sensor | Derived priority state. |
| Calibration Details | Diagnostic text sensor | Exact missing or invalid calibration reason, or `Valid`. |
| Forecast Status | Text sensor | Explains forecast availability and learning state. |
| Forecast Details | Diagnostic text sensor | Gives concise forecast learning progress or the current blocking reason. |
| Forecast Confidence | Diagnostic text sensor | Low/Medium/High evidence quality; disabled by default. |
| Firmware Version | Diagnostic text sensor | Installed project version, published at startup; visible in Device Maintenance and Home Assistant. |
| SaltWatch Firmware Update | Update | Checks the official release manifest every six hours and installs only after explicit approval. Distinct from Home Assistant's disabled-by-default Device Builder **Firmware** entity. |
| Local Web Address | Configuration text | Edits the mDNS hostname label beside a fixed `.local` suffix. Clearing the value restores the generated address. |
| Web Address Status | Diagnostic text sensor | The web UI previews the draft while editing. The device reports its active address or validation feedback after submission. |
| WiFi Signal | Diagnostic sensor | Standard ESPHome Wi-Fi RSSI. |
| Device IP | Diagnostic text sensor | Standard ESPHome Wi-Fi IP address. |
| Last Valid Measurement Age | Diagnostic sensor, s | Monotonic age of the most recent accepted raw reading; disabled by default to avoid unnecessary history. |

## Connectivity and resilience

- Wi-Fi and native API reboot timeouts are disabled (`reboot_timeout: 0s`).
- Home Assistant can remain offline without restarting SaltWatch or clearing
  calibration.
- Measurement and local status evaluation continue without Home Assistant.
- Home Assistant supplies calendar time for new daily forecast aggregates. Once
  synchronized, the device clock continues through temporary disconnections;
  an already learned forecast can be calculated after a restart even before
  the clock reconnects.
- The production native API uses encryption.
- The web interface's JavaScript and styles are served by the device. Controls
  work without internet access; uncached entity icons are fetched by the browser
  from Iconify and may be absent offline.
- The local web interface uses ESPHome web-server version 3 with Status,
  Calibration, Low Salt Alert, Forecast and Refill, Device Maintenance,
  Firmware Upload, and Diagnostics sections. Firmware Upload uses the native
  file picker and Update button in its own section below Device Maintenance.
- The managed updater checks the GitHub Pages manifest over verified HTTPS every
  six hours. It never installs a release automatically.
- The canonical OTA image preserves provisioned Wi-Fi, API encryption,
  calibration, forecast preferences, and the saved web address. Custom YAML builds should continue to
  be installed through Device Builder.
- The address control submits through ESPHome's native text entity. SaltWatch
  checks the requested hostname for IPv4 and IPv6 mDNS conflicts, applies it on
  the existing responder, and saves it after the responder probes for the name.
  The ESPHome API and discovery service retain the device's original identity.
- Browser log streaming is disabled.
- Web UI, web OTA, native OTA, and managed HTTP OTA are intentionally
  passwordless.
- No fallback access point or captive portal is enabled.

## Forecast architecture

Forecasting consumes only the already validated Salt Level. Every five minutes,
a fresh value is added to a RAM-only accumulator. Six-hour buckets require at
least 36 valid samples, daily values require two accepted buckets, and only 28
daily aggregates are persisted. A restart discards the incomplete RAM bucket.

The current-cycle rate uses a Theil–Sen median of all pairwise daily slopes.
The model requires seven values spanning six days, at least 2% modeled decline,
a rate of at least 0.05 percentage points/day, and median absolute residual no
greater than 4%. Restored samples are range- and order-checked before use.

A rise of 8 percentage points above the recent/cycle-low baseline becomes a
refill candidate. The next six-hour bucket must remain at least 6 points above
the baseline. An unconfirmed candidate is excluded from the daily trend. A
confirmed cycle's trustworthy rate is retained as exponentially weighted
historical evidence and blended with the new cycle; changing either calibration
point clears all learned rates and aggregates.

Automatic confirmation and a completed manual refill recording also set
the persistent **Last Recorded Refill** timestamp. Zero represents no recorded
refill and `-1` represents an accepted refill waiting for Home Assistant time.
The pending state survives restart and resolves on the next time synchronization.
Invalid restored timestamps are discarded independently of all forecast data.
The timestamp is an output of the refill transition and is never an input to
detection, learning, confidence, or forecast availability.

Forecast output is forced unavailable during initialization, Sensor Fault,
Calibration Required, missing Salt Level, or refill confirmation. Low Salt
publishes 0 forecast days. See the [forecast guide](forecast.md) for the
user-facing status reference.

## Manual refill coordinator and LED priority

GPIO39 is an active-low input with a 30 ms delayed-on/off debounce; the C008
provides the button's external pull-up. Initial-state triggering is enabled so
the first published state establishes a baseline. A held-at-boot button cannot request a refill until released and held
again. A hold of 2–10 seconds requests recording on release; shorter taps and
longer holds do nothing.

The physical input and public **Record Salt Refill** button both call
`request_salt_refill`. Pending state, monotonic timers, and feedback are RAM-only.
The raw-reading acceptance lambda increments a pending count for each valid
reading and resets it on rejection. The filtered `on_value` pipeline evaluates
sensor/calibration state before `process_salt_refill` can commit. Five accepted
post-request readings replace the five-reading median window; this is not a
lid-closure or surface-stability detector.

A five-second watchdog cancels on faults or timeout (five minutes); calibration
learning resets also cancel pending collection. The final commit guard checks
request/count/timeout, measurement age (<90 seconds), finite level, sensor
health, calibration, and cooldown. Only the guarded path calls
`commit_salt_refill`, which retains the existing manual forecast transition.
Automatic confirmation ends any pending request and sets the same RAM-only
five-minute cooldown, preventing duplicate manual commits during that uptime.

`update_low_salt_led` owns LED output. A one-second blue, green, or amber
feedback display temporarily stops the blink effect. A 250 ms update restores
current low-salt state and settings after feedback, rather than a saved state.
Normal blinking continues throughout collection outside feedback flashes.
Feedback uses the configured brightness and works with the alert switch off;
it does not mutate the alert switch or low-salt state.

## Deliberately excluded

The SaltWatch firmware does not implement automatic regeneration detection,
last regeneration, overdue warnings, raw measurement-history buffers, user-facing
usage trends, fast polling, MQTT, automatic unattended updates, cloud services,
RGB status behavior, a custom Home Assistant dashboard, or tank-height
configuration.

The built-in predictor stores compact daily aggregates and completed-cycle
statistics only; it does not add raw historical measurement storage. An optional
Home Assistant blueprint provides notifications and is not required for device
operation.

These may be considered later, but none is required for dependable measurement
and explicit failure reporting.

## Limitations

- The VL53L0X is optical. Salt dust, condensation, dark or angled surfaces, and
  external infrared light can reduce range or stability.
- Percentage assumes a linear relationship between distance and stored salt.
  Tank shape and brine voids make it an estimate rather than a mass measurement.
- The five-value median intentionally delays complete response to a changed
  surface by approximately two to three minutes.
- Recovery from a stalled or reconnected I²C sensor may require one controlled
  reboot to initialize the standard ESPHome driver.
- A first forecast needs at least seven valid daily values, six elapsed days,
  and meaningful decline. It remains an advisory estimate when water use or the
  optical salt surface changes.
- The predictor needs one Home Assistant time synchronization before it can add
  calendar-dated learning samples. Core monitoring does not require the clock.
- Automatic refill detection cannot always distinguish a physical refill from
  a persistent salt bridge or sensor/lid movement. Small top-ups may require the
  Record Salt Refill button.
- Network access is equivalent to device administration because the web UI and
  OTA paths are passwordless.

## Authoritative component documentation

- [ESPHome VL53L0X](https://esphome.io/components/sensor/vl53l0x/)
- [ESPHome sensor timeout filter](https://esphome.io/components/sensor/filter/timeout/)
- [ESPHome native API](https://esphome.io/components/api/)
- [ESPHome native OTA](https://esphome.io/components/ota/esphome/)
- [ESPHome web server](https://esphome.io/components/web_server/)
- [ESPHome web-server OTA](https://esphome.io/components/ota/web_server/)
- [ESPHome managed HTTP updates](https://esphome.io/components/update/http_request/)
