"""
tsgettoolbox utility functions.
"""

# Standard library imports
import configparser as cp
import contextlib
import datetime
import getpass
import io
import os
import platform
import shlex
import sys
import textwrap
import time
import warnings
import xml
from multiprocessing import Pool
from netrc import NetrcParseError, netrc
from pathlib import Path

# Third party imports
import cftime
import numpy as np
import pandas as pd
import requests
from haversine import haversine_vector
from platformdirs import user_cache_path, user_config_dir
from pydap.client import open_url
from requests.adapters import HTTPAdapter, Retry
from siphon.ncss import NCSS

# Local folder imports
from .toolbox_utils.src.toolbox_utils import tsutils

try:
    # Third party imports
    from pydantic import validate_call
except ImportError:
    # Third party imports
    from pydantic import validate_arguments as validate_call

__all__ = []


def _netrc_login_without_password(netrcpath, machine):
    """Get a login from a machine entry rejected for lacking a password."""
    login = None
    with open(netrcpath, encoding="ascii") as fpnetrc:
        lexer = shlex.shlex(fpnetrc)
        lexer.wordchars += r"""!"#$%&'()*+,-./:;<=>?@[\]^_`{|}~"""
        lexer.commenters = lexer.commenters.replace("#", "")

        token = lexer.get_token()
        while token:
            if token == "machine":
                entry_machine = lexer.get_token()
            elif token == "default":
                entry_machine = "default"
            elif token == "macdef":
                lexer.get_token()
                while True:
                    line = lexer.instream.readline()
                    if not line or line == "\n":
                        break
                token = lexer.get_token()
                continue
            else:
                token = lexer.get_token()
                continue

            while True:
                token = lexer.get_token()
                if token in ("", "machine", "default", "macdef"):
                    if entry_machine == machine:
                        return login
                    lexer.push_token(token)
                    break
                if token in ("login", "user", "account", "password"):
                    value = lexer.get_token()
                    if entry_machine == machine:
                        if token in ("login", "user"):
                            login = value
                        elif token == "password":
                            return None

            token = lexer.get_token()

    return None


def set_cache_env(src_name):
    """Set cache directory."""
    cache_path = user_cache_path("tsgettoolbox")
    os.environ["HYRIVER_CACHE_NAME"] = str(
        cache_path / f"aiohttp_cache_{src_name}.sqlite"
    )

    # Set cache expiration to 7 days (in seconds) does not clean up the cache,
    # just sets the expiration time for cached items.
    os.environ["HYRIVER_CACHE_EXPIRE"] = "604800"  # 7 days in seconds

    if cache_path.exists():
        now = time.time()
        # Clean up cache files older than 8 days.
        max_age_days = 8
        for item in cache_path.rglob("*"):
            if item.is_file():
                age_days = (now - item.stat().st_mtime) / 86400
                if age_days > max_age_days:
                    item.unlink()


