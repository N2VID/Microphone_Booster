# -*- coding: utf-8 -*-
"""
تقویت‌کننده میکروفون (Microphone Booster) - پخش مستقیم میکروفون روی بلندگو با تاخیر کم و کیفیت بالا
امکانات: نویزگیر، تشخیص صدا، تقویت صدا، نوار وظیفه (System Tray)، رابط تیره،
زبان فارسی/انگلیسی (راست‌چین/چپ‌چین)، فیلتر دستگاه‌های غیرفعال، تست بلندگو،
اجرای تک‌نمونه (Single Instance)
"""

import ctypes
import json
import logging
import logging.handlers
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
import urllib.request
import webbrowser
import winreg
from ctypes import wintypes
from tkinter import font as tkfont
from tkinter import messagebox, ttk

import numpy as np
import pystray
import sounddevice as sd
from PIL import Image, ImageDraw

APP_NAME = "Microphone Booster"
APP_TITLE = "Microphone Booster"
APP_VERSION = "1.7.18"


def logical_sides(rtl):
    """لبه‌های منطقی خط: (ابتدا، انتها، لنگر متن) بر اساس جهت زبان"""
    if rtl:
        return "right", "left", "e"
    return "left", "right", "w"


# --------------------------------------------------------------------------
# ترجمه‌ها
# --------------------------------------------------------------------------
UI_TEXT = {
    "app_title": ("تقویت‌کننده میکروفون", "Microphone Booster"),
    "mic_label": ("میکروفون (ورودی)", "Microphone (Input)"),
    "speaker_label": ("بلندگو (خروجی)", "Speaker (Output)"),
    "boost": ("تقویت صدا", "Voice Boost"),
    "gate": ("آستانه نویزگیر", "Noise Gate Threshold"),
    "volume": ("حجم خروجی", "Output Volume"),
    "gate_on": ("نویزگیر فعال باشد", "Noise Gate enabled"),
    "vad_on": ("حذف صدای اضافه هنگام سکوت (تشخیص صدا)",
               "Remove background noise in silence (Voice Detect)"),
    "meter_label": ("سطح صدا", "Sound Level"),
    "voice_talk": ("وضعیت: صحبت در حال تشخیص است", "Status: Voice detected"),
    "voice_silent": ("وضعیت: سکوت (نویز حذف شد)", "Status: Silence (noise removed)"),
    "voice_silent_off": ("وضعیت: سکوت", "Status: Silence"),
    "voice_off": ("وضعیت: —", "Status: —"),
    "btn_toggle_start": ("شروع", "Start"),
    "btn_toggle_stop": ("توقف", "Stop"),
    "btn_tray": ("پنهان در نوار وظیفه", "Hide to Tray"),
    "btn_quit": ("خروج از برنامه", "Quit"),
    "btn_test": ("تست صدای بلندگو", "Speaker Test"),
    "btn_lang": ("EN", "FA"),
    "err_title": ("خطا", "Error"),
    "err_sound": ("خطای صوتی", "Audio error"),
    "err_startup": ("نمی‌توان تنظیم اجرای خودکار ویندوز را تغییر داد.",
                    "Could not update the Windows startup setting."),
    "already": (
            "نرم افزار Microphone Booster از قبل در حال اجرا است.\n"
        "از پنجره ی قبلی یا آیکون نوار وظیفه استفاده کنید.",
        "Microphone Booster is already running.\nUse the existing window or the tray icon.",
    ),
    "refreshing": ("در حال بروزرسانی لیست...", "Updating device list..."),
    "tip_about": ("راهنمایی", "Help"),
    "link_github": ("ورود به صفحه گیتهاب", "Visit Github"),
    "tip_lang": ("تغییر زبان", "Change language"),
    "tip_refresh": ("بروزرسانی لیست دستگاه‌ها", "Update device list"),
    "settings": ("تنظیمات", "Settings"),
    "tip_settings": ("تنظیمات", "Settings"),
    "run_at_startup": ("باز شدن نرم افزار هنگام اجرای ویندوز", "Run app at Windows startup"),
    "auto_start": ("هنگام باز شدن نرم افزار خودکار روشن باشد", "Auto-start playback when app opens"),
    "hotkey_label": ("تغییر وضعیت صدا", "Toggle Audio State"),
    "hotkey_unset": ("برای ست کردن کلیک کنید", "Click to set"),
    "hotkey_prompt": ("برای تنظیم کردن یک کلید را فشار دهید", "Press a key to set"),
    "hotkey_cancel": ("برای لغو ESC را بزنید", "Press ESC to cancel"),
    "tip_hotkey": (
        "برای فعال و غیر فعال کردن سریع حالت میکروفون یک دکمه انتخاب کنید",
        "Choose a key to quickly enable or disable microphone mode",
    ),
    "tip_gate": ("هرچی عدد به صفر نزدیک‌تر باشد صدای پس‌زمینه بیشتر حذف می‌شود",
                 "The closer the value is to zero, the more background noise is removed."),
    "about_text": (
        "برای استفاده از نرم افزار برای بوست میکروفون در سیستم حتما به نرم افزار میکروفون مجازی "
        "نیاز است که حتما یکبار نصب شود",
        "To use this app for boosting your microphone system-wide, a virtual microphone software "
        "must be installed once.",
    ),
    "about_version": ("نسخه {}", "Version {}"),
    "btn_check_update": ("چک آپدیت", "Check for Updates"),
    "checking_update": ("در حال بررسی آپدیت...", "Checking for updates..."),
    "update_available": ("آپدیت جدیدی موجود است", "A new update is available"),
    "update_available_version": ("نسخه جدید: {}", "New version: {}"),
    "btn_update_close": ("خروج", "Close"),
    "btn_update_download": ("رفتن به صفحه دانلود", "Go to Download Page"),
    "btn_update_install": ("دانلود و نصب مستقیم", "Download and Install"),
    "update_no_asset": ("ورژن جدید موجود است، اما امکان دانلود نیست",
                        "A new version is available, but it cannot be downloaded"),
    "downloading_update": ("در حال دانلود آپدیت... {}%", "Downloading update... {}%"),
    "update_download_done": ("دانلود کامل شد؛ نرم افزار بسته و نسخه جدید باز می‌شود.",
                             "Download complete; the app will close and restart."),
    "update_download_error": ("دانلود آپدیت ناموفق بود.", "Update download failed."),
    "update_install_error": ("نصب خودکار ممکن نشد؛ لطفاً از صفحه دانلود نسخه جدید را بگیرید.",
                             "Automatic install failed; please use the download page."),
    "update_up_to_date": ("نرم افزار به‌روز است. نسخه فعلی: {}", "You are up to date. Current version: {}"),
    "update_error": ("بررسی آپدیت ناموفق بود.", "Could not check for updates."),
    "close": ("بستن", "Close"),
}


# --------------------------------------------------------------------------
# تنظیمات و ذخیره‌سازی
# --------------------------------------------------------------------------
def config_dir():
    base = os.getenv("APPDATA") or os.path.expanduser("~")
    d = os.path.join(base, APP_NAME)
    os.makedirs(d, exist_ok=True)
    return d


def config_path():
    return os.path.join(config_dir(), "config.json")


DEFAULT_CFG = {
    "input": "",
    "output": "",
    "boost_db": 0.0,
    "gate_db": -45.0,
    "gate_on": True,
    "vad_on": True,
    "volume": 0.9,
    "lang": "fa",
    "exe_path": "",
    "run_at_startup": False,
    "auto_start": False,
    "hotkey": "",
    "hotkey_vk": 0,
    "hotkey_mods": 0,
    "hotkey_mouse": 0,
}


def load_cfg():
    try:
        with open(config_path(), "r", encoding="utf-8") as f:
            cfg = json.load(f)
        merged = dict(DEFAULT_CFG)
        merged.update(cfg)
        return merged
    except Exception as e:
        log_exc("load_cfg")
        return dict(DEFAULT_CFG)


def save_cfg(cfg):
    try:
        with open(config_path(), "w", encoding="utf-8") as f:
            json.dump(cfg, f)
    except Exception as e:
        log_exc("save_cfg")


LOG_DIR = None


def setup_logging():
    """راه‌اندازی فایل لاگ در %APPDATA%\\Microphone Booster\\logs"""
    global LOG_DIR
    try:
        LOG_DIR = os.path.join(config_dir(), "logs")
        os.makedirs(LOG_DIR, exist_ok=True)
        fh = logging.handlers.RotatingFileHandler(
            os.path.join(LOG_DIR, "micmonitor.log"),
            maxBytes=512 * 1024, backupCount=3, encoding="utf-8")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(message)s"))
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        root.addHandler(fh)
        log("logging started: " + os.path.join(LOG_DIR, "micmonitor.log"))
    except Exception:
        pass


def log(*parts):
    try:
        logging.getLogger("micmonitor").info(" ".join(str(p) for p in parts))
    except Exception:
        pass


def log_exc(tag):
    try:
        logging.getLogger("micmonitor").exception("!!! %s", tag)
    except Exception:
        pass


# --------------------------------------------------------------------------
# اجرای تک‌نمونه
# --------------------------------------------------------------------------
_MUTEX_HANDLE = None
_SHOW_EVENT_NAME = "Local\\MicrophoneBooster_ShowEvent"
_SINGLE_INSTANCE_MUTEX = "Local\\MicrophoneBooster_SingleInstance"


def acquire_single_instance(show_existing=True):
    global _MUTEX_HANDLE
    try:
        _MUTEX_HANDLE = ctypes.windll.kernel32.CreateMutexW(None, False, _SINGLE_INSTANCE_MUTEX)
        err = ctypes.windll.kernel32.GetLastError()
        if err == 183:  # ERROR_ALREADY_EXISTS → نمونه دیگری در حال اجراست
            if show_existing:
                _signal_show_existing()
            return False
        return True
    except Exception:
        return True  # اگر قفل ممکن نشد، اجازه اجرا بده


def _signal_show_existing():
    """به نمونه اول سیگنال می‌دهد پنجره/ترهای خود را نشان دهد (و خارج می‌شود)"""
    for _ in range(20):
        ev = ctypes.windll.kernel32.OpenEventW(0x0002, False, _SHOW_EVENT_NAME)  # EVENT_MODIFY_STATE
        if ev:
            try:
                ctypes.windll.kernel32.SetEvent(ev)
            finally:
                ctypes.windll.kernel32.CloseHandle(ev)
            return
        time.sleep(0.05)


# --------------------------------------------------------------------------
# اجرای خودکار هنگام بالا آمدن ویندوز
# --------------------------------------------------------------------------
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_VALUE = APP_NAME


def startup_command():
    """دستوری که در Run ویندوز ذخیره میشود (همیشه در حالت tray اجرا شود)"""
    if getattr(sys, "frozen", False):
        return f'"{os.path.realpath(sys.executable)}" --autostart'
    script = os.path.abspath(__file__)
    return f'"{sys.executable}" "{script}" --autostart'


def startup_enabled():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, _RUN_VALUE)
        return bool(value)
    except FileNotFoundError:
        return False
    except OSError:
        log_exc("startup_enabled")
        return False


def set_startup(enabled):
    """درج/حذف کلید Run کاربر؛ در صورت موفقیت True برمیگرداند"""
    try:
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _RUN_KEY,
                                0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                winreg.SetValueEx(key, _RUN_VALUE, 0, winreg.REG_SZ, startup_command())
            else:
                try:
                    winreg.DeleteValue(key, _RUN_VALUE)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        log_exc("set_startup")
        return False


# --------------------------------------------------------------------------
# بررسی آپدیت از صفحه رسمی ریلیزها
# --------------------------------------------------------------------------
_RELEASES_PAGE = "https://github.com/N2VID/Microphone_Booster/releases"
_LATEST_RELEASE_PAGE = "https://github.com/N2VID/Microphone_Booster/releases/latest"
_RELEASES_API = "https://api.github.com/repos/N2VID/Microphone_Booster/releases/latest"
_UPDATE_ASSET_NAME = "Microphone.Booster.exe"
_UPDATE_DOWNLOAD_URL = ("https://github.com/N2VID/Microphone_Booster/releases/latest/"
                        "download/" + _UPDATE_ASSET_NAME)


def version_key(value):
    """نسخه را به تاپل عددی تبدیل میکند تا مقایسه 1.6.9 و 1.6.63 درست باشد"""
    return tuple(int(x) for x in re.findall(r"\d+", str(value).lstrip("vV"))[:4])


