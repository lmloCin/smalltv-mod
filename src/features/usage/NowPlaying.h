// NowPlaying.h — "now playing" overlay for a music player on the PC.
//
// A small bridge on the PC (tools/smalltv_spotify.py) reads the Windows media
// session of Spotify and pushes it here:
//   POST /api/np        JSON {"id","t","a","p","d","play"}: track id, title,
//                       artist, position and duration in seconds, playing.
//                       Answers {"ok":true,"needArt":bool,"need":[240]|[]}.
//   POST /api/np/art?id=<track id>&s=240   multipart, one file of 240 x 240
//                       raw RGB565 pixels, little-endian, row by row.
// The cover fills the screen, darkened at the top (a small clock) and at the
// bottom (title, artist, progress bar, times). The overlay covers the active
// mode while the track plays and the bridge keeps pushing (a push at least
// every NP_STALE_MS); a pause or silence hands the screen back. The cover is
// kept on LittleFS so a repaint needs no new upload, and the position runs on
// locally between pushes, so the timer moves every second without network
// traffic.
#pragma once
#include <Arduino.h>
#include "Mode.h"
#include "config.h"

#define NP_ART_SIDE   240
#define NP_ART_BYTES  ((uint32_t)NP_ART_SIDE * NP_ART_SIDE * 2)
#define NP_STALE_MS   12000UL

bool npPush(const String& body, String& reply);     // false: not a valid push
bool npActive();                                    // overlay should be on screen
enum { NP_UP_START, NP_UP_WRITE, NP_UP_END, NP_UP_ABORT };
// Upload callback, once per stage of the multipart body. `allowed` and `side`
// are read at NP_UP_START (guard check, ?s=); a refused upload stores nothing.
void npArtUpload(uint8_t stage, bool allowed, uint16_t side, const uint8_t* buf, size_t len);
bool npArtFinish(const String& id, uint16_t side);  // true if stored

class NowPlayingMode : public DisplayMode {
 public:
  const char* id() const override { return "music"; }
  uint8_t     modeConst() const override { return MODE_MUSIC; }
  void service(const Settings& s) override;
  void invalidate(const Settings& s) override { needFull_ = true; }
  void wake(const Settings& s) override { needFull_ = true; }

 private:
  void drawArt();
  void restoreRows(int y, int h);
  void drawTitle(bool full);
  void drawProgress(uint32_t posMs, uint32_t durMs);
  void drawClock(bool force);

  bool     needFull_ = true;
  uint32_t drawnGen_ = 0xFFFFFFFF;
  uint32_t drawnArtGen_ = 0xFFFFFFFF;
  int32_t  drawnSec_ = -1;
  int      drawnFill_ = -1;
  int      drawnMin_ = -1;
  uint16_t marquee_ = 0;
  uint32_t marqueeMs_ = 0;
};

extern NowPlayingMode g_npMode;