def read_netrc(machine, optional=False):
    """Read machine credentials from netrc, prompting if required and missing.

    If optional is True, missing credentials instead produce a rate-limit
    warning and return None for the missing values without prompting.
    """
    netrcfile = "_netrc" if platform.system() == "Windows" else ".netrc"
    netrcpath = Path.home() / netrcfile
    if not netrcpath.exists():
        if optional:
            warnings.warn(
                f"No credentials found for '{machine}'; requests may be subject "
                "to rate limits.",
                UserWarning,
                stacklevel=2,
            )
            return None, None
        with open(netrcpath, "w", encoding="ascii") as fpnetrc:
            fpnetrc.write("")
    try:
        nrc = netrc(str(netrcpath))
    except NetrcParseError as exc:
        parse_error = str(exc)
        error_prefix = f"malformed machine entry {machine} terminated by "
        terminator = (
            parse_error[len(error_prefix) :].split(" ", 1)[0]
            if parse_error.startswith(error_prefix)
            else None
        )
        valid_terminators = {"''", "'machine'", "'default'", "'macdef'"}
        if not optional or terminator not in valid_terminators:
            raise
        auths = (_netrc_login_without_password(netrcpath, machine), None, None)
    else:
        auths = nrc.authenticators(machine)

    if optional and (auths is None or not auths[2]):
        warnings.warn(
            f"No credentials found for '{machine}'; requests may be subject "
            "to rate limits.",
            UserWarning,
            stacklevel=2,
        )
        return (auths[0] if auths is not None else None), None

    if auths is None:
        if machine == "urs.earthdata.nasa.gov":
            print(
                textwrap.dedent(
                    f"""\
                    *
                    * To access NASA Earthdata services you need to create a free
                    * account at https://urs.earthdata.nasa.gov/users/new
                    *
                    * After creating your account you can enter your credentials
                    * below to have them stored in
                    * '{netrcpath}'
                    * file for future use.
                    *
                    """
                ),
                file=sys.stderr,
            )
        elif machine == "api.waterdata.usgs.gov":
            print(
                textwrap.dedent(
                    f"""\
                    *
                    * To access USGS Water Data for the Nation services you
                    * need to create a free * account at
                    * https://api.waterdata.usgs.gov/signup
                    *
                    * After creating your account you can enter your credentials
                    * below to have them stored in
                    * '{netrcpath}'
                    * file for future use.
                    *
                    """
                ),
                file=sys.stderr,
            )

        if machine == "urs.earthdata.nasa.gov":
            username = input(f"Username for '{machine}': ")
            password = getpass.getpass(f"Password for '{machine}': ")
        elif machine == "api.waterdata.usgs.gov":
            username = input(f"E-mail for '{machine}': ")
            password = getpass.getpass(f"Token for '{machine}': ")

        nrc.hosts[machine] = (username, None, password)
        with open(netrcpath, "w", encoding="ascii") as fpnetrc:
            fpnetrc.write(repr(nrc))
        os.chmod(netrcpath, 0o600)

    nrc = netrc(str(netrcpath))
    auths = nrc.authenticators(machine)
    return auths[0], auths[2]


def read_api_key(service):
    """Read API key from file if exists else create key place holder."""
    dirs = user_config_dir("tsgettoolbox", "tsgettoolbox")
    if not os.path.exists(dirs):
        os.makedirs(dirs)
    configfile = os.path.join(dirs, "config.ini")
    if not os.path.exists(configfile):
        with open(configfile, "w", encoding="ascii") as fpconfig:
            fpconfig.write(
                textwrap.dedent(
                    f"""\

                    [{service}]
                    api_key = ReplaceThisStringWithYourKey

                    """
                )
            )
    # Make sure read only by user.
    os.chmod(configfile, 0o600)

    inifile = cp.ConfigParser()
    with open(configfile, "r+", encoding="ascii") as fpconfig:
        inifile.read_file(fpconfig)

    try:
        api_key = inifile.get(service, "api_key")
    except KeyError:
        with open(configfile, "a", encoding="ascii") as fpconfig:
            fpconfig.write(
                textwrap.dedent(
                    f"""\

                    [{service}]
                    api_key = ReplaceThisStringWithYourKey

                    """
                )
            )
        api_key = "ReplaceThisStringWithYourKey"

    with open(configfile, "r+", encoding="ascii") as fpconfig:
        inifile.read_file(fpconfig)
    api_key = inifile.get(service, "api_key")
    if api_key == "ReplaceThisStringWithYourKey":
        raise ValueError(
            textwrap.dedent(f"""\
                *
                * Need to edit '{configfile}'
                * to add your API key that you got from
                * '{service}'.
                *
                """)
        )

    return api_key