def latest_release_version():
    """آخرین نسخه ریلیز؛ اول API و در صورت خطا خود صفحه ریلیزها"""
    try:
        req = urllib.request.Request(
            _RELEASES_API,
            headers={"User-Agent": APP_NAME,
                     "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        tag = str(data.get("tag_name") or data.get("name") or "").strip()
        if tag:
            return tag.lstrip("vV")
    except Exception:
        log_exc("latest_release_version: api")

    req = urllib.request.Request(_RELEASES_PAGE, headers={"User-Agent": APP_NAME})
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
    match = re.search(r"/releases/tag/v?([0-9][0-9A-Za-z.\-]*)", html)
    if match:
        return match.group(1)
    raise RuntimeError("release version not found")


def update_asset_available():
    """آیا فایل Microphone.Booster.exe در آخرین ریلیز قابل دانلود است؟"""
    for method in ("HEAD", "GET"):
        try:
            headers = {"User-Agent": APP_NAME}
            if method == "GET":
                headers["Range"] = "bytes=0-0"
            req = urllib.request.Request(_UPDATE_DOWNLOAD_URL, headers=headers,
                                         method=method)
            with urllib.request.urlopen(req, timeout=10) as resp:
                if method == "GET":
                    resp.read(1)  # فقط یک بایت، نه کل فایل
                return resp.status in (200, 206)
        except Exception:
            log_exc("update_asset_available: %s" % method)
    return False


def looks_like_exe(path):
    """بررسی سریع MZ و امضای PE تا صفحه خطای HTML به‌جای فایل اجرایی ذخیره نشود"""
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
        if len(head) < 64 or head[:2] != b"MZ":
            return False
        offset = int.from_bytes(head[0x3C:0x40], "little")
        if offset <= 0 or offset + 4 > len(head):
            return False
        return head[offset:offset + 4] == b"PE\0\0"
    except Exception:
        log_exc("looks_like_exe")
        return False


def installer_script(target, pid):
    """اسکریپت PowerShell: انتظار خروج برنامه، جایگزینی EXE و اجرای نسخه جدید"""
    def q(p):
        return str(p).replace("'", "''")

    new_path = target + ".new"
    wd = os.path.dirname(target) or "."
    return (
        f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
        "while ($p) { Start-Sleep -Milliseconds 250; "
        f"$p = Get-Process -Id {pid} -ErrorAction SilentlyContinue }}; "
        f"$src = '{q(new_path)}'; $dst = '{q(target)}'; "
        "for ($i = 0; $i -lt 40; $i++) { "
        "  try { Move-Item -LiteralPath $src -Destination $dst -Force "
        "-ErrorAction Stop; break } "
        "  catch { Start-Sleep -Milliseconds 500 } }; "
        f"Start-Process -FilePath '{q(target)}' -WorkingDirectory '{q(wd)}'"
    )


def latest_release_info():
    """نسخه آخرین ریلیز و آدرس دانلود مستقیم فایل اجرایی

    خروجی: {"version": "1.7.20", "url": "..." یا None}
    """
    try:
        req = urllib.request.Request(
            _RELEASES_API,
            headers={"User-Agent": APP_NAME,
                     "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        tag = str(data.get("tag_name") or data.get("name") or "").strip()
        version = tag.lstrip("vV")
        if version:
            url = None
            for asset in data.get("assets") or []:
                if str(asset.get("name", "")).lower() == _UPDATE_ASSET_NAME.lower():
                    url = asset.get("browser_download_url") or _UPDATE_DOWNLOAD_URL
                    break
            return {"version": version, "url": url}
    except Exception:
        log_exc("latest_release_info: api")

    # اگر API در دسترس نبود: نسخه از صفحه ریلیزها و بررسی سبک وجود فایل
    version = latest_release_version()
    return {"version": version,
            "url": _UPDATE_DOWNLOAD_URL if update_asset_available() else None}


# --------------------------------------------------------------------------
# شورتکات سراسری برای روشن/خاموش کردن پخش (هوک سطح پایین ویندوز)
# --------------------------------------------------------------------------
_WH_KEYBOARD_LL = 13
_WH_MOUSE_LL = 14
_WM_KEYDOWN = 0x0100
_WM_KEYUP = 0x0101
_WM_SYSKEYDOWN = 0x0104
_WM_SYSKEYUP = 0x0105
_WM_XBUTTONDOWN = 0x020B
_WM_XBUTTONUP = 0x020C
_WM_HOTKEY_WAKE = 0x8000 + 0x51
_HOTKEY_MODIFIER_VKS = {0x10, 0x11, 0x12, 0x5B, 0x5C,
                        0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}
_VK_CONTROL = 0x11
_VK_MENU = 0x12
_VK_SHIFT = 0x10
_VK_NAMES = {
    0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause",
    0x14: "CapsLock", 0x20: "Space", 0x21: "PageUp", 0x22: "PageDown",
    0x23: "End", 0x24: "Home", 0x25: "Left", 0x26: "Up",
    0x27: "Right", 0x28: "Down", 0x2C: "PrintScreen", 0x2D: "Insert",
    0x2E: "Delete", 0x90: "NumLock", 0x91: "ScrollLock",
    0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".",
    0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]",
    0xDE: "'", 0x6A: "Num*", 0x6B: "Num+", 0x6D: "Num-",
    0x6E: "Num.", 0x6F: "Num/",
}


class _KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


class _MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("pt", wintypes.POINT), ("mouseData", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


_LRESULT = ctypes.c_ssize_t if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_long
_HOOKPROC = ctypes.WINFUNCTYPE(_LRESULT, ctypes.c_int,
                               wintypes.WPARAM, wintypes.LPARAM)


def vk_display_name(vk):
    """نام انگلیسی کلید از کد ویندوز (مستقل از زبان کیبورد)"""
    if 0x41 <= vk <= 0x5A:
        return chr(vk)
    if 0x30 <= vk <= 0x39:
        return chr(vk)
    if 0x60 <= vk <= 0x69:
        return "Num%d" % (vk - 0x60)
    if 0x70 <= vk <= 0x87:
        return "F%d" % (vk - 0x6F)
    return _VK_NAMES.get(vk, "VK%d" % vk)


def hotkey_display(name, mods):
    """نمایش ترکیب کلید مثل Ctrl+Alt+M"""
    parts = []
    if mods & 0x0002:
        parts.append("Ctrl")
    if mods & 0x0001:
        parts.append("Alt")
    if mods & 0x0004:
        parts.append("Shift")
    if mods & 0x0008:
        parts.append("Win")
    parts.append(name)
    return "+".join(parts)


def mouse_display_name(index):
    """نام انگلیسی دکمه اضافه موس (4 به بالا)"""
    return "Mouse %d" % int(index)


# --------------------------------------------------------------------------
# فیلترهای ساده (بیکواد)
# --------------------------------------------------------------------------
class BiquadHighPass:
    """فیلتر بالاگذر مرتبه دو (باترورث) برای حذف صدای بم و لرزش"""

    def __init__(self, fs, cutoff=90.0, q=0.707):
        w0 = 2.0 * math.pi * cutoff / fs
        cosw = math.cos(w0)
        alpha = math.sin(w0) / (2.0 * q)
        a0 = 1.0 + alpha
        self.b0 = (1.0 + cosw) / 2.0 / a0
        self.b1 = -(1.0 + cosw) / a0
        self.b2 = (1.0 + cosw) / 2.0 / a0
        self.a1 = -2.0 * cosw / a0
        self.a2 = (1.0 - alpha) / a0
        self.x1 = 0.0
        self.x2 = 0.0
        self.y1 = 0.0
        self.y2 = 0.0

    def process(self, samples):
        n = samples.shape[0]
        out = np.empty(n, np.float32)
        x1, x2, y1, y2 = self.x1, self.x2, self.y1, self.y2
        b0, b1, b2, a1, a2 = self.b0, self.b1, self.b2, self.a1, self.a2
        s = samples
        for i in range(n):
            x0 = s[i]
            y0 = b0 * x0 + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            out[i] = y0
            x2 = x1
            x1 = x0
            y2 = y1
            y1 = y0
        self.x1, self.x2, self.y1, self.y2 = x1, x2, y1, y2
        return out


def make_ding(fs):
    """صدای کوتاه «دینگ» برای تست بلندگو"""
    dur = 0.30
    t = np.arange(0, dur, 1.0 / fs)
    env = np.exp(-t * 10.0)
    s = (0.5 * np.sin(2 * np.pi * 880.0 * t) +
         0.18 * np.sin(2 * np.pi * 1320.0 * t) +
         0.10 * np.sin(2 * np.pi * 1760.0 * t)) * env
    return s.astype(np.float32)


# --------------------------------------------------------------------------
# هسته پردازش صدا (نویزگیر + تشخیص صدا + تقویت)
# --------------------------------------------------------------------------
class AudioEngine:
    def __init__(self, fs=48000):
        self.fs = fs
        self.hp = BiquadHighPass(fs, cutoff=90.0, q=0.707)

        self.gate_on = True
        self.vad_on = True
        self.gate_threshold = 10 ** (DEFAULT_CFG["gate_db"] / 20.0)
        self.boost_db = 0.0
        self.volume = 0.9

        self._gain_smooth = 1.0
        self._lim_gain = 1.0
        self.in_level = 0.0

        self.level = 0.0
        self.voice_active = False
        self.latency_ms = None
        self.running = False

        self.ding = None
        self.ding_pos = 0

    def set_gate_db(self, db):
        self.gate_threshold = 10 ** (db / 20.0)

    def play_ding(self):
        self.ding = make_ding(self.fs)
        self.ding_pos = 0

    def process(self, indata):
        x_raw = np.ascontiguousarray(indata[:, 0], dtype=np.float32)
        x = self.hp.process(x_raw)

        # سطح واقعی میکروفون (بعد از حذف بم، قبل از تقویت) برای نوار وضعیت
        in_peak = float(np.max(np.abs(x))) if x.size else 0.0
        attack = 0.35
        release = 0.05
        if in_peak > self.in_level:
            self.in_level += (in_peak - self.in_level) * attack
        else:
            self.in_level += (in_peak - self.in_level) * release

        boost_gain = 10 ** (self.boost_db / 20.0)
        x = x * boost_gain * float(self.volume)

        # ۲) نویزگیر (حذف نویز) + تشخیص صدا (حذف صدای اضافه هنگام سکوت)
        # آستانه با همان سطحی سنجیده میشود که نوار دسیبل نشان میدهد (in_level)
        # تا برش دقیقاً روی خط سبز اتفاق بیفتد و تحت تأثیر تقویت نباشد.
        thr = self.gate_threshold
        env = self.in_level

        target = 1.0
        if self.gate_on:
            # نویزگیر: سیگنال‌های پایین‌تر از آستانه را تضعیف می‌کند
            if env >= thr:
                target = 1.0
            else:
                ratio = 2.0
                target = (env / max(thr, 1e-9)) ** ratio
                target = min(target, 1.0)
        if self.vad_on:
            # تشخیص صدا: هنگام سکوت (زیر آستانه) صدا کاملاً حذف می‌شود
            if env >= thr:
                target = min(target, 1.0)
            else:
                target = 0.0

        if self.gate_on or self.vad_on:
            if target >= self._gain_smooth:
                target_s = self._gain_smooth + (target - self._gain_smooth) * 0.30
            else:
                target_s = self._gain_smooth + (target - self._gain_smooth) * 0.04
            ramp = np.linspace(self._gain_smooth, target_s, x.shape[0], dtype=np.float32)
            x = x * ramp
            self._gain_smooth = target_s
        else:
            self._gain_smooth = 1.0

        self.voice_active = env >= thr

        # ۳) محدودکننده برای جلوگیری از کلیپ
        peak = float(np.max(np.abs(x))) if x.size else 0.0
        lim_thr = 0.951
        tgt = (lim_thr / peak) if peak > lim_thr else 1.0
        if tgt < self._lim_gain:
            self._lim_gain += (tgt - self._lim_gain) * 0.5
        else:
            self._lim_gain += (tgt - self._lim_gain) * 0.08
        x = x * self._lim_gain

        # ۴) میکس صدای تست بلندگو (دینگ)
        if self.ding is not None:
            n = min(self.ding.size - self.ding_pos, x.size)
            if n > 0:
                x[:n] += self.ding[self.ding_pos:self.ding_pos + n]
                self.ding_pos += n
                pk2 = float(np.max(np.abs(x))) if x.size else 0.0
                if pk2 > 0.951:
                    x *= 0.951 / pk2
            if self.ding_pos >= self.ding.size:
                self.ding = None

        if x.size:
            self.level = min(1.0, float(np.max(np.abs(x))) * 1.05)
        else:
            self.level = 0.0
        return x


# --------------------------------------------------------------------------
# انتخاب دستگاه‌های صوتی (فقط دستگاه‌های فعال)
# --------------------------------------------------------------------------
def _clean_env():
    """کپی از محیط بدون متغیرهای PyInstaller (_PYI_*).

    اگر نمونهٔ جدیدِ EXE متغیر _PYI_APPLICATION_HOME_DIR را از نمونهٔ در حال
    خارج شدن به ارث ببرد، python312.dll را از همان پوشهٔ موقت _MEI... (در حال
    پاک‌شدن) بار می‌کند و خطای «Failed to load Python DLL» رخ می‌دهد. با حذف این
    متغیرها، نمونهٔ جدید پوشهٔ موقت خودش را می‌سازد.
    """
    return {k: v for k, v in os.environ.items() if not k.startswith("_PYI_")}


def active_endpoint_names():
    """نام دستگاه‌های صوتی فعال (Status=OK) از کلاس AudioEndpoint ویندوز"""
    if hasattr(active_endpoint_names, "_cache"):
        return active_endpoint_names._cache
    names = set()
    try:
        ps = ("Get-PnpDevice -Class AudioEndpoint -ErrorAction SilentlyContinue | "
              "ForEach-Object { $_.Status + \"`t\" + $_.FriendlyName }")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                           capture_output=True, text=True, timeout=40,
                           creationflags=subprocess.CREATE_NO_WINDOW,
                           env=_clean_env())
        for line in r.stdout.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and parts[0].strip().upper() == "OK":
                nm = parts[1].strip()
                if nm:
                    names.add(nm.lower())
        log("active endpoints found:", len(names))
    except Exception:
        log_exc("active_endpoint_names")
    if not names:
        log("WARNING: no active endpoints detected - falling back to unfiltered device list")
    active_endpoint_names._cache = names
    return names


def canonical_name(pname, active_names):
    """پیدا کردن نام کامل/اصلی دستگاه فعال که این نام PortAudio به آن تعلق دارد"""
    p = pname.strip().lower()
    if not p:
        return None
    if not active_names:
        return pname
    if p in active_names:
        return pname
    cands = [n for n in active_names if p.startswith(n) or n.startswith(p)]
    if not cands:
        return None
    best = max(cands, key=len)
    return best


def list_devices():
    active = active_endpoint_names()
    hostapis = sd.query_hostapis()
    wasapi_idx = next((i for i, h in enumerate(hostapis) if "wasapi" in h["name"].lower()), None)

    raw_in, raw_out = [], []
    for i, d in enumerate(sd.query_devices()):
        it = {"id": i, "name": d["name"], "hostapi": d["hostapi"]}
        if d["max_input_channels"] > 0:
            raw_in.append(it)
        if d["max_output_channels"] > 0:
            raw_out.append(it)

    def clean(items):
        best = {}
        for it in items:
            canon = canonical_name(it["name"], active)
            if canon is None:
                continue  # فقط دستگاه‌های فعال نشان داده می‌شوند
            key = canon.lower()
            if key in best:
                # ترجیح دستگاه WASAPI برای تاخیر کمتر
                if it["hostapi"] == wasapi_idx and best[key]["hostapi"] != wasapi_idx:
                    best[key] = dict(it, name=canon)
            else:
                best[key] = dict(it, name=canon)
        return list(best.values())

    inputs = clean(raw_in)
    outputs = clean(raw_out)
    log("device list filtered -> inputs:", len(inputs), "outputs:", len(outputs))
    for d in inputs:
        log("  input :", d["name"])
    for d in outputs:
        log("  output:", d["name"])
    return {
        "inputs": inputs,
        "outputs": outputs,
        "hostapis": hostapis,
    }


# --------------------------------------------------------------------------
# انتخاب پیش‌فرض دستگاه‌ها
# --------------------------------------------------------------------------
def score_dev(dev, prefer_names, wasapi_idx, default_id):
    s = 0
    if dev["hostapi"] == wasapi_idx:
        s += 3
    if dev["id"] == default_id:
        s += 2
    n = dev["name"].lower()
    for p in prefer_names:
        if p in n:
            s += 4
            break
    return s


def pick_default(devices, prefer_names, hostapis, is_input):
    wasapi_idx = None
    h_wasapi = None
    for hi, h in enumerate(hostapis):
        if "wasapi" in h["name"].lower():
            wasapi_idx = hi
            h_wasapi = h
            break
    default_id = None
    if h_wasapi is not None:
        default_id = h_wasapi["default_input_device"] if is_input else h_wasapi["default_output_device"]
    best, best_score = None, -1
    for dev in devices:
        sc = score_dev(dev, prefer_names, wasapi_idx, default_id)
        if sc > best_score:
            best_score, best = sc, dev
    return best


# --------------------------------------------------------------------------
# نرم‌افزار
# --------------------------------------------------------------------------
class SquareCheck:
    """چک‌باکس مربعی: تیک خورده = مربع پر، تیک نخورده = مربع توخالی"""

    def __init__(self, parent, text="", checked=False, on_toggle=None,
                 bg="#1e2024", fg="#e8e8ea", accent="#2563eb", outline="#6b7280"):
        self._checked = bool(checked)
        self.on_toggle = on_toggle
        self.frame = ttk.Frame(parent, style="TCard.TFrame")
        self.cv = tk.Canvas(self.frame, width=26, height=26, bg=bg,
                            highlightthickness=0, bd=0)
        self.lbl = ttk.Label(self.frame, text=text, style="Card.TLabel")
        self.cv.pack(side="left", padx=(2, 0))
        self.lbl.pack(side="left", padx=(8, 2))
        self.cv.bind("<Button-1>", self._click)
        self.lbl.bind("<Button-1>", self._click)
        self._draw()

    def _click(self, event=None):
        self._checked = not self._checked
        self._draw()
        if self.on_toggle:
            try:
                self.on_toggle()
            except Exception:
                log_exc("SquareCheck.on_toggle")

    def _draw(self):
        self.cv.delete("all")
        if self._checked:
            self.cv.create_rectangle(3, 3, 23, 23, width=0, fill="#2563eb")
            self.cv.create_line(7, 13, 11, 17, 19, 8,
                                fill="#ffffff", width=2,
                                capstyle=tk.ROUND, joinstyle=tk.ROUND)
        else:
            self.cv.create_rectangle(3, 3, 23, 23, width=2,
                                     outline="#6b7280")

    def get(self):
        return self._checked

    def set(self, value):
        self._checked = bool(value)
        self._draw()

    def config(self, **kw):
        if "text" in kw:
            self.lbl.config(text=kw.pop("text"))
        if kw:
            self.lbl.config(**kw)

    def set_rtl(self, rtl):
        self.cv.pack_forget()
        self.lbl.pack_forget()
        if rtl:
            self.cv.pack(side="right", padx=(0, 2))
            self.lbl.pack(side="right", padx=(2, 8))
        else:
            self.cv.pack(side="left", padx=(2, 0))
            self.lbl.pack(side="left", padx=(8, 2))


class ToggleSwitch:
    """سوییچ روشن/خاموش کوچک با رنگ قابل تنظیم"""

    def __init__(self, parent, text="", checked=False, on_toggle=None,
                 on_color="#2563eb", off_color="#3a3f46", outline="#4b5563",
                 knob_on="#ffffff", knob_off="#9ca3af", tick_color="#2563eb",
                 bg="#1e2024"):
        self._checked = bool(checked)
        self.on_toggle = on_toggle
        self.on_color = on_color
        self.off_color = off_color
        self.outline = outline
        self.knob_on = knob_on
        self.knob_off = knob_off
        self.tick_color = tick_color
        self.frame = ttk.Frame(parent, style="TCard.TFrame")
        self.cv = tk.Canvas(self.frame, width=44, height=24, bg=bg,
                            highlightthickness=0, bd=0)
        self.lbl = ttk.Label(self.frame, text=text, style="Card.TLabel")
        self.cv.bind("<Button-1>", self._click)
        self.lbl.bind("<Button-1>", self._click)
        self._draw()
        self.set_rtl(False)

    def _click(self, event=None):
        self._checked = not self._checked
        self._draw()
        if self.on_toggle:
            try:
                self.on_toggle()
            except Exception:
                log_exc("ToggleSwitch.on_toggle")

    def _draw(self):
        c = self.cv
        c.delete("all")
        if self._checked:
            fill, knob, kx, outline = self.on_color, self.knob_on, 34, self.outline
        else:
            fill, knob, kx, outline = self.off_color, self.knob_off, 10, self.outline
        c.create_rectangle(8, 3, 36, 21, fill=fill, outline=outline, width=1)
        c.create_oval(2, 3, 20, 21, fill=fill, outline=outline, width=1)
        c.create_oval(24, 3, 42, 21, fill=fill, outline=outline, width=1)
        c.create_oval(kx - 8, 4, kx + 8, 20, fill=knob, outline="")
        if self._checked:
            c.create_line(kx - 4, 12, kx - 1, 15, kx + 4, 8,
                          fill=self.tick_color, width=2,
                          capstyle=tk.ROUND, joinstyle=tk.ROUND)

    def get(self):
        return self._checked

    def set(self, value):
        self._checked = bool(value)
        self._draw()

    def config(self, **kw):
        if "text" in kw:
            self.lbl.config(text=kw.pop("text"))
        if kw:
            self.lbl.config(**kw)

    def set_rtl(self, rtl):
        # چیدمان منطقی: متن ابتدای خط و سوییچ انتهای خط، با پر کردن عرض
        start, end, anchor = logical_sides(rtl)
        self.cv.pack_forget()
        self.lbl.pack_forget()
        self.cv.pack(side=end, padx=(8, 0) if end == "right" else (0, 8))
        self.lbl.configure(anchor=anchor, justify="right" if rtl else "left")
        self.lbl.pack(side=start, fill="x", expand=True)


class RoundedButton(tk.Canvas):
    """دکمه با گوشه‌های خمیده؛ رفتار شبیه ttk.Button با config/invoke"""

    def __init__(self, parent, text="", command=None, height=40, radius=9,
                 bg="#3b82f6", fg="#ffffff", hover="#2563eb",
                 disabled_bg="#3b3b3f", disabled_fg="#9ca3af",
                 card="#1e2024", font=("Segoe UI", 11, "bold")):
        super().__init__(parent, width=1, height=height, bg=card,
                         highlightthickness=0, bd=0, cursor="hand2")
        self._text = text
        self._command = command
        self._radius = radius
        self._bg = bg
        self._fg = fg
        self._hover = hover
        self._disabled_bg = disabled_bg
        self._disabled_fg = disabled_fg
        self._font = font
        self._pad_x = 22
        self._state = "normal"
        self._hovering = False
        self._pressed = False
        self._font_obj = tkfont.Font(self, font=font)
        self.configure(width=max(self.text_width(), 90))
        self.bind("<Configure>", lambda e: self._draw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._draw()

    def text_width(self):
        return self._font_obj.measure(self._text) + 2 * self._pad_x

    def cget(self, key):
        if key == "text":
            return self._text
        if key == "state":
            return self._state
        return super().cget(key)

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 2)
        h = max(self.winfo_height(), 2)
        if self._state == "disabled":
            fill, fg = self._disabled_bg, self._disabled_fg
        elif self._hovering or self._pressed:
            fill, fg = self._hover, self._fg
        else:
            fill, fg = self._bg, self._fg
        r = min(self._radius, h // 2)
        self._round_rect(0, 0, w - 1, h - 1, r, fill)
        self.create_text(w / 2, h / 2, text=self._text, fill=fg,
                         font=self._font, anchor="center")

    def _round_rect(self, x1, y1, x2, y2, r, fill):
        # مستطیل + چهار گوشه بیضی = مستطیل با گوشه‌های خمیده
        r = max(0, min(r, (x2 - x1) // 2, (y2 - y1) // 2))
        self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline="")
        self.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline="")
        for cx, cy in ((x1, y1), (x2 - 2 * r, y1),
                       (x1, y2 - 2 * r), (x2 - 2 * r, y2 - 2 * r)):
            self.create_oval(cx, cy, cx + 2 * r, cy + 2 * r,
                             fill=fill, outline="")

    def _on_enter(self, event=None):
        self._hovering = True
        self._draw()

    def _on_leave(self, event=None):
        self._hovering = False
        self._pressed = False
        self._draw()

    def _on_press(self, event=None):
        if self._state == "disabled":
            return
        self._pressed = True
        self._draw()

    def _on_release(self, event=None):
        if self._state == "disabled":
            return
        was = self._pressed
        self._pressed = False
        self._draw()
        if was and event is not None and \
                0 <= event.x < self.winfo_width() and \
                0 <= event.y < self.winfo_height():
            self.invoke()

    def invoke(self):
        if self._state == "disabled" or not self._command:
            return
        try:
            self._command()
        except Exception:
            log_exc("RoundedButton.command")

    def config(self, **kw):
        if "text" in kw:
            self._text = kw.pop("text")
            self.configure(width=max(self.text_width(), 90))
        if "command" in kw:
            self._command = kw.pop("command")
        if "state" in kw:
            self._state = "disabled" if str(kw.pop("state")) == "disabled" else "normal"
            self.configure(cursor="arrow" if self._state == "disabled" else "hand2")
        if kw:
            super().config(**kw)
        self._draw()


class ToolTip:
    """نکته نمایشی (tooltip) ساده: با بردن موس روی ویجت، متن کنار موس ظاهر می‌شود"""

    def __init__(self, widget, text, root):
        self.widget = widget
        self.text = text
        self.root = root
        self._tip = None
        self._after_id = None
        widget.bind("<Enter>", self._schedule_on_enter, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def set_text(self, text):
        self.text = text

    def _schedule_on_enter(self, event=None):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
        self._after_id = self.widget.after(500, self._show)

    def _show(self):
        self._after_id = None
        try:
            if self._tip is not None:
                self._tip.destroy()
            tip = tk.Toplevel(self.root)
            tip.wm_overrideredirect(True)
            lbl = ttk.Label(tip, text=self.text, style="Tip.TLabel")
            lbl.pack()
            tip.update_idletasks()
            x = self.widget.winfo_rootx() + 10
            # کادر نکته بالای ویجت نمایش داده میشود
            y = self.widget.winfo_rooty() - tip.winfo_height() - 6
            if y < 0:  # اگر بالا جا نبود، پایین ویجت بگذار
                y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
            tip.wm_geometry(f"+{x}+{y}")
            self._tip = tip
        except Exception:
            pass

    def _hide(self, event=None):
        if self._after_id is not None:
            try:
                self.widget.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        if self._tip is not None:
            try:
                self._tip.destroy()
            except Exception:
                pass
            self._tip = None


class App:
    def __init__(self, root, autostart=False):
        self.root = root
        self.autostart = bool(autostart)
        self.cfg = load_cfg()
        self.lang = "fa" if self.cfg.get("lang", "fa") not in ("en", "fa") else self.cfg.get("lang", "fa")
        self.engine = None
        self.stream = None
        self.cb_queue = queue.Queue(maxsize=8)
        self.icon = None
        self._voice_last = None

        # شورتکات سراسری روشن/خاموش کردن پخش
        self._hotkey_name = ""
        self._hotkey_vk = 0
        self._hotkey_mods = 0
        self._hotkey_mouse = 0
        self._hotkey_capture = False
        self._hotkey_tid = 0
        self._hotkey_alive = True
        self._hotkey_thread = None
        self._hotkey_dlg = None
        self._hotkey_down = set()
        self._hotkey_down_mouse = False
        self._hotkey_procs = None

        self.devices = list_devices()
        self.wasapi_idx = next((i for i, h in enumerate(self.devices["hostapis"])
                                if "wasapi" in h["name"].lower()), None)
        log("App initialized; lang =", self.lang)

        self._static = []
        self._mirror_grid = []
        self._mirror_pack = []
        self._ready = False  # تا پایان بازیابی تنظیمات، ذخیره‌سازی اسلایدرها انجام نشود

        # وضعیت دانلود و نصب آپدیت
        self._update_dlg = None
        self._update_downloading = False
        self._update_cancel = False
        self._update_queue = queue.Queue()

        self._build_ui()
        self._setup_tray()
        self._restore_cfg()
        self.root.protocol("WM_DELETE_WINDOW", self.hide_to_tray)
        self.root.after(50, self._tick)
        self._restarting = False
        self._setup_show_event()
        if self.autostart:
            self.hide_to_tray()
        if self.cfg.get("auto_start"):
            self._start_async()
        # یک‌بار در هر اجرا بررسی آپدیت؛ اگر چیزی نبود هیچ پیامی نمایش داده نمی‌شود
        self.root.after(1500, self._startup_update_check)

    # --------------------------------------------------------------- ترجمه
    def _t(self, key, **fmt):
        pair = UI_TEXT.get(key, ("?", "?"))
        s = pair[1] if self.lang == "en" else pair[0]
        if fmt:
            try:
                s = s.format(**fmt)
            except Exception:
                pass
        return s

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        self._set_window_icon()
        root = self.root
        C_BG = "#000000"
        C_CARD = "#1e2024"
        C_TEXT = "#e8e8ea"
        C_DIM = "#9a9aa2"
        C_ACCENT = "#3b82f6"
        C_OK = "#22c55e"
        C_BAD = "#ef4444"
        C_EDGE = "#4b4f57"   # خط خاکستری دور پنجره تنظیمات
        self._col_text = C_TEXT
        self._col_ok = C_OK

        root.title("Microphone Booster")
        root.configure(bg=C_BG)

        # نوار عنوان مشکی (Windows 11 DwmSetWindowAttribute)
        self._apply_dark_titlebar()

        # استایل کلی
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", background=C_BG, foreground=C_TEXT,
                        troughcolor="#0c0c0e", fieldbackground=C_CARD,
                        bordercolor=C_CARD, font=("Segoe UI", 10))
        style.configure("TCard.TFrame", background=C_CARD)
        style.configure("TLabel", background=C_BG, foreground=C_TEXT)
        style.configure("Card.TLabel", background=C_CARD, foreground=C_TEXT)
        style.configure("Dim.TLabel", background=C_BG, foreground=C_DIM)
        style.configure("CardDim.TLabel", background=C_CARD, foreground=C_DIM)
        # عنوان اصلی هم روی همان پس‌زمینه یکدست کارت‌ها؛ بدون نوار مشکی
        style.configure("Head.TLabel", background=C_CARD, foreground=C_TEXT, font=("Segoe UI", 13, "bold"))
        style.configure("Accent.TLabel", background=C_CARD, foreground=C_ACCENT, font=("Segoe UI", 10, "bold"))
        style.configure("CardAccent.TLabel", background=C_CARD, foreground=C_ACCENT, font=("Segoe UI", 10, "bold"))
        style.configure("Ghost.TButton", background=C_CARD, foreground=C_TEXT,
                        borderwidth=0, padding=(10, 6))
        style.map("Ghost.TButton", background=[("active", "#2a2d33")])
        style.configure("Refresh.TButton", background="#2b2f36", foreground=C_TEXT,
                        borderwidth=0, padding=(10, 1), font=("Segoe UI", 13))
        style.map("Refresh.TButton",
                  background=[("active", "#353a42")],
                  foreground=[("active", C_TEXT)])
        style.configure("Tip.TLabel", background="#26292e", foreground="#e8e8ea",
                        borderwidth=1, relief="solid", bordercolor="#3a3f46",
                        padding=(7, 4))
        style.configure("TCheckbutton", background=C_CARD, foreground=C_TEXT)
        style.map("TCheckbutton", background=[("active", C_CARD)])
        style.configure("Horizontal.TScale", background=C_CARD, troughcolor="#0c0c0e")
        # نوار درصد دانلود آپدیت
        style.configure("Update.Horizontal.TProgressbar", troughcolor="#12141a",
                        background="#2563eb", bordercolor=C_CARD,
                        lightcolor="#2563eb", darkcolor="#2563eb", thickness=13)

        # کادر انتخاب دستگاه: پس‌زمینه مشکی و فونت سفید
        root.option_add("*TCombobox*Listbox.background", "#000000")
        root.option_add("*TCombobox*Listbox.foreground", "#ffffff")
        root.option_add("*TCombobox*Listbox.selectBackground", "#2563eb")
        root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        style.configure("DarkCombo.TCombobox",
                        fieldbackground=C_CARD, background=C_CARD,
                        foreground="#ffffff", arrowcolor="#ffffff", bordercolor=C_CARD)
        style.map("DarkCombo.TCombobox",
                  fieldbackground=[("readonly", C_CARD)],
                  selectbackground=[("readonly", C_CARD)],
                  selectforeground=[("readonly", "#ffffff")],
                  background=[("readonly", C_CARD)],
                  foreground=[("readonly", "#ffffff")])

        # --> سربرگ
        self.hdr = ttk.Frame(root, style="TCard.TFrame")
        self.hdr.pack(fill="x", padx=10, pady=(10, 12))
        self.hdr_title = ttk.Label(self.hdr, text=self._t("app_title"), style="Head.TLabel")
        self.hdr_lang = ttk.Button(self.hdr, style="Ghost.TButton", width=3, command=self.toggle_lang)
        self.hdr_lang.config(text=self._t("btn_lang"))
        self.btn_about = ttk.Button(self.hdr, style="Ghost.TButton", width=2, command=self._show_about)
        self.btn_about.config(text="?")
        self._static.append((self.hdr_title, "app_title"))

        # --> کارت دستگاه
        dev = ttk.Frame(root, style="TCard.TFrame")
        dev.pack(fill="x", padx=10, pady=(0, 12))
        self.dev_card = dev
        self.dev_head = ttk.Frame(dev, style="TCard.TFrame")
        self.dev_head.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.lbl_mic = ttk.Label(self.dev_head, style="CardDim.TLabel")
        self.lbl_spk = ttk.Label(dev, style="CardDim.TLabel")
        self.lbl_spk.grid(row=2, column=0, sticky="ew", padx=10, pady=(6, 2))
        self.btn_refresh = ttk.Button(self.dev_head, style="Refresh.TButton", width=2,
                                      command=self._on_refresh_devices)
        self.btn_refresh.config(text="↻")
        self.cb_in = ttk.Combobox(dev, width=38, state="readonly", style="DarkCombo.TCombobox")
        self.cb_out = ttk.Combobox(dev, width=38, state="readonly", style="DarkCombo.TCombobox")
        self.cb_in.grid(row=1, column=0, sticky="ew", padx=10)
        self.cb_out.grid(row=3, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.cb_in.bind("<<ComboboxSelected>>", self._on_dev_change)
        self.cb_out.bind("<<ComboboxSelected>>", self._on_dev_change)
        dev.columnconfigure(0, weight=1)
        self._layout_dev_head()
        self._static.append((self.lbl_mic, "mic_label"))
        self._static.append((self.lbl_spk, "speaker_label"))
        self._mirror_grid.append(self.lbl_spk)

        # --> کارت تنظیمات
        settings = ttk.Frame(root, style="TCard.TFrame")
        settings.pack(fill="x", padx=10, pady=(0, 12))
        self.settings_card = settings
        self.lbl_boost = ttk.Label(settings, style="CardDim.TLabel")
        self.lbl_gate = ttk.Label(settings, style="CardDim.TLabel")
        self.lbl_vol = ttk.Label(settings, style="CardDim.TLabel")
        self.lbl_boost.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 0))
        self.lbl_gate.grid(row=2, column=0, sticky="ew", padx=10, pady=(8, 0))
        self.lbl_vol.grid(row=4, column=0, sticky="ew", padx=10, pady=(8, 0))
        self.sc_boost = ttk.Scale(settings, from_=0, to=30, style="Horizontal.TScale",
                                  command=lambda v: self._on_boost(v))
        self.sc_gate = ttk.Scale(settings, from_=-60, to=-15, style="Horizontal.TScale",
                                 command=lambda v: self._on_gate(v))
        self.sc_vol = ttk.Scale(settings, from_=0, to=1, style="Horizontal.TScale",
                                command=lambda v: self._on_vol(v))
        self.sc_boost.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10)
        self.sc_gate.grid(row=3, column=0, columnspan=2, sticky="ew", padx=10)
        self.sc_vol.grid(row=5, column=0, columnspan=2, sticky="ew", padx=10)
        self.tip_gate = ToolTip(self.sc_gate, self._t("tip_gate"), root)
        self.chk_gate = SquareCheck(settings, on_toggle=self._on_checks)
        self.chk_vad = SquareCheck(settings, on_toggle=self._on_checks)
        self.chk_gate.frame.grid(row=6, column=0, columnspan=2, sticky="ew", padx=10, pady=(10, 0))
        self.chk_vad.frame.grid(row=7, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10))
        settings.columnconfigure(0, weight=1)
        self._static.append((self.lbl_boost, "boost"))
        self._static.append((self.lbl_gate, "gate"))
        self._static.append((self.lbl_vol, "volume"))
        self._static.append((self.chk_gate, "gate_on"))
        self._static.append((self.chk_vad, "vad_on"))
        self._mirror_grid.append(self.lbl_boost)
        self._mirror_grid.append(self.lbl_gate)
        self._mirror_grid.append(self.lbl_vol)

        # --> نشانگر سطح صدا
        meter_card = ttk.Frame(root, style="TCard.TFrame")
        meter_card.pack(fill="x", padx=10, pady=(0, 12))
        self.meter_card = meter_card
        self.lbl_meter = ttk.Label(meter_card, style="CardDim.TLabel")
        self.lbl_meter.pack(fill="x", padx=10, pady=(10, 0))
        self.meter_cv = tk.Canvas(meter_card, height=18, bg="#0c0c0e", highlightthickness=0)
        self.meter_cv.pack(fill="x", padx=10)
        self.meter_rect = self.meter_cv.create_rectangle(0, 0, 0, 18, fill="#22c55e", outline="")
        # خط سبز نازک آستانه نویزگیر روی نوار دسیبل (جای آن بر اساس gate_db محاسبه می‌شود)
        self.meter_gate = self.meter_cv.create_line(0, 1, 0, 17, fill="#4ade80", width=2)
        self.lbl_voice = ttk.Label(meter_card, style="CardDim.TLabel")
        self.lbl_voice.pack(fill="x", padx=10, pady=(4, 10))
        self._static.append((self.lbl_meter, "meter_label"))
        self._mirror_pack.append(self.lbl_meter)
        self._mirror_pack.append(self.lbl_voice)

        # --> دکمه‌ها
        btns = ttk.Frame(root, style="TCard.TFrame")
        btns.pack(fill="x", padx=10, pady=(0, 12))
        self.btns_card = btns
        self.play_row = ttk.Frame(btns, style="TCard.TFrame")
        self.play_row.grid(row=0, column=0, columnspan=2, sticky="ew",
                           padx=10, pady=(10, 6))
        self.btn_toggle = RoundedButton(
            self.play_row, text=self._t("btn_toggle_start"),
            command=self.toggle_run, height=44, radius=10,
            font=("Segoe UI", 12, "bold"))
        self.btn_settings = RoundedButton(
            self.play_row, text="⚙", command=self._toggle_settings,
            height=44, radius=10, bg="#1e40af", hover="#2563eb",
            font=("Segoe UI", 18))
        self.btn_settings.configure(width=44)
        self.btn_tray = ttk.Button(btns, style="Ghost.TButton", command=self.hide_to_tray)
        self.btn_quit = ttk.Button(btns, style="Ghost.TButton", command=self.quit_app)
        self.btn_test = ttk.Button(btns, style="Ghost.TButton", command=self.test_sound)
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)
        self._btn_layout()

        # لایه نیمه‌شفاف تیره روی پنجره اصلی تا هنگام باز بودن تنظیمات، آن بخش بیشتر به چشم بیاید
        self.dim_overlay = tk.Toplevel(root)
        self.dim_overlay.withdraw()
        self.dim_overlay.overrideredirect(True)
        self.dim_overlay.transient(root)
        self.dim_overlay.configure(bg="#000000")
        try:
            self.dim_overlay.attributes("-alpha", 0.55)
        except Exception:
            log_exc("dim overlay alpha")
        # کلیک روی ناحیه تاریک (بیرون کارت) تنظیمات را می‌بندد
        self.dim_overlay.bind("<ButtonRelease-1>", lambda e: self._close_settings())

        # پنجره تنظیمات جداگانه؛ با دکمه چرخ‌دنده باز/بسته می‌شود
        self.settings_win = tk.Toplevel(root)
        self.settings_win.withdraw()
        self.settings_win.title(self._t("settings"))
        self.settings_win.configure(bg=C_EDGE)
        self.settings_win.resizable(False, False)
        self.settings_win.transient(root)
        self.settings_win.protocol("WM_DELETE_WINDOW", self._close_settings)
        self.settings_win.bind("<Escape>", self._esc_settings)
        settings_box = ttk.Frame(self.settings_win, style="TCard.TFrame")
        settings_box.pack(fill="both", expand=True, padx=1, pady=1)
        self.options_card = settings_box
        self.settings_box = settings_box
        self.lbl_settings = ttk.Label(settings_box, text=self._t("settings"), style="Card.TLabel")
        self.lbl_settings.pack(fill="x", padx=10, pady=(10, 4))
        self.sw_run_startup = ToggleSwitch(
            settings_box, text=self._t("run_at_startup"),
            on_toggle=self._on_run_startup,
            on_color="#2563eb", tick_color="#2563eb")
        self.sw_run_startup.frame.pack(fill="x", padx=10, pady=(4, 6))
        self.sw_auto_start = ToggleSwitch(
            settings_box, text=self._t("auto_start"),
            on_toggle=self._on_auto_start,
            on_color="#2563eb", tick_color="#2563eb")
        self.sw_auto_start.frame.pack(fill="x", padx=10, pady=(0, 10))
        self.hotkey_row = ttk.Frame(settings_box, style="TCard.TFrame")
        self.hotkey_row.pack(fill="x", padx=10, pady=(0, 10))
        self.lbl_hotkey = ttk.Label(self.hotkey_row, text=self._t("hotkey_label"),
                                    style="Card.TLabel")
        self.btn_hotkey = RoundedButton(
            self.hotkey_row, text=self._hotkey_name or self._t("hotkey_unset"),
            command=self._open_hotkey_dialog, height=30, radius=8,
            font=("Segoe UI", 9, "bold"))
        self._hotkey_row_layout()
        self._set_window_icon(self.settings_win)
        self._apply_dark_titlebar(self.settings_win)
        self._switches = (self.sw_run_startup, self.sw_auto_start)
        self._static.append((self.btn_toggle, "btn_toggle_start"))
        self._static.append((self.btn_tray, "btn_tray"))
        self._static.append((self.btn_quit, "btn_quit"))
        self._static.append((self.btn_test, "btn_test"))
        self._static.append((self.lbl_settings, "settings"))
        self._static.append((self.sw_run_startup, "run_at_startup"))
        self._static.append((self.sw_auto_start, "auto_start"))
        self._static.append((self.lbl_hotkey, "hotkey_label"))
        self._mirror_pack.append(self.lbl_settings)

        # فهرست دستگاه‌ها
        self.cb_in["values"] = [d["name"] for d in self.devices["inputs"]]
        self.cb_out["values"] = [d["name"] for d in self.devices["outputs"]]

        # نکته نمایشی (tooltip) برای دکمه‌ها
        self.tip_about = ToolTip(self.btn_about, self._t("tip_about"), root)
        self.tip_lang = ToolTip(self.hdr_lang,
                                "تغییر زبان" if self.lang == "en" else "Change Language", root)
        self.tip_refresh = ToolTip(self.btn_refresh, self._t("tip_refresh"), root)
        self.tip_settings = ToolTip(self.btn_settings, self._t("tip_settings"), root)
        self.tip_hotkey = ToolTip(self.lbl_hotkey, self._t("tip_hotkey"), root)

        root.bind("<Escape>", lambda e: self.hide_to_tray())
        root.update_idletasks()
        self._autosize()

    def _btn_layout(self):
        rtl = self.lang == "fa"
        if rtl:
            self.play_row.columnconfigure(0, weight=0)
            self.play_row.columnconfigure(1, weight=1)
            self.btn_settings.grid(row=0, column=0, padx=(0, 6))
            self.btn_toggle.grid(row=0, column=1, sticky="ew")
            self.btn_tray.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=(0, 6))
            self.btn_quit.grid(row=1, column=1, sticky="ew", padx=(5, 10), pady=(0, 6))
        else:
            self.play_row.columnconfigure(0, weight=1)
            self.play_row.columnconfigure(1, weight=0)
            self.btn_toggle.grid(row=0, column=0, sticky="ew")
            self.btn_settings.grid(row=0, column=1, padx=(6, 0))
            self.btn_quit.grid(row=1, column=0, sticky="ew", padx=(10, 5), pady=(0, 6))
            self.btn_tray.grid(row=1, column=1, sticky="ew", padx=(5, 10), pady=(0, 6))
        self.btn_test.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(0, 10))

    def _header_layout(self):
        rtl = self.lang == "fa"
        for w in (self.hdr_title, self.hdr_lang, self.btn_about):
            w.pack_forget()
        if rtl:
            # فارسی: عنوان راست، دکمه راهنما/زبان چپ (آینه انگلیسی)
            self.btn_about.pack(side="left", padx=(10, 6), pady=(10, 2))
            self.hdr_lang.pack(side="left", padx=(0, 6), pady=(10, 2))
            self.hdr_title.pack(side="right", padx=(0, 6), pady=(10, 2))
        else:
            self.hdr_title.pack(side="left", padx=(12, 0), pady=(10, 2))
            self.btn_about.pack(side="right", padx=(0, 6), pady=(10, 2))
            self.hdr_lang.pack(side="right", padx=(0, 12), pady=(10, 2))

    def _apply_rtl(self):
        rtl = self.lang == "fa"
        anchor = "e" if rtl else "w"
        just = "right" if rtl else "left"
        for w in self._mirror_grid:
            w.configure(anchor=anchor, justify=just)
            w.grid(sticky="ew")
        for w in self._mirror_pack:
            w.configure(anchor=anchor, justify=just)
            w.pack(fill="x")
        self.chk_gate.set_rtl(rtl)
        self.chk_vad.set_rtl(rtl)
        for sw in self._switches:
            sw.set_rtl(rtl)
        self._hotkey_row_layout()
        self._layout_dev_head()

    def _layout_dev_head(self):
        # فارسی: دکمه رفرش بالا-چپ | انگلیسی: بالا-راست
        rtl = self.lang == "fa"
        for w in (self.lbl_mic, self.btn_refresh):
            w.pack_forget()
        self.lbl_mic.configure(anchor="e" if rtl else "w", justify="right" if rtl else "left")
        if rtl:
            self.btn_refresh.pack(side="left", padx=(10, 0), pady=(5, 0))
            self.lbl_mic.pack(side="left", fill="x", expand=True, padx=(4, 10), pady=(10, 2))
        else:
            self.lbl_mic.pack(side="left", fill="x", expand=True, padx=(10, 4), pady=(10, 2))
            self.btn_refresh.pack(side="right", padx=(0, 10), pady=(5, 0))

    def _refresh_dynamic(self):
        db = float(self.cfg.get("boost_db", 0))
        gd = float(self.cfg.get("gate_db", -45))
        vol = float(self.cfg.get("volume", 0.9))
        if self.lang == "fa":
            t_boost = f"تقویت صدا: {db:.0f} دسیبل"
            t_gate = f"آستانه نویزگیر: {gd:.0f} دسیبل"
            t_vol = f"حجم خروجی: {vol * 100:.0f}٪"
        else:
            t_boost = f"Voice Boost: {db:.0f} dB"
            t_gate = f"Noise Gate Threshold: {gd:.0f} dB"
            t_vol = f"Output Volume: {vol * 100:.0f}%"
        self.lbl_boost.config(text=t_boost)
        self.lbl_gate.config(text=t_gate)
        self.lbl_vol.config(text=t_vol)
        self._refresh_hotkey_button()

    def _refresh_status(self):
        # بدون لیبل وضعیت؛ فقط رنگ نام نرم‌افزار نشان‌دهنده روشن/خاموش بودن است
        running = bool(self.engine and self.engine.running)
        try:
            self.hdr_title.config(foreground=self._col_ok if running else self._col_text)
        except Exception:
            pass

    def _refresh_ui(self):
        self.root.title("Microphone Booster")
        for w, key in self._static:
            try:
                w.config(text=self._t(key))
            except Exception:
                pass
        self.hdr_lang.config(text=self._t("btn_lang"))
        self.tip_about.set_text(self._t("tip_about"))
        self.tip_gate.set_text(self._t("tip_gate"))
        # نکته دکمه زبان همیشه به زبانی است که فعلاً فعال نیست (زبان مقصد)
        self.tip_lang.set_text("تغییر زبان" if self.lang == "en" else "Change Language")
        self.tip_refresh.set_text(self._t("tip_refresh"))
        self.tip_settings.set_text(self._t("tip_settings"))
        self.tip_hotkey.set_text(self._t("tip_hotkey"))
        try:
            self.settings_win.title(self._t("settings"))
        except Exception:
            pass
        self.btn_toggle.config(
            text=self._t("btn_toggle_stop") if (self.engine and self.engine.running)
            else self._t("btn_toggle_start"))
        self._header_layout()
        self._btn_layout()
        self._apply_rtl()
        self._refresh_dynamic()
        self._refresh_status()
        self._autosize()

    def toggle_lang(self):
        self.lang = "en" if self.lang == "fa" else "fa"
        self.cfg["lang"] = self.lang
        save_cfg(self.cfg)
        self._refresh_ui()
        self._voice_last = None
        try:
            self.icon.menu = self._tray_menu()
            self.icon.update_menu()
        except Exception:
            pass

    def _restore_cfg(self):
        c = self.cfg
        in_names = [d["name"] for d in self.devices["inputs"]]
        out_names = [d["name"] for d in self.devices["outputs"]]
        if c["input"] in in_names:
            self.cb_in.set(c["input"])
        else:
            p = pick_default(self.devices["inputs"], ["microphone"],
                             self.devices["hostapis"], True)
            if p:
                self.cb_in.set(p["name"])
        if c["output"] in out_names:
            self.cb_out.set(c["output"])
        else:
            p = pick_default(self.devices["outputs"], ["headphones", "speakers", "speaker"],
                             self.devices["hostapis"], False)
            if p:
                self.cb_out.set(p["name"])

        self.sc_boost.set(c["boost_db"])
        self.sc_gate.set(c["gate_db"])
        self.sc_vol.set(c["volume"])
        self.chk_gate.set(bool(c.get("gate_on", False)))
        self.chk_vad.set(bool(c.get("vad_on", False)))
        startup_on = startup_enabled()
        self.cfg["run_at_startup"] = startup_on
        self.sw_run_startup.set(startup_on)
        self.sw_auto_start.set(bool(c.get("auto_start", False)))
        # شورتکات ذخیره‌شده
        self._hotkey_name = str(c.get("hotkey", "") or "")
        try:
            self._hotkey_vk = int(c.get("hotkey_vk", 0) or 0)
            self._hotkey_mods = int(c.get("hotkey_mods", 0) or 0) & 0x7
            self._hotkey_mouse = int(c.get("hotkey_mouse", 0) or 0)
        except Exception:
            self._hotkey_vk = 0
            self._hotkey_mods = 0
            self._hotkey_mouse = 0
        if self._hotkey_mouse not in (4, 5):
            self._hotkey_mouse = 0
        if self._hotkey_mouse:
            # نام نمایشی دکمه موس از شماره آن ساخته می‌شود
            self._hotkey_name = mouse_display_name(self._hotkey_mouse)
            self._hotkey_vk = 0
            self._hotkey_mods = 0
        elif not self._hotkey_name or self._hotkey_vk <= 0:
            self._hotkey_name, self._hotkey_vk, self._hotkey_mods = "", 0, 0
        if startup_on:
            set_startup(True)  # مسیر EXE جابهجا شده را دوباره مینویسیم
        self._refresh_dynamic()
        self._refresh_ui()
        self._ready = True  # بازیابی تمام شد؛ از این به بعد اسلایدرها ذخیره می‌کنند
        self._start_hotkey_listener()

        # کش کردن مسیر اجرایی فعلی برای راه‌اندازی مجدد هنگام بروزرسانی
        if getattr(sys, "frozen", False):
            try:
                if not self.cfg.get("exe_path"):
                    self.cfg["exe_path"] = os.path.realpath(sys.executable)
                    save_cfg(self.cfg)
            except Exception:
                pass

    # ------------------------------------------------------ تغییر دستگاه‌ها
    def _on_dev_change(self, event=None):
        # وقتی ورودی/خروجی تغییر کرد: ذخیره کن و اگر پخش در حال اجراست دوباره راه‌اندازی شو
        if not self._ready:
            return
        self.cfg["input"] = self.cb_in.get()
        self.cfg["output"] = self.cb_out.get()
        self._save()
        changed = True
        self._request_restart(changed)

    def _on_refresh_devices(self):
        # بروزرسانی لیست دستگاه‌ها: برنامه کامل بسته شده و دوباره از اول اجرا می‌شود
        frozen = getattr(sys, "frozen", False)
        script = os.path.abspath(__file__)
        try:
            if frozen:
                # مسیر اجرایی فعلی در کش (config) ذخیره می‌شود تا نمونه جدید دقیقاً از همان
                # مسیر بالا بیاید و خطای بارگذاری python312.dll از پوشه موقت رخ ندهد
                saved = self.cfg.get("exe_path") or ""
                exe = os.path.realpath(saved) if os.path.isfile(saved) \
                    else os.path.realpath(sys.executable)
                self.cfg["exe_path"] = exe
                self._save()
            else:
                self._save()
                exe = os.path.realpath(sys.executable)
        except Exception:
            exe = os.path.realpath(sys.executable)
            log_exc("_on_refresh_devices: save")
        try:
            wd = os.path.dirname(exe) or "."
            if frozen:
                # ریاستارت ترتیبی: صبر کن نمونهٔ قبلی کاملاً خارج شد (و پوشهٔ موقت _MEI آن
                # حذف شد) تا نمونهٔ جدید extract کند؛ این کار خطای مقطعی «python312.dll
                # یافت نشد» در هم‌پوشانی بالا آمدن/بسته‌شدن نمونه‌های onefile را حذف می‌کند.
                ps = ("$p = Get-Process -Name 'Microphone Booster' -ErrorAction SilentlyContinue; "
                      "while ($p) { Start-Sleep -Milliseconds 250; "
                      "$p = Get-Process -Name 'Microphone Booster' -ErrorAction SilentlyContinue }; "
                      f"Start-Process -FilePath '{exe}' -WorkingDirectory '{wd}'")
            else:
                ps = (f"Start-Sleep -Seconds 2; "
                      f"Start-Process -FilePath '{exe}' -WorkingDirectory '{wd}' "
                      f"-ArgumentList '{script}'")
            subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                             creationflags=subprocess.CREATE_NO_WINDOW, env=_clean_env())
        except Exception:
            log_exc("_on_refresh_devices: restart")
        self.quit_app()

    def _request_restart(self, changed):
        # اگر تغییری واقعی شد و پخش فعال بود، یک بار stop/start بزن تا اعمال شود
        if not changed or self._restarting:
            return
        if not (self.engine and getattr(self.engine, "running", False)):
            return
        self._restarting = True
        threading.Thread(target=self._restart_worker, daemon=True).start()

    def _restart_worker(self):
        try:
            s = self.stream
            self.stream = None
            if self.engine:
                self.engine.running = False
            if s is not None:
                try:
                    s.stop()
                    s.close()
                except Exception:
                    pass
            self._start_async()
        finally:
            self._restarting = False

    # ------------------------------------------------------------------ لغزنده‌ها
    def _on_boost(self, v):
        self.cfg["boost_db"] = float(v)
        if self.engine:
            self.engine.boost_db = float(v)
        self._refresh_dynamic()
        if self._ready:
            self._save()

    def _on_gate(self, v):
        self.cfg["gate_db"] = float(v)
        if self.engine:
            self.engine.set_gate_db(float(v))
        self._refresh_dynamic()
        if self._ready:
            self._save()

    def _on_checks(self):
        """اعمال فوری وضعیت چکباکسها (حتی هنگام اجرا)"""
        self.cfg["gate_on"] = self.chk_gate.get()
        self.cfg["vad_on"] = self.chk_vad.get()
        if self.engine:
            self.engine.gate_on = self.chk_gate.get()
            self.engine.vad_on = self.chk_vad.get()
        self._save()

    def _toggle_settings(self):
        # پنجره تنظیمات را روی موقعیت فعلی برنامه باز/بسته می‌کند
        try:
            if self.settings_win.winfo_ismapped():
                self._close_settings()
                return
            self.root.update_idletasks()
            self.settings_win.update_idletasks()
            rw = self.root.winfo_width()
            if rw <= 1:
                rw = self.root.winfo_reqwidth()
            w = max(rw, self.settings_win.winfo_reqwidth())
            h = self.settings_win.winfo_reqheight()
            self.settings_win.geometry(
                "%dx%d+%d+%d" % (w, h, self.root.winfo_x(), self.root.winfo_y()))
            self._apply_dark_titlebar(self.settings_win)
            self._place_dim_overlay()
            self.dim_overlay.deiconify()
            self._bind_overlay_owner()
            self.dim_overlay.lift()
            self.settings_win.deiconify()
            self.settings_win.lift()
        except Exception:
            log_exc("_toggle_settings")

    def _close_settings(self):
        # بستن تنظیمات فقط پنجره را پنهان می‌کند و لایه تاریک را هم برمی‌دارد
        try:
            self.dim_overlay.withdraw()
        except Exception:
            pass
        try:
            self.settings_win.withdraw()
        except Exception:
            pass

    def _esc_settings(self, event=None):
        # Esc داخل پنجره تنظیمات فقط همان پنجره را می‌بندد و به میان‌بر مخفی‌کردن برنامه نمی‌رسد
        self._close_settings()
        return "break"

    def _bind_overlay_owner(self):
        # لایه بی‌قاب، مالک پنجره اصلی می‌شود تا همیشه روی آن بماند
        try:
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int,
                                                 ctypes.c_void_p]
            user32.SetWindowLongPtrW.restype = ctypes.c_void_p
            root_h = user32.GetParent(int(self.root.winfo_id()))
            ov_h = user32.GetParent(int(self.dim_overlay.winfo_id()))
            user32.SetWindowLongPtrW(ov_h, -8, ctypes.c_void_p(root_h))  # GWLP_HWNDPARENT
        except Exception:
            log_exc("_bind_overlay_owner")

    def _main_rect(self):
        # مستطیل کامل پنجره اصلی (شامل نوار عنوان) برای پوشش لایه تاریک
        try:
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            hwnd = user32.GetParent(int(self.root.winfo_id()))
            r = wintypes.RECT()
            if hwnd and user32.GetWindowRect(hwnd, ctypes.byref(r)):
                return (r.left, r.top, r.right - r.left, r.bottom - r.top)
        except Exception:
            log_exc("_main_rect")
        return (self.root.winfo_x(), self.root.winfo_y(),
                self.root.winfo_width(), self.root.winfo_height())

    def _place_dim_overlay(self):
        try:
            x, y, w, h = self._main_rect()
            self._dim_rect = (x, y, w, h)
            self.dim_overlay.geometry("%dx%d+%d+%d" % (max(1, w), max(1, h), x, y))
        except Exception:
            log_exc("_place_dim_overlay")

    def _sync_dim_overlay(self):
        # لایه تاریک همیشه دقیقاً روی پنجره اصلی بماند (جابه‌جایی/تغییر اندازه)
        try:
            if not self.dim_overlay.winfo_ismapped():
                return
            r = self._main_rect()
            if r != getattr(self, "_dim_rect", None):
                self._place_dim_overlay()
        except Exception:
            log_exc("_sync_dim_overlay")

    def _on_run_startup(self):
        enabled = self.sw_run_startup.get()
        if not set_startup(enabled):
            self.sw_run_startup.set(not enabled)
            messagebox.showerror(self._t("err_title"), self._t("err_startup"),
                                 parent=self.root)
            return
        self.cfg["run_at_startup"] = enabled
        self._save()

    def _on_auto_start(self):
        self.cfg["auto_start"] = self.sw_auto_start.get()
        self._save()

    # ------------------------------------------------------- شورتکات سراسری
    def _hotkey_row_layout(self):
        # چیدمان منطقی: متن ابتدای خط و دکمه انتهای خط، با پر کردن عرض
        start, end, anchor = logical_sides(self.lang == "fa")
        for w in (self.lbl_hotkey, self.btn_hotkey):
            w.pack_forget()
        self.lbl_hotkey.configure(anchor=anchor,
                                  justify="right" if self.lang == "fa" else "left")
        self.btn_hotkey.pack(side=end,
                             padx=(8, 0) if end == "right" else (0, 8))
        self.lbl_hotkey.pack(side=start, fill="x", expand=True)

    def _refresh_hotkey_button(self):
        label = (hotkey_display(self._hotkey_name, self._hotkey_mods)
                 if self._hotkey_name else self._t("hotkey_unset"))
        try:
            self.btn_hotkey.config(text=label)
            self.btn_hotkey.configure(width=max(self.btn_hotkey.text_width(), 90))
        except Exception:
            log_exc("_refresh_hotkey_button")

    def _open_hotkey_dialog(self):
        dlg = self._hotkey_dlg
        if dlg is not None:
            try:
                if dlg.winfo_exists():
                    dlg.lift()
                    dlg.focus_force()
                    return
            except Exception:
                pass
        card = "#1e2024"
        dlg = tk.Toplevel(self.root)
        dlg.title(self._t("hotkey_label"))
        dlg.configure(bg=card)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.protocol("WM_DELETE_WINDOW",
                     lambda: self._close_hotkey_dialog(dlg))
        tk.Label(dlg, text=self._t("hotkey_prompt"), bg=card, fg="#e5e7eb",
                 font=("Segoe UI", 12, "bold"),
                 wraplength=360).pack(padx=28, pady=(18, 6))
        tk.Label(dlg, text=self._t("hotkey_cancel"), bg=card, fg="#9ca3af",
                 font=("Segoe UI", 9)).pack(padx=28, pady=(0, 16))
        self._hotkey_dlg = dlg
        self._hotkey_capture = True
        self._hotkey_wake()
        dlg.bind("<KeyPress>", lambda e: self._capture_hotkey(e, dlg))
        # فوکوس با کلیک روی پنجره حفظ میشود تا کلیدها ثبت شوند
        dlg.bind("<Button-1>", lambda e: dlg.focus_force())

        def _focus_dialog():
            try:
                dlg.lift()
                dlg.focus_force()
            except Exception:
                pass

        try:
            dlg.focus_force()
            dlg.after(60, _focus_dialog)
        except Exception:
            pass

    def _capture_hotkey(self, event, dlg):
        if event.keysym == "Escape":
            self._close_hotkey_dialog(dlg)
            return "break"
        try:
            vk = int(event.keycode)
        except Exception:
            vk = 0
        # دکمههای مودیفایر (Ctrl/Shift/Alt/Win) بهتنهایی قابل ثبت نیستند
        if vk <= 0 or vk in _HOTKEY_MODIFIER_VKS:
            return "break"
        # مودیفایرهای نگه‌داشته‌شده را مستقیم از ویندوز می‌خوانیم
        mods = 0
        try:
            user32 = ctypes.windll.user32
            if user32.GetAsyncKeyState(_VK_CONTROL) & 0x8000:
                mods |= 0x0002  # Ctrl
            if user32.GetAsyncKeyState(_VK_MENU) & 0x8000:
                mods |= 0x0001  # Alt
            if user32.GetAsyncKeyState(_VK_SHIFT) & 0x8000:
                mods |= 0x0004  # Shift
        except Exception:
            log_exc("_capture_hotkey: modifiers")
        name = vk_display_name(vk)
        self._close_hotkey_dialog(dlg)
        self._apply_hotkey(name, vk, mods)
        return "break"

    def _close_hotkey_dialog(self, dlg):
        try:
            dlg.destroy()
        except Exception:
            log_exc("_close_hotkey_dialog")
        self._hotkey_dlg = None
        self._hotkey_capture = False
        self._hotkey_wake()

    def _apply_hotkey(self, name, vk, mods, mouse=0):
        # همان کلید/دکمه قبلی دوباره انتخاب شود = حذف شورتکات
        if name and (name == self._hotkey_name
                     and int(vk) == self._hotkey_vk
                     and int(mods) == self._hotkey_mods
                     and int(mouse) == self._hotkey_mouse):
            self._clear_hotkey()
            return
        # ثبت کلید جدید و به‌روزرسانی شنونده سراسری
        self._hotkey_name = name
        self._hotkey_vk = int(vk)
        self._hotkey_mods = int(mods)
        self._hotkey_mouse = int(mouse)
        self._hotkey_down.clear()
        self._hotkey_down_mouse = False
        self.cfg["hotkey"] = name
        self.cfg["hotkey_vk"] = int(vk)
        self.cfg["hotkey_mods"] = int(mods)
        self.cfg["hotkey_mouse"] = int(mouse)
        self._refresh_hotkey_button()
        try:
            save_cfg(self.cfg)
        except Exception:
            log_exc("_apply_hotkey: save")
        self._hotkey_wake()

    def _clear_hotkey(self):
        self._hotkey_name = ""
        self._hotkey_vk = 0
        self._hotkey_mods = 0
        self._hotkey_mouse = 0
        self._hotkey_down.clear()
        self._hotkey_down_mouse = False
        self.cfg["hotkey"] = ""
        self.cfg["hotkey_vk"] = 0
        self.cfg["hotkey_mods"] = 0
        self.cfg["hotkey_mouse"] = 0
        self._refresh_hotkey_button()
        try:
            save_cfg(self.cfg)
        except Exception:
            log_exc("_clear_hotkey: save")
        self._hotkey_wake()

    def _start_hotkey_listener(self):
        if self._hotkey_thread is not None and self._hotkey_thread.is_alive():
            return
        self._hotkey_alive = True
        self._hotkey_thread = threading.Thread(target=self._hotkey_loop, daemon=True)
        self._hotkey_thread.start()

    def _hotkey_wake(self):
        # بیدار کردن ترد شنونده تا وضعیت هوک‌ها را دوباره بررسی کند
        tid = int(self._hotkey_tid or 0)
        if not tid:
            return
        try:
            pm = ctypes.windll.user32.PostThreadMessageW
            pm.argtypes = [wintypes.DWORD, wintypes.UINT,
                           wintypes.WPARAM, wintypes.LPARAM]
            pm.restype = wintypes.BOOL
            pm(tid, _WM_HOTKEY_WAKE, 0, 0)
        except Exception:
            log_exc("_hotkey_wake")

    def _hotkey_loop(self):
        # هوک سطح پایین باید در همین ترد نصب شود و حلقه پیام همین ترد اجرا شود
        u = ctypes.windll.user32
        k = ctypes.windll.kernel32
        u.SetWindowsHookExW.restype = ctypes.c_void_p
        u.SetWindowsHookExW.argtypes = [ctypes.c_int, ctypes.c_void_p,
                                        ctypes.c_void_p, wintypes.DWORD]
        u.CallNextHookEx.restype = _LRESULT
        u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int,
                                     wintypes.WPARAM, wintypes.LPARAM]
        u.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
        u.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG),
                                  ctypes.c_void_p, wintypes.UINT, wintypes.UINT]
        u.GetAsyncKeyState.restype = ctypes.c_short
        k.GetCurrentThreadId.restype = wintypes.DWORD
        self._u32 = u
        self._hotkey_procs = (_HOOKPROC(self._on_keyboard_hook),
                              _HOOKPROC(self._on_mouse_hook))
        kb_proc, ms_proc = self._hotkey_procs
        msg = wintypes.MSG()
        # ساخت صف پیام ترد پیش از هر PostThreadMessage
        u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)
        self._hotkey_tid = int(k.GetCurrentThreadId())
        kb_hook = None
        ms_hook = None
        try:
            while self._hotkey_alive:
                need_kb = bool(self._hotkey_vk)
                need_ms = bool(self._hotkey_mouse or self._hotkey_capture)
                if need_kb != bool(kb_hook):
                    if kb_hook:
                        u.UnhookWindowsHookEx(kb_hook)
                        kb_hook = None
                    if need_kb:
                        kb_hook = u.SetWindowsHookExW(
                            _WH_KEYBOARD_LL, kb_proc, None, 0)
                        if not kb_hook:
                            log("keyboard hook install failed")
                if need_ms != bool(ms_hook):
                    if ms_hook:
                        u.UnhookWindowsHookEx(ms_hook)
                        ms_hook = None
                    if need_ms:
                        ms_hook = u.SetWindowsHookExW(
                            _WH_MOUSE_LL, ms_proc, None, 0)
                        if not ms_hook:
                            log("mouse hook install failed")
                # منتظر پیام می‌مانیم؛ هوک‌ها هنگام همین انتظار صدا زده می‌شوند
                if u.GetMessageW(ctypes.byref(msg), None, 0, 0) <= 0:
                    break
        except Exception:
            log_exc("_hotkey_loop")
        finally:
            for h in (kb_hook, ms_hook):
                if h:
                    try:
                        u.UnhookWindowsHookEx(h)
                    except Exception:
                        pass
            self._hotkey_tid = 0

    def _hook_next(self, nCode, wParam, lParam):
        try:
            return self._u32.CallNextHookEx(None, nCode, wParam, lParam)
        except Exception:
            return 0

    def _hotkey_mods_now(self, alt_down=False):
        u = self._u32
        mods = 0
        try:
            if u.GetAsyncKeyState(_VK_CONTROL) & 0x8000:
                mods |= 0x0002
            if alt_down or (u.GetAsyncKeyState(_VK_MENU) & 0x8000):
                mods |= 0x0001
            if u.GetAsyncKeyState(_VK_SHIFT) & 0x8000:
                mods |= 0x0004
        except Exception:
            pass
        return mods

    def _on_keyboard_hook(self, nCode, wParam, lParam):
        try:
            if nCode < 0:
                return self._hook_next(nCode, wParam, lParam)
            # هنگام ثبت کلید، خود Tk کلید را می‌گیرد
            if self._hotkey_capture or not self._hotkey_vk:
                return self._hook_next(nCode, wParam, lParam)
            kb = ctypes.cast(ctypes.c_void_p(lParam),
                             ctypes.POINTER(_KBDLLHOOKSTRUCT)).contents
            vk = int(kb.vkCode)
            if vk != self._hotkey_vk:
                return self._hook_next(nCode, wParam, lParam)
            if wParam in (_WM_KEYUP, _WM_SYSKEYUP):
                was = vk in self._hotkey_down
                self._hotkey_down.discard(vk)
                if was:
                    return 1
                return self._hook_next(nCode, wParam, lParam)
            if wParam not in (_WM_KEYDOWN, _WM_SYSKEYDOWN):
                return self._hook_next(nCode, wParam, lParam)
            if vk in self._hotkey_down:
                return 1  # تکرار خودکار کلید
            if self._hotkey_mods_now(bool(kb.flags & 0x20)) == self._hotkey_mods:
                self._hotkey_down.add(vk)
                self._hotkey_result("hotkey_toggle", 0)
                return 1
        except Exception:
            log_exc("_on_keyboard_hook")
        return self._hook_next(nCode, wParam, lParam)

    def _on_mouse_hook(self, nCode, wParam, lParam):
        try:
            if nCode < 0 or wParam not in (_WM_XBUTTONDOWN, _WM_XBUTTONUP):
                return self._hook_next(nCode, wParam, lParam)
            ms = ctypes.cast(ctypes.c_void_p(lParam),
                             ctypes.POINTER(_MSLLHOOKSTRUCT)).contents
            xbtn = (int(ms.mouseData) >> 16) & 0xFFFF
            if xbtn not in (1, 2):
                return self._hook_next(nCode, wParam, lParam)
            idx = 3 + xbtn
            if self._hotkey_capture:
                if wParam == _WM_XBUTTONDOWN:
                    self._hotkey_result("hotkey_capture_mouse", idx)
                return 1
            if idx == self._hotkey_mouse:
                if wParam == _WM_XBUTTONDOWN:
                    if not self._hotkey_down_mouse:
                        self._hotkey_down_mouse = True
                        self._hotkey_result("hotkey_toggle", 0)
                else:
                    self._hotkey_down_mouse = False
                return 1
        except Exception:
            log_exc("_on_mouse_hook")
        return self._hook_next(nCode, wParam, lParam)

    def _hotkey_result(self, kind, payload):
        try:
            self.cb_queue.put_nowait((kind, payload))
        except Exception:
            pass

    def _on_vol(self, v):
        self.cfg["volume"] = float(v)
        if self.engine:
            self.engine.volume = float(v)
        self._refresh_dynamic()
        if self._ready:
            self._save()

    def _save(self):
        self.cfg["input"] = self.cb_in.get()
        self.cfg["output"] = self.cb_out.get()
        self.cfg["gate_on"] = self.chk_gate.get()
        self.cfg["vad_on"] = self.chk_vad.get()
        save_cfg(self.cfg)

    # ------------------------------------------------------------------ صدا
    def _open_stream(self):
        if self.engine is None:
            return
        inp = self.cb_in.get()
        out = self.cb_out.get()
        in_dev = next((d for d in self.devices["inputs"] if d["name"] == inp), None)
        out_dev = next((d for d in self.devices["outputs"] if d["name"] == out), None)
        if in_dev is None or out_dev is None:
            raise RuntimeError("دستگاه صوتی انتخاب نشده است.")

        in_name = in_dev["name"]
        out_name = out_dev["name"]

        # پیدا کردن variantهای مختلف host API برای هر دستگاه (MME، DirectSound، WASAPI، WDM-KS)
        in_variants = []
        out_variants = []
        for i, d in enumerate(sd.query_devices()):
            cn = canonical_name(d["name"], active_endpoint_names())
            if cn and cn.lower() == in_name.lower() and d["max_input_channels"] > 0:
                in_variants.append(i)
            if cn and cn.lower() == out_name.lower() and d["max_output_channels"] > 0:
                out_variants.append(i)
        # اولویت: WASAPI → MME → DS → هر چه هست
        wasapi = self.wasapi_idx
        api_rank = {wasapi: 0} if wasapi is not None else {}
        for idx, h in enumerate(sd.query_hostapis()):
            if idx not in api_rank:
                api_rank[idx] = idx + 1
        in_variants.sort(key=lambda x: api_rank.get(sd.query_devices(x)["hostapi"], 99))
        out_variants.sort(key=lambda x: api_rank.get(sd.query_devices(x)["hostapi"], 99))
        if not in_variants:
            in_variants = [in_dev["id"]]
        if not out_variants:
            out_variants = [out_dev["id"]]

        log("input variants:", [(v, sd.query_devices(v)["name"], sd.query_devices(v)["hostapi"]) for v in in_variants])
        log("output variants:", [(v, sd.query_devices(v)["name"], sd.query_devices(v)["hostapi"]) for v in out_variants])

        info = sd.query_devices(in_dev["id"])
        fs = int(info["default_samplerate"])
        if fs > 96000:
            fs = 48000

        chans = (1, 2)
        last_err = None
        attempt_no = 0

        for iv in in_variants:
            for ov in out_variants:
                dev_pair = (iv, ov)
                for settings in ("wasapi", None):
                    attempt_no += 1
                    kw = dict(samplerate=fs, blocksize=256, dtype="float32",
                              channels=chans, latency="low", callback=self._audio_cb,
                              device=dev_pair)
                    if settings == "wasapi" and self.wasapi_idx is not None:
                        try:
                            kw["extra_settings"] = sd.WasapiSettings(exclusive=False)
                        except Exception:
                            continue
                    try:
                        st = sd.Stream(**kw)
                        st.start()
                        if st.samplerate is not None:
                            self.engine.fs = int(st.samplerate)
                            self.engine.hp = BiquadHighPass(int(st.samplerate), 90.0, 0.707)
                        host_name = sd.query_hostapis()[sd.query_devices(iv)["hostapi"]]["name"]
                        log("stream opened attempt", attempt_no,
                            "device", dev_pair, "hostapi", host_name, "fs", fs)
                        return st
                    except Exception as e:
                        last_err = e
                        log("stream attempt", attempt_no, "device", dev_pair,
                            "settings", settings, "failed:", repr(e))

        log_exc("_open_stream: all attempts failed")
        raise RuntimeError(str(last_err))

    def _audio_cb(self, indata, outdata, frames, time_info, status):
        try:
            if status:
                if status.input_overflow or status.output_underflow:
                    log("audio callback: warning -", status)
                    try:
                        self.cb_queue.put_nowait(("warn", 1))
                    except Exception:
                        pass
            y = self.engine.process(indata)
            if outdata.shape[1] >= 2:
                outdata[:, 0] = y
                outdata[:, 1] = y
            else:
                outdata[:, 0] = y
        except Exception as e:
            log_exc("_audio_cb")
            try:
                self.cb_queue.put_nowait(("err", str(e)))
            except Exception:
                pass

    def toggle_run(self):
        if self.stream is not None and self.engine and self.engine.running:
            self.stop_run()
        else:
            self._start_async()

    def _start_async(self):
        threading.Thread(target=self._start_worker, daemon=True).start()

    def _start_worker(self):
        try:
            eng = AudioEngine(48000)
            eng.gate_on = self.chk_gate.get()
            eng.vad_on = self.chk_vad.get()
            eng.boost_db = float(self.cfg.get("boost_db", 0))
            eng.volume = float(self.cfg.get("volume", 0.9))
            eng.set_gate_db(float(self.cfg.get("gate_db", -45)))
            self.engine = eng
            st = self._open_stream()
            self.stream = st
            eng.running = True
            lat = st.latency
            ms = latency_ms(lat)
            eng.latency_ms = ms
            try:
                self.cb_queue.put_nowait(("started", 1))
            except Exception:
                pass
        except Exception as e:
            log_exc("_start_worker")
            try:
                self.cb_queue.put_nowait(("err", str(e)))
            except Exception:
                pass

    def stop_run(self):
        s = self.stream
        self.stream = None
        if self.engine:
            self.engine.running = False
        if s is not None:
            try:
                s.stop()
                s.close()
            except Exception:
                pass
        self._refresh_status()
        self.btn_toggle.config(text=self._t("btn_toggle_start"))
        try:
            self.icon.menu = self._tray_menu()
        except Exception:
            pass

    def test_sound(self):
        """تست بلندگو: صدای کوتاه «دینگ»"""
        if self.engine is not None and self.engine.running:
            self.engine.play_ding()
            return
        out = next((d for d in self.devices["outputs"] if d["name"] == self.cb_out.get()), None)
        if out is None:
            return
        try:
            fs = int(sd.query_devices(out["id"])["default_samplerate"])
            if fs <= 0:
                fs = 48000
            sd.play(make_ding(fs), fs, device=out["id"])
        except Exception as e:
            try:
                messagebox.showerror(self._t("err_title"),
                                     f"{self._t('err_sound')}: {e}", parent=self.root)
            except Exception:
                pass

    # -------------------------------------------------------------- نوار وظیفه
    def _tray_menu(self):
        running = bool(self.stream is not None and self.engine and self.engine.running)
        if self.lang == "fa":
            txt_show, txt_toggle, txt_quit = "نمایش پنجره", "توقف" if running else "شروع", "خروج"
        else:
            txt_show, txt_toggle, txt_quit = "Show Window", "Stop" if running else "Start", "Quit"
        return pystray.Menu(
            pystray.MenuItem(txt_show, lambda: self.root.after(0, self.show_window), default=True),
            pystray.MenuItem(txt_toggle, lambda: self.root.after(0, self.toggle_run)),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(txt_quit, lambda: self.root.after(0, self.quit_app)),
        )

    def _setup_tray(self):
        try:
            img = self._make_icon()
            self.icon = pystray.Icon(APP_NAME, img, APP_TITLE, menu=self._tray_menu())
            threading.Thread(target=self.icon.run, daemon=True).start()
            log("tray icon started")
        except Exception:
            log_exc("_setup_tray")

    def _make_icon(self):
        # اول از فایل icon.ico (بسته‌شده یا کنار EXE) بارگذاری کن
        p = self._icon_path()
        if p and os.path.isfile(p):
            try:
                img = Image.open(p).convert("RGBA")
                return img.resize((64, 64), Image.Resampling.LANCZOS)
            except Exception:
                log_exc("_make_icon load")
        # اگر فایل نبود، آیکون قبلی (رسم‌شده با PIL)
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([2, 2, size - 2, size - 2], radius=14,
                            fill=(20, 30, 48, 255))
        cx = size / 2
        cy = size / 2 - 4
        r = size * 0.20
        d.ellipse([cx - r, cy - r + 4, cx + r, cy + r + 4], fill=(255, 255, 255, 255))
        d.line([cx, cy + r + 4, cx, cy + r + 12], fill=(255, 255, 255, 255), width=5)
        d.line([cx - r - 6, cy + r + 6, cx + r + 6, cy + r + 6], fill=(255, 255, 255, 255), width=5)
        d.line([cx, cy, cx, cy + 6], fill=(20, 30, 48, 255), width=3)
        return img

    @staticmethod
    def _icon_path():
        cands = []
        base = getattr(sys, "_MEIPASS", None)
        if base:
            cands.append(os.path.join(base, "icon.ico"))
        cands.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico"))
        cands.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "icon.ico"))
        for p in cands:
            if os.path.isfile(p):
                return p
        return None

    def _autosize(self):
        # ارتفاع پنجره = ارتفاع طبیعی محتوا (تا آخرین دکمه)؛ با تغییر اجزا هم همان‌قدر تغییر می‌کند
        try:
            self.root.update_idletasks()
            w = self.root.winfo_reqwidth()
            h = self.root.winfo_reqheight()
            self.root.minsize(400, h)
            self.root.geometry("%dx%d" % (max(400, w), h))
        except Exception:
            log_exc("_autosize")

    def _apply_dark_titlebar(self, win=None):
        # نوار عنوان مشکی با DwmSetWindowAttribute (فقط Windows 11+)
        win = win or self.root
        try:
            from ctypes import wintypes
            user32 = ctypes.windll.user32
            user32.GetParent.argtypes = [wintypes.HWND]
            user32.GetParent.restype = wintypes.HWND
            hwnd = user32.GetParent(int(win.winfo_id()))
            cap = 0x00000000      # مشکی کامل برای نوار عنوان
            txt = 0x00ffffff      # متن سفید روی نوار
            bdr = 0x00000000      # حاشیه مشکی
            dwm = ctypes.windll.dwmapi
            for attr, val in ((35, cap), (36, txt), (34, bdr)):
                dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(ctypes.c_uint32(val)), 4)
        except Exception:
            log_exc("_apply_dark_titlebar")

    def _set_window_icon(self, win=None):
        win = win or self.root
        # آیکون پنجره و تسکبار را به آیکون خود برنامه تنظیم می‌کند (نه آیکون پیش‌فرض Tk)
        p = self._icon_path()
        if not p:
            return
        try:
            win.iconbitmap(p)
        except Exception:
            try:
                img = Image.open(p).convert("RGBA").resize((32, 32), Image.Resampling.LANCZOS)
                from PIL import ImageTk
                photo = ImageTk.PhotoImage(img)
                win.iconphoto(True, photo)
                self._window_icon = photo  # نگهداری مرجع برای جلوگیری از جمع‌آوری
            except Exception:
                log_exc("_set_window_icon")

    def _show_about(self, event=None):
        card = "#1e2024"
        dlg = tk.Toplevel(self.root)
        dlg.title("Microphone Booster")
        dlg.configure(bg=card)
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()
        tk.Label(dlg, text="Made By N2VID", bg=card, fg="#e5e7eb",
                 font=("Segoe UI", 13, "bold")).pack(padx=24, pady=(16, 8))
        tk.Label(dlg, text=self._t("about_version").format(APP_VERSION), bg=card, fg="#9ca3af",
                 font=("Segoe UI", 10)).pack(padx=24, pady=(0, 6))
        tk.Label(dlg, text=self._t("about_text"), bg=card, fg="#a1a1aa",
                 justify="center", wraplength=420, font=("Segoe UI", 11)).pack(padx=24, pady=0)
        # لینک کلیک‌شونده به گیت‌هاب
        link = tk.Label(dlg, text=self._t("link_github"), bg=card, fg="#60a5fa",
                        cursor="hand2", font=("Segoe UI", 11, "underline"))
        link.pack(padx=24, pady=(10, 0))
        link.bind("<Button-1>", lambda e: webbrowser.open("https://github.com/N2VID/Microphone_Booster"))
        row = ttk.Frame(dlg, style="TCard.TFrame")
        row.pack(fill="x", padx=24, pady=(12, 14))
        btn_update = RoundedButton(row, text=self._t("btn_check_update"),
                                   command=lambda: self._check_updates(dlg, btn_update))
        btn_close = RoundedButton(row, text=self._t("close"),
                                  command=dlg.destroy)
        side = max(btn_update.text_width(), btn_close.text_width())
        btn_update.config(width=side)
        btn_close.config(width=side)
        if self.lang == "fa":
            btn_close.pack(side="left", fill="x", expand=True, padx=(0, 6))
            btn_update.pack(side="right", fill="x", expand=True, padx=(6, 0))
        else:
            btn_update.pack(side="left", fill="x", expand=True, padx=(0, 6))
            btn_close.pack(side="right", fill="x", expand=True, padx=(6, 0))

    def _check_updates(self, parent, btn):
        btn.config(state="disabled", text=self._t("checking_update"))
        threading.Thread(target=self._check_updates_worker,
                         args=(parent, btn), daemon=True).start()

    def _check_updates_worker(self, parent, btn):
        info = None
        try:
            info = latest_release_info()
        except Exception:
            log_exc("_check_updates_worker")
        # نتیجه از طریق صف به رشته UI می‌رسد (after در ترد امن نیست)
        self._update_queue.put(("check_done", parent, btn, info))

    def _on_check_done(self, parent, btn, info):
        try:
            if not parent.winfo_exists():
                return
            btn.config(state="normal", text=self._t("btn_check_update"))
            if not info:
                messagebox.showerror(self._t("err_title"),
                                     self._t("update_error"), parent=parent)
            elif version_key(info.get("version", "0")) > version_key(APP_VERSION):
                self._show_update_dialog(parent, info["version"], info.get("url"))
            else:
                messagebox.showinfo(
                    APP_TITLE,
                    self._t("update_up_to_date").format(APP_VERSION),
                    parent=parent)
        except Exception:
            log_exc("_on_check_done")

    def _show_update_dialog(self, parent, latest, url=None):
        card = "#1e2024"
        dlg = tk.Toplevel(parent)
        dlg.title(APP_TITLE)
        dlg.configure(bg=card)
        dlg.resizable(False, False)
        dlg.transient(parent)
        dlg.grab_set()
        self._update_dlg = dlg
        self._update_cancel = False
        dlg.protocol("WM_DELETE_WINDOW",
                     lambda: self._close_update_dialog(dlg, parent))
        tk.Label(dlg, text=self._t("update_available"), bg=card, fg="#e5e7eb",
                 font=("Segoe UI", 12, "bold")).pack(padx=28, pady=(18, 4))
        tk.Label(dlg, text=self._t("update_available_version").format(latest),
                 bg=card, fg="#60a5fa",
                 font=("Segoe UI", 11)).pack(padx=28, pady=(0, 14))
        # نسخه جدید هست ولی فایل اجرایی برای دانلود در ریلیز نیست
        if not url:
            tk.Label(dlg, text=self._t("update_no_asset"), bg=card, fg="#f59e0b",
                     font=("Segoe UI", 10), wraplength=360,
                     justify="center").pack(padx=28, pady=(0, 12))

        # نوار درصد دانلود؛ تا شروع دانلود مخفی است
        dlg._upd_bar = ttk.Progressbar(dlg, style="Update.Horizontal.TProgressbar",
                                       orient="horizontal", length=300,
                                       maximum=100, value=0)
        dlg._upd_pct = tk.Label(dlg, text="", bg=card, fg="#9ca3af",
                                font=("Segoe UI", 9))

        row = ttk.Frame(dlg, style="TCard.TFrame")
        row.pack(fill="x", padx=24, pady=(0, 16))
        if url and self._can_self_install():
            dlg._upd_btn = RoundedButton(
                row, text=self._t("btn_update_install"),
                command=lambda: self._start_update_download(dlg, url))
        else:
            dlg._upd_btn = RoundedButton(
                row, text=self._t("btn_update_download"),
                command=lambda: self._open_download(dlg))
        dlg._upd_close = RoundedButton(
            row, text=self._t("btn_update_close"),
            command=lambda: self._close_update_dialog(dlg, parent))
        side = max(dlg._upd_btn.text_width(), dlg._upd_close.text_width())
        dlg._upd_btn.config(width=side)
        dlg._upd_close.config(width=side)
        if self.lang == "fa":
            dlg._upd_close.pack(side="left", fill="x", expand=True, padx=(0, 6))
            dlg._upd_btn.pack(side="right", fill="x", expand=True, padx=(6, 0))
        else:
            dlg._upd_btn.pack(side="left", fill="x", expand=True, padx=(0, 6))
            dlg._upd_close.pack(side="right", fill="x", expand=True, padx=(6, 0))
        dlg._upd_row = row
        # وسط پنجره والد (پنجره اصلی یا پنجره درباره)
        try:
            dlg.update_idletasks()
            self._set_window_icon(dlg)
            self._apply_dark_titlebar(dlg)
            pw, ph = parent.winfo_width(), parent.winfo_height()
            px, py = parent.winfo_rootx(), parent.winfo_rooty()
            x = max(0, px + (pw - dlg.winfo_reqwidth()) // 2)
            y = max(0, py + (ph - dlg.winfo_reqheight()) // 2)
            dlg.geometry("+%d+%d" % (x, y))
        except Exception:
            log_exc("_show_update_dialog: position")

    def _can_self_install(self):
        # جایگزینی فایل فقط وقتی ممکن است که برنامه به صورت EXE اجرا شده باشد
        return bool(getattr(sys, "frozen", False))

    def _update_target_exe(self):
        if not self._can_self_install():
            return None
        exe = os.path.realpath(sys.executable)
        return exe if os.path.isfile(exe) else None

    def _start_update_download(self, dlg, url):
        if self._update_downloading:
            return
        target = self._update_target_exe()
        if not target:
            messagebox.showerror(self._t("err_title"),
                                 self._t("update_install_error"), parent=dlg)
            return
        self._update_downloading = True
        self._update_cancel = False
        dlg._upd_btn.config(state="disabled")
        dlg._upd_bar["value"] = 0
        dlg._upd_pct.config(text=self._t("downloading_update").format("…"))
        dlg._upd_bar.pack(padx=28, pady=(0, 4), before=dlg._upd_row)
        dlg._upd_pct.pack(padx=28, pady=(0, 10), before=dlg._upd_row)
        threading.Thread(target=self._download_update_worker,
                         args=(dlg, url, target), daemon=True).start()

    def _set_update_progress(self, dlg, pct):
        try:
            if not dlg.winfo_exists():
                return
            dlg._upd_bar["value"] = max(0, pct)
            dlg._upd_pct.config(
                text=self._t("downloading_update").format(pct if pct >= 0 else "…"))
        except Exception:
            log_exc("_set_update_progress")

    def _download_update_worker(self, dlg, url, target):
        # دانلود در ترد جدا؛ پیشرفت از طریق صف به رشته UI می‌رسد
        new_path = target + ".new"
        ok = False
        try:
            req = urllib.request.Request(url, headers={"User-Agent": APP_NAME})
            with urllib.request.urlopen(req, timeout=30) as resp, \
                    open(new_path, "wb") as f:
                total = int(resp.headers.get("Content-Length") or 0)
                got = 0
                last_pct = -2
                while True:
                    if self._update_cancel:
                        raise RuntimeError("download cancelled")
                    chunk = resp.read(64 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    pct = int(got * 100 / total) if total > 0 else -1
                    if pct != last_pct:
                        last_pct = pct
                        self._update_queue.put(("progress", dlg, pct))
            size = os.path.getsize(new_path)
            if size < 64 * 1024 or not looks_like_exe(new_path):
                raise RuntimeError("downloaded file is not a valid exe")
            ok = True
            log("update downloaded:", new_path, size)
        except Exception:
            log_exc("_download_update_worker")
            try:
                os.remove(new_path)
            except Exception:
                pass
        self._update_downloading = False
        self._update_queue.put(("finished", dlg, target, ok))

    def _update_download_finished(self, dlg, target, ok):
        try:
            if not dlg.winfo_exists():
                return
            if not ok:
                dlg._upd_bar["value"] = 0
                dlg._upd_pct.config(text=self._t("update_download_error"))
                dlg._upd_btn.config(state="normal")
                dlg._upd_close.config(state="normal")
                return
            dlg._upd_bar["value"] = 100
            dlg._upd_pct.config(text=self._t("update_download_done"))
            dlg._upd_close.config(state="disabled")
            self.root.after(1200, lambda: self._install_update(dlg, target))
        except Exception:
            log_exc("_update_download_finished")

    def _install_update(self, dlg, target):
        # بستن برنامه، جایگزینی فایل و اجرای نسخه جدید
        try:
            if not dlg.winfo_exists():
                # کاربر دیالوگ را بست؛ فایل دانلودشده بی‌استفاده است
                try:
                    os.remove(target + ".new")
                except Exception:
                    pass
                return
        except Exception:
            return
        try:
            self._spawn_installer(target)
        except Exception:
            log_exc("_install_update")
            try:
                messagebox.showerror(self._t("err_title"),
                                     self._t("update_install_error"), parent=dlg)
            except Exception:
                pass
            return
        log("installing update and restarting")
        self.quit_app()

    def _spawn_installer(self, target):
        """اجرای اسکریپت کمکی برای جایگزینی EXE بعد از خروج برنامه"""
        ps = installer_script(target, os.getpid())
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden",
                          "-Command", ps],
                         creationflags=subprocess.CREATE_NO_WINDOW,
                         env=_clean_env())

    def _drain_update_queue(self):
        # رخدادهای دانلود/بررسی آپدیت از تردهای کارگر؛ فقط در رشته UI اجرا می‌شود
        try:
            while True:
                msg = self._update_queue.get_nowait()
                kind = msg[0]
                if kind == "check_done":
                    self._on_check_done(msg[1], msg[2], msg[3])
                elif kind == "progress":
                    self._set_update_progress(msg[1], msg[2])
                elif kind == "finished":
                    self._update_download_finished(msg[1], msg[2], msg[3])
                elif kind == "startup_info":
                    self._on_startup_update_info(msg[1])
        except queue.Empty:
            pass
        except Exception:
            log_exc("_drain_update_queue")

    def _on_startup_update_info(self, info):
        try:
            if not info:
                return
            if version_key(info.get("version", "0")) <= version_key(APP_VERSION):
                return
            if self._update_dlg is not None and self._update_dlg.winfo_exists():
                return
            if not self.root.winfo_ismapped():
                self.show_window()
            self._show_update_dialog(self.root, info["version"], info.get("url"))
        except Exception:
            log_exc("_on_startup_update_info")

    def _startup_update_check(self):
        # یک‌بار در هر اجرا؛ اگر آپدیتی نبود هیچ پیامی نمایش داده نمی‌شود
        def worker():
            info = None
            try:
                info = latest_release_info()
            except Exception:
                log_exc("_startup_update_check")
            self._update_queue.put(("startup_info", info))

        threading.Thread(target=worker, daemon=True).start()

    def _close_update_dialog(self, dlg, parent):
        # بستن فقط همین دیالوگ آپدیت و برگرداندن grab به پنجره درباره
        self._update_cancel = True
        if self._update_dlg is dlg:
            self._update_dlg = None
        try:
            dlg.destroy()
        except Exception:
            log_exc("_close_update_dialog")
        try:
            if parent is not self.root and parent.winfo_exists():
                parent.grab_set()
        except Exception:
            pass

    def _open_download(self, dlg=None):
        try:
            webbrowser.open(_LATEST_RELEASE_PAGE)
        except Exception:
            log_exc("_open_download")
        if dlg is not None:
            self._close_update_dialog(dlg, dlg.master)

    def hide_to_tray(self):
        self._close_settings()
        self.root.withdraw()
        if self.icon and not getattr(self.icon, "visible", False):
            try:
                self.icon.visible = True
            except Exception:
                pass

    def _setup_show_event(self):
        """ایجاد event ویندوز برای درخواست نمایش بین نمونه‌ها (Single Instanc)"""
        try:
            self._show_event = ctypes.windll.kernel32.CreateEventW(None, True, False, _SHOW_EVENT_NAME)
            threading.Thread(target=self._show_event_loop, daemon=True).start()
        except Exception:
            log_exc("_setup_show_event")

    def _show_event_loop(self):
        ev = getattr(self, "_show_event", None)
        while ev:
            try:
                r = ctypes.windll.kernel32.WaitForSingleObject(ev, 0xFFFFFFFF)  # INFINITE
                if r != 0:
                    return
                ctypes.windll.kernel32.ResetEvent(ev)
                try:
                    self.root.after(0, self._handle_show_request)
                except Exception:
                    return
            except Exception:
                return

    def _handle_show_request(self):
        # نمونه دوم اجرا شد → پنجره/ترهای ویندوز را جلو بیاور و فقط یک بوق بزن
        self.show_window()
        try:
            self.root.bell()
        except Exception:
            pass

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    # ------------------------------------------------------------------ حلقه
    def _tick(self):
        if self.root.winfo_exists():
            try:
                while True:
                    msg = self.cb_queue.get_nowait()
                    if msg[0] == "started":
                        self._refresh_status()
                        self.btn_toggle.config(text=self._t("btn_toggle_stop"))
                        try:
                            self.icon.menu = self._tray_menu()
                        except Exception:
                            pass
                    elif msg[0] == "err":
                        log("UI error shown:", msg[1])
                        messagebox.showerror(self._t("err_title"),
                                             f"{self._t('err_sound')}: {msg[1]}",
                                             parent=self.root)
                        self.stop_run()
                    elif msg[0] == "hotkey_toggle":
                        self.toggle_run()
                    elif msg[0] == "hotkey_capture_mouse":
                        dlg = self._hotkey_dlg
                        if dlg is not None:
                            self._close_hotkey_dialog(dlg)
                            self._apply_hotkey(mouse_display_name(msg[1]),
                                               0, 0, mouse=msg[1])
            except queue.Empty:
                pass
            self._drain_update_queue()
            # نشانگر سطح صدا
            if getattr(self, "meter_cv", None) and self.meter_cv.winfo_exists():
                w = self.meter_cv.winfo_width()
                if w > 10:
                    in_lvl = self.engine.in_level if self.engine else 0.0
                    dbv = 20 * math.log10(max(float(in_lvl), 1e-9))
                    lvl = max(0.0, min(1.0, (dbv + 60.0) / 48.0))
                    self.meter_cv.coords(self.meter_rect, 0, 0, w * lvl, 18)
                    if lvl > 0.75:
                        self.meter_cv.itemconfig(self.meter_rect, fill="#ef4444")
                    elif lvl > 0.4:
                        self.meter_cv.itemconfig(self.meter_rect, fill="#f59e0b")
                    else:
                        self.meter_cv.itemconfig(self.meter_rect, fill="#22c55e")
                    # جای خط آستانه نویزگیر: مقیاس دسیبل مشابه نوار (−60 تا −12)
                    gd = float(self.cfg.get("gate_db", -45))
                    gx = max(0.0, min(1.0, (gd + 60.0) / 48.0)) * w
                    self.meter_cv.coords(self.meter_gate, gx, 1, gx, 17)
                if self.engine and self.engine.running:
                    if self.engine.voice_active:
                        vtxt = self._t("voice_talk")
                    elif self.engine.gate_on or self.engine.vad_on:
                        vtxt = self._t("voice_silent")
                    else:
                        vtxt = self._t("voice_silent_off")
                    vfg = "#22c55e" if self.engine.voice_active else "#6b7280"
                else:
                    vtxt = self._t("voice_off")
                    vfg = "#9a9aa2"
                if vtxt != self._voice_last:
                    self._voice_last = vtxt
                    self.lbl_voice.config(text=vtxt, foreground=vfg)
            self._sync_dim_overlay()
            self.root.after(40, self._tick)

    # ------------------------------------------------------------------ خروج
    def quit_app(self):
        log("quit requested")
        # توقف شنونده شورتکات و آزاد کردن کلید ثبت‌شده
        self._hotkey_alive = False
        self._hotkey_capture = False
        self._hotkey_wake()
        if self._hotkey_dlg is not None:
            try:
                self._hotkey_dlg.destroy()
            except Exception:
                pass
            self._hotkey_dlg = None
        try:
            self._hotkey_thread.join(timeout=1.0)
        except Exception:
            pass
        try:
            self._save()
            save_cfg(self.cfg)
        except Exception:
            log_exc("quit_app: saving config")
        self.stop_run()
        if self.icon:
            try:
                self.icon.stop()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass
        log("app exited cleanly")


def latency_ms(lat):
    if isinstance(lat, (tuple, list)):
        v = lat[1] if len(lat) > 1 else lat[0]
    else:
        v = lat
    if isinstance(v, (int, float)):
        return v * 1000.0
    return None


def run_test(seconds=3):
    """تست کوتاه صدا برای بررسی کارکرد"""
    devs = list_devices()
    print("INPUTS:")
    for d in devs["inputs"]:
        print("  -", d["name"], f"(hostapi {d['hostapi']})")
    print("OUTPUTS:")
    for d in devs["outputs"]:
        print("  -", d["name"], f"(hostapi {d['hostapi']})")
    inp = pick_default(devs["inputs"], ["microphone"], devs["hostapis"], True)
    out = pick_default(devs["outputs"], ["headphones", "speakers"], devs["hostapis"], False)
    print("in:", inp["name"] if inp else None)
    print("out:", out["name"] if out else None)
    if not inp or not out:
        print("no devices")
        return
    eng = AudioEngine(48000)
    fs = int(sd.query_devices(inp["id"])["default_samplerate"])
    def cb(indata, outdata, frames, time_info, status):
        y = eng.process(indata)
        outdata[:, 0] = y
        outdata[:, 1] = y
    with sd.Stream(device=(inp["id"], out["id"]), samplerate=fs, blocksize=256,
                   dtype="float32", channels=(1, 2), latency="low",
                   callback=cb) as st:
        time.sleep(seconds)
        print("buffer ok. latency:", st.latency)


def main():
    setup_logging()
    log("=" * 60)
    log("app starting, argv =", sys.argv)
    try:
        if "--test" in sys.argv:
            run_test()
            return
        autostart = "--autostart" in sys.argv
        if not acquire_single_instance(show_existing=not autostart):
            log("another instance is already running; exiting")
            return
        root = tk.Tk()
        if autostart:
            root.withdraw()
        app = App(root, autostart=autostart)
        root.mainloop()
    except Exception:
        log_exc("unhandled error in main")
        _show_crash_msg()
        sys.exit(1)


def _show_crash_msg():
    """نمایش پیام خطا و مسیر فایل لاگ وقتی خطای غیرمنتظره رخ دهد"""
    try:
        lang = load_cfg().get("lang", "fa")
        path = os.path.join(LOG_DIR, "micmonitor.log") if LOG_DIR else "?"
        if lang == "fa":
            msg = ("خطای غیرمنتظره رخ داد!\n"
                   "برای پیدا کردن مشکل، فایل لاگ را باز کنید:\n%s\n\n"
                   "متن همین پیام را برای پشتیبانی بفرستید." % path)
        else:
            msg = ("Unexpected error!\n"
                   "Check the log file to find the problem:\n%s\n\n"
                   "Send this message to support." % path)
        ctypes.windll.user32.MessageBoxW(0, msg, APP_NAME, 0x10 | 0x1000)
    except Exception:
        pass


if __name__ == "__main__":
    main()
