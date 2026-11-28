# Installation and updates

[← Back to SaltWatch](../README.md)

The browser installer is the recommended path. It installs a ready-to-provision
factory image over USB, collects Wi-Fi credentials, and makes SaltWatch
available for adoption in ESPHome Device Builder.

## Browser installation

### What you need

- M5Stack ATOM Lite C008
- USB **data** cable: USB-C for the ATOM Lite, with USB-C or USB-A to match the
  computer
- desktop Chrome or Microsoft Edge
- 2.4 GHz Wi-Fi credentials
- Home Assistant with the ESPHome integration; ESPHome Device Builder is used
  for adoption and custom builds, not for installing standard release updates

### Install SaltWatch

1. Close M5Burner, serial monitors, ESPHome upload sessions, and any other
   application that may be using the serial port.
2. Open the [SaltWatch web installer](https://thomasgregg.github.io/saltwatch/).
3. Connect the ATOM Lite directly to the computer using the USB data cable.
   The C008 normally enters download/programming mode automatically; no button
   combination is normally required.
4. Select **Connect and install SaltWatch**.
5. Choose the port named **M5Stack**, **USB Serial**, or similar.
6. Approve erasing the device and wait for installation to finish.
7. Enter the 2.4 GHz Wi-Fi network and password when prompted.

After provisioning, the installer reports the device address. The local
interface is available immediately at that address without a login.

### If no serial port appears

1. Confirm the cable supports data; some USB cables supply power only.
2. Disconnect and reconnect the ATOM Lite.
3. Use a direct computer USB port instead of a hub.
4. Close any software that may have claimed the serial port.
5. Reload the installer in desktop Chrome or Microsoft Edge.
6. If the device still does not appear, install the FTDI VCP driver from
   [M5Stack's ATOM Lite programming instructions](https://docs.m5stack.com/en/uiflow2/atomlite/program).

## Adopt in ESPHome Device Builder

Adding SaltWatch to Home Assistant provisions its API encryption key. Adoption
in Device Builder gives you an editable configuration for custom builds; it is
optional when you use the official firmware and its managed updater.

1. When the browser installer reports that the device is connected, select
   **Add to Home Assistant**. This provisions and stores the unique encrypted
   API key on the device.
2. Open **ESPHome Device Builder** in Home Assistant.
3. Find the discovered SaltWatch device and select **Adopt** or **Take Control**.
4. Keep the generated API encryption configuration.
5. Select **Install → Wirelessly** to install the adopted configuration.

If SaltWatch was added directly under **Settings → Devices & services**, that is
equivalent to the first step. Enter the generated API key if prompted.

Complete initial Wi-Fi and Home Assistant setup within ten minutes of boot.
The public installer build closes its provisioning window after that interval
if setup is incomplete. If the window expires, power-cycle the device and retry;
its saved settings are retained.

The web UI and all OTA components are part of the shared SaltWatch package, so
adoption does not require extra OTA/web secrets or copied YAML blocks.

## Change the local web address

SaltWatch starts with a MAC-suffixed address such as
`saltwatch-a1b2c3.local`. To change it, open **Device Maintenance**, edit
**Local Web Address**, and click or tab out of the field. The field shows
the editable name, such as `saltwatch-utility`, next to the fixed `.local`
suffix. Pasting a name ending in `.local` fills in just the editable part.
Use up to 31 letters, digits, or hyphens, with a letter or digit at each end.

**Web Address Status** previews the full address while you type. It shows the
active address or explains a rejected change when you finish editing.
Open the new address once it takes effect. If the old tab loses its
connection, use the device IP shown under **Diagnostics** or look it up in
your router. To restore the generated address, clear the field and leave it.

The web address is saved on the device and survives official updates. If an
adopted ESPHome Device Builder configuration still targets the old address,
set its `wifi.use_address` to the new hostname or IP for wireless uploads.

## Managed firmware updates

SaltWatch checks its official GitHub Pages release manifest every six hours. A
**SaltWatch Firmware Update** entity appears in Home Assistant and under
**Device Maintenance** in the local interface. When a newer version is
available, review the release information and explicitly approve the
installation. **Firmware Version** in Device Maintenance shows the currently
installed release and is also a Home Assistant diagnostic sensor. SaltWatch does
not install updates automatically.

The managed updater installs the canonical SaltWatch firmware and preserves
Wi-Fi credentials, API encryption, calibration, forecast data, low-salt
threshold, and LED alert settings. If you have added custom YAML overrides,
continue using Device Builder so those changes are included in the compiled
firmware.

Devices running releases older than 2.2.2 do not have the managed updater.
Install a current release through Device Builder or a manual OTA upload first.
Later releases will then be detected by **SaltWatch Firmware Update**.

### Why Home Assistant can show two firmware entries

After SaltWatch is adopted in ESPHome Device Builder, its Home Assistant device
page can contain both of these entries:

| Entry | Provided by | What it installs | Recommended use |
| --- | --- | --- | --- |
| **SaltWatch Firmware Update** | SaltWatch device | The published, versioned SaltWatch OTA image from the official release manifest. | Normal SaltWatch updates. |
| **Firmware** | Home Assistant's ESPHome Device Builder integration | A newly compiled image from the adopted YAML configuration. | Custom YAML changes, development, or recovery. |

These entries update the same physical device, but they are not duplicates:
they obtain and build the firmware differently. Home Assistant normally keeps
its **Firmware** entry disabled, which is why it can appear grey with no state.
Leave it disabled when using the standard SaltWatch firmware. It can be enabled
later if a custom Device Builder build is needed. Disabling it does not remove
SaltWatch, Device Builder, or either OTA capability.

## Updates through Device Builder

Use this method for custom YAML changes, development, or recovery. For normal
published SaltWatch releases, use **SaltWatch Firmware Update** instead.

To install through Device Builder:

1. Open SaltWatch in ESPHome Device Builder.
2. Select **Install → Wirelessly**.
3. Wait for compilation, upload, and reboot to complete.

ESPHome's native OTA path is passwordless in SaltWatch. The encrypted native
API is separate and remains protected after adoption.

## Updates through the local web interface

1. Download `saltwatch-<version>.ota.bin` from the
   [SaltWatch releases](https://github.com/thomasgregg/saltwatch/releases/latest).
   For a custom build, use **Install → Manual download** in Device Builder and
   select the OTA image, normally `firmware.bin` or `firmware.ota.bin`.
2. Open the active local address, or use the device IP.
3. Use the file picker in **Firmware Upload**, directly below **Device Maintenance**.
4. Select the OTA image and choose **Update**.
5. Keep power connected until SaltWatch reboots.

Never upload `firmware.factory.bin` through the local web updater. A factory
image is a merged USB-flashing image; the web updater requires an OTA image.

## Manual source installation in Device Builder

Use this path only if you do not want the hosted installer.

1. Download or clone the repository.
2. Copy `saltwatch.yaml`, `saltwatch-core.yaml`, and the `web/` directory into
   the Device Builder configuration directory, preserving their relative paths.
   The build requires `web/saltwatch-web.js`; the two YAML files alone are not
   sufficient.
3. Copy `secrets.yaml.example` to `secrets.yaml` and set:

   ```yaml
   wifi_ssid: "YOUR_WIFI_NAME"
   wifi_password: "YOUR_WIFI_PASSWORD"
   api_encryption_key: "YOUR_32_BYTE_BASE64_KEY"
   ```

4. Generate the API key with Device Builder or:

   ```sh
   openssl rand -base64 32
   ```

5. Open `saltwatch.yaml`, select **Install**, and choose the USB option offered
   for your computer or Home Assistant host.
6. Select the ATOM Lite serial port and complete the flash.

Do not commit `secrets.yaml`.

## Command-line installation

With ESPHome 2026.11.1 installed and `secrets.yaml` present:

```sh
esphome config saltwatch.yaml
esphome run saltwatch.yaml --device /dev/ttyUSB0
```

On macOS, the serial port commonly resembles `/dev/cu.usbserial-*`. After the
first flash, use the active hostname or the device IP for a wireless update:

```sh
esphome run saltwatch.yaml --device saltwatch-a1b2c3.local
```

Replace `a1b2c3` with the suffix assigned to your device.

## Network access warning

The local HTTP interface, its controls, web OTA, and native ESPHome OTA have no
authentication. Anyone with network access to SaltWatch can change calibration,
press exposed buttons, or replace the firmware. Keep the device on a trusted,
preferably isolated IoT network, never expose its ports to the internet, and
restrict access with firewall rules where possible.

## Check for updates or restart

Open the SaltWatch device in Home Assistant or **Device Maintenance** in the
local interface. Select **Check for Updates** to check for the latest official
release immediately. It does not install anything; if an update is available,
select **SaltWatch Firmware Update** to install it. Internet access is needed
for the release check. The normal six-hour checks continue automatically.

Select **Restart Device** to reboot SaltWatch from either interface. Saved
Wi-Fi credentials, calibration, alert settings, and forecast learning remain.
The device briefly goes offline, and any unfinished refill request is cancelled.
If you only want to find a new release, use **Check for Updates**.
