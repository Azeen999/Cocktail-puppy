import ctypes
import json
import os
import sys
import threading
import traceback
from pathlib import Path

from PIL import Image
import pystray
import webview

BASE_DIR = Path(__file__).resolve().parent
if getattr(sys, "frozen", False):
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
    WIDGET_HTML = RESOURCE_DIR / "widget.html"
    LIBRARY_HTML = RESOURCE_DIR / "library.html"
    ICON_PATH = RESOURCE_DIR / "puppy_bar_logo.ico"
    DATA_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / "PuppyBarWidget"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE = DATA_DIR / "widget_state.json"
else:
    REPO_DIR = BASE_DIR.parent
    WIDGET_HTML = BASE_DIR / "widget.html"
    LIBRARY_HTML = BASE_DIR / "library.html"
    ICON_PATH = REPO_DIR / "assets" / "puppy_bar_logo.ico"
    STATE_FILE = BASE_DIR / "widget_state.json"

WIDGET_SIZE = 230
CORNER_RADIUS = 18
LIB_W = 580
LIB_H = 620

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
dwmapi = ctypes.windll.dwmapi
SPI_GETWORKAREA = 0x0030
GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_APPWINDOW = 0x00040000
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_FRAMECHANGED = 0x0020
DWMWA_USE_IMMUTABLE_DARK_MODE = 20


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def get_logical_work_area():
    rect = RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
    scale = 1.0
    try:
        dpi = user32.GetDpiForSystem()
        if dpi > 0:
            scale = dpi / 96.0
    except Exception:
        pass
    return (
        int(rect.left / scale),
        int(rect.top / scale),
        int(rect.right / scale),
        int(rect.bottom / scale),
    )


class BridgeApi:
    """Dedicated JS bridge with ONLY private _ctrl so pywebview never reflects over WinForms objects."""

    def __init__(self, ctrl):
        self._ctrl = ctrl

    def get_ui_state(self):
        return self._ctrl.get_ui_state()

    def move_to(self, x, y):
        self._ctrl.move_to(x, y)

    def save_pos(self):
        self._ctrl.save_state()

    def set_on_top(self, val):
        return self._ctrl.set_on_top(val)

    def set_sfx_state(self, val):
        return self._ctrl.set_sfx_state(val)

    def set_time_state(self, mode):
        return self._ctrl.set_time_state(mode)

    def open_library(self):
        self._ctrl.open_library()

    def record_tasted(self, drink_id):
        self._ctrl.record_tasted(drink_id)

    def hide_window(self):
        self._ctrl.toggle_visibility()

    def snap_corner(self):
        self._ctrl.snap_bottom_right()

    def quit_from_ui(self):
        self._ctrl.quit_from_ui()


class LibraryBridgeApi:
    """Dedicated minimal JS bridge for the standalone Cocktail Library window."""

    def __init__(self, ctrl):
        self._ctrl = ctrl

    def get_tasted(self):
        return list(self._ctrl.tasted)

    def order_drink(self, drink_id):
        self._ctrl.order_from_library(drink_id)

    def close_library(self):
        self._ctrl.hide_library()


