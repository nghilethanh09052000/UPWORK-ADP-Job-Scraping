from urllib.parse import urlencode

import scrapy
from scrapy.exceptions import CloseSpider


class AdpJobLinksSpider(scrapy.Spider):
    name = "adp_job_links"
    custom_settings = {"RETRY_ENABLED": False, "DOWNLOAD_TIMEOUT": 30}

    base_url = "https://myjobs.adp.com"
    site = "fmgexternaljobs"
    orgoid = "01WMBZJ6W2W00K1D"
    page_size = 100

    async def start(self):
        self.requisition_ids = {}
        yield self.listing_request(0)

    def listing_request(self, offset):
        query = urlencode(
            {"careerSiteDomain": self.site, "$top": self.page_size, "$skip": offset}
        )
        return scrapy.Request(
            f"{self.base_url}/public/staffing/v1/job-requisitions?{query}",
            headers={
                "Accept": "application/json",
                "Accept-Language": "en-US",
                "orgoid": self.orgoid,
            },
            cb_kwargs={"offset": offset},
            errback=self.listing_failed,
        )

    def parse(self, response, offset):
        payload = response.json()
        jobs, count = payload["jobRequisitions"], payload["count"]
        if not isinstance(jobs, list) or type(count) is not int or count < 0:
            raise CloseSpider("invalid_adp_listing")

        previous_unique = len(self.requisition_ids)
        for job in jobs:
            req_id = job["reqId"]
            if type(req_id) not in (str, int) or not str(req_id).strip():
                raise CloseSpider("invalid_adp_requisition_id")
            self.requisition_ids[str(req_id)] = None

        next_offset = offset + len(jobs)
        if jobs and next_offset < count and len(self.requisition_ids) > previous_unique:
            yield self.listing_request(next_offset)
            return

        unique_count = len(self.requisition_ids)
        self.crawler.stats.set_value("adp/reported_count", count)
        if unique_count != count:
            self.logger.error("ADP reported %d jobs, received %d unique IDs", count, unique_count)
            raise CloseSpider("incomplete_adp_listing")

        for req_id in self.requisition_ids:
            query = urlencode({"reqId": req_id})
            yield {"url": f"{self.base_url}/{self.site}/cx/job-details?{query}"}

    def listing_failed(self, failure):
        self.logger.error("ADP listing request failed: %s", failure.getErrorMessage())
        raise CloseSpider("adp_listing_request_failed")
