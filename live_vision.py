"""Detect the Korean World Arena result overlay in an in-memory BGR frame."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np


@lru_cache(maxsize=1)
def _load():
    with np.load(Path(__file__).with_name("live_data.npz"), allow_pickle=False) as data:
        return dict(data)


def _match(gray, template):
    _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED))
    return score, x + template.shape[1] // 2, y


def detect_live(frame):
    """Return a high-confidence live result or None. Score is banner correlation."""
    if (not isinstance(frame, np.ndarray) or frame.dtype != np.uint8 or
            frame.ndim != 3 or frame.shape[2] != 3):
        return None
    h, w = frame.shape[:2]
    if w < 640 or h < 360 or abs(w/h - 16/9) > .013:
        return None
    im = cv2.resize(frame, (800, 450),
                    interpolation=cv2.INTER_AREA if w >= 800 else cv2.INTER_LINEAR)
    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    bank = _load()
    # The banner changes height with the progression of the results animation.
    area = gray[103:217, 257:548]
    win, loss = _match(area, bank["win"]), _match(area, bank["loss"])
    victory = win[0] > loss[0]
    score, x, y = win if victory else loss
    x, y = x + 257, y + 103
    # Require two additional RTA landmarks to reject other modes and overlays.
    anchors = (_match(gray[213:352, 360:440], bank["points"])[0],
               _match(gray[:80, 350:450], bank["versus"])[0],
               _match(gray[355:448, 550:703], bank["result"])[0])
    if sum(s >= .58 for s in anchors) < 2:
        return None
    # Even a banner obscured by an animation can be archived for later review
    # when all three independent RTA-specific landmarks are clear.
    b, g, r = cv2.mean(im[y-55:y+72, x-37:x+37])[:3]
    color = (r-b >= 7 and g-b >= 3) if victory else (b-g >= 4 and r-g >= 3 and b+5 >= r)
    if score < .73 or abs(x - 404) > 12 or abs(win[0] - loss[0]) < .17 or not color:
        if min(anchors) >= .74:
            # A combat readiness notification can cover the upper half of
            # the banner. Require the lower lettering, matching hue, full
            # banner preference and all three RTA landmarks together.
            tail_win, tail_loss = (_match(area, bank[k][22:]) for k in ("win", "loss"))
            t, tx, ty = tail_win if victory else tail_loss
            if (color and score >= .50 and abs(x-404) <= 12 and
                    abs(tx+257-x) <= 4 and abs(ty+103-y-22) <= 4 and
                    t >= .85 and t - (tail_loss if victory else tail_win)[0] >= .20):
                return dict(stage="result", source="live", outcome="win" if victory else "loss",
                            score=round(min(1.,t),4))
            return dict(stage="result", source="live", outcome=None, score=0.)
        return None
    return dict(stage="result", source="live", outcome="win" if victory else "loss",
                score=round(min(1., score), 4))

