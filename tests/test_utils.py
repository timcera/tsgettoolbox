# Standard library imports
import datetime

# Third party imports
import pytest

# First party imports
from tsgettoolbox import utils
from tsgettoolbox.ulmo import util


@pytest.mark.parametrize("existing_file", [False, True])
def test_read_netrc_optional_missing(tmp_path, monkeypatch, existing_file):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    netrcpath = tmp_path / ".netrc"
    if existing_file:
        netrcpath.write_text(
            "machine other login user password key\n", encoding="ascii"
        )

    with pytest.warns(UserWarning, match="rate limits"):
        assert utils.read_netrc("api.waterdata.usgs.gov", optional=True) == (None, None)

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

    assert utils.read_netrc("api.waterdata.usgs.gov", optional=True) == ("user", "key")


def test_read_netrc_required_still_prompts(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    monkeypatch.setattr("builtins.input", lambda _: "user")
    monkeypatch.setattr(utils.getpass, "getpass", lambda _: "key")

    assert utils.read_netrc("urs.earthdata.nasa.gov") == ("user", "key")


def test_read_netrc_optional_missing_password(tmp_path, monkeypatch):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    (tmp_path / ".netrc").write_text(
        "machine api.waterdata.usgs.gov login user\n", encoding="ascii"
    )

    with pytest.warns(UserWarning, match="rate limits"):
        assert utils.read_netrc("api.waterdata.usgs.gov", optional=True) == (
            "user",
            None,
        )


@pytest.mark.parametrize(
    ("entry_suffix", "terminator"),
    [("", "''"), ("machine other login other password key\n", "'machine'")],
)
def test_read_netrc_optional_missing_password_netrc_parse_error(
    tmp_path, monkeypatch, entry_suffix, terminator
):
    monkeypatch.setattr(utils.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(utils.platform, "system", lambda: "Linux")
    netrcpath = tmp_path / ".netrc"
    netrcpath.write_text(
        f"machine api.waterdata.usgs.gov login user\n{entry_suffix}",
        encoding="ascii",
    )

    def raise_missing_password_error(_):
        raise utils.NetrcParseError(
            "malformed machine entry api.waterdata.usgs.gov "
            f"terminated by {terminator}",
            str(netrcpath),
            2,
        )

    monkeypatch.setattr(utils, "netrc", raise_missing_password_error)
    with pytest.warns(UserWarning, match="rate limits"):
        assert utils.read_netrc("api.waterdata.usgs.gov", optional=True) == (
            "user",
            None,
        )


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
