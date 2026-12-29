#!/usr/bin/env python3
"""Apply CWM theme to LineageOS 23.2 bootable/recovery."""
import re, sys
from pathlib import Path

CWM_CYAN = "0, 191, 255, 255"
CWM_GRAY = "200, 200, 200, 255"
BG_INJECT = """
    // CWM tiled background (injected)
    if (cwm_bg_ != nullptr) {
        int bw = gr_get_width(cwm_bg_);
        int bh = gr_get_height(cwm_bg_);
        for (int by = 0; by < gr_fb_height(); by += bh) {
            for (int bx = 0; bx < gr_fb_width(); bx += bw) {
                gr_blit(cwm_bg_, 0, 0, bw, bh, bx, by);
            }
        }
    }
"""

def patch_colors(f):
    c = f.read_text()
    n = 0
    for pat, rep in [
        (r"gr_color\s*\(\s*249\s*,\s*194\s*,\s*0\s*,\s*255\s*\)", f"gr_color({CWM_CYAN})"),
        (r"gr_color\s*\(\s*247\s*,\s*0\s*,\s*6\s*,\s*255\s*\)", f"gr_color({CWM_GRAY})"),
        (r"gr_color\s*\(\s*0\s*,\s*106\s*,\s*157\s*,\s*255\s*\)", f"gr_color({CWM_CYAN})"),
        (r"gr_color\s*\(\s*0\s*,\s*156\s*,\s*100\s*,\s*255\s*\)", "gr_color(0, 160, 220, 255)"),
        (r"gr_color\s*\(\s*196\s*,\s*196\s*,\s*196\s*,\s*255\s*\)", f"gr_color({CWM_GRAY})"),
    ]:
        c, k = re.subn(pat, rep, c)
        n += k
    f.write_text(c)
    print(f"[colors] {n} replacements")

def patch_header(h):
    t = h.read_text()
    if "cwm_bg_" in t:
        print("[header] cwm_bg_ already present")
        return
    m = re.search(r"(GRSurface\*\s+\w+\s*=\s*nullptr\s*;)", t)
    if m:
        t = t[:m.end()] + "\n    GRSurface* cwm_bg_ = nullptr;" + t[m.end():]
        h.write_text(t)
        print("[header] cwm_bg_ added")
    else:
        print("[header] WARN: no GRSurface* anchor; skipping member")

def patch_background(cpp):
    c = cpp.read_text()
    if "CWM tiled background" in c:
        print("[bg] already patched")
        return
    m = re.search(r"void\s+\w+::draw_background_locked\s*\(\s*\)\s*\{", c)
    if not m:
        print("[bg] WARN: draw_background_locked not found")
        return
    start = m.end()
    depth, i = 1, start
    while i < len(c) and depth > 0:
        if c[i] == '{': depth += 1
        elif c[i] == '}': depth -= 1
        i += 1
    body = c[start:i]
    cm = re.search(r"gr_clear\s*\(\s*\)\s*;", body)
    if not cm:
        print("[bg] WARN: gr_clear() not found inside function")
        return
    ins = start + cm.end()
    c = c[:ins] + BG_INJECT + c[ins:]
    if 'LoadBitmap("stitch"' not in c:
        lb = re.search(r"LoadBitmap\s*\(\s*\"[^\"]+\"\s*,[^)]+\)\s*;", c)
        if lb:
            c = c[:lb.end()] + '\n    LoadBitmap("stitch", &cwm_bg_);' + c[lb.end():]
            print("[bg] LoadBitmap added")
    cpp.write_text(c)
    print("[bg] injected")

def main():
    rec = Path(sys.argv[1])
    cpp = rec / "recovery_ui" / "screen_ui.cpp"
    h   = rec / "recovery_ui" / "screen_ui.h"
    if not cpp.exists():
        print(f"ERROR: {cpp} not found"); sys.exit(1)
    patch_colors(cpp)
    if h.exists(): patch_header(h)
    patch_background(cpp)
    print("Done")

if __name__ == "__main__":
    main()
