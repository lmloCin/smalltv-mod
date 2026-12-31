#include "NowPlaying.h"
#include <Arduino_GFX_Library.h>
#include <ArduinoJson.h>
#include <LittleFS.h>
#include "Clock.h"
#include "Gfx.h"
#include "Utf8Font.h"

NowPlayingMode g_npMode;

#define NP_ART_PATH "/np_cover.raw"
#define NP_TMP_PATH "/np_art.tmp"

// Spotify-like dark palette, through gfxTint() like the rest of the firmware.
#define NP_BG     gfxTint(0x1082)   // #121212
#define NP_GREEN  gfxTint(0x1DCA)   // #1DB954
#define NP_TRACK  gfxTint(0x4208)   // #404040
#define NP_DIM    gfxTint(0xB596)   // #B3B3B3
#define NP_CARD   gfxTint(0x2965)   // #282828

// Layout (240x240): the cover fills the screen. A light shade on top carries
// the clock, a deep one from NP_SHADE_Y down carries the track.
#define NP_TOP_SHADE 36
#define NP_CLOCK_Y   8
#define NP_SHADE_Y   124
#define NP_TITLE_Y   160
#define NP_ARTIST_Y  180
#define NP_BAR_X     12
#define NP_BAR_Y     202
#define NP_BAR_W     216
#define NP_BAR_H     4
#define NP_TIME_Y    212
#define NP_COLS      19            // characters of size 2 that fit in 228 px

// ---- state pushed by the bridge ---------------------------------------------
static char     s_id[40] = {0};
static char     s_title[96] = {0};     // font bytes (utf8ToFont), not UTF-8
static char     s_artist[64] = {0};
static uint32_t s_posMs = 0, s_durMs = 0, s_recvMs = 0, s_lastPushMs = 0;
static bool     s_playing = false;
static uint32_t s_gen = 0;             // bumps when the track or its text changes

static char     s_artId[40] = {0};     // track the stored cover belongs to
static uint32_t s_artGen = 0;          // bumps when a new cover is stored

static File     s_up;                  // cover upload in progress
static uint32_t s_upBytes = 0;
static bool     s_upOk = false;

static bool artMatches() { return s_id[0] && strcmp(s_id, s_artId) == 0; }

bool npPush(const String& body, String& reply) {
  JsonDocument filter;
  filter["id"] = true; filter["t"] = true; filter["a"] = true;
  filter["p"] = true;  filter["d"] = true; filter["play"] = true;
  JsonDocument doc;
  if (deserializeJson(doc, body, DeserializationOption::Filter(filter))) return false;
  if (!doc["play"].is<bool>()) return false;

  char title[96], artist[64];
  utf8ToFont(doc["t"] | "", title, sizeof title);
  utf8ToFont(doc["a"] | "", artist, sizeof artist);
  const char* id = doc["id"] | "";

  if (strcmp(id, s_id) != 0 || strcmp(title, s_title) != 0 || strcmp(artist, s_artist) != 0) {
    strlcpy(s_id, id, sizeof s_id);
    strlcpy(s_title, title, sizeof s_title);
    strlcpy(s_artist, artist, sizeof s_artist);
    s_gen++;
  }
  float p = doc["p"] | 0.0f, d = doc["d"] | 0.0f;
  s_posMs = p > 0 ? (uint32_t)(p * 1000.0f) : 0;
  s_durMs = d > 0 ? (uint32_t)(d * 1000.0f) : 0;
  s_recvMs = s_lastPushMs = millis();
  s_playing = doc["play"].as<bool>();
  const bool need = s_id[0] && !artMatches();
  reply = need ? F("{\"ok\":true,\"needArt\":true,\"need\":[240]}")
               : F("{\"ok\":true,\"needArt\":false,\"need\":[]}");
  return true;
}

bool npActive() {
  if (!s_playing) return false;
  if (millis() - s_lastPushMs > NP_STALE_MS) { s_playing = false; return false; }
  return true;
}

void npArtUpload(uint8_t stage, bool allowed, uint16_t side, const uint8_t* buf, size_t len) {
  if (stage == NP_UP_START) {
    s_upOk = allowed && side == NP_ART_SIDE;
    s_upBytes = 0;
    if (s_up) s_up.close();
    if (!s_upOk) return;
    LittleFS.remove(NP_TMP_PATH);
    s_up = LittleFS.open(NP_TMP_PATH, "w");
    if (!s_up) s_upOk = false;
  } else if (stage == NP_UP_WRITE) {
    if (!s_upOk) return;
    if (s_upBytes + len > NP_ART_BYTES || s_up.write(buf, len) != len) {
      s_upOk = false;
      s_up.close();
      LittleFS.remove(NP_TMP_PATH);
      return;
    }
    s_upBytes += len;
  } else if (stage == NP_UP_END) {
    if (s_up) s_up.close();
    if (s_upOk && s_upBytes != NP_ART_BYTES) s_upOk = false;
    if (!s_upOk) LittleFS.remove(NP_TMP_PATH);
  } else {  // NP_UP_ABORT
    if (s_up) s_up.close();
    s_upOk = false;
    LittleFS.remove(NP_TMP_PATH);
  }
  yield();
}

