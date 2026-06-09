from workframe import console


def test_configure_console_viewport_sets_requested_window_without_maximizing(monkeypatch):
    commands = []

    monkeypatch.setattr(console.os, "name", "nt")

    def record_command(command):
        commands.append(command)
        return 0

    monkeypatch.setattr(console.os, "system", record_command)

    viewport = console.configure_console_viewport(120, 36)

    assert commands == ["mode con: cols=120 lines=36"]
    assert viewport == (120, 36)
    assert not hasattr(console, "_maximize_console_window")


def test_configure_console_viewport_falls_back_when_mode_command_fails(monkeypatch):
    commands = []

    monkeypatch.setattr(console.os, "name", "nt")

    def fail_command(command):
        commands.append(command)
        return 1

    monkeypatch.setattr(console.os, "system", fail_command)

    viewport = console.configure_console_viewport(120, 36)

    assert commands == [
        "mode con: cols=120 lines=36",
        "mode con: cols=100 lines=28",
    ]
    assert viewport == (100, 28)
