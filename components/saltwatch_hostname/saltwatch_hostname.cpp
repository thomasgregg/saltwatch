#include "saltwatch_hostname.h"

#include "esphome/components/network/util.h"
#include "esphome/components/ota/ota_backend.h"
#include "esphome/core/application.h"
#include "esphome/core/hal.h"

#include <algorithm>

namespace esphome::saltwatch_hostname {

namespace {

constexpr uint32_t HOSTNAME_PREFERENCE_KEY = 0x5D01CC89;
constexpr uint32_t QUERY_TIMEOUT_MS = 800;
// After the setter returns, the network stack still needs time to probe and
// may elect a different name if two devices claimed it at the same time.
constexpr uint32_t ANNOUNCE_SETTLE_MS = 2000;
constexpr uint32_t READ_INTERVAL_MS = 1000;

bool is_space(char c) {
  return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\f' || c == '\v';
}

}  // namespace

bool normalize_hostname(std::string_view input, std::string &label) {
  while (!input.empty() && is_space(input.front()))
    input.remove_prefix(1);
  while (!input.empty() && is_space(input.back()))
    input.remove_suffix(1);
  if (input.size() > 37)
    return false;

  label.assign(input);
  for (auto &c : label) {
    if (c >= 'A' && c <= 'Z')
      c += 'a' - 'A';
  }
  if (label.ends_with(".local"))
    label.resize(label.size() - 6);
  if (label.empty())
    return input.empty();
  return label.size() <= 31 && label.front() != '-' && label.back() != '-' &&
         std::all_of(label.begin(), label.end(), [](char c) {
           return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-';
         });
}

void LocalHostname::set_entities(text::Text *address, text_sensor::TextSensor *status) {
  this->address_ = address;
  this->status_ = status;
}

void LocalHostname::setup() {
  this->default_name_ = App.get_name().c_str();
  this->active_name_ = this->default_name_;
  this->preference_ = global_preferences->make_preference<StoredHostname>(HOSTNAME_PREFERENCE_KEY);
  if (this->preference_.load(&this->stored_)) {
    std::string normalized;
    const auto end = std::find(this->stored_.begin(), this->stored_.end(), '\0');
    const std::string_view saved(this->stored_.data(), end - this->stored_.begin());
    if (normalize_hostname(saved, normalized) && saved == normalized) {
      this->restore_pending_ = !saved.empty();
    } else {
      this->stored_.fill('\0');
    }
  }
  this->address_->publish_state(this->default_name_);
  this->status_->publish_state("Waiting for network");
}

bool LocalHostname::read_active_(std::string &label) {
  char hostname[MDNS_NAME_BUF_LEN];
  if (mdns_hostname_get(hostname) != ESP_OK)
    return false;
  label.assign(hostname);
  return true;
}

void LocalHostname::publish_active_(const char *error) {
  this->address_->publish_state(this->active_name_);
  if (error != nullptr)
    this->status_->publish_state(error);
  else
    this->status_->publish_state("Active: " + this->active_name_ + ".local");
}

void LocalHostname::request_change(std::string_view input) {
  std::string label;
  if (this->stage_ != Stage::IDLE) {
    this->status_->publish_state("Address change in progress. Try again in a moment.");
    return;
  }
  if (!normalize_hostname(input, label)) {
    this->finish_("Use up to 31 letters, digits or hyphens.");
    return;
  }
  if (this->start_change_(label)) {
    this->restore_pending_ = false;
  }
}

bool LocalHostname::start_change_(const std::string &label) {
  if (!network::is_connected() || !this->read_active_(this->active_name_)) {
    this->finish_("Network unavailable. Try again when connected.");
    return false;
  }
  ota::UpdateLock lock;
  if (!lock.try_acquire()) {
    this->finish_("Firmware update in progress. Try again later.");
    return false;
  }

  this->requested_override_ = label == this->default_name_ ? "" : label;
  this->requested_name_ = label.empty() ? this->default_name_ : label;
  this->previous_name_ = this->active_name_;
  if (this->requested_name_ == this->active_name_) {
    const bool saved = this->persist_();
    this->finish_(saved ? nullptr : "Unable to save the web address.");
    return saved;
  }

  this->lookups_ = {};
  this->lookup_error_ = nullptr;
  constexpr std::array query_types{MDNS_TYPE_A, MDNS_TYPE_AAAA};
  for (size_t index = 0; index < query_types.size(); ++index) {
    auto &lookup = this->lookups_[index];
    lookup.query = mdns_query_async_new(this->requested_name_.c_str(), nullptr, nullptr, query_types[index],
                                        QUERY_TIMEOUT_MS, 1, nullptr);
    if (lookup.query == nullptr) {
      this->lookup_error_ = "Unable to check the web address. Try again.";
      break;
    }
  }
  this->stage_ = Stage::LOOKUP;
  this->status_->publish_state("Checking address");
  return true;
}

void LocalHostname::poll_lookup_(uint32_t now) {
  if (!network::is_connected())
    this->lookup_error_ = "Network disconnected. Try again when connected.";
  for (auto &lookup : this->lookups_) {
    if (lookup.query == nullptr)
      continue;
    mdns_result_t *result = nullptr;
    if (!mdns_query_async_get_results(lookup.query, 0, &result, nullptr))
      continue;
    lookup.in_use = result != nullptr;
    mdns_query_results_free(result);
    // Espressif requires a completed query before it can be deleted.
    mdns_query_async_delete(lookup.query);
    lookup.query = nullptr;
  }
  if (std::any_of(this->lookups_.begin(), this->lookups_.end(),
                  [](const Lookup &lookup) { return lookup.query != nullptr; }))
    return;
  if (this->lookup_error_ != nullptr) {
    this->finish_(this->lookup_error_);
    return;
  }
  for (const auto &lookup : this->lookups_) {
    if (lookup.in_use) {
      this->finish_("Address in use. Choose another name.");
      return;
    }
  }

  ota::UpdateLock lock;
  if (!lock.try_acquire()) {
    this->finish_("Firmware update in progress. Try again later.");
    return;
  }
  if (mdns_hostname_set(this->requested_name_.c_str()) != ESP_OK) {
    this->finish_("Unable to change the web address.");
    return;
  }
  this->applied_at_ = now;
  this->stage_ = Stage::ANNOUNCING;
}

bool LocalHostname::persist_() {
  StoredHostname updated{};
  std::copy(this->requested_override_.begin(), this->requested_override_.end(), updated.begin());
  if (updated == this->stored_)
    return true;
  if (!this->preference_.save(&updated))
    return false;
  if (!global_preferences->sync()) {
    // Replace any queued new value so a later sync cannot save a failed rename.
    this->preference_.save(&this->stored_);
    global_preferences->sync();
    return false;
  }
  this->stored_ = updated;
  return true;
}

void LocalHostname::finish_announcement_() {
  const char *error = nullptr;
  ota::UpdateLock lock;
  if (!lock.try_acquire()) {
    error = "Firmware update in progress. Try again later.";
  } else if (!this->read_active_(this->active_name_)) {
    error = "Unable to confirm the web address. Try again.";
  } else if (this->active_name_ != this->requested_name_) {
    error = "Address in use. Choose another name.";
  } else if (!this->persist_()) {
    error = "Unable to save the web address.";
  }
  if (error != nullptr)
    this->rollback_(error);
  else
    this->finish_();
}

void LocalHostname::rollback_(const char *error) {
  if (mdns_hostname_set(this->previous_name_.c_str()) != ESP_OK)
    error = "Could not restore the prior address. See the field above.";
  this->finish_(error);
}

void LocalHostname::finish_(const char *error) {
  this->stage_ = Stage::IDLE;
  this->read_active_(this->active_name_);
  this->active_reported_ = true;
  this->publish_active_(error);
}

void LocalHostname::loop() {
  const auto now = millis();
  if (this->stage_ != Stage::IDLE) {
    if (this->stage_ == Stage::LOOKUP) {
      this->poll_lookup_(now);
    } else if (!network::is_connected()) {
      this->rollback_("Network disconnected. Try again when connected.");
    } else if (now - this->applied_at_ >= ANNOUNCE_SETTLE_MS) {
      this->finish_announcement_();
    }
    return;
  }

  if (now - this->last_read_at_ < READ_INTERVAL_MS || !network::is_connected())
    return;
  this->last_read_at_ = now;
  std::string actual;
  if (!this->read_active_(actual))
    return;
  if (!this->active_reported_ || actual != this->active_name_) {
    const bool address_changed = this->active_reported_;
    this->active_name_ = actual;
    this->active_reported_ = true;
    this->publish_active_(address_changed ? "The network changed the address. See the field above." : nullptr);
  }
  if (this->restore_pending_) {
    this->restore_pending_ = false;
    this->start_change_(this->stored_.data());
  }
}

}  // namespace esphome::saltwatch_hostname