bool npArtFinish(const String& id, uint16_t side) {
  bool ok = s_upOk && side == NP_ART_SIDE && s_upBytes == NP_ART_BYTES;
  s_upOk = false;
  if (!ok) return false;
  LittleFS.remove(NP_ART_PATH);
  // Covers of earlier builds: the 128 px one and the per-layout ones.
  LittleFS.remove("/np_art.raw");
  LittleFS.remove("/np_a0.raw"); LittleFS.remove("/np_a1.raw"); LittleFS.remove("/np_a2.raw");
  if (!LittleFS.rename(NP_TMP_PATH, NP_ART_PATH)) return false;
  strlcpy(s_artId, id.c_str(), sizeof s_artId);
  s_artGen++;
  return true;
}

// ---- rendering ----------------------------------------------------------------
static void fmtTime(uint32_t ms, char* out, size_t n) {
  uint32_t s = ms / 1000;
  if (s >= 3600) snprintf(out, n, "%u:%02u:%02u", (unsigned)(s / 3600), (unsigned)(s / 60 % 60), (unsigned)(s % 60));
  else           snprintf(out, n, "%u:%02u", (unsigned)(s / 60), (unsigned)(s % 60));
}

// 565 colour scaled by k/256.
static inline uint16_t dim565(uint16_t p, uint16_t k) {
  uint16_t r = ((p >> 11) & 31) * k >> 8, g = ((p >> 5) & 63) * k >> 8, b = (p & 31) * k >> 8;
  return (r << 11) | (g << 5) | b;
}
// How much of the cover row y keeps (256 = all).
static inline uint16_t shadeK(int y) {
  if (y < NP_TOP_SHADE) return 120 + y * (256 - 120) / NP_TOP_SHADE;
  if (y < NP_SHADE_Y) return 256;
  int a = (y - NP_SHADE_Y) * 5 / 2;
  return 256 - (a > 226 ? 226 : a);
}

// Text over the cover: transparent background, the strip is repainted first.
static void textAt(int x, int y, const char* s, uint16_t fg) {
  Arduino_GFX* gfx = gfxDev();
  gfx->setTextSize(2);
  gfx->setTextColor(fg);
  gfx->setCursor(x, y);
  gfx->print(s);
}
static void textCentered(int y, const char* s, uint16_t fg) {
  textAt((TFT_WIDTH - gfxTextW(s, 2)) / 2, y, s, fg);
}

static void placeholder(int x, int y, int side) {
  Arduino_GFX* gfx = gfxDev();
  gfx->fillRoundRect(x, y, side, side, side / 16, NP_CARD);
  int cx = x + side / 2, cy = y + side / 2;
  gfx->fillCircle(cx - 14, cy + 22, 11, NP_GREEN);
  gfx->fillCircle(cx + 22, cy + 14, 11, NP_GREEN);
  gfx->fillRect(cx - 6, cy - 34, 6, 56, NP_GREEN);
  gfx->fillRect(cx + 30, cy - 42, 6, 56, NP_GREEN);
  gfx->fillRect(cx - 6, cy - 42, 42, 10, NP_GREEN);
}

// Stream rows [y, y+h) of the shaded cover; false when there is no cover.
static bool blitRows(int y, int h) {
  if (!artMatches()) return false;
  File f = LittleFS.open(NP_ART_PATH, "r");
  if (!f || f.size() != NP_ART_BYTES || !f.seek((uint32_t)y * NP_ART_SIDE * 2)) {
    if (f) f.close();
    return false;
  }
  uint16_t row[NP_ART_SIDE];
  Arduino_TFT* t = static_cast<Arduino_TFT*>(gfxDev());
  t->startWrite();
  t->writeAddrWindow(0, y, NP_ART_SIDE, h);
  for (int i = 0; i < h; i++) {
    if (f.read((uint8_t*)row, sizeof row) != sizeof row) memset(row, 0, sizeof row);
    uint16_t k = shadeK(y + i);
    for (int x = 0; x < NP_ART_SIDE; x++) row[x] = gfxTint(k < 256 ? dim565(row[x], k) : row[x]);
    t->writePixels(row, NP_ART_SIDE);
    if ((i & 31) == 31) yield();
  }
  t->endWrite();
  f.close();
  return true;
}

