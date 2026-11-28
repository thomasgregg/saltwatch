# Offline device web interface

`saltwatch-web.js` is the offline ESPHome v3 frontend bundled with ESPHome
2026.11.1, with the CSS corrections in `layout.css`: centered unit labels,
unbroken number inputs, and a narrow-screen layout that puts number controls
below their full labels.

The header uses the blue SaltWatch icon in `saltwatch-icon.svg` and links to
the SaltWatch GitHub project in a new tab. The same SVG is embedded as the
browser favicon; neither icon needs internet access.

The **Forecast and Refill** group includes **Refill Status** below the
manual control. Its short messages use the existing entity layout. Manual recording waits for fresh readings;
the status lets someone who walked away check its result later.

The **Local Web Address** row uses ESPHome's native text field and save
behavior. `hostname.js` keeps `.local` outside the editable value and previews
the draft in the **Web Address Status** row until editing ends.

The native OTA upload form has its own **Firmware Upload** section immediately
below **Device Maintenance**, using the original file picker and **Update**
button without a disclosure or helper sentence.
`maintenance.css` keeps the file picker within narrow screens. A named slot
keeps the form owned by the original component, preserving its selected file
when live readings refresh. Uploads still use ESPHome's native multipart POST
endpoint, including when the interface is served under a URL prefix. The section is shown
only when web OTA is enabled.

The firmware embeds this script through `web_server.js_include` and serves it
locally at `/0.js`. The external script URL is disabled, so the interface's
controls work without internet access. ESPHome's Iconify component still fetches
uncached entity icons from external Iconify services; those icons may be absent
offline. ESPHome's `local` option is false because its stock all-in-one page
bypasses custom script includes.

Regenerate using the validated ESPHome environment:

```sh
python tools/build_web_ui.py
```

After changing the ESPHome version, review the patch and verify the slider,
unit labels, number inputs, switches, and the manual upload at desktop and
narrow widths. The generator fails if an upstream patch location changes.

Upstream: <https://github.com/esphome/esphome-webserver> (MIT; see `LICENSE`).
Third-party license notices are retained in the generated script.
