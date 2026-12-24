"""Spiralside shell: pause background animations while bloom2d / bloom3d is open (and when a view is hidden).

BloomStudio runs in a same-origin iframe, so it shares one main thread with the Spiralside page.
The header sky and the Spiral view already idle while body.gm-full is set (engine tabs open).
This patch does the same for the three loops that kept running at full speed behind the game:
  1. js/app/particles.js      - the particle overlay: idles (blank) while gm-full is set.
  2. js/app/musicview.js      - the music visualizer: only draws while the music view is on screen and
                                no engine tab is open. The music itself keeps playing.
  3. js/app/views/bloomengine.js - the Bloom Engine sim: only runs while its view is on screen and
                                no engine tab is open (before, it never stopped once opened).
Each idles at ~4 checks a second and resumes on its own. Files keep their LF line endings.

Usage (Git Bash, from the repo root):
  python scripts/spiralside_bgpause_patch.py
"""
from pathlib import Path  # file reading and writing

# (file, old text, new text): every old text must match exactly once.
PATCHES = [
    # 1. Particle overlay: idle while an engine tab is open.
    ("js/app/particles.js",
     "function frame() {\n  if (!running) return;\n",
     "function frame() {\n  if (!running) return;\n"
     "  // Engine tabs (bloom2d / bloom3d, body.gm-full) share this page's main thread with the game.\n"
     "  // Blank the overlay once, then just check back 4x a second until the engine tab closes.\n"
     "  if (document.body.classList.contains('gm-full')) {\n"
     "    if (!cv._bgIdle) { ctx.clearRect(0, 0, W, H); cv._bgIdle = true; }\n"
     "    raf = null;\n"
     "    setTimeout(() => { if (running && !raf) raf = requestAnimationFrame(frame); }, 250);\n"
     "    return;\n"
     "  }\n"
     "  cv._bgIdle = false;\n"),
    # 2a. Music visualizer: a generation counter so stopRaf also cancels an idle wait.
    ("js/app/musicview.js",
     "let rafId     = null;   // requestAnimationFrame handle\n",
     "let rafId     = null;   // requestAnimationFrame handle\n"
     "let rafGen    = 0;      // bumped by startRaf / stopRaf so an idle check-back never revives a stopped loop\n"),
    # 2b. Only draw while the music view is visible and no engine tab is open.
    ("js/app/musicview.js",
     "function startRaf() {\n  stopRaf();\n  function frame() {\n    drawVisualizer();\n",
     "function startRaf() {\n  stopRaf();\n  const gen = ++rafGen;\n  function frame() {\n"
     "    // Draw only while the music view is on screen and no engine tab (bloom2d / bloom3d) is open;\n"
     "    // otherwise check back 4x a second. The audio itself keeps playing either way.\n"
     "    const mv = document.getElementById('view-music');\n"
     "    if (document.body.classList.contains('gm-full') || !mv || !mv.classList.contains('active')) {\n"
     "      rafId = null;\n"
     "      setTimeout(() => { if (gen === rafGen && !rafId) rafId = requestAnimationFrame(frame); }, 250);\n"
     "      return;\n"
     "    }\n"
     "    drawVisualizer();\n"),
    ("js/app/musicview.js",
     "function stopRaf() {\n  if (rafId) { cancelAnimationFrame(rafId); rafId = null; }\n",
     "function stopRaf() {\n  rafGen++;   // cancels a pending idle check-back too\n  if (rafId) { cancelAnimationFrame(rafId); rafId = null; }\n"),
    # 3. Bloom Engine sim: run only while its view is on screen and no engine tab is open.
    ("js/app/views/bloomengine.js",
     "  if (!st.canvas||!document.getElementById('view-bloomengine')) {\n    if (st.animId){cancelAnimationFrame(st.animId);st.animId=null;} return;\n  }\n",
     "  if (!st.canvas||!document.getElementById('view-bloomengine')) {\n    if (st.animId){cancelAnimationFrame(st.animId);st.animId=null;} return;\n  }\n"
     "  // The view element never goes away (it is only hidden), so the check above never stopped the loop.\n"
     "  // Idle while the view is hidden or an engine tab (bloom2d / bloom3d) is open; resume on its own.\n"
     "  const beView = document.getElementById('view-bloomengine');\n"
     "  if (document.body.classList.contains('gm-full') || !beView.classList.contains('active')) {\n"
     "    st.animId = null;\n"
     "    setTimeout(() => { if (!st.animId && _BEState === st) st.animId = requestAnimationFrame(_beLoop); }, 250);\n"
     "    return;\n"
     "  }\n"),
]


def main():
    files = {}                                             # path -> current text
    for path, old, new in PATCHES:
        if path not in files:
            files[path] = Path(path).read_bytes().decode("utf-8")
        src = files[path]
        assert "\r\n" not in src, path + " has CRLF endings - this patch expects LF"
        n = src.count(old)                                 # every anchor must match exactly once
        if n != 1:
            raise SystemExit("anchor matched %d times in %s:\n%s" % (n, path, old[:120]))
        files[path] = src.replace(old, new, 1)
    for path, text in files.items():
        Path(path).write_bytes(text.encode("utf-8"))       # keep LF, keep UTF-8
        print("patched", path)


if __name__ == "__main__":
    main()
