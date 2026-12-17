"""Read-only recovery from saved RTA screens. No changes to the recorder's data."""
from base64 import b64decode
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

import vision

# The bank in vision_data.npz includes verified_faces.py. These extra normalized
# 20 x 20 descriptors use the same geometry (zero-based, left then right).
# They cover Luna in the last slot and two alternate enemy portraits. No
# historical archive dependency or changes to the live recognition bank.
_EXTRA = {
    "c2066": (
        "7/jz4fD4+Pn5+Pj3+Pr6+O7SwMLt4cvf9/j4+ff4+fn5+vjp4t/Jwc/K2/T4+PT09/f2+Pn36OLo6L++ydDn+Pbq"
        "4+Xo7/f26N3k5+369vDG1OXu49/f3ubz4drl5+Lg8fXv58XM1tXY19nZ0M3W3tnYx9Po6evY3d/e2crCyt7k5+TO"
        "wr/F4+bo4N3T2N7alV5SlMvMz82+vOLi5uLl2MbGy9PUqY9tZZvA0sre4+jm5dvL0tXI0NXMx7CScc7U4OTn6ebH"
        "v+XT0tXp5OPl0+jZt+To6ejhz93Y1dDF4Ozr6uvq6d3k6+nj1sLX5+bizpnh6+vq6d/b4+Pc0MOrmK7I4eOgetvr"
        "6+Xh29ze2czL2a2KZmKXx2aQw+zs7Ozs6ujn6Ozt28ar0WCklrGz5Ons7e3s7Ozq6+3t3+XXpMKyua/G4fDw5u3t"
        "7evt7ezq5q6+187EsK3k8/Xu3Oju7ezt4+O7ur6t89fDrMLv9vbz6+/u7OjdwreNfKTk6uPOs9729vXy8O3qzG9J"
        "OTGzzQ=="
    ),
    "c1153": (
        "ioCPn63EyvPm0tzqqomWpr7U6NlbZ3qbtO/f8t/H8d2MeoyNipXV5Yd1hoXS8+/nmdjx0uDNm4SUm7Havpx5kOnz"
        "8a6F6ujh7e7msHiUrNTJwH658O7cc7Lw6e3u7u3ov5Opz9vLleDx5X+M0+rn7O3t7ezWsbTO6NC5yNPAaLnO4ejq"
        "6+3t7dewvMTexs+hc1+b18ng6erq6+3t1LLY39C82NjXiXyhwdfp6erq7OzEtNbirMHa3JSyqKbH5Onp6ejn37mx"
        "zt6Futeyh+DZ2efs6ufTuKKfo5LE14HCynTM6+rh7u3r5KqTrbWtncrTlMydl+rs6ePv7evq2p9/gHCe0dCYxnzf"
        "7Ozs4+7p6erlycTPkorSzJyjtuzs7Ozs7tHh6ejk2s3Am9bHpnnI6urp6uvq1ufo5+XkzIqSzMCya7fl6OTa4enq"
        "6ejn5deadqC6t358v8bn5uPb1ufo5+fUl4Rxq6SiVY7FqNjn5ubm5+fir3GHoX60jJlksbOjsuXm5uXbrF8uJllf"
        "arN3og=="
    ),
    "c2049": (
        "lZqanarQ1NXTztDH0tXP0MPOyMuVlI+WvMjNzsvRw8/R1cvlwMe1yIiGjZygpKvHybfP0NDPv9ayqp7MeY+XmaGw"
        "ubCiu7e8y7+1v5eTlLSTl5qanqGim5+np7+7rrqzy7mQppaeoqapqJ+Zp6q5ra2+q7Tg3cWwuqaYpbO6ra6wtKWf"
        "2Laf1+XhyqqglbBsPYzEwb61qM/crbfs6OTJnrzH4XRfns/T0cfX6b+3z9fX3rSXw+TlZmiQzuHh6PHhw9Hq8O3P"
        "m5i72N20tMnx7fHy6sp6V16XyMyrm77R0tDS7PLz8/Heqk1bhHxdurWhuNjU1d/s8fj19PGgaVrD1IK8tI6l5ePi"
        "5+/y9vPx7My8rvHMzMCRiXPn7O3u6fL08+/l28/Y29alnZx9SLPs79eyytrq8ene1dHVwoGKakBEdc/s2MXEw7Lr"
        "7+nj3tCqeZ9ZRE5ie9Phy8rG0u7v7uzXb2R7fJRzbGByptza0drr7evdr19Wi3Q2RJSuq6Kbotjm4cywkWNEQWqK"
        "mEw+eA=="
    ),
}


