"""Fetch public source files, or check the local cache. Never overwrite mismatched inputs."""

import csv
import hashlib
import os
import time
from pathlib import Path
from urllib.parse import urlparse

import requests
from inputs import RAW, ROOT
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

HOSTS = {
    "api.fdic.gov",
    "markets.newyorkfed.org",
    "api.fiscaldata.treasury.gov",
    "www.sec.gov",
    "www.blackrock.com",
}


def fetch():
    RAW.mkdir(exist_ok=True)
    with (ROOT / "sources.csv").open(encoding="utf8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({x["file"] for x in rows}) == 47
    session = requests.Session()
    session.mount(
        "https://",
        HTTPAdapter(
            max_retries=Retry(
                total=3, backoff_factor=1.5, status_forcelist=(429, 500, 502, 503, 504)
            )
        ),
    )
    for i, record in enumerate(rows, 1):
        url = record["url"]
        name = record["file"]
        if (
            urlparse(url).hostname not in HOSTS
            or urlparse(url).scheme != "https"
            or Path(name).name != name
        ):
            raise ValueError("Check source manifest")
        target = RAW / name
        if target.is_file():
            block = target.read_bytes()
        else:
            headers = {}
            if urlparse(url).hostname == "www.sec.gov":
                ua = os.environ.get("SEC_USER_AGENT", "")
                if "@" not in ua:
                    raise ValueError(
                        "Set SEC_USER_AGENT with a name and contact email for SEC downloads. See README."
                    )
                headers["User-Agent"] = ua
            response = session.get(url, headers=headers, timeout=90)
            response.raise_for_status()
            block = response.content
            time.sleep(0.45)
        if hashlib.sha256(block).hexdigest() != record["sha256"]:
            raise ValueError(
                f"{name} differs from the study version. Check dates and source revisions before reuse."
            )
        if not target.exists():
            target.write_bytes(block)
        print(f"{i:2}/47 verified {name}", flush=True)
    session.close()


if __name__ == "__main__":
    fetch()
