"""Unit tests for the parts of virtualboy-xr that need no display: python3 -m pytest -q"""

import importlib.machinery
import importlib.util
import os
import signal
import subprocess
import time

_path = os.path.join(os.path.dirname(__file__), "virtualboy-xr")
_loader = importlib.machinery.SourceFileLoader("virtualboy_xr", _path)
_spec = importlib.util.spec_from_loader("virtualboy_xr", _loader)
vx = importlib.util.module_from_spec(_spec)
_loader.exec_module(vx)


XRANDR = """Screen 0: minimum 320 x 200, current 5760 x 1200, maximum 16384 x 16384
eDP connected primary 1920x1200+0+0 (normal left inverted right x axis y axis) 302mm x 188mm
   1920x1200     60.00*+
DisplayPort-0 connected 3840x1080+1920+0 (normal left inverted right x axis y axis) 120mm x 70mm
   3840x1080     60.00*+
DisplayPort-1 disconnected (normal left inverted right x axis y axis)
"""

MONITORS = """Monitors: 2
 0: +*eDP 1920/302x1200/188+0+0  eDP
 1: +DisplayPort-0 3840/120x1080/70+1920+0  DisplayPort-0
"""


def test_parse_xrandr_and_pick():
    outs = vx.parse_xrandr(XRANDR)
    assert outs == [("eDP", 1920, 1200, 0, 0), ("DisplayPort-0", 3840, 1080, 1920, 0)]
    assert vx.pick_output(outs, None)[0] == "DisplayPort-0"
    assert vx.pick_output(outs[:1], None) is None


def test_listmonitors():
    assert vx.parse_listmonitors(MONITORS) == ["eDP", "DisplayPort-0"]
    assert vx.parse_listmonitors("") == []


def test_driver_state():
    st = vx.parse_driver_state("heartbeat=100\nsbs_mode_supported=true\nsbs_mode_enabled=false\n")
    assert vx.driver_sbs_problem(st, 102) is None
    assert "not running" in vx.driver_sbs_problem(st, 200)
    st["sbs_mode_enabled"] = "true"
    assert "already" in vx.driver_sbs_problem(st, 100)


def test_session_kind():
    assert vx.session_kind({"DISPLAY": ":0"}) == "x11"
    assert vx.session_kind({"DISPLAY": ":0", "XDG_SESSION_TYPE": "wayland"}) == "wayland"
    assert vx.session_kind({"DISPLAY": ":0", "GAMESCOPE_WAYLAND_DISPLAY": "gamescope-0"}) == "gamescope"
    assert vx.session_kind({"XDG_CURRENT_DESKTOP": "gamescope"}) == "gamescope"


def test_eye_layout():
    # The default gap: 4x, and each eye exactly in the middle of its 1920x1080 half.
    assert vx.eye_layout(96) == (4, 1536, 896, 0)
    # No gap: still 4x, but each eye is 192 px toward the middle.
    assert vx.eye_layout(0) == (4, 1536, 896, 192)
    # A wider gap moves the eyes outward.
    assert vx.eye_layout(104)[3] == -16
    # Past 192 the frame no longer fits at 4x.
    assert vx.eye_layout(192)[0] == 4
    assert vx.eye_layout(196)[0] == 3
    assert "centered in its half" in vx.describe_layout(96, "integer")
    assert "192 px toward the middle" in vx.describe_layout(0, "integer")


def test_retroarch_separation_steps():
    assert [vx.retroarch_separation(s) for s in (0, 95, 96, 98, 300)] == [0, 96, 96, 96, 256]


def test_retroarch_options_keep_the_users_own():
    base = 'vb_cpu_emulation = "accurate"\nvb_3dmode = "anaglyph"\nvb_color_mode = "black & white"\n'
    t = vx.retroarch_options(base, 96, "red", "integer")
    assert t.splitlines() == [
        'vb_cpu_emulation = "accurate"',
        'vb_3dmode = "side-by-side"',
        'vb_color_mode = "black & red"',
        'vb_sidebyside_separation = "96"',
        'vb_vr = "disabled"',
    ]
    assert 'vb_sidebyside_separation = "0"' in vx.retroarch_options("", 96, "red", "crop")


