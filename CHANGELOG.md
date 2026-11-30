# Changelog

## 0.1.1 — 2026-11-30

Every failure is now a one-line message and exit code 2 instead of a Python
traceback, and nothing is written when the arguments cannot work.

### Fixed
- `render` / `still` / `inspect` on a missing or unreadable script printed a
  `FileNotFoundError` traceback; now `error: script not found: <path>`.
- Broken TOML and unknown step types are reported with the offending line or
  type name (`ScriptError`).
- `--fps 0` used to render exactly one frame and still report success; fps must
  now be a positive integer.
- An unsupported output extension (e.g. `.xyz`) crashed inside the ffmpeg pipe
  with `OSError`; extensions are validated before a single frame is rendered,
  and `--gif` must agree with the `.gif` extension.
- `still` now refuses a non-image output path instead of writing a PNG under a
  misleading name.
- If ffmpeg fails, its last stderr lines are surfaced instead of `ffmpeg failed
  with code 1` alone; a zero-byte output is treated as failure.
- `from-session` on a missing log now says `session log not found` instead of
  raising from inside the format sniffer.
- An output directory that cannot be created is reported before rendering.

### Added
- 14 CLI/encode failure-path tests (53 total).

## 0.1.0 — 2026-11-27

First public release.

### Added
- `demoreel render` — TOML script to MP4 or GIF, frames streamed straight into ffmpeg.
- `demoreel still` — single PNG frame at any timestamp.
- `demoreel inspect` — timeline and caption stats without rendering.
- `demoreel from-session` — convert a real **Claude Code** or **Codex** JSONL session log into a demo script, then optionally render it.
- Terminal mode (`cmd` / `out` / `clear` / `pause` / `banner`) and agent mode (`user` / `assistant` / `tool`) in one timeline.
- Six themes: github-dark, dracula, nord, light, midnight, solarized.
- Correct CJK double-width layout with per-script font fallback.
- Captions rendered as a bottom-of-frame pill.
- 39-test unittest suite at release time (session fixtures are synthesised in temp dirs).

### Known limitations
- DSH `.jsonl.zstd` sessions are not decoded (no bundled zstd).
- Windows-terminal font auto-detection is a fixed path list; pass `font_path` to override.
