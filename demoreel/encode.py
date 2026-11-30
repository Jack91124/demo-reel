"""Stream raw frames into ffmpeg (mp4 / gif)."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from typing import Iterable, Optional


VIDEO_SUFFIXES = (".mp4", ".gif")


class EncodeError(RuntimeError):
    """ffmpeg or the output path rejected the job; message is user-facing."""


# Fallbacks for installs that do not touch PATH. No machine-specific paths:
# candidates are expanded per platform so the wheel stays portable.
_FALLBACKS = {
    "win32": (
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        r"C:\ProgramData\chocolatey\bin\ffmpeg.exe",
    ),
    "darwin": ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"),
    "linux": ("/usr/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/snap/bin/ffmpeg"),
}


def find_ffmpeg(explicit: Optional[str] = None) -> str:
    """Resolve an ffmpeg binary: explicit flag, then PATH, then common installs."""
    if explicit:
        return explicit
    for name in ("ffmpeg", "ffmpeg.exe"):
        found = shutil.which(name)
        if found:
            return found
    for candidate in _FALLBACKS.get(sys.platform, ()):
        if os.path.exists(candidate):
            return candidate
    raise RuntimeError(
        "ffmpeg not found. Install it (brew install ffmpeg / apt install ffmpeg / "
        "winget install Gyan.FFmpeg) or pass --ffmpeg /path/to/ffmpeg"
    )


def check_output(out: str, gif: bool) -> None:
    """Reject output paths ffmpeg cannot mux *before* any frame is rendered."""
    suffix = os.path.splitext(out)[1].lower()
    if not suffix:
        raise EncodeError(
            f"output has no extension: {out} -- use .mp4 (or .gif with --gif)")
    if suffix not in VIDEO_SUFFIXES:
        raise EncodeError(
            f"unsupported output extension {suffix!r}: demo-reel writes "
            f"{' or '.join(VIDEO_SUFFIXES)} only")
    if gif and suffix != ".gif":
        raise EncodeError(f"--gif needs a .gif output path, got {out}")
    if not gif and suffix == ".gif":
        raise EncodeError(f"{out} is .gif -- add --gif, or change the path to .mp4")


def stream(frames: Iterable, width: int, height: int, fps: int, out: str,
           ffmpeg: Optional[str] = None, crf: int = 18, gif: bool = False,
           gif_width: int = 1200) -> str:
    if int(fps) <= 0:
        raise EncodeError(f"fps must be a positive integer, got {fps!r}")
    check_output(out, gif)
    exe = find_ffmpeg(ffmpeg)
    if gif:
        vf = (f"scale={gif_width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=192[p];"
              f"[b][p]paletteuse=dither=bayer:bayer_scale=4")
        cmd = [exe, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
               "-r", str(fps), "-i", "-", "-vf", vf, "-loop", "0", out]
    else:
        cmd = [exe, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
               "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium",
               "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    errfile = tempfile.TemporaryFile()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=errfile)
    try:
        try:
            for img in frames:
                proc.stdin.write(img.tobytes())
            proc.stdin.close()
        except BrokenPipeError:
            # ffmpeg died early; the real reason is in its stderr below.
            pass
        rc = proc.wait()
    finally:
        if proc.stdin and not proc.stdin.closed:
            try:
                proc.stdin.close()
            except OSError:
                pass
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    if rc != 0:
        errfile.seek(0)
        tail = errfile.read().decode("utf-8", "replace").strip().splitlines()[-8:]
        errfile.close()
        detail = "\n  ".join(tail) if tail else "(no stderr)"
        raise EncodeError(f"ffmpeg failed with code {rc}:\n  {detail}")
    errfile.close()
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        raise EncodeError(f"ffmpeg reported success but wrote nothing to {out}")
    return out


def probe(path: str, ffmpeg: Optional[str] = None) -> dict:
    exe = find_ffmpeg(ffmpeg)
    probe_exe = exe.replace("ffmpeg", "ffprobe")
    out = subprocess.run([probe_exe, "-v", "quiet", "-print_format", "json",
                          "-show_format", "-show_streams", path],
                         capture_output=True, text=True)
    import json
    try:
        return json.loads(out.stdout)
    except Exception:
        return {}
