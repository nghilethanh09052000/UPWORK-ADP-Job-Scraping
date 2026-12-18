# ADP job posting links

Run from the project directory with Python 3. The script uses the standard library.

```bash
python3 adp_job_links.py > job_links.txt
```

Standard output contains one unique posting URL per line. Standard error shows the unique link count, ADP's API count, and the number of HTTP requests attempted. A failed run exits with a nonzero status and does not print a partial list.

The script calls ADP's public job-requisitions endpoint directly for the Fincantieri Marine Group board. It requests up to 100 jobs per page and uses the response count to decide whether another page is needed. It builds the detail URLs from requisition IDs locally. A single listing response takes one GET when it contains all jobs and ADP serves it without a redirect. The script uses the known public organization ID by default. Pass `--discover-orgoid` to refresh it with a separate settings GET.

## Verification on December 18, 2026

The live ADP board showed 18 openings in Edge. The Financial Analyst I posting (displayed job number 4337) opened from the board. Separately, the Python run attempted one GET and failed during DNS resolution for `myjobs.adp.com`, before sending an HTTP request. The live API response, equality between script output and the board count, and a detail URL generated from a live API requisition ID remain unverified.

Mocked runs passed for a one-page board, pagination, an empty board, duplicate IDs causing a count mismatch, and an incomplete response.

## Scrapy spider

```bash
cd project
python3 -m scrapy crawl adp_job_links -s TELNETCONSOLE_ENABLED=False -O adp_job_links.jsonl
```

Each exported item has a `url` field. Both clients send `Accept-Language: en-US` explicitly because ADP can return an empty listing for some language headers. The spider keeps the project's robots.txt check, so Scrapy attempts one robots.txt GET in addition to the listing GETs. The live crawl in this workspace failed DNS resolution on both requests and exported zero items.

A Mac Terminal crawl reached ADP before the language header change. Both GETs returned HTTP 200, but the listings response reported zero jobs. Live verification of the updated header is pending.
