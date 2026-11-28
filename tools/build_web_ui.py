#!/usr/bin/env python3
"""Bundle ESPHome's offline frontend with SaltWatch's layout adjustments."""

import gzip
from importlib.metadata import version
from pathlib import Path
import re
from urllib.parse import quote

import esphome


ESPHOME_VERSION = "2026.11.1"


def replace_once(script, old, new):
    assert script.count(old) == 1, "Upstream frontend changed; review the patch"
    return script.replace(old, new)


def main():
    assert version("esphome") == ESPHOME_VERSION, "Use the validated ESPHome version"
    header = Path(esphome.__file__).parent / "components/web_server/server_index_v3.h"
    array = header.read_text().split("constexpr uint8_t INDEX_GZ[] PROGMEM = {", 1)[1].split("};", 1)[0]
    html = gzip.decompress(bytes(int(x, 16) for x in re.findall(r"0x([0-9a-f]{2})", array))).decode()
    script = re.search(r"<script\b[^>]*>(.*?)</script>", html, re.S).group(1)
    web = Path(__file__).resolve().parents[1] / "web"
    # Share one embedded asset between the header and favicon, including offline.
    icon = (web / "saltwatch-icon.svg").read_text().strip()
    icon_url = "data:image/svg+xml," + quote(icon, safe="")
    script = replace_once(
        script,
        '<a href="https://esphome.io/web-api" id="logo" title="${this.version}">'
        '<esp-logo style="width:52px;height:40px"></esp-logo></a>',
        '<a href="https://github.com/thomasgregg/saltwatch" id="logo" '
        'title="SaltWatch project on GitHub" aria-label="SaltWatch project on GitHub" '
        'target="_blank" rel="noopener noreferrer">'
        f'<img src="{icon_url}" alt="SaltWatch" width="52" height="40" '
        'style="object-fit:contain;object-position:center"></a>',
    )
    favicon = re.search(r'n&&\(n\.href=`data:image/svg\+xml,.*?</svg>`\)', script)
    assert favicon is not None, "Upstream favicon changed; review the patch"
    script = replace_once(script, favicon.group(0), f'n&&(n.href=`{icon_url}`)')
    marker = "input[type=color]::-webkit-color-swatch-wrapper{padding:0!important}"
    assert script.count(marker) == 1, "Upstream layout changed; review the patch"
    css = (web / "layout.css").read_text()
    assert "`" not in css and "${" not in css
    script = replace_once(script, marker, marker + "\n" + css)

    # Keep the native multipart upload form owned by esp-app, but project it
    # immediately after the maintenance group through a named slot. Lit retains
    # the form and selected file when sensor readings rerender.
    script = replace_once(
        script,
        '<esp-entity-table .scheme="${this.scheme}"></esp-entity-table>${this.renderOta()}',
        '<esp-entity-table .scheme="${this.scheme}">${this.renderOta()}</esp-entity-table>',
    )
    script = replace_once(
        script,
        '</div>`)}</div>`)} ${this.renderShowAll()}',
        '</div>`)}</div>${e===`Device Maintenance`?D`<slot name="saltwatch-maintenance"></slot>`:k}'
        '`)} ${this.renderShowAll()}',
    )
    script = replace_once(
        script,
        'D`<div class="tab-header">OTA Update</div><form method="POST" '
        'action="${hr()}/update" enctype="multipart/form-data" class="tab-container">'
        '<input class="btn" type="file" name="update" accept="application/octet-stream"> '
        '<input class="btn" type="submit" value="Update"></form>`',
        'D`<div slot="saltwatch-maintenance">'
        '<div class="tab-header">Firmware Upload</div>'
        '<form class="tab-container manual-update" '
        'method="POST" action="${hr()}/update" enctype="multipart/form-data">'
        '<input id="manual-firmware-file" class="btn" type="file" name="update" '
        'aria-label="OTA firmware file (.bin)" accept=".bin,application/octet-stream" required> '
        '<input class="btn" type="submit" value="Update"></form></div>`',
    )
    maintenance_css = (web / "maintenance.css").read_text()
    assert "`" not in maintenance_css and "${" not in maintenance_css
    script = replace_once(script, 'form .btn{margin-right:0}',
                          'form .btn{margin-right:0}\n' + maintenance_css)

    # Keep ESPHome's native text input and change action. Only the hostname
    # entity gets a suffix and a draft preview in its existing status row.
    script = (web / "hostname.js").read_text() + "\n" + script
    script = replace_once(
        script,
        'render_text(){if(this.entity)return this._textinput(this.entity,`set`,`value`,this.entity.value,'
        'this.entity.min_length,this.entity.max_length,this.entity.pattern)}',
        'render_text(){const entity=this.entity;if(!entity)return;'
        'const isHostname=entity.unique_id===saltwatchHostnameId;'
        'const field=this._textinput(entity,`set`,`value`,entity.value,entity.min_length,'
        'entity.max_length,entity.pattern,isHostname);'
        'return isHostname?D`<div class="saltwatch-hostname-input">${field}'
        '<span id="saltwatch-hostname-suffix">.local</span></div>`:field;}',
    )
    script = replace_once(
        script,
        '_textinput(e,t,n,r,i,a,o){return D`<input',
        '_textinput(e,t,n,r,i,a,o,isHostname=false){return D`<input',
    )
    script = replace_once(
        script,
        'maxlength="${a??255}" pattern="${o||``}" .value="${r}" @change="${r=>{let i=r.target?.value;'
        'this.actioner?.restAction(e,`${t}?${n}=${encodeURIComponent(i)}`)}}">',
        'maxlength="${a??255}" pattern="${o||``}" .value="${r}" '
        'spellcheck="${isHostname?\"false\":k}" '
        'aria-describedby="${isHostname?\"saltwatch-hostname-suffix\":k}" '
        '@input="${isHostname?(event=>saltwatchPreviewHostname(this.actioner,e,event.target)):undefined}" '
        '@blur="${isHostname?(()=>saltwatchEndHostnameEdit(this.actioner)):undefined}" '
        '@change="${event=>{let value=event.target?.value;'
        'if(isHostname){value=saltwatchInputHostname(value).trim().toLowerCase();event.target.value=value;'
        'saltwatchEndHostnameEdit(this.actioner);}'
        'this.actioner?.restAction(e,`${t}?${n}=${encodeURIComponent(value)}`)}}">',
    )
    script = replace_once(
        script,
        'this.has_controls&&e.has_action?this.control(e):D`<div>${e.state}</div>`',
        'this.has_controls&&e.has_action?this.control(e):e.unique_id===saltwatchHostnameStatusId?D`'
        '<div class="saltwatch-hostname-status" '
        'aria-live="${saltwatchHostnameDraft.has(this)?"off":"polite"}">'
        '${saltwatchHostnameStatus(this,e)}</div>`:D`<div>${e.state}</div>`',
    )
    target = web / "saltwatch-web.js"
    target.parent.mkdir(exist_ok=True)
    target.write_text(f"// ESPHome {ESPHOME_VERSION} offline web UI; see README.md and LICENSE.\n" + script + "\n")
    print(f"Generated {target}")


if __name__ == "__main__":
    main()
