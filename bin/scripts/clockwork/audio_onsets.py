"""Tìm điểm phát âm (onset) trong file WAV PCM / IEEE Float — chỉ dùng thư viện chuẩn. Dùng xếp chốt trống chuông theo nhạc."""

from __future__ import annotations

import array
import math
import struct
import wave


def _read_riff_wav_fallback(path: str) -> tuple[list[float], int]:
    """Đọc WAV IEEE Float (format 3) hoặc WAVE_FORMAT_EXTENSIBLE (0xFFFE) xuất từ FL Studio / ToneForge."""
    with open(path, "rb") as fh:
        blob = fh.read()
    if len(blob) < 44 or blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        raise ValueError(f"Không phải file RIFF WAVE hợp lệ: {path}")
    pos = 12
    fmt_tag = 0
    ch = 1
    sr = 44100
    bits = 16
    raw = b""
    while pos + 8 <= len(blob):
        cid = blob[pos : pos + 4]
        csz = struct.unpack_from("<I", blob, pos + 4)[0]
        body = blob[pos + 8 : pos + 8 + csz]
        if cid == b"fmt " and len(body) >= 16:
            fmt_tag, ch, sr, _br, _align, bits = struct.unpack_from("<HHIIHH", body, 0)
            if fmt_tag == 0xFFFE and len(body) >= 26:
                fmt_tag = struct.unpack_from("<H", body, 24)[0]
        elif cid == b"data":
            raw = body
            break
        pos += 8 + csz + (csz & 1)
    if not raw or ch <= 0:
        return [], sr
    width = bits // 8
    if fmt_tag == 3 and width == 4:
        n_vals = (len(raw) // 4) - ((len(raw) // 4) % ch)
        floats = struct.unpack_from(f"<{n_vals}f", raw, 0)
        return [sum(floats[i : i + ch]) / ch for i in range(0, n_vals, ch)], sr
    if fmt_tag == 3 and width == 8:
        n_vals = (len(raw) // 8) - ((len(raw) // 8) % ch)
        floats = struct.unpack_from(f"<{n_vals}d", raw, 0)
        return [sum(floats[i : i + ch]) / ch for i in range(0, n_vals, ch)], sr
    if fmt_tag == 1 and width in (1, 2, 3, 4):
        frame_bytes = width * ch
        raw = raw[: (len(raw) // frame_bytes) * frame_bytes]
        if width == 2:
            data = array.array("h", raw)
            scale = 32768.0
        elif width == 4:
            data = array.array("i", raw)
            scale = 2147483648.0
        elif width == 3:
            data = [int.from_bytes(raw[i : i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
            scale = 8388608.0
        else:
            data = [b - 128 for b in raw]
            scale = 128.0
        return [sum(data[i : i + ch]) / (ch * scale) for i in range(0, len(data), ch)], sr
    raise ValueError(f"Định dạng WAV tag={fmt_tag} ({bits}-bit) chưa hỗ trợ: {path}")


def _read_mono(path: str) -> tuple[list[float], int]:
    try:
        with wave.open(path, "rb") as w:
            ch, width, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
            raw = w.readframes(n)
    except wave.Error:
        return _read_riff_wav_fallback(path)
    if width == 2:
        data = array.array("h", raw)
        scale = 32768.0
    elif width == 4:
        data = array.array("i", raw)
        scale = 2147483648.0
    elif width == 3:
        data = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
        scale = 8388608.0
    elif width == 1:
        data = [b - 128 for b in raw]
        scale = 128.0
    else:
        raise ValueError(f"Độ sâu mẫu {width * 8}-bit chưa hỗ trợ: {path}")
    mono = [sum(data[i:i + ch]) / (ch * scale) for i in range(0, len(data), ch)]
    return mono, sr


def detect_onsets(wav_path: str, min_gap_s: float = 0.12, window_ms: float = 10.0) -> list[float]:
    """Thời điểm (giây) các âm bắt đầu: năng lượng RMS vượt ngưỡng 10% đỉnh, rồi dò ngược tới mẫu đầu tiên vượt 10% biên độ."""
    x, sr = _read_mono(wav_path)
    if not x:
        return []
    peak = max(abs(v) for v in x)
    if peak < 1e-4:
        return []
    win = max(1, int(sr * window_ms / 1000.0))
    hop = max(1, int(sr * 0.001))
    sq = [0.0]
    for v in x:
        sq.append(sq[-1] + v * v)
    env = [math.sqrt((sq[min(i + win, len(x))] - sq[i]) / win) for i in range(0, len(x), hop)]
    thresh = 0.10 * max(env)
    amp_thresh = 0.10 * peak
    onsets: list[float] = []
    above = False
    for k, e in enumerate(env):
        if e > thresh and not above:
            start = k * hop
            idx = next((i for i in range(start, min(start + win, len(x))) if abs(x[i]) > amp_thresh), start)
            t = idx / sr
            if not onsets or t - onsets[-1] >= min_gap_s:
                onsets.append(round(t, 4))
            above = True
        elif e < 0.5 * thresh:
            above = False
    return onsets
