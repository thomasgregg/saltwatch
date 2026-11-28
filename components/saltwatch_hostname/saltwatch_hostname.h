#pragma once

#include "esphome/components/text/text.h"
#include "esphome/components/text_sensor/text_sensor.h"
#include "esphome/core/component.h"
#include "esphome/core/preferences.h"

#include <array>
#include <mdns.h>
#include <string>
#include <string_view>

namespace esphome::saltwatch_hostname {

// An empty label requests the factory address. Keep the label within ESPHome's
// node name length so it can also be used from Device Builder.
bool normalize_hostname(std::string_view input, std::string &label);

class LocalHostname : public Component {
 public:
  float get_setup_priority() const override { return setup_priority::AFTER_CONNECTION - 1; }
  void setup() override;
  void loop() override;
  void set_entities(text::Text *address, text_sensor::TextSensor *status);
  void request_change(std::string_view input);

 protected:
  using StoredHostname = std::array<char, 32>;
  enum class Stage { IDLE, LOOKUP, ANNOUNCING };
  struct Lookup {
    mdns_search_once_t *query{nullptr};
    bool in_use{false};
  };

  bool start_change_(const std::string &label);
  void poll_lookup_(uint32_t now);
  void finish_announcement_();
  bool persist_();
  void finish_(const char *error = nullptr);
  void rollback_(const char *error);
  void publish_active_(const char *error = nullptr);
  bool read_active_(std::string &label);

  text::Text *address_{nullptr};
  text_sensor::TextSensor *status_{nullptr};
  ESPPreferenceObject preference_;
  StoredHostname stored_{};
  bool restore_pending_{false};
  bool active_reported_{false};
  Stage stage_{Stage::IDLE};
  std::string default_name_;
  std::string active_name_;
  std::string previous_name_;
  std::string requested_name_;
  std::string requested_override_;
  std::array<Lookup, 2> lookups_{};
  const char *lookup_error_{nullptr};
  uint32_t applied_at_{0};
  uint32_t last_read_at_{0};
};

class HostnameText : public text::Text {
 public:
  explicit HostnameText(LocalHostname *parent) : parent_(parent) {}

 protected:
  void control(const std::string &value) override { this->parent_->request_change(value); }
  LocalHostname *parent_;
};

}  // namespace esphome::saltwatch_hostname
