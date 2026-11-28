# Development and validation

[← Back to SaltWatch](../README.md)

## Repository structure

| Path | Purpose |
| --- | --- |
| `saltwatch-core.yaml` | Shared, credential-free hardware and monitoring configuration. |
| `components/saltwatch_hostname/` | Firmware component that validates, applies, and stores the local web address. |
| `web/` | Bundled offline device interface with the slider unit-alignment fix and upstream license. |
| `tools/build_web_ui.py` | Regenerates the bundled interface from the validated ESPHome version. |
| `saltwatch.yaml` | Production entry point with Wi-Fi credentials and encrypted API key. |
| `saltwatch-webinstall.yaml` | Credential-free browser-installer build and adoption metadata. |
| `saltwatch-emulator.yaml` | Hardware-free ESPHome host device for Home Assistant and card testing. |
| `secrets.yaml.example` | Required secret names for manual production builds. |
| `docs/index.html` | ESP Web Tools installer page. |
| `docs/manifest.json` | Versioned ESP Web Tools manifest. |
| `docs/*.factory.bin` | Published versioned browser-installer factory images. |
| `docs/*.ota.bin` | Canonical managed-update images. |
| `home-assistant/blueprints/` | Optional SaltWatch notification blueprint. |
| `tests/` | Small logic, Home Assistant YAML, and release-metadata regression checks. |
| `.github/workflows/esphome.yml` | Clean configuration and compile validation. |
| `CHANGELOG.md` | Release history. |
| `LICENSE` | MIT license. |

Keeping the hardware and behavior in `saltwatch-core.yaml` ensures that the
production and public installer builds use the same measurement, calibration,
and fault logic.

## Manual build secrets

Copy the example and replace every value:

```sh
cp secrets.yaml.example secrets.yaml
```

```yaml
wifi_ssid: "YOUR_WIFI_NAME"
wifi_password: "YOUR_WIFI_PASSWORD"
api_encryption_key: "YOUR_32_BYTE_BASE64_KEY"
```

Generate a compatible API key with:

```sh
openssl rand -base64 32
```

`secrets.yaml` is ignored by Git and must never be committed. OTA and the local
web interface intentionally do not have credentials.

## ESPHome version

The firmware build is pinned to:

- ESPHome 2026.11.1
- ESP-IDF 5.5.6
- `m5stack-atom` board definition

Install the matching ESPHome CLI in an isolated environment if required:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install "esphome==2026.11.1"
```

## Validate and compile

With `secrets.yaml` present:

```sh
esphome version
esphome config saltwatch.yaml
esphome compile saltwatch.yaml
esphome config saltwatch-webinstall.yaml
esphome compile saltwatch-webinstall.yaml
esphome config saltwatch-emulator.yaml
esphome compile saltwatch-emulator.yaml
python3 tests/test_logic.py
python3 tests/test_led.py
python3 tests/test_refill.py
python3 tests/test_hostname.py
python3 tests/validate_yaml.py
```

The LED regression check requires a native C++ compiler (`c++`). It extracts
and executes the state-evaluation, LED-control, and blink-effect lambdas from
the firmware YAML, checking boundaries, failures, blink timing, and brightness
changes during both phases without rewriting those algorithms in Python.
The refill check executes the actual button, raw-reading acceptance,
request/commit, forecast, automatic-refill, and LED actions with a simulated
clock. It covers hold boundaries, startup, fresh-reading counts, cancellations,
duplicate requests, learning preservation, delayed timestamps, and LED handoff.
Its small action translator fails on unsupported actions instead of silently
skipping them. GPIO debounce and ESPHome's median filter are framework behavior;
the harness supplies button events and a five-reading median for integration.
Physical button operation, LED color, brightness, and persistence still need
the hardware acceptance checklist.

Run the emulator interactively with `esphome run saltwatch-emulator.yaml`, then
add the ESPHome integration manually in Home Assistant using the development
computer's LAN address and API port `6053`. The process exposes adjustable test
controls and must remain running while Home Assistant uses the virtual device.

The production and browser-installer builds create:

```text
.esphome/build/saltwatch/build/firmware.factory.bin
.esphome/build/saltwatch/build/firmware.ota.bin
```

Use `firmware.factory.bin` only for USB flashing. Use `firmware.ota.bin` for the
managed updater or local web updater. Public OTA images are built from
`saltwatch-webinstall.yaml`, so they contain no per-installation credentials and
reuse the Wi-Fi and API encryption values provisioned on the device.

## Release validation

The GitHub Actions workflow creates temporary dummy secrets, validates both
entry points, compiles both complete ESP-IDF firmware variants, and validates
and compiles the host emulator on a clean runner. The workflow never uses
production credentials.

Additional release checks include:

```sh
git diff --check
git status --short
git check-ignore secrets.yaml .esphome/build/saltwatch
rg -n "web_server|reboot_timeout|api:|ota:|password:" \
  saltwatch.yaml saltwatch-webinstall.yaml saltwatch-core.yaml
```

The published browser and OTA images are scanned for validation credentials,
checked for the ESP32 image header, and hashed before and after GitHub Pages
deployment. The manifest's OTA MD5 must match the published OTA image.

## Current v2.5.0 build results

| Build | RAM | Application flash | Result |
| --- | ---: | ---: | --- |
| Production | 28.9% | 57.3% | Passed |
| Browser installer | 29.0% | 57.9% | Passed |

The release process builds and verifies the v2.5.0 hosted images. These are
the published image sizes and hashes.

```text
Factory size: 1,127,232 bytes
Factory SHA-256: 338c11adbf06e939025aa5c6bb4b321156085c5db103a758bfd1340dab906aff
OTA size: 1,061,696 bytes
OTA MD5: 71521a514385e09b293c46aead66da78
OTA SHA-256: fac09fcf28ed6ac2df0ca7626ab61a47da503c10a1541900010cb14f37bf0e6a
```

## Configuration audit expectations

- `api.reboot_timeout: 0s`
- `wifi.reboot_timeout: 0s`
- production API encryption key supplied only through `secrets.yaml`
- no web-server authentication
- no native or web OTA password
- no MQTT
- no fallback access point or captive portal
- managed update checks use verified HTTPS and never install automatically
- no tracked `secrets.yaml`, build directory, compiled production firmware, or
  logs
