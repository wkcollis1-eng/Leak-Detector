// Off-device test of ../leak_logic.h, the exact header the node compiles.
//   python -m ziglang c++ -std=c++17 -Wall -Wextra -Werror test_leak_logic.cpp -o t.exe && ./t.exe
// Run it from this folder: it reads the limits from ../leak-node-common.yaml.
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

// The limits as shipped, so the test cannot drift from the firmware. NAN if not found.
static float shipped(const char *key) {
  FILE *f = fopen("../leak-node-common.yaml", "r");
  if (!f) return NAN;
  char line[256], name[64];
  float v = NAN, x;
  while (std::isnan(v) && fgets(line, sizeof line, f))
    if (sscanf(line, " %63[a-z_]: \"%f\"", name, &x) == 2 && !strcmp(name, key)) v = x;
  fclose(f);
  return v;
}
static const float WET_V = shipped("wet_threshold_init"), OPEN_V = shipped("open_threshold_init"),
                   STRAY_V = shipped("stray_limit");
static Reading cls(float rest, float drive) { return leak::classify(rest, drive, WET_V, OPEN_V, STRAY_V); }

// Divider from the README: 3.3 V, R1+R2 = 2k, R3 = 100k, R5 = 300k in parallel with the water.
static float volts(float water_k, float r5_k = 300.0f) {
  const float par = r5_k * water_k / (r5_k + water_k);
  const float v = 3.3f * 100.0f / (par + 2.0f + 100.0f);
  return v > 2.5f ? 2.5f : v;   // the ADC tops out near here
}

// 60 Hz hum of `amp` V peak on the sense pin, the same in both halves because the drive pin is low
// impedance in both. The ADC reads once a millisecond and clips at 0 and about 2.5 V. Returns how
// many of 24 x 24 phase pairs give reading r.
static constexpr int PAIRS = 24 * 24;
static int hum(float dc, float amp, float stray_v, Reading r) {
  auto adc = [](float v) { return v < 0 ? 0.0f : v > 2.5f ? 2.5f : v; };
  auto wave = [&](int phase, int ms) { return amp * sinf(6.2831853f * (phase / 24.0f + 0.060f * ms)); };
  int hits = 0;
  for (int p = 0; p < 24; p++) {
    float rest = 0;
    for (int ms = 0; ms < 17; ms++) rest += adc(wave(p, ms)) / 17;
    for (int q = 0; q < 24; q++) {
      leak::PulseMean pulse;
      for (int ms = 0; ms < 17; ms++) pulse.add(adc(dc + wave(q, ms)));
      if (leak::classify(rest, pulse.mean(), WET_V, OPEN_V, stray_v) == r) hits++;
    }
  }
  return hits;
}

// One 2 s LED frame as text, '#' = lit.
static const char *led(bool alarm, bool ha_connected) {
  static char s[leak::LED_FRAME + 1];
  for (uint8_t t = 0; t < leak::LED_FRAME; t++) s[t] = leak::led_on(alarm, ha_connected, t) ? '#' : '.';
  s[leak::LED_FRAME] = 0;
  return s;
}

int main() {
  // --- the limits were found (if not, run this from firmware/test) ---
  CHECK(!std::isnan(WET_V) && !std::isnan(OPEN_V) && !std::isnan(STRAY_V));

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

  // --- mains hum, 0 to 3 V peak: a dry floor never reads WET, a wet one never reads DRY ---
  { int dry_as_wet = 0, wet_as_dry = 0, at_half_volt = 0;
    for (int i = 0; i <= 150; i++) {
      const float amp = i * 0.02f;
      for (float dry : {volts(1e9f), 0.90f}) {           // nominal, and worst-case parts (README)
        if (hum(dry, amp, STRAY_V, W) * 2 >= PAIRS) dry_as_wet++;
        if (hum(dry, amp, 0.5f, W) * 2 >= PAIRS) at_half_volt++;
      }
      for (float water_k : {400.0f, 200.0f, 28.0f}) wet_as_dry += hum(volts(water_k), amp, STRAY_V, D);
    }
    CHECK(dry_as_wet == 0);
    CHECK(wet_as_dry == 0);
    CHECK(at_half_volt > 0); }                           // why the limit is not 0.5 V: this check can fire
  CHECK(hum(volts(28), 0.25f, STRAY_V, W) == PAIRS);     // 0.08 V at rest: a puddle still reads WET
  CHECK(hum(volts(1e9f), 0.80f, STRAY_V, D) == PAIRS);   // 0.25 V at rest: a dry floor stays quiet
  CHECK(hum(volts(28), 1.50f, STRAY_V, Reading::STRAY) == PAIRS);   // strong hum is a fault, not silence

  // --- averaging one pulse, with failed reads arriving as 0 V ---
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(i % 4 ? 2.1f : 0.0f);   // 1 in 4 failed
    CHECK(p.mean() > 2.09f && cls(0, p.mean()) == W); CHECK(p.dropped() == 4); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(i % 4 ? 0.0f : 2.1f); CHECK(std::isnan(p.mean()));
    CHECK(p.dropped() == 12); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(0.0f); CHECK(cls(0, p.mean()) == O);
    CHECK(p.dropped() == 0); }                           // an open cable is not a run of failed reads
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(i % 2 ? 0.015f : 0.025f);   // open, noisy
    CHECK(cls(0, p.mean()) == O); CHECK(p.dropped() == 0); }
  { leak::PulseMean p; for (int i = 0; i < 16; i++) p.add(0.821f); CHECK(cls(0, p.mean()) == D);
    CHECK(p.dropped() == 0); }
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
