from __future__ import annotations

import ctypes
import os
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
user32.SetProcessDPIAware()

STARTF_USESHOWWINDOW = 0x1
STARTF_USEPOSITION = 0x4
SW_SHOWNOACTIVATE = 4
PW_RENDERFULLCONTENT = 2
KEY_EVENT = 1
TH32CS_SNAPPROCESS = 2

VK = {
    "enter": 0x0D,
    "esc": 0x1B,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "tab": 0x09,
    "backspace": 0x08,
}


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.c_void_p),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


class KEY_EVENT_RECORD(ctypes.Structure):
    _fields_ = [
        ("bKeyDown", wintypes.BOOL),
        ("wRepeatCount", wintypes.WORD),
        ("wVirtualKeyCode", wintypes.WORD),
        ("wVirtualScanCode", wintypes.WORD),
        ("uChar", wintypes.WCHAR),
        ("dwControlKeyState", wintypes.DWORD),
    ]


class _Event(ctypes.Union):
    _fields_ = [("KeyEvent", KEY_EVENT_RECORD), ("pad", ctypes.c_byte * 16)]


class INPUT_RECORD(ctypes.Structure):
    _fields_ = [("EventType", wintypes.WORD), ("Event", _Event)]


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.c_size_t),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


def children_of(pid: int) -> list[int]:
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(entry)
    found: list[int] = []
    ok = kernel32.Process32FirstW(snap, ctypes.byref(entry))
    while ok:
        if entry.th32ParentProcessID == pid:
            found.append(entry.th32ProcessID)
        ok = kernel32.Process32NextW(snap, ctypes.byref(entry))
    kernel32.CloseHandle(snap)
    return found


def windows_of(pid: int) -> list[int]:
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid:
            found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    return found


class Console:
    def __init__(self, shell: str, env: dict[str, str], cols: int, rows: int, x: int, y: int):
        self.cols, self.rows = cols, rows
        command = " ".join(
            ["conhost.exe", "--width", str(cols), "--height", str(rows), "--", shell]
        )
        si = STARTUPINFOW()
        si.cb = ctypes.sizeof(si)
        si.dwFlags = STARTF_USESHOWWINDOW | STARTF_USEPOSITION
        si.wShowWindow = SW_SHOWNOACTIVATE
        si.dwX, si.dwY = x & 0xFFFFFFFF, y & 0xFFFFFFFF
        pi = PROCESS_INFORMATION()
        block = "\0".join(f"{k}={v}" for k, v in env.items()) + "\0\0"
        ok = kernel32.CreateProcessW(
            None,
            ctypes.create_unicode_buffer(command),
            None,
            None,
            False,
            0x00000400 | 0x00000008,
            ctypes.create_unicode_buffer(block),
            None,
            ctypes.byref(si),
            ctypes.byref(pi),
        )
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())
        self.pid = pi.dwProcessId
        self.process = pi.hProcess
        try:
            self.shell_pid = self._wait_child()
            self.hwnd = self._wait_window()
        except RuntimeError:
            self.shell_pid = 0
            self.close()
            raise
        self._attach()

    def _wait_child(self) -> int:
        for _ in range(100):
            kids = children_of(self.pid)
            if kids:
                return kids[0]
            time.sleep(0.1)
        raise RuntimeError("shell did not start")

    def _wait_window(self) -> int:
        for _ in range(100):
            for hwnd in windows_of(self.shell_pid) + windows_of(self.pid):
                buf = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, buf, 64)
                if buf.value == "ConsoleWindowClass":
                    return hwnd
            time.sleep(0.1)
        raise RuntimeError("console window not found")

    def _attach(self) -> None:
        kernel32.FreeConsole()
        for _ in range(50):
            if kernel32.AttachConsole(self.shell_pid):
                break
            time.sleep(0.2)
        else:
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())
        kernel32.CreateFileW.restype = wintypes.HANDLE
        self.conin = kernel32.CreateFileW("CONIN$", 0xC0000000, 3, None, 3, 0, None)

    def _send(self, records: list[INPUT_RECORD]) -> None:
        array = (INPUT_RECORD * len(records))(*records)
        written = wintypes.DWORD()
        kernel32.WriteConsoleInputW(self.conin, array, len(records), ctypes.byref(written))

    @staticmethod
    def _key(char: str, vk: int, down: bool) -> INPUT_RECORD:
        record = INPUT_RECORD()
        record.EventType = KEY_EVENT
        key = record.Event.KeyEvent
        key.bKeyDown = down
        key.wRepeatCount = 1
        key.wVirtualKeyCode = vk
        key.wVirtualScanCode = user32.MapVirtualKeyW(vk, 0)
        key.uChar = char
        return record

    def press(self, name: str) -> None:
        vk = VK[name]
        char = "\r" if name == "enter" else ("\x1b" if name == "esc" else "\0")
        self._send([self._key(char, vk, True), self._key(char, vk, False)])

    def type_char(self, char: str) -> None:
        vk = user32.VkKeyScanW(char) & 0xFF
        self._send([self._key(char, vk, True), self._key(char, vk, False)])

    def type_text(self, text: str, delay: float = 0.06, tick=None) -> None:
        for char in text:
            self.type_char(char)
            if tick:
                tick(delay)
            else:
                time.sleep(delay)

    def frame(self) -> Image.Image:
        rect = wintypes.RECT()
        user32.GetWindowRect(self.hwnd, ctypes.byref(rect))
        width, height = rect.right - rect.left, rect.bottom - rect.top
        client = wintypes.RECT()
        user32.GetClientRect(self.hwnd, ctypes.byref(client))
        origin = wintypes.POINT(0, 0)
        user32.ClientToScreen(self.hwnd, ctypes.byref(origin))
        dx, dy = origin.x - rect.left, origin.y - rect.top
        hdc = user32.GetDC(None)
        mem = gdi32.CreateCompatibleDC(hdc)
        bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
        gdi32.SelectObject(mem, bitmap)
        user32.PrintWindow(self.hwnd, mem, PW_RENDERFULLCONTENT)
        header = BITMAPINFOHEADER()
        header.biSize = ctypes.sizeof(header)
        header.biWidth, header.biHeight = width, -height
        header.biPlanes, header.biBitCount = 1, 32
        buffer = ctypes.create_string_buffer(width * height * 4)
        gdi32.GetDIBits(mem, bitmap, 0, height, buffer, ctypes.byref(header), 0)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(None, hdc)
        image = Image.frombuffer("RGBA", (width, height), buffer, "raw", "BGRA", 0, 1)
        box = (dx, dy, dx + client.right, dy + client.bottom)
        return image.crop(box).convert("RGB")

    def close(self) -> None:
        kernel32.FreeConsole()
        for pid in (self.shell_pid, self.pid):
            if not pid:
                continue
            handle = kernel32.OpenProcess(0x0001, False, pid)
            if handle:
                kernel32.TerminateProcess(handle, 0)
                kernel32.CloseHandle(handle)
        kernel32.CloseHandle(self.process)


def clean_env(extra: dict[str, str]) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k != "NO_COLOR"}
    env.update(extra)
    return env


def save_frames(frames: list[tuple[Image.Image, float]], folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for index, (image, _) in enumerate(frames):
        image.save(folder / f"{index:04d}.png")
