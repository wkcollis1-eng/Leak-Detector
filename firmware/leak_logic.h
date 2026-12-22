// Leak node decision logic, kept out of the YAML so test/test_leak_logic.cpp runs the exact code
// that ships. No ESPHome or ESP-IDF calls in here.
#pragma once
#include <cmath>
#include <cstdint>

namespace leak {

enum class Reading : uint8_t { DRY, WET, OPEN, STRAY, ADC_FAIL, BAD_LIMITS, SHORT };
enum class Fault : uint8_t { NONE, OPEN, STRAY, ADC_FAIL, BAD_LIMITS, UNSTABLE, SHORT };   // SHORT: pump switch only

// Averages the ADC reads of one driven pulse. ESPHome's adc sample() returns 0 V, not NaN, when a
// read fails (adc_sensor_esp32.cpp, 2026.12.2), and a few zeros averaged in would drag a wet
// reading down into the dry band. So near-zero reads are dropped when the rest are clearly not
// near zero; if they are the majority, the sample is NaN (ADC_FAIL). When every read is near zero
// an open cable and a dead ADC look the same, and it reports as an open cable: still a fault.
class PulseMean {
 public:
  void add(float v) {
    if (v < 0.02f) {
      this->low_++;
      this->low_sum_ += v;
    } else {                       // NaN lands here too, and makes the mean NaN
      this->good_++;
      this->good_sum_ += v;
    }
  }
  float mean() const {
    if (this->low_ + this->good_ == 0) return NAN;
    const float good_mean = this->good_ ? this->good_sum_ / this->good_ : 0.0f;
    if (good_mean < 0.1f) return (this->low_sum_ + this->good_sum_) / (this->low_ + this->good_);
    return this->good_ >= this->low_ ? good_mean : NAN;
  }

 protected:
  int low_{0};
  int good_{0};
  float low_sum_{0};
  float good_sum_{0};
};

// One sample -> one reading.
//   rest_v  : sense voltage with the drive pin released (should be ~0 V: R3 pulls it down)
//   drive_v : sense voltage with the drive pin at 3.3 V
// Anything that cannot be trusted is a fault reading, never DRY.
inline Reading classify(float rest_v, float drive_v, float wet_v, float open_v, float stray_v) {
  if (std::isnan(rest_v) || std::isnan(drive_v)) return Reading::ADC_FAIL;
  // Limits this close leave no dry band. Written as !(>=) so a NaN limit also lands here.
  if (!(wet_v - open_v >= 0.2f)) return Reading::BAD_LIMITS;
  if (rest_v > stray_v) return Reading::STRAY;   // voltage with no drive: the driven value means nothing
  if (drive_v > wet_v) return Reading::WET;
  if (drive_v < open_v) return Reading::OPEN;
  return Reading::DRY;
}

// Looks at the last 5 samples (10 s apart):
//   3 or more WET               -> leak on
//   3 or more not DRY           -> fault on; the leak state is left as it was
//   5 of 5 DRY                  -> leak off, fault off
//   none of these for 30 samples -> fault on (UNSTABLE): 5 min without a clear answer is not "dry"
// So a leak clears only on a confirmed dry floor. A cable that fails while wet reports both.
class Monitor {
 public:
  void add(Reading r) {
    this->hist_[this->next_] = r;
    this->next_ = (this->next_ + 1) % N;
    if (this->count_ < N) this->count_++;

    uint8_t wet = 0, dry = 0;
    for (uint8_t i = 0; i < this->count_; i++) {
      if (this->hist_[i] == Reading::WET) wet++;
      if (this->hist_[i] == Reading::DRY) dry++;
    }
    if (wet >= NEED) {
      this->leak_ = true;
      this->leak_known_ = true;
      this->settle_(Fault::NONE);
    } else if (this->count_ - dry >= NEED) {
      this->settle_(this->newest_fault_());
    } else if (dry == N) {
      this->leak_ = false;
      this->leak_known_ = true;
      this->settle_(Fault::NONE);
    } else if (this->undecided_ < UNSTABLE_AFTER && ++this->undecided_ == UNSTABLE_AFTER) {
      this->fault_ = Fault::UNSTABLE;
      this->decided_ = true;
    }
  }