class PuppyBarController:
    def __init__(self):
        self.cfg = self.load_state()
        self.always_on_top = bool(self.cfg.get("always_on_top", True))
        self.tasted = [str(x) for x in self.cfg.get("tasted", []) if isinstance(x, str)]
        self.sfx_on = True
        self.time_mode = "auto"
        self.visible = True
        self.window = None
        self.lib_window = None
        self.tray = None
        self._cur_x = 0
        self._cur_y = 0
        self._tray_started = False
        self._lib_lock = threading.Lock()

    def load_state(self):
        try:
            if STATE_FILE.exists():
                return json.loads(STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
        return {}

    def save_state(self):
        try:
            data = {
                "x": int(self._cur_x),
                "y": int(self._cur_y),
                "always_on_top": bool(self.always_on_top),
                "tasted": list(self.tasted),
            }
            STATE_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def default_logical_pos(self):
        left, top, right, bottom = get_logical_work_area()
        return max(left, right - WIDGET_SIZE - 26), max(top, bottom - WIDGET_SIZE - 26)

    def initial_logical_pos(self):
        left, top, right, bottom = get_logical_work_area()
        x = self.cfg.get("x")
        y = self.cfg.get("y")
        if isinstance(x, int) and isinstance(y, int):
            x = max(left, min(right - WIDGET_SIZE, x))
            y = max(top, min(bottom - WIDGET_SIZE, y))
            self._cur_x, self._cur_y = x, y
            return x, y
        x, y = self.default_logical_pos()
        self._cur_x, self._cur_y = x, y
        return x, y

    def library_logical_pos(self):
        left, top, right, bottom = get_logical_work_area()
        mid_x = (left + right) / 2
        if self._cur_x + WIDGET_SIZE / 2 >= mid_x:
            lx = self._cur_x - LIB_W - 14
        else:
            lx = self._cur_x + WIDGET_SIZE + 14
        ly = self._cur_y + WIDGET_SIZE - LIB_H
        lx = max(left + 12, min(right - LIB_W - 12, int(lx)))
        ly = max(top + 12, min(bottom - LIB_H - 12, int(ly)))
        return lx, ly

    def _run_on_window_ui(self, win, fn):
        if not win:
            return
        native = getattr(win, "native", None)
        if native is None:
            return
        try:
            from System import Action

            if native.InvokeRequired:
                native.BeginInvoke(Action(fn))
            else:
                fn()
        except Exception:
            pass

    def _run_on_ui_thread(self, fn):
        self._run_on_window_ui(self.window, fn)

    def _apply_native_style_on_ui(self):
        native = getattr(self.window, "native", None)
        if native is None:
            return
        try:
            from System.Drawing import Size

            scale = float(getattr(native, "_scale", 1.0) or 1.0)
            phys = int(round(WIDGET_SIZE * scale))
            native.ClientSize = Size(phys, phys)

            hwnd = int(native.Handle.ToInt64())
            # Strip taskbar button via Win32 ex-style WITHOUT calling WinForms ShowInTaskbar (which recreates HWND!)
            ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            ex = (ex | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW
            user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex)
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED)

            rad = max(8, int(round(CORNER_RADIUS * scale)))
            hrgn = gdi32.CreateRoundRectRgn(0, 0, phys + 1, phys + 1, rad * 2, rad * 2)
            if hrgn:
                user32.SetWindowRgn(hwnd, hrgn, True)
        except Exception:
            pass

    def _style_lib_window_on_ui(self):
        native = getattr(self.lib_window, "native", None)
        if native is None:
            return
        try:
            hwnd = int(native.Handle.ToInt64())
            dark = ctypes.c_int(1)
            dwmapi.DwmSetWindowAttribute(hwnd, DWMWA_USE_IMMUTABLE_DARK_MODE, ctypes.byref(dark), ctypes.sizeof(dark))
            if ICON_PATH.exists():
                from System.Drawing import Icon

                native.Icon = Icon(str(ICON_PATH))
        except Exception:
            pass

    def run_js(self, code):
        if self.window:
            try:
                self.window.evaluate_js(code)
            except Exception:
                pass

    def run_lib_js(self, code):
        if self.lib_window:
            try:
                self.lib_window.evaluate_js(code)
            except Exception:
                pass

    def get_ui_state(self):
        return {
            "x": int(self._cur_x),
            "y": int(self._cur_y),
            "on_top": bool(self.always_on_top),
            "sfx": bool(self.sfx_on),
            "time_mode": self.time_mode,
        }

    def move_to(self, x, y):
        if not self.window:
            return
        ix, iy = int(round(x)), int(round(y))
        self._cur_x, self._cur_y = ix, iy
        self._run_on_ui_thread(lambda: self.window.move(ix, iy))

    def set_on_top(self, val):
        self.always_on_top = bool(val)

        def _set():
            native = getattr(self.window, "native", None)
            if native is not None:
                native.TopMost = self.always_on_top

        self._run_on_ui_thread(_set)
        self.save_state()
        if self.tray:
            self.tray.update_menu()
        return self.always_on_top

    def set_sfx_state(self, val):
        self.sfx_on = bool(val)
        if self.tray:
            self.tray.update_menu()
        return self.sfx_on

    def set_time_state(self, mode):
        self.time_mode = str(mode)
        if self.tray:
            self.tray.update_menu()
        return self.time_mode

    def record_tasted(self, drink_id):
        did = str(drink_id or "").strip()
        if not did:
            return
        if did not in self.tasted:
            self.tasted.append(did)
            self.save_state()
        self.run_lib_js(f"if(typeof setTastedIds==='function') setTastedIds({json.dumps(self.tasted)});")

    def open_library(self, *_):
        threading.Thread(target=self._open_library_worker, daemon=True).start()

    def _on_lib_shown(self):
        self._run_on_window_ui(self.lib_window, self._style_lib_window_on_ui)

    def _on_lib_loaded(self):
        self._run_on_window_ui(self.lib_window, self._style_lib_window_on_ui)
        self.run_lib_js(f"if(typeof setTastedIds==='function') setTastedIds({json.dumps(self.tasted)});")

    def _on_lib_closing(self):
        self.hide_library()
        return False

    def _open_library_worker(self):
        with self._lib_lock:
            if self.lib_window is not None:
                def _show_lib():
                    native = getattr(self.lib_window, "native", None)
                    if native is None:
                        return
                    try:
                        import System.Windows.Forms as WinForms

                        if native.WindowState == WinForms.FormWindowState.Minimized:
                            native.WindowState = WinForms.FormWindowState.Normal
                    except Exception:
                        pass
                    native.Show()
                    self._style_lib_window_on_ui()
                    native.BringToFront()
                    native.Activate()

                self._run_on_window_ui(self.lib_window, _show_lib)
                self.run_lib_js(f"if(typeof setTastedIds==='function') setTastedIds({json.dumps(self.tasted)});")
                return

            lx, ly = self.library_logical_pos()
            lib_api = LibraryBridgeApi(self)
            lib_win = webview.create_window(
                title="Puppy 酒馆 · 酒单库",
                url=LIBRARY_HTML.resolve().as_uri(),
                width=LIB_W,
                height=LIB_H,
                x=lx,
                y=ly,
                resizable=True,
                min_size=(480, 480),
                frameless=False,
                on_top=False,
                background_color="#140c09",
                js_api=lib_api,
            )
            self.lib_window = lib_win
            lib_win.events.shown += self._on_lib_shown
            lib_win.events.loaded += self._on_lib_loaded
            lib_win.events.closing += self._on_lib_closing
            self._run_on_window_ui(lib_win, self._style_lib_window_on_ui)

    def hide_library(self):
        if self.lib_window:
            self._run_on_window_ui(self.lib_window, lambda: self.lib_window.native.Hide())

    def order_from_library(self, drink_id):
        self.hide_library()
        if not self.visible:
            self.toggle_visibility()
        else:
            def _activate_main():
                native = getattr(self.window, "native", None)
                if native is not None:
                    native.Activate()

            self._run_on_ui_thread(_activate_main)
        self.run_js(f"if(typeof orderDrinkFromLibrary==='function') orderDrinkFromLibrary({json.dumps(str(drink_id))});")

    def quit_from_ui(self):
        threading.Timer(0.05, self.quit_app).start()

    def toggle_visibility(self, *_):
        if not self.window:
            return
        if self.visible:
            self.visible = False
            self._run_on_ui_thread(lambda: self.window.native.Hide())
        else:
            self.visible = True

            def _show():
                self.window.native.Show()
                self._apply_native_style_on_ui()
                self.window.native.Activate()

            self._run_on_ui_thread(_show)
        if self.tray:
            self.tray.update_menu()

    def toggle_on_top(self, *_):
        self.set_on_top(not self.always_on_top)

    def toggle_sfx(self, *_):
        self.sfx_on = not self.sfx_on
        self.run_js(f"if(typeof sfxOn!=='undefined'){{ sfxOn={str(self.sfx_on).lower()}; if(typeof drawSfxCornerIcon==='function') drawSfxCornerIcon(); }}")
        if self.tray:
            self.tray.update_menu()

    def set_time_mode(self, mode):
        self.time_mode = mode
        self.run_js(f"if(typeof setTimeMode==='function') setTimeMode('{mode}');")
        if self.tray:
            self.tray.update_menu()

    def snap_bottom_right(self, *_):
        x, y = self.default_logical_pos()
        self.move_to(x, y)
        self.save_state()

    def quit_app(self, *_):
        self.save_state()
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass
        os._exit(0)

    def start_tray(self):
        if self._tray_started:
            return
        self._tray_started = True
        if ICON_PATH.exists():
            icon_img = Image.open(ICON_PATH)
        else:
            icon_img = Image.new("RGBA", (64, 64), (184, 98, 27, 255))

        menu = pystray.Menu(
            pystray.MenuItem(
                lambda _: "隐藏浮窗" if self.visible else "显示浮窗",
                self.toggle_visibility,
                default=True,
            ),
            pystray.MenuItem("打开酒单库（165 款）", self.open_library),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("窗口置顶", self.toggle_on_top, checked=lambda _: self.always_on_top),
            pystray.MenuItem("音效开启", self.toggle_sfx, checked=lambda _: self.sfx_on),
            pystray.MenuItem(
                "时段招牌与问候",
                pystray.Menu(
                    pystray.MenuItem("跟随实时时间", lambda *_: self.set_time_mode("auto"), checked=lambda _: self.time_mode == "auto", radio=True),
                    pystray.MenuItem("早上（木牌）", lambda *_: self.set_time_mode("morning"), checked=lambda _: self.time_mode == "morning", radio=True),
                    pystray.MenuItem("下午（木牌）", lambda *_: self.set_time_mode("afternoon"), checked=lambda _: self.time_mode == "afternoon", radio=True),
                    pystray.MenuItem("夜晚（霓虹）", lambda *_: self.set_time_mode("night"), checked=lambda _: self.time_mode == "night", radio=True),
                ),
            ),
            pystray.MenuItem("重置位置", self.snap_bottom_right),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出 Puppy 酒馆", self.quit_app),
        )
        self.tray = pystray.Icon("PuppyBar", icon_img, "Puppy 酒馆 · 230×230 桌面小酒馆", menu)
        threading.Thread(target=self.tray.run, daemon=True).start()

    def on_shown(self):
        self._run_on_ui_thread(self._apply_native_style_on_ui)
        self.start_tray()

    def on_loaded(self):
        self._run_on_ui_thread(self._apply_native_style_on_ui)

    def on_closed(self):
        self.save_state()
        try:
            if self.tray:
                self.tray.stop()
        except Exception:
            pass


def main():
    ctrl = PuppyBarController()
    api = BridgeApi(ctrl)
    x, y = ctrl.initial_logical_pos()
    url = WIDGET_HTML.resolve().as_uri()
    win = webview.create_window(
        title="Puppy 酒馆",
        url=url,
        width=WIDGET_SIZE,
        height=WIDGET_SIZE,
        x=x,
        y=y,
        resizable=False,
        frameless=True,
        easy_drag=False,
        shadow=False,
        on_top=ctrl.always_on_top,
        background_color="#120b09",
        js_api=api,
    )
    ctrl.window = win
    win.events.shown += ctrl.on_shown
    win.events.loaded += ctrl.on_loaded
    win.events.closed += ctrl.on_closed
    webview.start(gui="edgechromium", debug=False, private_mode=False)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_dir = Path(os.environ.get("APPDATA", str(Path.home()))) / "PuppyBarWidget"
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "crash.log").write_text(traceback.format_exc(), encoding="utf-8")
        raise
