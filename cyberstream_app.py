#!/usr/bin/env python3
"""Standalone Linux Desktop App for ZXC // CyberStream."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("WEBKIT_DISABLE_COMPOSITING_MODE", "1")

APP_URL = "https://cyberstream-hub-one.vercel.app/"
PROFILE_DIR = Path.home() / ".local/share/cyberstream-desktop"


def launch_webkit_desktop() -> bool:
    try:
        import gi
    except ImportError:
        return False

    for ver in ("4.1", "4.0"):
        try:
            gi.require_version("Gtk", "3.0")
            gi.require_version("WebKit2", ver)
            from gi.repository import Gtk, WebKit2
            break
        except Exception:
            continue
    else:
        return False

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    data_dir = PROFILE_DIR / "data"
    cache_dir = PROFILE_DIR / "cache"
    data_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    mgr = WebKit2.WebsiteDataManager(
        base_data_directory=str(data_dir),
        base_cache_directory=str(cache_dir),
    )
    try:
        if hasattr(WebKit2, "MemoryPressureSettings") and hasattr(mgr, "set_memory_pressure_settings"):
            mps = WebKit2.MemoryPressureSettings()
            mps.set_memory_limit(360)
            mps.set_poll_interval(6.0)
            mps.set_kill_threshold(0.0)
            mps.set_strict_threshold(0.75)
            mps.set_conservative_threshold(0.45)
            mgr.set_memory_pressure_settings(mps)
    except Exception:
        pass

    ctx = WebKit2.WebContext.new_with_website_data_manager(mgr)
    try:
        ctx.set_cache_model(WebKit2.CacheModel.DOCUMENT_VIEWER)
    except Exception:
        pass
    try:
        cm = ctx.get_cookie_manager()
        cm.set_persistent_storage(
            str(PROFILE_DIR / "cookies.sqlite"),
            WebKit2.CookiePersistentStorage.SQLITE,
        )
    except Exception:
        pass

    ucm = WebKit2.UserContentManager()
    try:
        ucm.add_script(WebKit2.UserScript(
            """
            (function(){
              if (window.__cyberCodecGuard) return;
              window.__cyberCodecGuard = true;
              const h = (location.hostname || '').toLowerCase();
              const forceH264 = /(^|\\.)(youtube\\.com|youtube-nocookie\\.com|youtu\\.be|twitch\\.tv|vimeo\\.com)$/.test(h);
              const blocked = (t) => {
                const s = String(t || '').toLowerCase();
                if (/av01|av1/.test(s)) return true;
                if (forceH264 && /vp0?9|vp0?8/.test(s)) return true;
                return false;
              };
              const origCanPlay = HTMLMediaElement.prototype.canPlayType;
              HTMLMediaElement.prototype.canPlayType = function(t){
                return blocked(t) ? '' : origCanPlay.call(this, t);
              };
              if (window.MediaSource && MediaSource.isTypeSupported) {
                const origMSE = MediaSource.isTypeSupported.bind(MediaSource);
                MediaSource.isTypeSupported = function(t){
                  return blocked(t) ? false : origMSE(t);
                };
              }
            })();
            """,
            WebKit2.UserContentInjectedFrames.ALL_FRAMES,
            WebKit2.UserScriptInjectionTime.START,
            None,
            None,
        ))
    except Exception:
        pass

    win = Gtk.Window(title="ZXC // CyberStream App")
    win.set_default_size(1280, 820)
    icon_p = Path("/home/israil/NEXT  GENEARATION/CyberStream-Web/icon.svg")
    if icon_p.is_file():
        try:
            win.set_icon_from_file(str(icon_p))
        except Exception:
            pass

    try:
        wv = WebKit2.WebView(web_context=ctx, user_content_manager=ucm)
    except Exception:
        wv = WebKit2.WebView.new_with_context(ctx)
    st = wv.get_settings()
    st.set_enable_javascript(True)
    st.set_enable_webgl(False)
    st.set_enable_media_stream(True)
    st.set_javascript_can_open_windows_automatically(True)
    if hasattr(st, "set_enable_page_cache"):
        st.set_enable_page_cache(False)
    if hasattr(st, "set_enable_smooth_scrolling"):
        st.set_enable_smooth_scrolling(False)
    if hasattr(st, "set_hardware_acceleration_policy"):
        st.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)

    def _on_download(_ctx, dl):
        dl_dir = Path.home() / "Downloads"
        dl_dir.mkdir(parents=True, exist_ok=True)
        dl.connect("decide-destination", lambda d, name: d.set_destination((dl_dir / (name or "cyberstream-download")).as_uri()) or True)

    def _on_load_failed(_wv, _ev, failing_uri, _err):
        local_fallback = Path("/home/israil/NEXT  GENEARATION/CyberStream-Web/index.html")
        if failing_uri.startswith("https://") and local_fallback.is_file():
            wv.load_uri(local_fallback.as_uri() + "#local")
            return True
        return False

    def _play_in_mpv(*_a):
        target = (wv.get_uri() or "").strip()
        if not target.startswith(("http://", "https://")):
            return
        try:
            wv.run_javascript("document.querySelectorAll('video,audio').forEach(m=>{try{m.pause()}catch(e){}})", None, None, None)
        except Exception:
            pass
        mpv_bin = shutil.which("mpv")
        if mpv_bin:
            subprocess.Popen(
                [mpv_bin, "--force-window=yes", target],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )

    def _free_ram(*_a):
        try:
            mgr.clear(WebKit2.WebsiteDataTypes.MEMORY_CACHE | WebKit2.WebsiteDataTypes.DISK_CACHE, 0, None, None, None)
            ctx.clear_cache()
        except Exception:
            pass

    bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    bar.set_margin_top(3)
    bar.set_margin_bottom(3)
    bar.set_margin_start(6)
    bar.set_margin_end(6)
    b_back = Gtk.Button(label="◀")
    b_fwd = Gtk.Button(label="▶")
    b_reload = Gtk.Button(label="↻")
    b_home = Gtk.Button(label="🏠 Home")
    b_mpv = Gtk.Button(label="🎬 MPV")
    b_mpv.set_tooltip_text("Play current video in ultra-low-RAM MPV (~60MB RAM)")
    b_ram = Gtk.Button(label="🧹 RAM")
    b_ram.set_tooltip_text("Clear WebKit memory & disk cache")
    b_back.connect("clicked", lambda *_: wv.go_back())
    b_fwd.connect("clicked", lambda *_: wv.go_forward())
    b_reload.connect("clicked", lambda *_: wv.reload())
    b_home.connect("clicked", lambda *_: wv.load_uri(APP_URL))
    b_mpv.connect("clicked", _play_in_mpv)
    b_ram.connect("clicked", _free_ram)
    bar.pack_start(b_back, False, False, 0)
    bar.pack_start(b_fwd, False, False, 0)
    bar.pack_start(b_reload, False, False, 0)
    bar.pack_start(b_home, False, False, 0)
    bar.pack_end(b_ram, False, False, 0)
    bar.pack_end(b_mpv, False, False, 0)

    vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    vbox.pack_start(bar, False, False, 0)
    vbox.pack_start(wv, True, True, 0)

    wv.connect("load-failed", _on_load_failed)
    ctx.connect("download-started", _on_download)
    wv.load_uri(APP_URL)
    win.add(vbox)
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()
    return True


def main() -> int:
    if launch_webkit_desktop():
        return 0
    for br in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"):
        exe = shutil.which(br)
        if exe:
            subprocess.Popen([exe, f"--app={APP_URL}"])
            return 0
    import webbrowser
    webbrowser.open(APP_URL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
