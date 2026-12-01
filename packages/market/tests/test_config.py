import equicast_market.config as config
import equicast_market.icons as icons
import equicast_market.images as images


def test_timeout_is_a_positive_number() -> None:
    assert isinstance(config.TIMEOUT_SECONDS, int | float)
    assert not isinstance(config.TIMEOUT_SECONDS, bool)
    assert config.TIMEOUT_SECONDS > 0


def test_timeout_is_five_seconds() -> None:
    assert config.TIMEOUT_SECONDS == 5


def test_module_only_holds_settings() -> None:
    public = {name for name in vars(config) if not name.startswith("_")}
    assert public == {"TIMEOUT_SECONDS"}


def test_downloaders_share_the_same_timeout() -> None:
    assert icons.TIMEOUT_SECONDS == config.TIMEOUT_SECONDS
    assert images.TIMEOUT_SECONDS == config.TIMEOUT_SECONDS