  bool decided() const { return this->decided_; }        // false until the first verdict after boot
  bool leak_known() const { return this->leak_known_; }  // false after boot if only faults were seen
  bool leak() const { return this->leak_; }
  Fault fault() const { return this->fault_; }
  bool alarm() const { return this->leak_ || this->fault_ != Fault::NONE; }

  const char *text() const {
    if (!this->decided_) return "Starting";
    switch (this->fault_) {
      case Fault::OPEN: return this->leak_ ? "Wet, then open cable" : "Open cable";
      case Fault::STRAY: return this->leak_ ? "Wet, then stray voltage" : "Stray voltage";
      case Fault::ADC_FAIL: return this->leak_ ? "Wet, then ADC failed" : "ADC failed";
      case Fault::BAD_LIMITS: return this->leak_ ? "Wet, then bad thresholds" : "Bad thresholds";
      case Fault::UNSTABLE: return this->leak_ ? "Wet, then unstable" : "Unstable reading";
      case Fault::SHORT: return this->leak_ ? "Wet, then shorted cable" : "Shorted cable";
      case Fault::NONE: break;
    }
    return this->leak_ ? "Wet" : "Dry";
  }

 protected:
  static constexpr uint8_t N = 5;
  static constexpr uint8_t NEED = 3;
  static constexpr uint8_t UNSTABLE_AFTER = 30;

  void settle_(Fault f) {
    this->fault_ = f;
    this->decided_ = true;
    this->undecided_ = 0;
  }

  // The most recent fault reading in the window. Called only with 3 or more not DRY and fewer than
  // 3 WET, so there always is one; the UNSTABLE at the end is unreachable.
  Fault newest_fault_() const {
    for (uint8_t k = 1; k <= this->count_; k++) {
      switch (this->hist_[(this->next_ + N - k) % N]) {
        case Reading::OPEN: return Fault::OPEN;
        case Reading::STRAY: return Fault::STRAY;
        case Reading::ADC_FAIL: return Fault::ADC_FAIL;
        case Reading::BAD_LIMITS: return Fault::BAD_LIMITS;
        case Reading::SHORT: return Fault::SHORT;
        default: break;
      }
    }
    return Fault::UNSTABLE;
  }

  Reading hist_[N]{};
  uint8_t next_{0};
  uint8_t count_{0};
  uint8_t undecided_{0};
  bool decided_{false};
  bool leak_known_{false};
  bool leak_{false};
  Fault fault_{Fault::NONE};
};

// Pump high-water switch (basement node). 3.3 V -> R6 1k -> cable -> R9 330R -> the pump's normally
// closed contact, with R8 680R across it -> GND. So all four states sit at different voltages:
//   shorted cable or dead ADC 0 V | contact closed 0.82 V | contact open 1.66 V | cut cable 3.3 V (reads ~2.5)
// The same Monitor then decides, with "WET" meaning high water and "DRY" meaning normal.
inline Reading classify_pump(float v) {
  if (std::isnan(v)) return Reading::ADC_FAIL;
  if (v < 0.4f) return Reading::SHORT;
  if (v < 1.2f) return Reading::DRY;
  if (v < 2.1f) return Reading::WET;
  return Reading::OPEN;
}

inline const char *pump_text(const Monitor &m) {
  if (!m.decided()) return "Starting";
  switch (m.fault()) {
    case Fault::OPEN: return m.leak() ? "High water, then cut cable" : "Cut cable";
    case Fault::SHORT: return m.leak() ? "High water, then shorted cable or ADC failed" : "Shorted cable or ADC failed";
    case Fault::NONE: return m.leak() ? "High water" : "Normal";
    default: return m.leak() ? "High water, then unclear reading" : "Unclear reading";
  }
}

// Status LED: is it lit in this 100 ms tick (0 to LED_FRAME - 1) of the 2 s frame?
// An alarm always wins, so a lost connection can never hide a leak or a fault.
static constexpr uint8_t LED_FRAME = 20;
inline bool led_on(bool alarm, bool ha_connected, uint8_t tick) {
  if (alarm) return tick % 2 == 0;                 // 5 Hz flash
  return tick == 0 || (!ha_connected && tick == 3);  // one blink, or two when HA is not connected
}

inline Monitor &monitor() {
  static Monitor m;
  return m;
}

// Never fed, so never in alarm, on a node without leak-pump-switch.yaml.
inline Monitor &pump_monitor() {
  static Monitor m;
  return m;
}

}  // namespace leak
