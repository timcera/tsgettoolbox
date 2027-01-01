# Standard library imports
import datetime
import os
import sys

# Third party imports
import pytest

# First party imports
from tsgettoolbox import utils
from tsgettoolbox.ulmo import util


@pytest.mark.parametrize("existing_file", [False, True])
def test_read_netrc_optional_missing(tmp_path, monkeypatch, existing_file):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)
    netrcpath = tmp_path / ".netrc"
    if existing_file:
        netrcpath.write_text(
            "machine other login user password key\n", encoding="ascii"
        )

    with pytest.warns(UserWarning, match="rate limits"):
        assert utils.read_netrc("api.waterdata.usgs.gov") == (None, None)

    if existing_file:
        assert netrcpath.read_text(encoding="ascii") == (
            "machine other login user password key\n"
        )
    else:
        assert not netrcpath.exists()


def test_read_netrc_optional_credentials(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    (tmp_path / ".netrc").write_text(
        "machine api.waterdata.usgs.gov login user password key\n", encoding="ascii"
    )

    assert utils.read_netrc("api.waterdata.usgs.gov") == ("user", "key")


def test_read_netrc_required_still_prompts(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: True)
    usernames = iter(["", "user"])
    passwords = iter(["", "key"])
    monkeypatch.setattr("builtins.input", lambda _: next(usernames))
    monkeypatch.setattr(utils.getpass, "getpass", lambda _: next(passwords))

    assert utils.read_netrc("urs.earthdata.nasa.gov") == ("user", "key")
    assert utils.read_netrc("urs.earthdata.nasa.gov") == ("user", "key")


def test_read_netrc_required_noninteractive(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)

    with pytest.raises(RuntimeError, match="Credentials.*required"):
        utils.read_netrc("urs.earthdata.nasa.gov")
    assert not (tmp_path / ".netrc").exists()


@pytest.mark.parametrize("existing_netrc", [False, True])
def test_read_netrc_migrates_ncei_token(tmp_path, monkeypatch, existing_netrc):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(config_dir))
    config = config_dir / "config.ini"
    contents = "[ncei_cdo]\napi_key = legacy-token\n"
    config.write_text(contents, encoding="ascii")
    netrcpath = tmp_path / ".netrc"
    if existing_netrc:
        existing_contents = (
            "# Keep this comment\nmachine other login user password key\n"
        )
        netrcpath.write_text(existing_contents, encoding="ascii")

    with pytest.warns(UserWarning, match="migrated"):
        assert utils.read_netrc("www.ncdc.noaa.gov") == ("ncei", "legacy-token")

    assert utils.netrc(str(netrcpath)).authenticators("www.ncdc.noaa.gov")[2] == (
        "legacy-token"
    )
    if existing_netrc:
        assert netrcpath.read_text(encoding="ascii").startswith(existing_contents)
        assert utils.netrc(str(netrcpath)).authenticators("other") == (
            "user",
            "" if sys.version_info >= (3, 11) else None,
            "key",
        )
    assert config.read_text(encoding="ascii") == contents
    if os.name == "posix":
        assert netrcpath.stat().st_mode & 0o077 == 0


def test_read_netrc_ncei_uses_netrc_first(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)
    netrcpath = tmp_path / ".netrc"
    netrcpath.write_text(
        "machine www.ncdc.noaa.gov password netrc-token\n", encoding="ascii"
    )
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(tmp_path))
    (tmp_path / "config.ini").write_text("[broken", encoding="ascii")

    assert utils.read_netrc("www.ncdc.noaa.gov") == ("", "netrc-token")


def test_read_netrc_ncei_does_not_use_default_credentials(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(tmp_path))
    (tmp_path / ".netrc").write_text(
        "default login other password unrelated\n", encoding="ascii"
    )
    (tmp_path / "config.ini").write_text(
        "[ncei_cdo]\napi_key = legacy-token\n", encoding="ascii"
    )

    with pytest.warns(UserWarning, match="migrated"):
        assert utils.read_netrc("www.ncdc.noaa.gov") == ("ncei", "legacy-token")
    assert utils.read_netrc("www.ncdc.noaa.gov") == ("ncei", "legacy-token")


