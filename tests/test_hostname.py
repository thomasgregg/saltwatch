#!/usr/bin/env python3
"""Exercise the firmware hostname component with simulated mDNS and flash."""

from pathlib import Path
import os
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "components/saltwatch_hostname"
HEADERS = (
    "esphome/components/text/text.h",
    "esphome/components/text_sensor/text_sensor.h",
    "esphome/components/network/util.h",
    "esphome/components/ota/ota_backend.h",
    "esphome/core/application.h",
    "esphome/core/component.h",
    "esphome/core/hal.h",
    "esphome/core/preferences.h",
    "mdns.h",
)

STUB = r"""
#pragma once
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <string>
#include <utility>

inline uint32_t clock_ms = 0;
inline bool connected = true, ota_active = false, fail_sync = false, fail_aaaa = false;
inline size_t query_count = 0, write_count = 0;
inline std::string active = "saltwatch-a1b2c3", occupied_v4, occupied_v6;
inline std::array<char, 32> flash{}, pending{};

constexpr int ESP_OK = 0;
constexpr int MDNS_TYPE_A = 1, MDNS_TYPE_AAAA = 28, MDNS_NAME_BUF_LEN = 64;
struct mdns_result_t {};
struct mdns_search_once_t {
  uint32_t deadline;
  bool in_use;
  bool complete = false;
};
inline int mdns_hostname_get(char *value) {
  std::strcpy(value, active.c_str());
  return ESP_OK;
}
inline int mdns_hostname_set(const char *value) {
  active = value;
  return ESP_OK;
}
inline mdns_search_once_t *mdns_query_async_new(
    const char *name, const char *, const char *, uint16_t type, uint32_t timeout, size_t, void *) {
  if (type == MDNS_TYPE_AAAA && fail_aaaa)
    return nullptr;
  ++query_count;
  return new mdns_search_once_t{clock_ms + timeout, (type == MDNS_TYPE_A ? occupied_v4 : occupied_v6) == name};
}
inline bool mdns_query_async_get_results(
    mdns_search_once_t *query, uint32_t, mdns_result_t **result, uint8_t *) {
  if (clock_ms < query->deadline)
    return false;
  query->complete = true;
  *result = query->in_use ? new mdns_result_t{} : nullptr;
  return true;
}
inline int mdns_query_async_delete(mdns_search_once_t *query) {
  assert(query->complete);
  delete query;
  --query_count;
  return ESP_OK;
}
inline void mdns_query_results_free(mdns_result_t *result) { delete result; }

namespace esphome {
inline uint32_t millis() { return clock_ms; }
namespace setup_priority { constexpr float AFTER_CONNECTION = 100; }
namespace network { inline bool is_connected() { return connected; } }
namespace ota {
class UpdateLock {
 public:
  bool try_acquire() { return !ota_active; }
};
}
class Component {
 public:
  virtual float get_setup_priority() const = 0;
  virtual void setup() = 0;
  virtual void loop() = 0;
};
inline struct {
  std::string get_name() const { return "saltwatch-a1b2c3"; }
} App;
class ESPPreferenceObject {
 public:
  bool load(std::array<char, 32> *value) {
    *value = flash;
    return true;
  }
  bool save(const std::array<char, 32> *value) {
    ++write_count;
    pending = *value;
    return true;
  }
};
struct Preferences {
  template<typename T> ESPPreferenceObject make_preference(uint32_t) { return {}; }
  bool sync() {
    if (std::exchange(fail_sync, false))
      return false;
    flash = pending;
    return true;
  }
};
inline Preferences preferences;
inline Preferences *global_preferences = &preferences;
namespace text {
class Text {
 public:
  std::string state;
  void publish_state(const std::string &value) { state = value; }
 protected:
  virtual void control(const std::string &) = 0;
};
}
namespace text_sensor {
class TextSensor {
 public:
  std::string state;
  void publish_state(const std::string &value) { state = value; }
};
}
}
"""

