"""Read-only STOVE client capture. No desktop fallback or in-game input.

capture_frame() returns an independent H x W x 3 uint8 BGR array. Call it
on a worker thread because Windows PrintWindow is synchronous.
"""
from __future__ import annotations

import ctypes as ct
from ctypes import wintypes as w
from functools import lru_cache
import os
from pathlib import PureWindowsPath

import numpy as np


class _DIBHeader(ct.Structure):
    _fields_ = [
        ("size", w.DWORD), ("width", w.LONG), ("height", w.LONG),
        ("planes", w.WORD), ("bits", w.WORD), ("compression", w.DWORD),
        ("image_bytes", w.DWORD), ("xppm", w.LONG), ("yppm", w.LONG),
        ("colors", w.DWORD), ("important", w.DWORD),
    ]


_TITLE = {"에픽세븐", "Epic Seven", "EpicSeven"}
_EXE = {"epicseven.exe", "epic7.exe"}
_INVALID = ct.c_void_p(-1).value


def _bind(dll, name, result, *args):
    func = getattr(dll, name)
    func.argtypes = args
    func.restype = result
    return func


class _Windows:
    def __init__(self):
        u = ct.WinDLL("user32", use_last_error=True)
        k = ct.WinDLL("kernel32", use_last_error=True)
        g = ct.WinDLL("gdi32", use_last_error=True)
        self.visitor = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        self.enum = _bind(u, "EnumWindows", w.BOOL, self.visitor, w.LPARAM)
        self.title = _bind(u, "GetWindowTextW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
        self.kind = _bind(u, "GetClassNameW", ct.c_int, w.HWND, w.LPWSTR, ct.c_int)
        self.pid = _bind(u, "GetWindowThreadProcessId", w.DWORD, w.HWND, ct.POINTER(w.DWORD))
        self.visible = _bind(u, "IsWindowVisible", w.BOOL, w.HWND)
        self.minimized = _bind(u, "IsIconic", w.BOOL, w.HWND)
        self.hung = _bind(u, "IsHungAppWindow", w.BOOL, w.HWND)
        self.rect = _bind(u, "GetClientRect", w.BOOL, w.HWND, ct.POINTER(w.RECT))
        self.dpi = _bind(u, "SetThreadDpiAwarenessContext", w.HANDLE, w.HANDLE)
        self.render = _bind(u, "PrintWindow", w.BOOL, w.HWND, w.HDC, w.UINT)
        self.open_process = _bind(k, "OpenProcess", w.HANDLE, w.DWORD, w.BOOL, w.DWORD)
        self.exe = _bind(k, "QueryFullProcessImageNameW", w.BOOL, w.HANDLE,
                         w.DWORD, w.LPWSTR, ct.POINTER(w.DWORD))
        self.close = _bind(k, "CloseHandle", w.BOOL, w.HANDLE)
        self.new_dc = _bind(g, "CreateCompatibleDC", w.HDC, w.HDC)
        self.delete_dc = _bind(g, "DeleteDC", w.BOOL, w.HDC)
        self.dib = _bind(g, "CreateDIBSection", w.HANDLE, w.HDC, ct.POINTER(_DIBHeader),
                         w.UINT, ct.POINTER(ct.c_void_p), w.HANDLE, w.DWORD)
        self.select = _bind(g, "SelectObject", w.HANDLE, w.HDC, w.HANDLE)
        self.delete = _bind(g, "DeleteObject", w.BOOL, w.HANDLE)
        self.flush = _bind(g, "GdiFlush", w.BOOL)


@lru_cache(maxsize=1)
def _native():
    if os.name != "nt":
        raise RuntimeError("에픽세븐 화면 연결은 Windows에서만 지원합니다.")
    try:
        return _Windows()
    except (OSError, AttributeError) as exc:
        raise RuntimeError("Windows 화면 캡처 구성 요소를 불러올 수 없습니다.") from exc


def _text(fn, hwnd):
    buf = ct.create_unicode_buffer(256)
    fn(hwnd, buf, len(buf))
    return buf.value


def _pid(api, hwnd):
    result = w.DWORD()
    api.pid(hwnd, ct.byref(result))
    return result.value


def _process_name(api, pid):
    handle = api.open_process(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""
    try:
        buf = ct.create_unicode_buffer(32768)
        length = w.DWORD(len(buf))
        if api.exe(handle, 0, buf, ct.byref(length)):
            return PureWindowsPath(buf.value).name.casefold()
        return ""
    finally:
        api.close(handle)


def _candidate(api, hwnd):
    return (api.visible(hwnd) and _text(api.kind, hwnd) == "GLFW30"
            and _text(api.title, hwnd) in _TITLE)


def _find(api):
    windows = []

    @api.visitor
    def visit(hwnd, _):
        if _candidate(api, hwnd):
            windows.append(hwnd)
        return True

    if not api.enum(visit, 0):
        raise RuntimeError("Windows 창 목록을 읽지 못했습니다.")
    clients = []
    denied = False
    for hwnd in windows:
        pid = _pid(api, hwnd)
        name = _process_name(api, pid) if pid else ""
        if name in _EXE:
            clients.append((hwnd, pid))
        elif not name:
            denied = True
    if denied:
        raise RuntimeError("게임 프로세스를 확인할 수 없습니다. 두 프로그램의 실행 권한을 확인해 주세요.")
    if not clients:
        raise RuntimeError("STOVE 에픽세븐 PC 게임 창을 찾지 못했습니다. 게임을 실행해 주세요.")
    if len(clients) != 1:
        raise RuntimeError("에픽세븐 게임 창이 여러 개입니다. 한 개만 열어 주세요.")
    return clients[0]


def _size(api, hwnd, pid):
    if not _candidate(api, hwnd) or _pid(api, hwnd) != pid:
        raise RuntimeError("게임 창이 바뀌어 자동으로 다시 연결하고 있어요.")
    if api.minimized(hwnd):
        raise RuntimeError("에픽세븐 창이 최소화되어 있습니다. 창을 복원해 주세요.")
    if api.hung(hwnd):
        raise RuntimeError("에픽세븐이 응답할 때까지 기다려 주세요.")
    rect = w.RECT()
    if not api.rect(hwnd, ct.byref(rect)):
        raise RuntimeError("게임 화면 크기를 읽지 못했습니다.")
    width, height = rect.right, rect.bottom
    if width < 640 or height < 360 or abs(width / height - 16 / 9) > .013:
        raise RuntimeError(f"게임 창은 16:9, 최소 640×360이어야 해요. 현재 {width}×{height}")
    return width, height


def _capture(api):
    hwnd, pid = _find(api)
    width, height = _size(api, hwnd, pid)
    # Negative height requests a top-down DIB in Windows' native BGRX order.
    header = _DIBHeader(ct.sizeof(_DIBHeader), width, -height, 1, 32)
    address = ct.c_void_p()
    dc = api.new_dc(None)
    if not dc:
        raise RuntimeError("캡처용 메모리 DC를 생성할 수 없습니다.")
    bitmap = previous = None
    try:
        bitmap = api.dib(dc, ct.byref(header), 0, ct.byref(address), None, 0)
        if not bitmap or not address.value:
            raise RuntimeError("게임 화면 버퍼를 할당할 수 없습니다.")
        previous = api.select(dc, bitmap)
        if not previous or previous == _INVALID:
            raise RuntimeError("게임 화면 버퍼를 선택할 수 없습니다.")
        data = (ct.c_ubyte * (width * height * 4)).from_address(address.value)
        pixels = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 4)
        # Both flags include PW_CLIENTONLY. Some GPU drivers return blank
        # frames despite success with PW_RENDERFULLCONTENT.
        for flags in (3, 1):
            if _size(api, hwnd, pid) != (width, height):
                break
            pixels.fill(0)
            ct.set_last_error(0)
            ok = api.render(hwnd, dc, flags)
            err = ct.get_last_error()
            flushed = api.flush()
            if not ok and err == 5:
                raise RuntimeError("Windows가 캡처를 거부했습니다. 게임과 기록기의 실행 권한을 확인해 주세요.")
            if not ok or not flushed or pixels[::4, ::4, :3].max() < 15:
                continue
            if _size(api, hwnd, pid) != (width, height):
                break
            return pixels[:, :, :3].copy(order="C")
        else:
            raise RuntimeError("게임 화면이 비어 있거나 캡처되지 않았습니다. 게임 창과 로딩 상태를 확인해 주세요.")
        raise RuntimeError("크기가 바뀐 게임 창을 다시 확인하고 있어요.")
    finally:
        if previous and previous != _INVALID:
            api.select(dc, previous)
        if bitmap:
            api.delete(bitmap)
        api.delete_dc(dc)


def capture_frame() -> np.ndarray:
    """Return a native-size, client-only BGR frame or raise RuntimeError."""
    api = _native()
    previous = api.dpi(-4)  # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2
    try:
        return _capture(api)
    except OSError as exc:
        raise RuntimeError(f"Windows 게임 창 캡처 오류가 발생했습니다. {exc}") from exc
    finally:
        if previous:
            api.dpi(previous)

