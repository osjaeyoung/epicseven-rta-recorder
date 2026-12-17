"""Read the two actual ban stamps on the Korean pre-battle lineup screen."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np


@lru_cache(maxsize=1)
def _templates():
    with np.load(Path(__file__).with_name('ban_data.npz'), allow_pickle=False) as z:
        return z['title'], z['position'], z['stamp']


def _red(image):
    b, g, r = cv2.split(image)
    return cv2.subtract(r, cv2.addWeighted(b, .35, g, .65, 0))


def _score(image, ref, x, y, rx, ry):
    h, w = ref.shape
    patch = image[max(0, y-ry):y+h+ry, x-rx:x+w+rx]
    response = cv2.matchTemplate(patch, ref, cv2.TM_CCOEFF_NORMED)
    return cv2.minMaxLoc(response)[1]


def _rail(stamps, ref, x):
    # Do not remove row 3 before scoring. A stamp in the protected slot
    # indicates a shifted screen, and several stamps indicate an unsafe read.
    scores = [_score(stamps, ref, x, 97 + 75*j, 44, 23) for j in range(5)]
    top, runner = sorted(scores, reverse=True)[:2]
    row = scores.index(top)
    if row == 2 or top < .67 or runner > .56 or top - runner < .20:
        return None
    return row, top


def detect_final(frame):
    """Return zero-based bannedLeft (ours) / bannedRight (theirs), or None.

    The score is the weakest normalized correlation of the four UI checks.
    Do not use this to infer bans on the preceding ban-selection screen.
    """
    if not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3 or frame.dtype != np.uint8:
        return None
    h, w = frame.shape[:2]
    if w < 640 or h < 360 or abs(w/h - 16/9) > .013:
        return None
    title, position, stamp = _templates()
    f = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA if w >= 960 else cv2.INTER_LINEAR)
    gray = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    heading = _score(gray, title, 343, 18, 18, 18)
    if heading < .70:
        return None
    prompt = _score(gray, position, 323, 432, 18, 25)
    if prompt < .63:
        return None
    red = _red(f)
    left = _rail(red, stamp, 110)
    right = _rail(red, stamp, 564)
    if left is None or right is None:
        # A clear lineup is itself the evidence. A covered stamp cannot veto
        # saving it. Only publish ban positions from two validated stamps.
        if min(heading, prompt) < .84:
            return None
        return dict(stage='lineup',bannedLeft=None,bannedRight=None,score=round(min(heading,prompt),4))
    return dict(stage='lineup', bannedLeft=left[0], bannedRight=right[0],
                score=round(min(heading, prompt, left[1], right[1]), 4))