@pytest.mark.skipif(sys.version_info < (3, 11), reason="Python 3.10 rejects this netrc")
def test_read_netrc_ncei_migrates_over_missing_password(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(tmp_path))
    netrcpath = tmp_path / ".netrc"
    original = "machine www.ncdc.noaa.gov login existing\n"
    netrcpath.write_text(original, encoding="ascii")
    (tmp_path / "config.ini").write_text(
        "[ncei_cdo]\napi_key = legacy-token\n", encoding="ascii"
    )

    with pytest.warns(UserWarning, match="migrated"):
        assert utils.read_netrc("www.ncdc.noaa.gov") == ("existing", "legacy-token")
    assert netrcpath.read_text(encoding="ascii").startswith(original)
    assert utils.read_netrc("www.ncdc.noaa.gov") == ("existing", "legacy-token")


@pytest.mark.parametrize("legacy_key", [None, "", "ReplaceThisStringWithYourKey"])
def test_read_netrc_ncei_required_noninteractive(tmp_path, monkeypatch, legacy_key):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(tmp_path))
    if legacy_key is not None:
        (tmp_path / "config.ini").write_text(
            f"[ncei_cdo]\napi_key = {legacy_key}\n", encoding="ascii"
        )

    with pytest.raises(RuntimeError, match="required"):
        utils.read_netrc("www.ncdc.noaa.gov")
    assert not (tmp_path / ".netrc").exists()


def test_read_netrc_ncei_prompts_for_token(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(tmp_path))
    token = "new-token" if sys.version_info < (3, 11) else 'new token "quoted" \\ value'
    tokens = iter(["", token])
    monkeypatch.setattr(utils.getpass, "getpass", lambda _: next(tokens))

    expected = ("ncei", token)
    assert utils.read_netrc("www.ncdc.noaa.gov") == expected
    assert utils.read_netrc("www.ncdc.noaa.gov") == expected