@lru_cache(maxsize=1)
def _bank():
    base = vision._load()
    codes = list(base["codes"])
    additions = [(codes.index(k), np.frombuffer(b64decode(v), np.uint8).reshape(20, 20))
                 for k, v in _EXTRA.items() if k in codes]
    if not additions:
        return base
    ids, patches = zip(*additions)
    return dict(base,
                ids=np.concatenate([base["ids"], np.asarray(ids, dtype=base["ids"].dtype)]),
                bank=np.concatenate([base["bank"], vision._unit(patches)]))


def _screen(folder, image, stage, missing):
    if not isinstance(image, str) or not image or Path(image).name != image:
        return None
    frame = cv2.imdecode(np.frombuffer((folder / image).read_bytes(), np.uint8), 1)
    if frame is None:
        return None
    h, w = frame.shape[:2]
    if w < 640 or h < 360 or abs(w / h - 16 / 9) > .013:
        return None
    data = _bank()
    f = cv2.resize(frame, (960, 540), interpolation=cv2.INTER_AREA if w >= 960 else cv2.INTER_LINEAR)
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    found, dy, scale = vision._corners(g, data)
    if found != stage:
        return None
    f = vision._normalized(f, stage, dy, scale)
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    order = None
    if stage == "draft":
        from recorder import late_order
        locked = [vision._committed(f, j) for j in range(10)]
        order = late_order(frame, {"stage": "draft", "locked": locked})
        # With one empty slot, require the turn label to agree with its side.
        if order is not None and sum(locked) == 9:
            mine, theirs = (vision._match_anchor(g, data[k], 350, 17)[0]
                            for k in ("mine", "theirs"))
            if max(mine, theirs) < .90 or abs(mine - theirs) < .15 or order != (theirs > mine):
                order = None
        missing = [j for j in missing if locked[j]]
    faces = {}
    if missing:
        patches = [vision._patches(g, j, False) for j in missing]
        rows = vision._score_patches(data, patches, False)
        for j, row in zip(missing, rows):
            other, top = np.argsort(row)[-2:]
            score = float(row[top])
            if score >= .69 and score - row[other] >= .105:
                faces[j] = (str(data["codes"][top]), score)
    return order, faces


def supplement_faces(folder: Path, record: dict) -> dict:
    """Return only reliable additions, keyed by team and zero-based slot string."""
    images = record.get("images") or {}
    slots = [(side, i, v) for side in ("left", "right")
             for i, v in enumerate((record.get(side) or [])[:5])]
    if len(slots) != 10 or not isinstance(images, dict):
        return {}
    missing = [j for j, (_, _, value) in enumerate(slots) if value is None]
    need_order = record.get("first") is None
    if not missing and not need_order:
        return {}
    blocked = {v.get("code") for _, _, v in slots if isinstance(v, dict)}
    blocked.update(v.get("code") for v in record.get("bans") or [] if isinstance(v, dict))
    out, votes = {}, {}
    for stage in ("final", "draft"):
        if stage == "final" and not missing:
            continue
        try:
            evidence = _screen(Path(folder), images.get(stage), stage, missing)
        except (OSError, ValueError, IndexError, KeyError, cv2.error):
            continue
        if evidence is None:
            continue
        order, faces = evidence
        if need_order and order is not None:
            out["first"] = bool(order)
        for j, candidate in faces.items():
            votes.setdefault(j, []).append(candidate)

    winners = {}
    for j, options in votes.items():
        code = options[0][0]
        if code in blocked or any(c != code for c, _ in options):
            continue
        # A single frame must match decisively. Borderline readings require
        # agreement between the locked draft and the final selection screen.
        if len(options) == 1 and options[0][1] < .80:
            continue
        winners[j] = code
    accepted = list(winners.values())
    for j, code in winners.items():
        if accepted.count(code) == 1:
            side, i, _ = slots[j]
            out.setdefault(side, {})[str(i)] = code
    return out