def requests_retry_session(
    retries=3,
    backoff_factor=0.1,
    status_forcelist=(429, 500, 502, 503, 504),
    session=None,
):
    """Retry requests session."""
    session = session or requests.Session()
    retry = Retry(
        total=retries,
        read=retries,
        connect=retries,
        backoff_factor=backoff_factor,
        status_forcelist=status_forcelist,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    return session


def read_csv(filename):
    """Read csv file."""
    req = requests_retry_session().get(filename)
    try:
        req.raise_for_status()
        return pd.read_csv(
            io.StringIO(req.content.decode("utf-8")),
            low_memory=False,
            parse_dates=True,
            converters={"REPORT_TYPE": str.strip},
        )
    except requests.exceptions.HTTPError:
        return pd.DataFrame()


def file_downloader(baseurl, station, startdate=None, enddate=None):
    """Generic NCEI/NOAA file downloader."""
    if startdate:
        startdate = pd.to_datetime(startdate)
    else:
        startdate = pd.to_datetime("1901-01-01")
    enddate = (
        pd.to_datetime(enddate)
        if enddate
        else datetime.datetime.now(tz=datetime.timezone.utc)
    )
    station = station.split(":")[-1]
    urls = []
    for year in range(startdate.year, enddate.year + 1):
        url = baseurl.format(station=station, year=year)
        urls.append(url)

    with Pool(processes=os.cpu_count()) as pool:
        # have your pool map the file names to dataframes
        df_list = pool.map(read_csv, urls)

    final = pd.concat(df_list)
    final = final.set_index("DATE")
    final.index.name = "Datetime"
    final.index = pd.to_datetime(final.index)
    final = final.sort_index()
    return final[startdate:enddate]


def dapdownloader(url: str, lat, lon, var, start_date=None, end_date=None):
    """Download data from a OpenDAP server using NCSS."""
    for u in tsutils.make_list(url):
        with contextlib.suppress(xml.etree.ElementTree.ParseError):
            ncss = NCSS(u.format(**locals()))
            break
    avail_vars = list(ncss.variables)
    var = tsutils.make_list(var)
    lat = tsutils.make_list(lat)
    lon = tsutils.make_list(lon)

    if not var:
        var = avail_vars
    else:
        nvar = []
        for i in avail_vars:
            nvar.extend(i for j in var if i.lower() == j.lower())
        var = nvar

    query = ncss.query()

    if start_date is None:
        start_date = datetime.datetime(1, 1, 1, tzinfo=datetime.timezone.utc)
    if end_date is None:
        end_date = datetime.datetime(9999, 1, 1, tzinfo=datetime.timezone.utc)
    query.time_range(start_date, end_date)
    query.variables(*var)

    if len(lon) == 2 and len(lat) == 2:
        query.lonlat_box(lon[0], lon[1], lat[0], lat[1])
    else:
        query.lonlat_point(lon[0], lat[0])

    ncss.validate_query(query)

    data = ncss.get_data(query)

    # Sometimes the variable name is different.  Remove all the other keys to
    # arrive at the variable name.

    ndf = pd.DataFrame()
    for v in var:
        standard_name = avail_vars[v]["standard_name"]
        lname = avail_vars[v]["lname"]

        meta = ncss.metadata.variables[standard_name]["attributes"]
        scale_factor = meta.get("scale_factor", [1.0])[0]
        offset = meta.get("add_offset", [0.0])[0]
        missing_value = meta.get("missing_value", [None])[0]

        units = meta["units"]
        units = units.replace(" per ", "/")
        units = units.replace("millimeters", "mm")
        units = units.replace("square meter", "m^2")
        units = units.replace("meters", "m")
        units = units.replace("second", "s")
        units = units.replace("Percent", "%")
        units = units.replace("deg C", "degC")

        tdf = (
            pd.DataFrame(data[standard_name], index=data["date"]) * scale_factor
            + offset
        )
        tdf[tdf == missing_value] = None
        tdf.columns = [f"{lname}:{units}"]
        ndf = ndf.join(tdf, how="outer")
    return ndf


@validate_call
def opendap(
    url: str,
    lat: float,
    lon: float,
    variable_map,
    variables=None,
    start_date=None,
    end_date=None,
    time_name="date",
    missing_value=None,
    lat_name="lat",
    lon_name="lon",
    single_var_url=False,
    tzname="UTC",
):
    """Read data from a OpenDAP server using pydap."""
    if variables is None:
        variables = sorted(variable_map.keys())
    else:
        variables = tsutils.make_list(variables)
        for variable in variables:
            if variable not in variable_map:
                raise ValueError(
                    tsutils.error_wrapper(
                        f"""
                        The variable "{variable}" is not available from this
                        service.  The available variables are
                        "{variable_map.keys()}".
                        """
                    )
                )

    # Need to download lat and lon data to determine the closest grid point.
    # If the url is a single variable url, it doesn't matter which variable is
    # used to download the lat and lon data.  So use the first.
    if single_var_url is True:
        dataset = open_url(url.format(variables[0]))
    else:
        dataset = open_url(url)

    # Determine lat and lon index in the grid closest to target (lat, lon).
    lat_vals = dataset[lat_name][:].data
    lon_vals = dataset[lon_name][:].data

    nlat, nlon = np.meshgrid(lat_vals, lon_vals)

    nlat = nlat.flatten()
    nlon = nlon.flatten()

    ngrid = list(zip(nlat, nlon))
    distances = haversine_vector([(lat, lon)], ngrid, comb=True)
    closest = np.argmin(distances)

    ilat = int(np.argmax(lat_vals == nlat[closest]))
    ilon = int(np.argmax(lon_vals == nlon[closest]))

    ndf = pd.DataFrame()
    for var in variables:
        if single_var_url is True:
            dataset = open_url(url.format(var))
        try:
            ds = dataset[var]
        except KeyError:
            ds = dataset[variable_map[var]["standard_name"]]

        # EXAMPLE CONTENTS OF TYPICAL ds.attributes
        # ds.attributes.units: mm
        # ds.attributes.description: Daily Accumulated Precipitation
        # ds.attributes.long_name: pr
        # ds.attributes.standard_name: pr
        # ds.attributes.dimensions: lon lat time
        # ds.attributes.grid_mapping: crs
        # ds.attributes.coordinate_system: WGS84,EPSG:4326

        # The following normalizes the units string to conform to the 'pint'
        # library.
        units = ds.attributes.get("units", "").replace(" per ", "/")
        units = units.replace("millimeters", "mm")
        units = units.replace("square meter", "m^2")
        units = units.replace("meters", "m")
        units = units.replace("second", "s")
        units = units.replace("Percent", "%")
        units = units.replace("deg C", "degC")
        units = units.replace("Unitless", "")
        units = units.replace("unitless", "")
        units = {"C": "degC"}.get(units, units)

        time_ds = dataset[time_name]
        try:
            time_units = time_ds.attributes.get("units", "")
            calendar = time_ds.attributes.get("calendar", "standard")
            time_ds = cftime.num2pydate(
                time_ds.data[:],
                units=time_units,
                calendar=calendar,
            )
        except ValueError:
            with contextlib.suppress(AttributeError):
                # If the dates are byte strings b"2001-01-01"...
                time_ds = pd.to_datetime([i.decode("ascii") for i in time_ds.data[:]])

        ser = time_ds.data[:]
        ser = ser.astype(ser.dtype.newbyteorder("="))
        time_ds.data = ser

        if (start_date is not None) or (end_date is not None):
            tndf = pd.DataFrame(range(len(time_ds)), index=time_ds)
            timedfindex = tndf.index

        if start_date is None:
            start_date_index = None
        else:
            start_date_index = timedfindex.get_indexer(
                [pd.to_datetime(start_date)], method="nearest"
            )[0]

        if end_date is None:
            end_date_index = None
        else:
            end_date_index = timedfindex.get_indexer(
                [pd.to_datetime(end_date)], method="nearest"
            )[0]

        try:
            point = ds.array[
                start_date_index:end_date_index, ilat : ilat + 1, ilon : ilon + 1
            ]
        except AttributeError:
            point = ds.data[
                start_date_index:end_date_index, ilat : ilat + 1, ilon : ilon + 1
            ]

        df = pd.DataFrame(
            np.squeeze(point), index=time_ds[start_date_index:end_date_index]
        )

        for col in df.columns:
            ser = df[col].to_numpy()
            ser = ser.astype(ser.dtype.newbyteorder("="))
            df[col].data = ser

        df[df == missing_value] = pd.NA
        df = df * ds.attributes.get("scale_factor", 1.0) + ds.attributes.get(
            "add_offset", 0.0
        )

        df.columns = [f"{variable_map[var]['lname']}:{units}"]
        ndf = ndf.join(df, how="outer")

    if len(ndf.dropna(how="all")) == 0:
        if start_date is None:
            start_date = "beginning of record"
        if end_date is None:
            end_date = "end of record"
        raise ValueError(
            tsutils.error_wrapper(
                f"""
                No data is available for lat/lon "{lat}/{lon}" and variables
                "{variables}" between {start_date} and {end_date}.
                """
            )
        )

    try:
        try:
            ndf.index = ndf.index.tz_localize(tzname)
        except TypeError:
            ndf.index = ndf.index.tz_convert(tzname)

        ndf.index.name = f"Datetime:{tzname}"
    except AttributeError:
        ndf.index.name = "Index"

    return ndf


def erddap(
    url,
    lat,
    lon,
    variables=None,
    start_date=None,
    end_date=None,
    time_name="date",
    single_var_url=False,
):
    """Download data from an ERDDAP server."""
    variables = tsutils.make_list(variables)

    # Third party imports
    from erddapy import ERDDAP

    if single_var_url is True:
        url = url.format(variables[0])

    e = ERDDAP(
        server=url,
        protocol="opendap",
        response="csv",
    )

    e.constraints = {
        "time>=": start_date,
        "time<=": end_date,
        "latitude>=": lat,
        "latitude<=": lat,
        "longitude>=": lon,
        "longitude<=": lon,
    }

    return e.to_pandas(
        index_col=time_name,
        parse_dates=True,
    ).dropna()


# Uses NCSS and is slow...
def nopendap(
    url,
    lat,
    lon,
    variable_map,
    variables=None,
    start_date=None,
    end_date=None,
    tzname="UTC",
    time_name="date",
    missing_value=None,
    single_var_url=False,
):
    """Download data from a OPeNDAP server using NCSS."""
    variables = tsutils.make_list(variables)

    if single_var_url is True:
        cdf = pd.DataFrame()
        for var in variables:
            rdf = opendap(
                url.format(var),
                lat,
                lon,
                variable_map,
                variables=None,
                start_date=start_date,
                end_date=end_date,
                time_name=time_name,
                missing_value=missing_value,
                single_var_url=False,
            )
            cdf = cdf.join(rdf, how="outer")
        return cdf

    ncss = NCSS(url)

    avail_vars = list(ncss.variables)
    var = tsutils.make_list(variables)
    if var is None:
        var = avail_vars
        var.sort()
    else:
        nvar = []
        for i in avail_vars:
            nvar.extend(i for j in var if i.lower() == j.lower())
        var = nvar

    query = ncss.query()

    if start_date is None:
        start_date = datetime.datetime(1, 1, 1, tzinfo=datetime.timezone.utc)
    if end_date is None:
        end_date = datetime.datetime(9999, 1, 1, tzinfo=datetime.timezone.utc)
    query.time_range(start_date, end_date)

    query.variables(*var)

    query.lonlat_point(lon, lat)

    ncss.validate_query(query)

    data = ncss.get_data(query)

    # Sometimes the variable name is different.  Remove all the other keys to
    # arrive at the variable name.
    data_keys = list(data.keys())
    data_keys.remove(time_name)
    ndf = pd.DataFrame()
    for nv in var:
        v = nv.lower()
        try:
            vmap = variable_map[v]
        except KeyError:
            vmap = {
                variable_map[key]["lname"]: value for key, value in variable_map.items()
            }

            vmap = vmap[v]
        standard_name = vmap["standard_name"]
        lname = vmap["lname"]

        meta = ncss.metadata.variables[standard_name]["attributes"]
        scale_factor = meta.get("scale_factor", [1.0])[0]
        offset = meta.get("add_offset", [0.0])[0]
        missing_value = meta.get("missing_value", [missing_value])[0]

        units = meta["units"]

        # The following normalizes the units string to conform to the 'pint'
        # library.
        units = units.replace(" per ", "/")
        units = units.replace("millimeters", "mm")
        units = units.replace("square meter", "m^2")
        units = units.replace("meters", "m")
        units = units.replace("second", "s")
        units = units.replace("Percent", "%")
        units = units.replace("deg C", "degC")

        tdf = (
            pd.DataFrame(data[standard_name], index=data["date"]) * scale_factor
            + offset
        )
        tdf[tdf == missing_value] = None
        tdf.columns = [f"{lname}:{units}"]
        ndf = ndf.join(tdf, how="outer")

    ndf = tsutils.asbestfreq(ndf)

    try:
        ndf.index = ndf.index.tz_localize(tzname)
    except TypeError:
        ndf.index = ndf.index.tz_convert(tzname)

    ndf.index.name = f"Datetime:{tzname}"

    if len(ndf.dropna(how="all")) == 0:
        if start_date is None:
            start_date = "beginning of record"
        if end_date is None:
            end_date = "end of record"
        raise ValueError(
            tsutils.error_wrapper(
                f"""
                Returned no data for lat/lon "{lat}/{lon}", variables
                "{variables}" between {start_date} and {end_date}.
                """
            )
        )

    return ndf
