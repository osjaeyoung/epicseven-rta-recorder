"""Windows taskbar monitor. Reading a game window never sends it input."""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import tkinter as tk
import webbrowser

import cv2
import numpy as np

from capture import capture_frame
from recorder import ARCHIVE, Recorder
from world_stats16 import REPORT_NAME, publish
import version_gate as gate


TITLE = "실레나 자동 기록기"
REPORT_INTERVAL = 4.
RECORDER_MUTEX = r"Local\EpicSeven_RtaPassiveRecorder"
REPORT_MUTEX = r"Local\EpicSeven_RtaPassiveRecorder_Stats"
STATES = {"preban":"프리밴 진행 중", "draft":"영웅 선택 중", "final":"양쪽 최종 픽 저장됨",
          "lineup":"출전 화면 저장됨", "result":"결과 저장됨", "unknown":"다음 경기 대기 중"}


def claim_instance(name=RECORDER_MUTEX):
    # Hold the kernel object until process exit. Do not interrupt an existing session.
    kernel = ct.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = [ct.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    ct.set_last_error(0)
    handle = create(None, False, name)
    if not handle:
        raise ct.WinError(ct.get_last_error())
    if ct.get_last_error() != 183:
        return True
    # Keeping this duplicate handle would prevent the old instance's mutex
    # from disappearing after it exits, blocking a seamless handover.
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    if not close(handle):
        raise ct.WinError(ct.get_last_error())
    return False


class Monitor:
    def __init__(self, root=ARCHIVE, reader=capture_frame, *, linked=False):
        self.root, self.reader = Path(root), reader
        self.linked = linked
        self.done = threading.Event()
        self.policy = None
        self.status = ("준비 중", "게임 창을 확인하고 있어요.", 0, "", False)
        self.worker = threading.Thread(target=self.run, daemon=True)
        self.report_stop = threading.Event()
        self.report_status = ("전적 준비 중", False)
        self.report_worker = threading.Thread(target=self.run_reports, daemon=True)

    def refresh_report(self):
        if not self.policy or not self.policy.allowed:
            self.report_status = ("전적 갱신 대기 중", False)
            return
        try:
            self.root.mkdir(parents=True, exist_ok=True)
            publish(self.root)
            if not (self.root / REPORT_NAME).is_file():
                raise FileNotFoundError(REPORT_NAME)
            self.report_status = ("전적 자동 갱신 중", True)
        except Exception as error:
            # Keep capturing even if the report is unavailable or locked.
            self.report_status = (f"전적 갱신 재시도 중 · {type(error).__name__}",
                                  self.report_status[1])

    def run_reports(self):
        self.refresh_report()
        while not self.report_stop.wait(REPORT_INTERVAL):
            self.refresh_report()
        self.refresh_report()

    def run(self):
        try:
            self.record_loop()
        finally:
            # Do the last pass only after the last capture has been written.
            self.report_stop.set()
            if self.report_worker.ident is not None:
                self.report_worker.join()

    def record_loop(self):
        recorder = None
        check_at = gallery_at = 0.
        while not self.done.is_set():
            t = time.monotonic()
            delay = .36
            try:
                if t >= check_at:
                    self.policy = gate.check_policy()
                    check_at = time.monotonic() + gate.REFRESH_SECONDS
                    if self.report_worker.ident is None:
                        self.report_worker.start()
                if not self.policy.allowed:
                    self.status = ("업데이트 필요",self.policy.message,*self.status[2:4],True)
                    self.done.wait(3.)
                    continue
                if self.linked:
                    if not claim_instance():
                        self.status = ("기존 기록기와 연동 중",
                                       "기존 기록기의 전적을 읽고 있어요. 기존 기록기를 닫으면 여기서 자동으로 기록을 이어갑니다.",
                                       0, "", False)
                        self.done.wait(2.)
                        continue
                    self.linked = False
                if recorder is None:
                    recorder = Recorder(self.root)
                if recorder.pending_gallery and t >= gallery_at:
                    recorder.flush_gallery()
                    gallery_at = t + (8 if recorder.gallery_error else 1.5)
                stage = recorder.observe(self.reader())
                note = STATES[stage]
                if stage == "unknown" and recorder.record and "result" not in recorder.record["images"]:
                    note = "경기 결과를 기다리고 있어요."
                if stage == "result":
                    note = recorder.last or "결과 화면 확인 중"
                    note += "  ·  다음 경기도 자동 기록"
                if recorder.gallery_error:
                    note += "  ·  목록 갱신 재시도 중"
                self.status = ("자동 기록 중",note,recorder.count,recorder.last,False)
            except RuntimeError as error:
                self.status = ("게임 연결 대기",str(error),*self.status[2:4],True)
                delay = 1.1
            except OSError as error:
                note = f"폴더 권한과 디스크 공간을 확인해 주세요. 오류 {error.errno}"
                self.status = ("저장 재시도 중",note,*self.status[2:4],True)
                delay = .8
            except Exception as error:
                self.status = ("다시 읽는 중",type(error).__name__,*self.status[2:4],True)
                delay = .8
            self.done.wait(max(.06,delay-(time.monotonic()-t)))
        if recorder and recorder.pending_gallery:
            recorder.flush_gallery()


class Window:
    def __init__(self, app, watch):
        self.app, self.watch = app, watch
        app.title(f"{TITLE}  {gate.VERSION}")
        app.configure(bg="#111923")
        app.resizable(False,False)
        font = "맑은 고딕"
        body = tk.Frame(app, bg="#111923", padx=20, pady=16)
        body.pack(fill="both", expand=True)
        def label(size, color, bold=False, **kw):
            return tk.Label(body,font=(font,size,"bold" if bold else "normal"),
                            bg="#111923",fg=color,anchor="w",justify="left",**kw)
        self.live = label(14,"#7ee5c4",True)
        self.live.grid(row=0,column=0,columnspan=2,sticky="w")
        self.total = label(10,"#d2dbe6",True)
        self.total.grid(row=0,column=2,sticky="e")
        self.note = label(10,"#f8fafc",wraplength=385,height=2)
        self.note.grid(row=1,column=0,columnspan=3,sticky="ew",pady=(6,4))
        label(9,"#b5c5d9",text="기록기는 최소화해도 돼요. 게임 창은 열어 두세요.").grid(
            row=2,column=0,columnspan=3,sticky="w",pady=(0,14))
        def button(title,cmd,primary=False):
            return tk.Button(body,text=title,font=(font,10,"bold"),command=cmd,
                 bg="#8de6cc" if primary else "#2b3a4e",fg="#102438" if primary else "#ecf1fa",
                 cursor="hand2", relief="flat", bd=0,padx=14,pady=7)
        self.report = button("전적 열기",self.open_report,True)
        self.report.grid(row=3,column=0,sticky="ew",padx=(0,5))
        self.files = button("기록 폴더 열기",self.open_files)
        self.files.grid(row=3,column=1,sticky="ew",padx=5)
        button("최소화",app.iconify).grid(row=3,column=2,sticky="ew",padx=(5,0))
        self.report_note = label(9,"#9eb4ca")
        self.report_note.grid(row=4,column=0,columnspan=3,sticky="w",pady=(6,0))
        for col in range(3):
            body.columnconfigure(col,minsize=117,weight=1)
        self.update_link = button("업데이트 열기",lambda:webbrowser.open(watch.policy.download_url))
        self.prev = None
        app.protocol("WM_DELETE_WINDOW", self.shutdown)
        self.refresh()

    def open_files(self):
        try:
            self.watch.root.mkdir(parents=True,exist_ok=True)
            os.startfile(self.watch.root)
        except OSError:
            self.note.config(text="기록 폴더를 열 수 없어요. 폴더 권한을 확인해 주세요.")

    def open_report(self):
        if not self.watch.policy or not self.watch.policy.allowed:
            return
        try:
            os.startfile(self.watch.root / REPORT_NAME)
        except OSError:
            self.report_note.config(text="전적을 열 수 없어요. 기록 폴더에서 HTML 파일을 확인해 주세요.")

    def refresh(self):
        values = self.watch.status, self.watch.policy, self.watch.report_status, self.watch.linked
        if values != self.prev:
            self.prev = values
            (state,info,count,last,warn), policy, (report_note,available), linked = values
            self.live.config(text="●  "+state,fg="#f2c279" if warn else "#7ee5c4")
            self.total.config(text="전적만 읽기" if linked else f"이번 실행  {count}건")
            self.note.config(text=info)
            self.report_note.config(text=report_note + (f"  ·  최근 {last}" if last else ""))
            self.report.config(state="normal" if policy and policy.allowed and available else "disabled")
            if policy and policy.download_url:
                self.update_link.grid(row=5,column=0,columnspan=3,sticky="ew",pady=(8,0))
            else:
                self.update_link.grid_remove()
        self.app.after(260,self.refresh)

    def shutdown(self):
        self.watch.done.set()
        self.app.withdraw()
        if self.watch.worker.ident is not None:
            self.watch.worker.join(timeout=10)
        self.app.destroy()


def verify(paths):
    """Offline packaged smoke test. No capture and no writes to the real archive."""
    if len(paths) != 6:
        return 2
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "sample"
        rec = Recorder(out)
        for i, path in enumerate(paths):
            f = cv2.imdecode(np.fromfile(path,dtype=np.uint8),1)
            if f is None or rec.observe(f) != ("final","lineup","result")[i%3]:
                return 3
            rec.observe(f)
        rec.flush_gallery()
        files = sorted(out.glob("*/*/기록.json"))
        rows = [json.loads(p.read_bytes()) for p in files]
        if [r["outcome"] for r in rows] != ["loss","win"] or rec.count != 2:
            return 4
        for p,r in zip(files,rows):
            if len(r["images"])!=3 or not all((p.parent/name).is_file() for name in r["images"].values()):
                return 5
        if not list(out.glob("*/경기목록.html")):
            return 6
        # Exercise the bundled publisher with the sample archive only. No
        # policy fetch, game reader, process mutex or browser in this mode.
        watch = Monitor(out)
        watch.policy = gate.PolicyDecision("current","","","offline-test")
        watch.report_stop.set()
        watch.report_worker.start()
        watch.report_worker.join(30)
        if (watch.report_worker.is_alive() or not watch.report_status[1] or
                not (out / REPORT_NAME).stat().st_size):
            return 7
        app = tk.Tk()
        app.withdraw()
        window = Window(app, watch)
        app.update_idletasks()
        ready = str(window.report.cget("state")) == "normal"
        app.destroy()
        if not ready:
            return 8
    return 0


def main():
    cv2.setNumThreads(2)
    if sys.argv[1:2] == ["--verify"]:
        return verify(sys.argv[2:])
    if not claim_instance(REPORT_MUTEX):
        return 0
    app = tk.Tk()
    worker = Monitor(linked=not claim_instance())
    window = Window(app, worker)
    worker.worker.start()
    app.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

