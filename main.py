#!/usr/bin/env python3
"""
  main.py
  =======

  Description:           Scrape SEEK for software dev job listings and send
                         notifications for each new job that appears.
  Author:                Michael De Pasquale
  Creation Date:         2025-09-18
  Modification Date:     2025-09-22

"""

# need to run:
# >uv run playwright install


import logging
import re
import sys
import time
from typing import Iterable, Union

from playwright.sync_api import sync_playwright

from model import JobDB, SeekJobModel
from notify import sendNotification


# Change these as/if needed.
JOB_PAGE_URI = (
    # Posted in the last day, and in Melbourne
    "https://www.seek.com.au/Software-Developer-jobs/in-All-Melbourne-VIC?daterange=1"
)
USER_AGENT = (
    "Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:142.0) Gecko/20100101 Firefox/142.0"
)

JOB_SELECTOR = 'div > article[data-card-type="JobCard"]'
JOB_ID_EXP = re.compile(r"^/job/(?P<jobId>\d+)")

POLL_TIME_SEC = 30 * 60  # 30 mins

logging.basicConfig(level=logging.DEBUG)
LOG = logging.getLogger()


def _getJobId(href: str) -> Union[int, None]:
    """Get job ID for a job link. Returns None if no job ID was found."""
    m = JOB_ID_EXP.match(href)

    return None if not m else int(m.group("jobId"))


def getJobs() -> Iterable[SeekJobModel]:
    """Retrieve seek job listings (first page only) from JOB_PAGE_URI. Yields
    SeekJobModel instances.
    """
    with sync_playwright() as play:
        browser = play.chromium.launch(
            args=["--disable-blink-features=AutomationControlled"]
        )
        ctx = browser.new_context(user_agent=USER_AGENT)
        page = ctx.new_page()
        page.goto(JOB_PAGE_URI, wait_until="networkidle")
        page.wait_for_selector(JOB_SELECTOR, timeout=10000)

        # Get job info
        for el in page.query_selector_all(JOB_SELECTOR):
            try:
                jobId = next(
                    filter(
                        None,
                        map(
                            lambda e: _getJobId(e.get_attribute("href")),
                            el.query_selector_all("a"),
                        ),
                    )
                )

            except StopIteration as ex:
                raise ValueError("Job ID not found!") from ex

            title = el.get_attribute("aria-label")  # accessibility fan
            desc = el.inner_text()
            LOG.debug(f"Job found: {title=} {desc=} {jobId=}")

            yield SeekJobModel(name=title, desc=desc, jobId=jobId)

        browser.close()


def main(*args):
    """Entry point."""
    assert not args[1:]
    db = JobDB("sqlite:///jobs.db")

    LOG.info(f"Polling every {POLL_TIME_SEC} sec")

    while True:
        for job in db.addNewJobs(getJobs()):
            sendNotification(title=job.name, body=job.desc)

        time.sleep(POLL_TIME_SEC)


if __name__ == "__main__":
    sys.exit(main(*sys.argv))
