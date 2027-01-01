# Third party imports
import pandas as pd

# First party imports
from tsgettoolbox import ulmo


def test_get_services():
    ulmo.cuahsi.his_central.core.HIS_CENTRAL_WSDL_URL.split("?")[0]

    # with utils.mocked_urls(url_files):
    services = ulmo.cuahsi.his_central.get_services()
    print(services)
    check_services = [
        {
            "title": "Los Nevados",
            "service_description_url": "http://hiscentral.cuahsi.org/pub_network.aspx?n=5606",
            "email": "Help@cuahsi.org",
            "phone": "339-221-5400",
            "organization": "Escuela de Ingenieria de Antioquia ",
            "citation": "Los Nevados Observatory. Accessed via the CUAHSI Water Data Center.",
            "service_id": 5606,
            "network_name": "Nevados",
            "service_status": None,
            "abstract": "This data set has been created by the Escuela de Ingenieria de Antioquia. As part of a working group in the Global Network of Mountain Observatories (GNOMO), CUAHSI staff formatted metadata and re-published the data using CUAHSI's Cloud HydroServer.",
            "max_x": -75.35194,
            "max_y": 4.982278,
            "min_x": -75.53911,
            "min_y": 4.8197,
            "organization_website": "http://www.eia.edu.co",
            "service_url": "https://hydroportal.cuahsi.org/nevados/cuahsi_1_1.asmx?WSDL",
            "site_count": 20,
            "value_count": 3945600,
            "variable_count": 3,
        },
    ]

    assert 89 <= len(services) <= 110

    services = pd.DataFrame(services)
    for check_service in check_services:
        assert check_service["network_name"] in services["network_name"].tolist()
        assert check_service["organization"] in services["organization"].tolist()
        assert check_service["title"] in services["title"].tolist()
