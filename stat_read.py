"""Conservative, local-only reading of Korean arena screenshots stored by Recorder."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np


_RULES = ("지원", "방어", "저항", "특수")


@lru_cache(maxsize=1)
def _load():
    with np.load(Path(__file__).with_name("stat_read.npz"), allow_pickle=False) as data:
        return dict(data)


def _match(area, template):
    return cv2.minMaxLoc(cv2.matchTemplate(area, template, cv2.TM_CCOEFF_NORMED))[1]


def _read_rating(gray, bank):
    # Require the gold label and all four white digits. The early victory
    # animation, placement overlay or a cursor can obscure part of the score.
    if _match(gray[398:435,610:672], bank["label"]) < .74:
        return None
    number = 0
    for x in (603, 634, 656, 678):
        region = gray[433:475, x-15:x+15]
        scores = sorted(((_match(region, glyph), digit) for digit, glyph in
                         enumerate(bank["digits"])), reverse=True)
        (best, digit), (alt, _) = scores[:2]
        if best < .79 or best - alt < .065:
            return None
        number = number * 10 + digit
    return number if number >= 1000 else None


def _read_rule(gray, bank):
    area = gray[641:685,74:211]
    anchor = bank["rules"][0,:,:74]
    if _match(area[:, :104], anchor) < .72:
        return ""
    scores = sorted(((_match(area[:, 76:], tpl[:, 75:]), rule)
                     for tpl, rule in zip(bank["rules"], _RULES)), reverse=True)
    (best, rule), (alt, _) = scores[:2]
    return rule if best >= .74 and best - alt >= .10 else ""


@lru_cache(maxsize=640)
def _parse(path, stamp, length, is_result):
    # Cache scalar answers only. A later screenshot can replace the first
    # result image; the key changes when the file is rewritten.
    if length <= 0 or length > 64 * 1024 * 1024:
        return None
    frame = cv2.imdecode(np.frombuffer(path.read_bytes(), dtype=np.uint8),
                         cv2.IMREAD_GRAYSCALE)
    if frame is None:
        return None
    h, w = frame.shape
    if w < 640 or h < 360 or abs(w/h - 16/9) > .013:
        return None
    gray = cv2.resize(frame, (1280, 720),
                      interpolation=cv2.INTER_AREA if w >= 1280 else cv2.INTER_LINEAR)
    bank = _load()
    if is_result:
        replay = _match(gray[20:82,430:850], bank["replay"]) >= .78
        return None if replay else _read_rating(gray, bank), replay
    return _read_rule(gray, bank)


def read_supplement(folder: Path, record: dict) -> dict:
    """Return rating, displayed opening rule, and a replay flag. Never write files."""
    answer = {"rating": None, "rule": "", "replay": False}
    images = record.get("images") if isinstance(record, dict) else None
    if not isinstance(images, dict):
        return answer
    for key in ("result", "draft", "final", "lineup"):
        filename = images.get(key)
        if not isinstance(filename, str) or not filename.lower().endswith(".png"):
            continue
        if Path(filename).name != filename or ":" in filename:
            continue
        try:
            path = Path(folder) / filename
            if path.is_symlink():
                continue
            info = path.stat()
            parsed = _parse(path, info.st_mtime_ns, info.st_size, key == "result")
            if key == "result" and parsed is not None:
                answer["rating"], answer["replay"] = parsed
            elif parsed:
                answer["rule"] = parsed
                break
        except (OSError, TypeError, ValueError, KeyError, cv2.error):
            continue
    return answer
