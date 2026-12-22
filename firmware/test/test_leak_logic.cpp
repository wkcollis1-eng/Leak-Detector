// Off-device test of ../leak_logic.h, the exact header the node compiles.
//   python -m ziglang c++ -std=c++17 -Wall -Wextra -Werror test_leak_logic.cpp -o t.exe && ./t.exe
// Exit 0 only if every check passes.
#include "../leak_logic.h"
#include <cstdio>
#include <cstring>
#include <initializer_list>

using leak::Fault;
using leak::Monitor;
using leak::Reading;

static int bad = 0, total = 0;
#define CHECK(c) do { total++; if (!(c)) { bad++; printf("FAIL line %d: %s\n", __LINE__, #c); } } while (0)

static const Reading D = Reading::DRY, W = Reading::WET, O = Reading::OPEN, A = Reading::ADC_FAIL;
static void feed(Monitor &m, Reading r, int n) { while (n--) m.add(r); }
static Reading cls(float rest, float drive) { return leak::classify(rest, drive, 1.1f, 0.4f, 0.5f); }

// Divider from the README: 3.3 V, R1+R2 = 2k, R3 = 100k, R5 = 300k in parallel with the water.
static float volts(float water_k, float r5_k = 300.0f) {
  const float par = r5_k * water_k / (r5_k + water_k);
  const float v = 3.3f * 100.0f / (par + 2.0f + 100.0f);
  return v > 2.5f ? 2.5f : v;   // the ADC tops out near here
}

// One 2 s LED frame as text, '#' = lit.
static const char *led(bool alarm, bool ha_connected) {
  static char s[leak::LED_FRAME + 1];
  for (uint8_t t = 0; t < leak::LED_FRAME; t++) s[t] = leak::led_on(alarm, ha_connected, t) ? '#' : '.';
  s[leak::LED_FRAME] = 0;
  return s;
}