def test_retroarch_config():
    t = vx.retroarch_config("/tmp/o.cfg", 1, "integer")
    for line in ('config_save_on_exit = "false"', 'video_monitor_index = "2"',
                 'video_scale_integer = "true"', 'video_scale_integer_scaling = "0"',
                 'aspect_ratio_index = "22"', 'core_options_path = "/tmp/o.cfg"',
                 'global_core_options = "true"', 'game_specific_options = "false"'):
        assert line in t.splitlines()
    assert 'video_monitor_index = "0"' in vx.retroarch_config("/o", None, "integer")
    assert 'video_scale_integer_scaling = "1"' in vx.retroarch_config("/o", 0, "crop")
    t = vx.retroarch_config("/o", 0, "stretch")
    assert 'aspect_ratio_index = "24"' in t and 'video_scale_integer = "false"' in t


def test_mednafen_settings():
    t = vx.mednafen_settings(96, "red", "integer", True, 1).splitlines()
    for line in ("vb.3dmode sidebyside", "vb.sidebyside.separation 96", "vb.3dreverse 1",
                 "vb.default_color 0xFF0000", "vb.stretch aspect_int", "video.fs 1",
                 "video.fs.display 1"):
        assert line in t
    t = vx.mednafen_settings(96, "white", "stretch", False, None).splitlines()
    assert "vb.sidebyside.separation 0" in t and "vb.stretch full" in t
    assert "video.fs.display -1" in t and "vb.3dreverse 0" in t


def test_pick_emulator():
    assert vx.pick_emulator("auto", False, True, True) == ("retroarch", None)
    assert vx.pick_emulator("auto", False, False, True) == ("mednafen", None)
    assert vx.pick_emulator("auto", True, True, True) == ("mednafen", None)
    assert vx.pick_emulator("auto", False, False, False) == ("retroarch", None)
    name, why = vx.pick_emulator("retroarch", True, True, True)
    assert name is None and "eye swap" in why
    assert vx.pick_emulator("mednafen", True, True, True) == ("mednafen", None)


def _fake(tmp_path, name):
    exe = tmp_path / name
    exe.write_text("#!/bin/sh\nexit 0\n")
    exe.chmod(0o755)
    return str(exe)


def test_retroarch_run_writes_only_session_files(tmp_path, monkeypatch, capfd):
    cfg = tmp_path / "config"
    core = cfg / "retroarch" / "cores" / vx.CORE_FILE
    core.parent.mkdir(parents=True)
    core.write_bytes(b"vb_sidebyside_separation")
    user_cfg = cfg / "retroarch" / "retroarch.cfg"
    user_cfg.write_text('video_fullscreen = "false"\n')
    rom = tmp_path / "game.vb"
    rom.write_text("")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(cfg))
    monkeypatch.setenv("XRD_XRDRIVER_DIR", str(tmp_path / "nodriver"))
    rc = vx.main(["--no-place", "--retroarch", _fake(tmp_path, "retroarch"), str(rom)])
    assert rc == 0
    assert user_cfg.read_text() == 'video_fullscreen = "false"\n'
    sdir = cfg / "retroarch" / "virtualboy-xr"
    assert 'vb_3dmode = "side-by-side"' in (sdir / "options.cfg").read_text()
    assert f'core_options_path = "{sdir / "options.cfg"}"' in (sdir / "session.cfg").read_text()
    assert "each eye 1536x896 at 4x, centered in its half" in capfd.readouterr().err


def test_mednafen_run_and_swap(tmp_path, monkeypatch):
    rom = tmp_path / "game.vb"
    rom.write_text("")
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("XRD_XRDRIVER_DIR", str(tmp_path / "nodriver"))
    rc = vx.main(["--no-place", "--swap-eyes", "--emulator", "mednafen",
                  "--mednafen", _fake(tmp_path, "mednafen"), str(rom)])
    assert rc == 0
    t = (tmp_path / "cache" / "virtualboy-xr" / "mednafen-session.cfg").read_text()
    assert "vb.3dreverse 1" in t
    assert vx.main(["--no-place", "--swap-eyes", "--emulator", "retroarch", str(rom)]) == 2