CASES = r"""
#include "saltwatch_hostname.h"

using namespace esphome;
using namespace esphome::saltwatch_hostname;

class EditableAddress : public HostnameText {
 public:
  using HostnameText::HostnameText;
  using HostnameText::control;
};

struct Device {
  LocalHostname hostname;
  EditableAddress field{&hostname};
  text_sensor::TextSensor status;

  Device() {
    hostname.set_entities(&field, &status);
    hostname.setup();
    advance(1000);
  }
  void advance(uint32_t ms) {
    clock_ms += ms;
    hostname.loop();
  }
  void change(const std::string &text) {
    field.control(text);
    advance(1000);
    advance(2100);
  }
};

int main() {
  std::string label;
  assert(normalize_hostname("  SaltWatch-Utility.LOCAL  ", label) && label == "saltwatch-utility");
  assert(normalize_hostname(std::string(31, 'x') + ".local", label));
  assert(normalize_hostname("", label) && label.empty());
  for (const auto *invalid : {".local", "http://local", "bad_host", "-leading", "space here", "folder/page",
                              "trailing-", "foo.local.local", "ümlaut", "01234567890123456789012345678901"})
    assert(!normalize_hostname(invalid, label));

  Device device;
  assert(device.field.state == "saltwatch-a1b2c3");
  assert(device.status.state == "Active: saltwatch-a1b2c3.local");
  device.change("SALTWATCH-a1b2c3.LOCAL");
  assert(write_count == 0 && query_count == 0);

  device.field.control(" Utility.LOCAL ");
  assert(query_count == 2 && device.status.state == "Checking address");
  device.field.control("other");
  assert(device.status.state.find("in progress") != std::string::npos);
  device.advance(1000);
  assert(active == "utility" && query_count == 0 && write_count == 0);
  device.advance(2100);
  assert(device.field.state == "utility" && std::string(flash.data()) == "utility");
  assert(device.status.state == "Active: utility.local");

  device.change("bad_name");
  assert(device.field.state == "utility" && device.status.state.find("Use up to") == 0);
  occupied_v4 = "occupied";
  device.change("occupied");
  occupied_v4.clear();
  occupied_v6 = "occupied";
  device.change("occupied");
  occupied_v6.clear();
  assert(active == "utility" && device.status.state.find("Address in use") == 0);

  device.field.control("claimed-at-the-same-time");
  device.advance(1000);
  active = "claimed-at-the-same-time-2";
  device.advance(2100);
  assert(active == "utility" && device.status.state.find("Address in use") == 0);

  fail_sync = true;
  device.change("flash-failure");
  assert(active == "utility" && std::string(flash.data()) == "utility");
  assert(device.status.state == "Unable to save the web address.");

  fail_aaaa = true;
  device.change("probe-error");
  fail_aaaa = false;
  assert(query_count == 0 && active == "utility");
  assert(device.status.state.find("Unable to check") == 0);

  device.field.control("offline");
  connected = false;
  device.advance(100);
  assert(query_count == 2);
  device.advance(1000);
  assert(query_count == 0 && active == "utility");
  assert(device.status.state.find("Network disconnected") == 0);
  connected = true;

  device.field.control("offline-after-claim");
  device.advance(1000);
  connected = false;
  device.advance(100);
  assert(active == "utility" && std::string(flash.data()) == "utility");
  connected = true;

  ota_active = true;
  device.change("updating");
  ota_active = false;
  assert(active == "utility" && query_count == 0);
  assert(device.status.state.find("Firmware update") == 0);

  device.field.control("ota-after-claim");
  device.advance(1000);
  ota_active = true;
  device.advance(2100);
  ota_active = false;
  assert(active == "utility" && std::string(flash.data()) == "utility");
  assert(device.status.state.find("Firmware update") == 0);

  active = "saltwatch-a1b2c3";
  Device rebooted;
  rebooted.advance(1000);
  rebooted.advance(2100);
  assert(active == "utility" && rebooted.field.state == "utility");
  assert(rebooted.status.state == "Active: utility.local");
  rebooted.change("");
  assert(active == "saltwatch-a1b2c3" && flash.front() == '\0');
  assert(rebooted.field.state == "saltwatch-a1b2c3");
  assert(rebooted.status.state == "Active: saltwatch-a1b2c3.local");
}
"""


def main():
    with tempfile.TemporaryDirectory(prefix="saltwatch-hostname-test-") as directory:
        sandbox = Path(directory)
        (sandbox / "test_esp.h").write_text(STUB)
        for header in HEADERS:
            path = sandbox / header
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('#include "test_esp.h"\n')
        cases = sandbox / "cases.cpp"
        cases.write_text(CASES)
        binary = sandbox / "test"
        subprocess.run(
            [os.environ.get("CXX", "c++"), "-std=c++20", "-I", str(sandbox),
             "-I", str(COMPONENT), str(cases), str(COMPONENT / "saltwatch_hostname.cpp"),
             "-o", str(binary)],
            check=True,
        )
        subprocess.run([str(binary)], check=True)
    print("SaltWatch hostname checks passed")


if __name__ == "__main__":
    main()