int main() {
  // --- classify ---
  CHECK(cls(0, 0.821f) == D);
  CHECK(cls(0, volts(1e9f)) == D);
  CHECK(cls(0, volts(1e9f, 270)) == D);  // README: 270k to 330k also works as R5
  CHECK(cls(0, volts(1e9f, 330)) == D);
  CHECK(cls(0, volts(560)) == W);        // README: WET > 1.1 V sees water below ~582k
  CHECK(cls(0, volts(600)) == D);
  CHECK(cls(0, volts(10)) == W);
  CHECK(cls(0, 2.5f) == W);              // shorted cable: false alarm, not silence
  CHECK(cls(0, 0) == O);
  CHECK(cls(NAN, 1.6f) == A);
  CHECK(cls(0, NAN) == A);
  CHECK(cls(0.82f, 0.82f) == Reading::STRAY);   // ADC stuck at the dry level must not read dry
  CHECK(leak::classify(0, 1.6f, 0.8f, 0.8f, 0.5f) == Reading::BAD_LIMITS);
  CHECK(leak::classify(0, 1.6f, 0.5f, 1.5f, 0.5f) == Reading::BAD_LIMITS);
  CHECK(leak::classify(0, 1.6f, NAN, 0.8f, 0.5f) == Reading::BAD_LIMITS);
  CHECK(leak::classify(0, 0.30f, 0.6f, 0.15f, 0.5f) == D);   // the 1M fallback
  CHECK(leak::classify(0, 1.00f, 0.6f, 0.15f, 0.5f) == W);

  // --- averaging one pulse, with failed reads arriving as 0 V ---
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(i % 4 ? 2.1f : 0.0f);   // 1 in 4 failed
    CHECK(p.mean() > 2.09f && cls(0, p.mean()) == W); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(i % 4 ? 0.0f : 2.1f); CHECK(std::isnan(p.mean())); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(0.0f); CHECK(cls(0, p.mean()) == O); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(i % 2 ? 0.015f : 0.025f);   // open, noisy
    CHECK(cls(0, p.mean()) == O); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(0.821f); CHECK(cls(0, p.mean()) == D); }
  { leak::PulseMean p; CHECK(std::isnan(p.mean())); p.add(NAN); p.add(1.6f); CHECK(std::isnan(p.mean())); }

  // --- dry floor: silent, and undecided until 5 samples ---
  { Monitor m; CHECK(!m.decided() && !m.alarm()); feed(m, D, 4); CHECK(!m.decided());
    feed(m, D, 1); CHECK(m.decided() && m.leak_known() && !m.alarm() && !strcmp(m.text(), "Dry"));
    feed(m, D, 10000); CHECK(!m.alarm()); }
  // --- wet: on at the 3rd sample, not before; clears only after 5 dry ---
  { Monitor m; feed(m, D, 5); feed(m, W, 2); CHECK(!m.leak()); feed(m, W, 1);
    CHECK(m.leak() && m.fault() == Fault::NONE && !strcmp(m.text(), "Wet"));
    feed(m, D, 4); CHECK(m.leak()); feed(m, D, 1); CHECK(!m.leak() && !m.alarm()); }
  // --- booting on a wet floor ---
  { Monitor m; feed(m, W, 2); CHECK(!m.leak_known()); feed(m, W, 1); CHECK(m.leak() && m.leak_known()); }
  // --- one noisy sample changes nothing ---
  { Monitor m; feed(m, D, 5); feed(m, W, 1); feed(m, D, 5); CHECK(!m.alarm()); feed(m, O, 1); feed(m, D, 5); CHECK(!m.alarm()); }
  // --- open cable: fault, and it recovers ---
  { Monitor m; feed(m, D, 5); feed(m, O, 3); CHECK(m.fault() == Fault::OPEN && !m.leak());
    feed(m, D, 5); CHECK(!m.alarm()); }
  // --- booting with an open cable: the leak state is unknown, not "off" ---
  { Monitor m; feed(m, O, 3); CHECK(m.decided() && m.fault() == Fault::OPEN && !m.leak_known()); }
  // --- cable fails while wet: both stay on ---
  { Monitor m; feed(m, W, 5); feed(m, O, 50); CHECK(m.leak() && m.fault() == Fault::OPEN);
    CHECK(!strcmp(m.text(), "Wet, then open cable")); }
  // --- mixed wet and open is a fault ---
  { Monitor m; feed(m, D, 5); m.add(W); m.add(O); m.add(W); CHECK(m.fault() == Fault::OPEN); }
  // --- flickering between dry and wet, 1 in 3: no answer for 5 min -> fault ---
  { Monitor m; for (int i = 0; i < 12; i++) m.add(i % 3 == 2 ? W : D); CHECK(!m.decided());
    for (int i = 0; i < 36; i++) m.add(i % 3 == 2 ? W : D); CHECK(m.fault() == Fault::UNSTABLE);
    feed(m, D, 5); CHECK(!m.alarm()); }

  // --- pump switch: 3.3 V, R6 = 1k, loop = R9 330 + (R8 680 when the contact is open) ---
  { auto pv = [](float loop) { const float v = 3.3f * loop / (1000.0f + loop); return v > 2.5f ? 2.5f : v; };
    const Reading S = Reading::SHORT;
    CHECK(leak::classify_pump(pv(330)) == D);
    CHECK(leak::classify_pump(pv(330 + 680)) == W);
    CHECK(leak::classify_pump(pv(330 + 660)) == W);         // two 330R in series as R8
    CHECK(leak::classify_pump(pv(1e9f)) == O);              // cut cable
    CHECK(leak::classify_pump(0) == S);                     // shorted cable, or an ADC whose reads fail
    CHECK(leak::classify_pump(NAN) == A);
    CHECK(leak::classify_pump(pv(330 + 200)) == D);         // 200R of contact resistance: still normal
    for (float k : {0.95f, 1.05f}) for (float e : {-0.04f, 0.04f}) for (float r : {0.97f, 1.03f}) {
      CHECK(leak::classify_pump(pv(330 * k) * r + e) == D);
      CHECK(leak::classify_pump(pv(1010 * k) * r + e) == W); }
    Monitor m; CHECK(!strcmp(leak::pump_text(m), "Starting"));
    feed(m, D, 5); CHECK(!m.alarm() && !strcmp(leak::pump_text(m), "Normal"));
    feed(m, W, 2); CHECK(!m.leak()); feed(m, W, 1); CHECK(m.leak() && !strcmp(leak::pump_text(m), "High water"));
    feed(m, O, 9); CHECK(m.leak() && !strcmp(leak::pump_text(m), "High water, then cut cable"));
    feed(m, D, 5); CHECK(!m.alarm());
    feed(m, S, 3); CHECK(m.fault() == Fault::SHORT && !m.leak() && !strcmp(leak::pump_text(m), "Shorted cable or ADC failed")); }
  CHECK(!leak::pump_monitor().alarm());                     // a node without the switch never alarms on it

  // --- status LED: three patterns, and an alarm looks the same with or without HA ---
  CHECK(!strcmp(led(false, true), "#..................."));
  CHECK(!strcmp(led(false, false), "#..#................"));
  CHECK(!strcmp(led(true, true), "#.#.#.#.#.#.#.#.#.#."));
  CHECK(!strcmp(led(true, false), "#.#.#.#.#.#.#.#.#.#."));

  // --- every sequence of 8 readings (D, W, O): the two promises that matter ---
  int seqs = 0;
  for (int code = 0; code < 6561; code++, seqs++) {
    Monitor m; Reading h[8]; int c = code; bool was_leak = false;
    for (int i = 0; i < 8; i++, c /= 3) {
      h[i] = c % 3 == 0 ? D : c % 3 == 1 ? W : O;
      m.add(h[i]);
      int wet = 0, dry = 0, k = 0;
      for (int j = i; j >= 0 && k < 5; j--, k++) { wet += h[j] == W; dry += h[j] == D; }
      if (wet >= 3 && !m.leak()) { bad++; printf("FAIL seq %d: 3 wet, no leak\n", code); }
      if (k - dry >= 3 && !m.alarm()) { bad++; printf("FAIL seq %d: 3 not dry, silent\n", code); }
      if (was_leak && !m.leak() && dry != 5) { bad++; printf("FAIL seq %d: leak cleared early\n", code); }
      was_leak = m.leak();
    }
  }
  printf("%d checks and %d sequences, %d failed\n", total, seqs, bad);
  return bad ? 1 : 0;
}
