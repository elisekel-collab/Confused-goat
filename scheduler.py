"""
Schedules the daily scrape-and-email job using APScheduler.
"""

import asyncio
import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from config import CONFIG
from scraper import LinkedInScraper
from digest import send_digest

logger = logging.getLogger(__name__)


def run_job() -> None:
    """Single execution: scrape LinkedIn posts and send digest."""
    cfg = CONFIG
    keywords = cfg["keywords"]
    if not keywords:
        logger.warning("No keywords configured — nothing to do.")
        return

    logger.info("Starting LinkedIn scrape for keywords: %s", keywords)

    scraper = LinkedInScraper(
        email=cfg["linkedin"]["email"],
        password=cfg["linkedin"]["password"],
        max_posts=cfg["max_posts_per_keyword"],
    )

    posts = asyncio.run(scraper.scrape_keywords(keywords))
    logger.info("Collected %d posts total.", len(posts))

    send_digest(
        posts=posts,
        smtp_host=cfg["smtp"]["host"],
        smtp_port=cfg["smtp"]["port"],
        smtp_user=cfg["smtp"]["user"],
        smtp_password=cfg["smtp"]["password"],
        from_addr=cfg["smtp"]["from"],
        to_addr=cfg["smtp"]["to"],
    )


def start_scheduler() -> None:
    """Block and run the job daily at the configured time."""
    digest_time = CONFIG["digest_time"]
    hour, minute = (int(p) for p in digest_time.split(":"))

    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        run_job,
        trigger="cron",
        hour=hour,
        minute=minute,
        id="linkedin_digest",
        replace_existing=True,
    )

    logger.info("Scheduler started. Digest will run daily at %s UTC.", digest_time)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")