def test_portable_appimage_config_folder(tmp_path):
    exe = _fake(tmp_path, "RetroArch.AppImage")
    assert vx.find_retroarch(exe)[1].endswith(os.path.join(".config", "retroarch"))
    (tmp_path / "RetroArch.AppImage.home").mkdir()
    assert vx.find_retroarch(exe)[1] == str(tmp_path / "RetroArch.AppImage.home" / ".config" / "retroarch")


def test_old_core_falls_back_to_crop(tmp_path, monkeypatch, capfd):
    cfg = tmp_path / "config"
    core = cfg / "retroarch" / "cores" / vx.CORE_FILE
    core.parent.mkdir(parents=True)
    core.write_bytes(b"\x7fELF vb_3dmode vb_color_mode")
    assert not vx.core_has_separation(str(core))
    rom = tmp_path / "game.vb"
    rom.write_text("")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(cfg))
    monkeypatch.setenv("XRD_XRDRIVER_DIR", str(tmp_path / "nodriver"))
    assert vx.main(["--no-place", "--retroarch", _fake(tmp_path, "retroarch"), str(rom)]) == 0
    sdir = cfg / "retroarch" / "virtualboy-xr"
    assert 'video_scale_integer_scaling = "1"' in (sdir / "session.cfg").read_text()
    assert 'vb_sidebyside_separation = "0"' in (sdir / "options.cfg").read_text()
    assert "too old" in capfd.readouterr().err
    core.write_bytes(b"\x7fELF vb_sidebyside_separation")
    assert vx.core_has_separation(str(core))


def test_shortcut(tmp_path, monkeypatch):
    assert vx.shortcut_title("/roms/Mario's Tennis (Japan, USA).zip") == "Mario's Tennis"
    assert vx.shortcut_options(["--color", "white", "--steam-shortcut", "g.vb"]) == ["--color", "white"]
    rom = tmp_path / "Red Alarm (USA).vb"
    rom.write_text("")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("PATH", str(tmp_path / "nothing"))
    assert vx.main(["--color", "white", "--steam-shortcut", str(rom)]) == 0
    script = tmp_path / "data" / "virtualboy-xr" / "shortcuts" / "Red Alarm (3D)"
    body = script.read_text()
    assert body.startswith("#!/bin/sh\n")
    assert f"--color white '{rom}'" in body or f"--color white {rom}" in body
    assert os.access(script, os.X_OK)


def test_being_stopped_by_steam_stops_the_emulator_and_switches_the_glasses_back(tmp_path):
    pidfile = tmp_path / "pid"
    exe = tmp_path / "mednafen"
    # Only the start with the game writes the file: the launcher may ask for the version first.
    exe.write_text(f"#!/bin/sh\ncase \"$*\" in *game.vb*) ;; *) exit 0 ;; esac\n"
                   f"echo $$ > {pidfile}\nexec sleep 60\n")
    exe.chmod(0o755)
    game = tmp_path / "game.vb"
    game.write_text("")
    driver = tmp_path / "driver"
    driver.mkdir()
    (driver / "xr_driver_state").write_text(
        f"heartbeat={int(time.time())}\nsbs_mode_supported=true\nsbs_mode_enabled=false\n")
    env = {k: v for k, v in os.environ.items() if k != "SteamVirtualGamepadInfo"}
    env.update(HOME=str(tmp_path), XDG_CONFIG_HOME=str(tmp_path / "config"),
               XDG_CACHE_HOME=str(tmp_path / "cache"), XRD_XRDRIVER_DIR=str(driver))
    p = subprocess.Popen([_path, "--no-place", "--emulator", "mednafen", "--mednafen", str(exe), str(game)],
                         env=env, stderr=subprocess.PIPE, text=True)
    for _ in range(200):
        if pidfile.exists() and pidfile.read_text().strip():
            break
        time.sleep(0.05)
    child = int(pidfile.read_text())
    assert (driver / "xr_driver_control").read_text() == "sbs_mode=enable\n"
    p.send_signal(signal.SIGTERM)
    _, err = p.communicate(timeout=30)
    assert (driver / "xr_driver_control").read_text() == "sbs_mode=disable\n", err
    assert not os.path.exists(f"/proc/{child}")
