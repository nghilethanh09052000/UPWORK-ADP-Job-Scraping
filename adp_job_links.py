"""Print every public Fincantieri Marine Group ADP posting URL."""

import argparse
import json
import sys
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import BaseHandler, Request, build_opener

BASE_URL = "https://myjobs.adp.com"
SITE = "fmgexternaljobs"
API = f"{BASE_URL}/public/staffing/v1"
# Public board identifier from /public/staffing/v1/career-site/fmgexternaljobs.
DEFAULT_ORGOID = "01WMBZJ6W2W00K1D"
PAGE_SIZE = 100


class RequestCounter(BaseHandler):
    def __init__(self):
        self.attempts = 0

    def http_request(self, request):
        self.attempts += 1
        return request

    https_request = http_request


def get_json(opener, url, orgoid=None):
    headers = {"Accept": "application/json", "Accept-Language": "en-US"}
    if orgoid:
        headers["orgoid"] = orgoid
    with opener.open(Request(url, headers=headers), timeout=30) as response:
        return json.load(response)


def posting_links(opener, orgoid):
    ids = {}
    offset = 0
    while True:
        params = urlencode(
            {"careerSiteDomain": SITE, "$top": PAGE_SIZE, "$skip": offset}
        )
        payload = get_json(opener, f"{API}/job-requisitions?{params}", orgoid)
        jobs = payload["jobRequisitions"]
        count = payload["count"]
        if not isinstance(jobs, list) or type(count) is not int or count < 0:
            raise ValueError("Unexpected ADP job listing response")

        previous_unique = len(ids)
        for job in jobs:
            req_id = job["reqId"]
            if type(req_id) not in (str, int) or not str(req_id).strip():
                raise ValueError("ADP returned a job without a valid reqId")
            ids[str(req_id)] = None

        offset += len(jobs)
        if offset >= count or not jobs:
            break
        if len(ids) == previous_unique:
            raise ValueError(f"ADP returned no new job IDs at offset {offset}")

    if len(ids) != count:
        raise ValueError(f"ADP reported {count} jobs but returned {len(ids)} unique IDs")

    links = [
        f"{BASE_URL}/{SITE}/cx/job-details?{urlencode({'reqId': req_id})}"
        for req_id in ids
    ]
    return links, count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--discover-orgoid",
        action="store_true",
        help="Resolve the board identifier from ADP with one additional GET",
    )
    args = parser.parse_args()
    counter = RequestCounter()
    opener = build_opener(counter)
    try:
        orgoid = DEFAULT_ORGOID
        if args.discover_orgoid:
            orgoid = get_json(opener, f"{API}/career-site/{SITE}")["orgoid"]
            if not isinstance(orgoid, str) or not orgoid.strip():
                raise ValueError("ADP returned an invalid orgoid")
        links, count = posting_links(opener, orgoid)
    except (URLError, KeyError, TypeError, ValueError, TimeoutError) as exc:
        print(f"Unable to extract ADP job links: {exc}", file=sys.stderr)
        print(f"HTTP requests attempted: {counter.attempts}", file=sys.stderr)
        return 1

    for link in links:
        print(link)
    print(
        f"Unique links: {len(links)} | ADP reported: {count} | "
        f"HTTP requests attempted: {counter.attempts}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