void NowPlayingMode::drawArt() {
  if (blitRows(0, TFT_HEIGHT)) return;
  gfxDev()->fillScreen(NP_BG);
  placeholder(56, 26, 128);   // until the cover arrives
}

void NowPlayingMode::restoreRows(int y, int h) {
  if (!blitRows(y, h)) gfxDev()->fillRect(0, y, TFT_WIDTH, h, NP_BG);
}

// Title: fits, or a marquee one character per step with a gap before it repeats.
void NowPlayingMode::drawTitle(bool full) {
  size_t n = strlen(s_title);
  char line[NP_COLS + 1];
  if (n <= NP_COLS) {
    if (!full) return;
    textCentered(NP_TITLE_Y, s_title, C_WHITE);
    return;
  }
  const size_t loop = n + 4;
  for (int i = 0; i < NP_COLS; i++) {
    size_t k = (marquee_ + i) % loop;
    line[i] = k < n ? s_title[k] : ' ';
  }
  line[NP_COLS] = 0;
  if (!full) restoreRows(NP_TITLE_Y, 16);
  textAt((TFT_WIDTH - NP_COLS * GFX_FONT_W * 2) / 2, NP_TITLE_Y, line, C_WHITE);
}

void NowPlayingMode::drawProgress(uint32_t posMs, uint32_t durMs) {
  Arduino_GFX* gfx = gfxDev();
  int fill = durMs ? (int)((uint64_t)NP_BAR_W * posMs / durMs) : 0;
  fill = constrain(fill, 0, NP_BAR_W);
  if (fill != drawnFill_) {
    if (fill > 0) gfx->fillRect(NP_BAR_X, NP_BAR_Y, fill, NP_BAR_H, NP_GREEN);
    if (fill < NP_BAR_W) gfx->fillRect(NP_BAR_X + fill, NP_BAR_Y, NP_BAR_W - fill, NP_BAR_H, NP_TRACK);
    drawnFill_ = fill;
  }
  char a[12], b[12];
  fmtTime(posMs, a, sizeof a);
  fmtTime(durMs, b, sizeof b);
  restoreRows(NP_TIME_Y, 16);
  textAt(NP_BAR_X, NP_TIME_Y, a, NP_DIM);
  textAt(NP_BAR_X + NP_BAR_W - gfxTextW(b, 2), NP_TIME_Y, b, NP_DIM);
}

// Small clock at the top centre, on the light shade.
void NowPlayingMode::drawClock(bool force) {
  struct tm t;
  if (!clockNow(t)) return;
  if (!force && t.tm_min == drawnMin_) return;
  drawnMin_ = t.tm_min;
  char hm[8];
  snprintf(hm, sizeof hm, "%02d:%02d", t.tm_hour, t.tm_min);
  if (!force) restoreRows(NP_CLOCK_Y, 16);
  textCentered(NP_CLOCK_Y, hm, C_WHITE);
}

void NowPlayingMode::service(const Settings& s) {
  Arduino_GFX* gfx = gfxDev();
  if (!gfx) return;
  uint32_t now = millis();
  if (drawnGen_ != s_gen) { needFull_ = true; marquee_ = 0; }
  if (drawnArtGen_ != s_artGen) needFull_ = true;   // a cover arrived: repaint around it

  if (needFull_) {
    drawArt();
    drawClock(true);
    drawTitle(true);
    char artist[NP_COLS + 1];
    strlcpy(artist, s_artist, sizeof artist);
    if (strlen(s_artist) > NP_COLS) { artist[NP_COLS - 2] = '.'; artist[NP_COLS - 1] = '.'; }
    textCentered(NP_ARTIST_Y, artist, NP_DIM);
    drawnGen_ = s_gen;
    drawnArtGen_ = s_artGen;
    drawnSec_ = -1;
    drawnFill_ = -1;
    marqueeMs_ = now;
    needFull_ = false;
  }

  if (strlen(s_title) > NP_COLS && now - marqueeMs_ >= 350) {
    marqueeMs_ = now;
    marquee_++;
    drawTitle(false);
  }

  uint32_t pos = s_posMs + (s_playing ? now - s_recvMs : 0);
  if (s_durMs && pos > s_durMs) pos = s_durMs;
  int32_t sec = (int32_t)(pos / 1000);
  if (sec != drawnSec_) {
    drawProgress(pos, s_durMs);
    drawClock(false);
    drawnSec_ = sec;
  }
}
