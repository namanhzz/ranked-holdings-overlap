"""Construct the three non-equity samples from the archived public download specifications."""

import csv
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
DATES = ("2024-01-31", "2024-07-31", "2025-04-30", "2025-12-31")
STATES = {
    "AL",
    "AK",
    "AZ",
    "AR",
    "CA",
    "CO",
    "CT",
    "DE",
    "DC",
    "FL",
    "GA",
    "HI",
    "ID",
    "IL",
    "IN",
    "IA",
    "KS",
    "KY",
    "LA",
    "ME",
    "MD",
    "MA",
    "MI",
    "MN",
    "MS",
    "MO",
    "MT",
    "NE",
    "NV",
    "NH",
    "NJ",
    "NM",
    "NY",
    "NC",
    "ND",
    "OH",
    "OK",
    "OR",
    "PA",
    "RI",
    "SC",
    "SD",
    "TN",
    "TX",
    "UT",
    "VT",
    "VA",
    "WA",
    "WV",
    "WI",
    "WY",
}
CREDIT = {
    "Financial Company Commercial Paper",
    "Non-Financial Company Commercial Paper",
    "Asset Backed Commercial Paper",
    "Certificate of Deposit",
    "Non-Negotiable Time Deposit",
}


def banks(year):
    """County deposits in thousands of USD, identified by institution certificate and county FIPS."""
    amounts = defaultdict(Counter)
    seen = set()
    for off in range(0, 80000, 10000):
        with (RAW / f"sod{year}_{off}.csv").open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                assert row["UNINUMBR"] not in seen and int(row["YEAR"]) == year
                seen.add(row["UNINUMBR"])
                v = int(row["DEPSUMBR"])
                if row["STALPBR"] in STATES and v > 0:
                    county = row["STCNTYBR"].zfill(5)
                    assert county.isdecimal() and len(county) == 5
                    amounts[row["CERT"]][county] += v
    assert len(seen) == {2024: 76727, 2025: 76097}[year]
    eligible = [(key, pos) for key, pos in amounts.items() if len(pos) >= 11]
    return dict(sorted(eligible, key=lambda item: (-sum(item[1].values()), item[0]))[:30])


def valid_lei(code):
    """Check structure and ISO 7064 MOD 97-10 check digits, without verifying registration status."""
    return (
        re.fullmatch(r"[A-Z0-9]{18}[0-9]{2}", code) is not None
        and int("".join(str(int(c, 36)) for c in code)) % 97 == 1
    )


def prime(year):
    eligible = defaultdict(Counter)
    totals = Counter()
    with zipfile.ZipFile(RAW / f"nmfp{year}.zip") as archive:

        def records(name):
            with archive.open(f"NMFP_{name}.tsv") as member:
                text = io.TextIOWrapper(member, encoding="utf-8-sig", errors="replace")
                yield from csv.DictReader(text, delimiter="\t", quoting=csv.QUOTE_NONE)

        names = {
            x["ACCESSION_NUMBER"]: x["SERIESID"]
            for x in records("SUBMISSION")
            if x["REPORTDATE"] == f"31-DEC-{year}"
        }
        active = {
            x["ACCESSION_NUMBER"]: names[x["ACCESSION_NUMBER"]]
            for x in records("SERIESLEVELINFO")
            if x["MONEYMARKETFUNDCATEGORY"] == "Prime"
            and x["FEEDERFUNDFLAG"] != "Y"
            and x["ACCESSION_NUMBER"] in names
        }
        assert len(active) == len(set(active.values()))
        for x in records("SCHPORTFOLIOSECURITIES"):
            series = active.get(x["ACCESSION_NUMBER"])
            group = x["INVESTMENTCATEGORY"]
            if not series or group not in CREDIT:
                continue
            lei = x["LEI"].strip().upper()
            amount = Decimal(x["EXCLUDINGVALUEOFANYSPONSORSUPP"]) * 100
            assert amount == int(amount)
            if amount <= 0:
                continue
            totals[series] += int(amount)
            if valid_lei(lei):
                eligible[series][lei + "/" + group] += int(amount)
    return {
        i: q
        for i, q in sorted(eligible.items())
        if len(q) >= 11 and 10 * sum(q.values()) >= 9 * totals[i]
    }


def treasury(date):
    """Match face amounts in USD for the same nominal issues inside and outside SOMA."""
    rows = json.loads((RAW / f"mspd{date}.json").read_bytes())["data"]
    holdings = json.loads((RAW / f"soma{date}.json").read_bytes())["soma"]["holdings"]
    amounts, classes = {}, {}
    for x in rows:
        assert x["record_date"] == date
        label = x["security_class2_desc"]
        group = x["security_class1_desc"].replace("Bills Maturity Value", "Bills")
        if group not in ("Bills", "Notes", "Bonds") or not re.fullmatch("[A-Z0-9]{9}", label):
            continue
        if x["outstanding_amt"] in ("null", "*"):
            continue
        face = Decimal(x["outstanding_amt"]) * 1000000
        assert face == int(face) and label not in amounts
        if face > 0:
            amounts[label], classes[label] = int(face), group
    fed = Counter()
    for x in holdings:
        assert x["asOfDate"] == date
        if x["securityType"] in ("Bills", "NotesBonds"):
            assert x["cusip"] in amounts, (date, x["cusip"])
            fed[x["cusip"]] += int(Decimal(x["parValue"]))
    assert all(0 <= fed[s] <= amounts[s] for s in amounts)
    for group in ("Bills", "Notes", "Bonds", "Combined"):
        issues = sorted(s for s in amounts if classes[s] == group or group == "Combined")
        inside = {s: fed[s] for s in issues if fed[s] > 0}
        outside = {s: amounts[s] - fed[s] for s in issues if amounts[s] > fed[s]}
        yield group, inside, outside, len(issues)
