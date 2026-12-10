from equicast_desktop._config._loader import _CONFIG_FILE, _load_config


def test_settings_are_read_from_the_shipped_file() -> None:
    assert _CONFIG_FILE.is_file()
    config = _load_config()

    assert set(config) == {"general", "window", "loading"}
    assert config["general"]["title"] == "equiCast"
    assert config["loading"]["theme"] == "dark"


def test_settings_are_read_once() -> None:
    assert _load_config() is _load_config()
