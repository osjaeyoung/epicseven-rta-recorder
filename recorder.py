"""Passive RTA recording. No browser, hero confirmation or input into the game."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
import tempfile
import time

import cv2
import numpy as np

import vision
from ban_vision import detect_final
from live_vision import detect_live


ARCHIVE = Path.home() / "Documents" / "FribbelsOptimizerSaves" / "실레나_자동기록"
NAMES = {"draft":"01_프리밴과픽.png", "final":"02_최종픽.png",
         "lineup":"03_출전.png", "result":"04_결과.png"}
EXPIRY = 30 * 60  # Do not pair a stale unfinished draft with a later result.


def classify(frame):
    """Only the live game UI can open/close a match. Never replay history cards."""
    end = detect_live(frame)
    if end:
        return end
    setup = detect_final(frame)
    if setup:
        area = cv2.INTER_AREA if frame.shape[1] >= 960 else cv2.INTER_LINEAR
        gray = cv2.cvtColor(cv2.resize(frame, (960,540), interpolation=area), cv2.COLOR_BGR2GRAY)
        picks = vision._suppress_repeats(vision.portraits(gray))
        return dict(setup, left=picks[:5], right=picks[5:])
    return vision.analyze(frame)


def atomic_write(path, data):
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def iso(ts):
    return datetime.fromtimestamp(ts).astimezone().isoformat(timespec="milliseconds")


def first_vote(locked):
    """Infer only at asymmetric, prefix-filled turns. Ambiguous boards abstain."""
    a, b = locked[:5], locked[5:]
    l, r = sum(a), sum(b)
    if abs(l-r) != 1 or not (all(a[:l]) and all(b[:r])):
        return None
    return l % 2 == 1


def late_order(frame, event):
    """Fallback for a missing vote, confined to the last regular draft image."""
    locked = event.get("locked", [])
    if event.get("stage") != "draft" or len(locked) != 10:
        return None
    if sum(locked) == 9:
        return first_vote(locked)
    if not all(locked):
        return None
    # The player completing the tenth selection went second. Never use the
    # turn label alone during the alternating double-pick rounds.
    h, w = frame.shape[:2]
    small = cv2.resize(frame, (960,540), interpolation=cv2.INTER_AREA if w>=960 else cv2.INTER_LINEAR)
    gray = cv2.cvtColor(small,cv2.COLOR_BGR2GRAY)
    data = vision._load()
    mine, theirs = (vision._match_anchor(gray,data[k],350,17)[0] for k in ("mine","theirs"))
    if max(mine, theirs) >= .90 and abs(mine-theirs) >= .15:
        return theirs > mine
    return None


def fresh(ts):
    return dict(schema=1, startedAt=iso(ts), first=None, left=[None]*5, right=[None]*5,
                bans=[None]*4, bannedLeft=None, bannedRight=None, outcome=None,
                images={}, capturedAt={}, quality={})


class Recorder:
    """The screenshots are authoritative. Names, bans and first side are optional."""
    def __init__(self, root=ARCHIVE, clock=time.time):
        self.root = Path(root)
        self.clock = clock
        self.root.mkdir(parents=True, exist_ok=True)
        self.directory = None
        self.record = None
        self.last_seen = None
        self.count = 0
        self.last = ""
        self.gallery_error = False
        self.pending_gallery = set()
        self._reset_draft()
        self._restore()

    def _reset_draft(self):
        self.draft = None
        self.votes = [0,0]
        self.draft_seen = None

    def _restore(self):
        # Only a recent unfinished game may receive a result after a restart.
        # Keep a finished game latched too, to ignore repeat scans of its banner.
        days = sorted(self.root.glob("????-??-??"), reverse=True)
        for day in days[:2]:
            for path in sorted(day.glob("*/기록.json"), reverse=True):
                try:
                    r = json.loads(path.read_bytes())
                    last = max(datetime.fromisoformat(x).timestamp() for x in r["capturedAt"].values())
                    if not 0 <= self.clock() - last < EXPIRY:
                        return
                    if (r["schema"] != 1 or len(r["left"]) != 5 or len(r["right"]) != 5 or
                            len(r["bans"]) != 4 or not isinstance(r["images"], dict) or
                            not isinstance(r["quality"],dict)):
                        return
                    self.directory, self.record = path.parent, r
                    self.last_seen = last
                    self.pending_gallery.add(day)
                    return
                except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError):
                    continue

    def _open(self, now):
        start = self.draft[0] if self.draft else now
        dt = datetime.fromtimestamp(start)
        day = self.root / dt.date().isoformat()
        day.mkdir(exist_ok=True)
        name = dt.strftime("%H%M%S_%f")
        folder = day / name
        n = 0
        while True:
            try:
                folder.mkdir()
                break
            except FileExistsError:
                n += 1
                folder = day / f"{name}_{n}"
        self.directory, self.record = folder, fresh(start)
        if max(self.votes) >= 2 and not min(self.votes):
            self.record["first"] = bool(self.votes[1])
        elif self.draft:
            order = late_order(self.draft[1], self.draft[2])
            if order is not None:
                self.record.update(first=order,firstInferred=True)

    def _separate(self):
        self.directory = self.record = None
        self.last_seen = None
        self._reset_draft()

    def _same_screen(self, stage, frame):
        # After a long capture gap, two matches can show the same outcome.
        # Avoid duplicating an unchanged page, including after app restarts.
        try:
            path = self.directory / NAMES[stage]
            prior = cv2.imdecode(np.fromfile(path, dtype=np.uint8),1)
            if prior is None:
                return False
            def thumbnail(f):
                return cv2.resize(f,(160,90),interpolation=cv2.INTER_AREA)
            return cv2.absdiff(thumbnail(prior),thumbnail(frame)).mean() < 5.
        except (OSError, cv2.error):
            return False

    def _save(self, stage, frame, now, quality, changes):
        # Replace weak provisional images only when a more legible one is available.
        # Commit state after BOTH writes, so a transient disk error remains retryable.
        r = self.record
        if list(quality) <= r["quality"].get(stage, []):
            return False
        ok, encoded = cv2.imencode(".png", frame, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        if not ok:
            raise OSError("이미지를 저장할 수 없어요.")
        atomic_write(self.directory / NAMES[stage], encoded)
        updated = dict(r, **changes)
        updated["images"] = {**r["images"],stage:NAMES[stage]}
        updated["quality"] = {**r["quality"],stage:list(quality)}
        updated["capturedAt"] = {**r["capturedAt"],stage:iso(now)}
        atomic_write(self.directory / "기록.json", json.dumps(updated,ensure_ascii=False,indent=2).encode())
        self.record = updated
        self.pending_gallery.add(self.directory.parent)
        if stage == "result":
            self.count += int(stage not in r["images"])
            self.last = {"win":"승리","loss":"패배",None:"승패 미확인"}[updated["outcome"]]
        return True

    def flush_gallery(self):
        """The optional daily overview is generated separately from the evidence."""
        from gallery import render_day
        for day in tuple(self.pending_gallery):
            try:
                atomic_write(day / "경기목록.html", render_day(day).encode("utf-8"))
                self.pending_gallery.remove(day)
            except Exception:
                self.gallery_error = True
                return
        self.gallery_error = False

    def _observe_draft(self, event, frame, now):
        locked = event.get("locked", [False]*10)
        vote = first_vote(locked)
        if vote is not None:
            self.votes[int(vote)] += 1
        # Save one late regular draft for pre-bans, which disappear at ban time.
        bans = event.get("bans") or [None]*4
        quality = (sum(bool(v) for v in bans), sum(locked))
        if not self.draft or quality > self.draft[3]:
            self.draft = now, frame.copy(), event, quality
        self.draft_seen = now

    def observe(self, frame, event=None):
        now = self.clock()
        e = classify(frame) if event is None else event
        stage = e["stage"]
        if stage == "unknown" or e.get("source") == "history":
            return "unknown"
        if self.draft_seen is not None and now-self.draft_seen > 300:
            self._reset_draft()
        r = self.record
        if r and r["capturedAt"]:
            times = r["capturedAt"]
            gap = now - self.last_seen
            same_phase = stage in times
            next_screen = (same_phase and gap > 45 and not self._same_screen(stage,frame))
            # New lobby/picks or a fresh ban phase after combat. Unfinished
            # games stay on disk with no invented loss or accidental next win.
            if (stage in ("preban","draft") or
                    (stage in ("final","lineup") and "result" in times) or
                    (stage == "final" and "lineup" in times) or
                    next_screen or
                    (not same_phase and stage == "lineup" and gap > 80) or
                    (not same_phase and gap > EXPIRY)):
                self._separate()
        if stage == "preban":
            self._reset_draft()
            return stage
        if stage == "draft":
            self._observe_draft(e, frame, now)
            return stage
        if stage not in ("final","lineup","result"):
            return "unknown"
        if self.record is None:
            self._open(now)
        self.last_seen = now

        # Prioritize the actual final and result over the ancillary pre-ban image.
        r = self.record
        changes = {}
        if self.draft:
            changes["bans"] = self.draft[2].get("bans") or [None]*4
        if stage == "result":
            outcome = e.get("outcome")
            if r["outcome"] and outcome != r["outcome"]:
                return stage
            changes.update(outcome=outcome)
            # Keep the clearest available score panel as the animation settles.
            panel = frame[frame.shape[0]//2:,frame.shape[1]*2//5:frame.shape[1]*3//5]
            quality = (int(outcome is not None), int(np.percentile(panel[::4,::4],99.5)//32))
        else:
            for side in ("left","right"):
                previous = r[side]
                if self.draft:
                    previous = self.draft[2].get(side) or previous
                cells = e.get(side) or [None]*5
                if stage == "lineup" and "final" in r["images"]:
                    cells = [a or b for a,b in zip(previous,cells)]
                else:
                    cells = [a or b for a,b in zip(cells,previous)]
                changes[side] = cells
            known = sum(bool(v) for v in changes["left"] + changes["right"])
            stamped = stage == "lineup" and all(e.get(k) in (0,1,3,4) for k in ("bannedLeft","bannedRight"))
            if stamped:
                changes.update(bannedLeft=e["bannedLeft"],bannedRight=e["bannedRight"])
            quality = (int(stamped), known, int(cv2.mean(frame[::8,::8])[1]//18))
        self._save(stage, frame, now, quality, changes)
        if self.draft:
            t, prev, draft, q = self.draft
            # If the game ended during selection, the latest draft is all we have.
            extra = {}
            if stage == "result":
                extra = {side:draft.get(side) or [None]*5 for side in ("left","right")}
            self._save("draft", prev, t, q, extra)
            self._reset_draft()
        return stage

