import os
import time

import requests
from urllib3.exceptions import InsecureRequestWarning

dmg_endpoint = os.getenv("DMG_ENDPOINT", "http://localhost:5000")
ad_endpoint = os.getenv("AD_ENDPOINT", "http://localhost:5001")

username = os.getenv("USERNAME")
password = os.getenv("PASSWORD")

print("Tests are starting...")

time.sleep(3)


def authenticate(endpoint: str):
    requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)
    credentials = {"username": username, "password": password}
    response = requests.post(
        f"{endpoint}/login",
        json=credentials,
        verify=False,
    )

    token = response.json().get("access_token")
    return token


# Mostly because endpoints aren't up right away
connect_retries = 3

headers = {
    "Content-type": "application/json",
    "User-Agent": "python-requests-test-services",
}


def test_dmg_endpoint():
    requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)
    token = authenticate(dmg_endpoint)
    assert token is not None

    headers["Authorization"] = f"Bearer {token}"
    retr = connect_retries
    while retr > 0:
        try:
            response = requests.get(dmg_endpoint, headers=headers, verify=False)
            break
        except requests.exceptions.ConnectionError:
            time.sleep(3)
        retr -= 1
    else:
        raise AssertionError(f"Could not connect to {dmg_endpoint}")

    assert response.status_code == 200

    json_data = response.json()
    expected_keys = {
        "stato_allarmi",
        "stato_assi",
        "stato_energia",
        "stato_macchina",
        "stato_mandrino",
        "stato_potenza_attiva",
        "stato_potenza_reattiva",
        "stato_tensione",
    }

    assert expected_keys.issubset(json_data.keys())


def test_ad_endpoint():
    requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)
    token = authenticate(ad_endpoint)
    assert token is not None

    headers["Authorization"] = f"Bearer {token}"
    retr = connect_retries
    while retr > 0:
        try:
            response = requests.get(ad_endpoint, headers=headers, verify=False)
            break
        except requests.exceptions.ConnectionError:
            time.sleep(3)
        retr -= 1
    else:
        raise AssertionError(f"Could not connect to {ad_endpoint}")

    assert response.status_code == 200

    json_data = response.json()
    expected_keys = {
        "IODIAG_ENV",
        "IODIAG_SENSORS",
        "IODIAG_AIR",
        "IODIAG_GAS",
        "IODIAG_O2MANAGER",
        "IODIAG_FILTER",
        "IODIAG_PREHEATING",
        "MOTORDIAG_WORK_CHAMBER",
        "MOTORDIAG_SUPPLY1_CHAMBER",
        "MOTORDIAG_SUPPLY2_CHAMBER",
        "MOTORDIAG_COATER",
        "MEM_USAGE",
        "IODIAG_OVERFLOWBIN",
        "IODIAG_LASER",
    }

    # Keys we get should be in our expected_keys
    assert set(json_data.keys()).issubset(expected_keys)

    # And vice versa, but after a while, as all messages take a bit to arrive
    time.sleep(10)

    retr = connect_retries
    while retr > 0:
        try:
            response = requests.get(ad_endpoint, headers=headers, verify=False)
            break
        except requests.exceptions.ConnectionError:
            time.sleep(3)
        retr -= 1
    else:
        raise AssertionError(f"Could not connect to {ad_endpoint}")

    assert response.status_code == 200

    json_data = response.json()

    assert expected_keys.issubset(json_data.keys())