@pytest.mark.skipif(sys.version_info >= (3, 11), reason="Python 3.10 netrc format")
def test_read_netrc_ncei_rejects_unrepresentable_token(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(utils, "user_config_dir", lambda *_: str(tmp_path))
    monkeypatch.setattr(utils.getpass, "getpass", lambda _: "invalid token")

    with pytest.raises(ValueError, match="cannot safely store"):
        utils.read_netrc("www.ncdc.noaa.gov")
    assert not (tmp_path / ".netrc").exists()


@pytest.mark.parametrize(
    "entry_suffix", ["", "machine other login other password key\n"]
)
def test_read_netrc_optional_missing_password(tmp_path, monkeypatch, entry_suffix):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    netrcpath = tmp_path / ".netrc"
    contents = f"machine api.waterdata.usgs.gov login user\n{entry_suffix}"
    netrcpath.write_text(contents, encoding="ascii")

    with pytest.warns(UserWarning, match="rate limits"):
        assert utils.read_netrc("api.waterdata.usgs.gov") == (
            None if sys.version_info < (3, 11) else "user",
            None,
        )
    assert netrcpath.read_text(encoding="ascii") == contents


@pytest.mark.parametrize("token", ["", "key"])
def test_read_netrc_usgs_interactive(tmp_path, monkeypatch, token):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr(utils.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _: "user")
    monkeypatch.setattr(utils.getpass, "getpass", lambda _: token)

    if token:
        assert utils.read_netrc("api.waterdata.usgs.gov") == ("user", token)
        assert utils.read_netrc("api.waterdata.usgs.gov") == ("user", token)
    else:
        with pytest.warns(UserWarning, match="rate limits"):
            assert utils.read_netrc("api.waterdata.usgs.gov") == ("user", None)
        assert not (tmp_path / ".netrc").exists()


@pytest.mark.parametrize("contents", ["bad-token\n", "machine other bad-token value\n"])
def test_read_netrc_malformed_file(tmp_path, monkeypatch, contents):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    netrcpath = tmp_path / ".netrc"
    netrcpath.write_text(contents, encoding="ascii")

    with pytest.raises(utils.NetrcParseError):
        utils.read_netrc("api.waterdata.usgs.gov")
    assert netrcpath.read_text(encoding="ascii") == contents


@pytest.mark.skipif(sys.version_info >= (3, 11), reason="Python 3.10 parser behavior")
def test_read_netrc_python310_other_missing_password(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    netrcpath = tmp_path / ".netrc"
    contents = "machine other login user\n"
    netrcpath.write_text(contents, encoding="ascii")

    with pytest.raises(utils.NetrcParseError):
        utils.read_netrc("api.waterdata.usgs.gov")
    assert netrcpath.read_text(encoding="ascii") == contents


def test_convert_date_from_string():
    compare_dates = [
        ("2011-12-31", datetime.date(2011, 12, 31)),
        ("12/31/2011", datetime.date(2011, 12, 31)),
        ("2012-02-29", datetime.date(2012, 2, 29)),
        ("2012-2-29", datetime.date(2012, 2, 29)),
        ("2/29/2012", datetime.date(2012, 2, 29)),
        ("02/29/2012", datetime.date(2012, 2, 29)),
        ("2013-01-01", datetime.date(2013, 1, 1)),
    ]

    for test_str, test_date in compare_dates:
        date = util.convert_date(test_str)
        assert date == test_date


def test_convert_date_from_date():
    compare_dates = [
        datetime.date(2011, 12, 31),
        datetime.date(2012, 2, 29),
        datetime.date(2013, 1, 1),
    ]

    for test_date in compare_dates:
        date = util.convert_date(test_date)
        assert date == test_date


def test_convert_date_from_datetime():
    compare_dates = [
        (
            datetime.datetime(2011, 12, 31, 20, tzinfo=datetime.timezone.utc),
            datetime.date(2011, 12, 31),
        ),
        (
            datetime.datetime(2011, 12, 31, 0, 0, 0, tzinfo=datetime.timezone.utc),
            datetime.date(2011, 12, 31),
        ),
        (
            datetime.datetime(2011, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc),
            datetime.date(2011, 12, 31),
        ),
    ]

    for test_datetime, test_date in compare_dates:
        date = util.convert_date(test_datetime)
        assert date == test_date


def test_convert_datetime_from_string():
    compare_datetimes = [
        ("2011-12-31", datetime.datetime(2011, 12, 31, tzinfo=datetime.timezone.utc)),
        (
            "2011-12-31 4:28",
            datetime.datetime(2011, 12, 31, 4, 28, tzinfo=datetime.timezone.utc),
        ),
        (
            "2011-12-31 4:28:15",
            datetime.datetime(2011, 12, 31, 4, 28, 15, tzinfo=datetime.timezone.utc),
        ),
        ("12/31/2011", datetime.datetime(2011, 12, 31, tzinfo=datetime.timezone.utc)),
        (
            "12/31/2011 1:30:29",
            datetime.datetime(2011, 12, 31, 1, 30, 29, tzinfo=datetime.timezone.utc),
        ),
        (
            "12/31/2011 01:30:29",
            datetime.datetime(2011, 12, 31, 1, 30, 29, tzinfo=datetime.timezone.utc),
        ),
        (
            "12/31/2011 01:30",
            datetime.datetime(2011, 12, 31, 1, 30, 0, tzinfo=datetime.timezone.utc),
        ),
        ("2012-02-29", datetime.datetime(2012, 2, 29, tzinfo=datetime.timezone.utc)),
        ("2012-2-29", datetime.datetime(2012, 2, 29, tzinfo=datetime.timezone.utc)),
        ("2/29/2012", datetime.datetime(2012, 2, 29, tzinfo=datetime.timezone.utc)),
        ("02/29/2012", datetime.datetime(2012, 2, 29, tzinfo=datetime.timezone.utc)),
        ("2013-01-01", datetime.datetime(2013, 1, 1, tzinfo=datetime.timezone.utc)),
    ]

    for test_str, test_datetime in compare_datetimes:
        converted = util.convert_datetime(test_str)
        assert converted == test_datetime


def test_convert_datetime_from_datetime():
    compare_datetimes = [
        datetime.datetime(2011, 12, 31, tzinfo=datetime.timezone.utc),
        datetime.datetime(2011, 12, 31, 3, 30, tzinfo=datetime.timezone.utc),
        datetime.datetime(2011, 12, 31, 1, 30, 19, tzinfo=datetime.timezone.utc),
        datetime.datetime(2011, 12, 31, 0, 0, 1, tzinfo=datetime.timezone.utc),
        datetime.datetime(2012, 2, 29, tzinfo=datetime.timezone.utc),
        datetime.datetime(2013, 1, 1, tzinfo=datetime.timezone.utc),
    ]

    for test_datetime in compare_datetimes:
        converted = util.convert_datetime(test_datetime)
        assert converted == test_datetime


def test_convert_datetime_from_date():
    compare_datetimes = [
        (
            datetime.date(2011, 12, 31),
            datetime.datetime(2011, 12, 31, 0, 0, 0, tzinfo=datetime.timezone.utc),
        )
    ]

    for test_date, test_datetime in compare_datetimes:
        converted = util.convert_datetime(test_date)
        assert converted == test_datetime
