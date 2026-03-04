"""
LinkedIn post scraper using Playwright.

LinkedIn actively blocks automated access, so this module uses a
persistent browser context (saves cookies/session) to reduce login
frequency and mimics human-like behaviour with small delays.
"""

import asyncio
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from playwright.async_api import async_playwright, BrowserContext, Page

logger = logging.getLogger(__name__)


@dataclass
class Post:
    keyword: str
    author: str
    author_title: str
    text: str
    post_url: str
    likes: int
    comments: int
    timestamp: str
    scraped_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


class LinkedInScraper:
    SESSION_FILE = ".linkedin_session.json"

    def __init__(self, email: str, password: str, max_posts: int = 10):
        self.email = email
        self.password = password
        self.max_posts = max_posts

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def scrape_keywords(self, keywords: list[str]) -> list[Post]:
        """Scrape posts for all keywords and return a flat list of Post objects."""
        all_posts: list[Post] = []
        async with async_playwright() as pw:
            context = await self._build_context(pw)
            page = await context.new_page()
            try:
                await self._ensure_logged_in(page)
                for keyword in keywords:
                    logger.info("Scraping keyword: %s", keyword)
                    posts = await self._scrape_keyword(page, keyword)
                    all_posts.extend(posts)
                    await self._human_delay(2, 4)
            finally:
                await context.storage_state(path=self.SESSION_FILE)
                await context.close()
        return all_posts

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _build_context(self, pw) -> BrowserContext:
        import os

        browser = await pw.chromium.launch(headless=True)
        if os.path.exists(self.SESSION_FILE):
            context = await browser.new_context(storage_state=self.SESSION_FILE)
        else:
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 900},
            )
        return context

    async def _ensure_logged_in(self, page: Page) -> None:
        await page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
        await self._human_delay(1, 2)

        if "feed" in page.url:
            logger.info("Already logged in via saved session.")
            return

        logger.info("Logging in to LinkedIn...")
        await page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
        await self._human_delay(1, 2)

        await page.fill("#username", self.email)
        await self._human_delay(0.3, 0.7)
        await page.fill("#password", self.password)
        await self._human_delay(0.3, 0.7)
        await page.click('button[type="submit"]')
        await page.wait_for_load_state("domcontentloaded")
        await self._human_delay(2, 4)

        if "checkpoint" in page.url or "challenge" in page.url:
            logger.warning(
                "LinkedIn security checkpoint detected. "
                "Please complete verification manually and re-run."
            )
            raise RuntimeError("LinkedIn security checkpoint — manual action required.")

        if "feed" not in page.url:
            raise RuntimeError(f"Login failed. Current URL: {page.url}")

        logger.info("Login successful.")

    async def _scrape_keyword(self, page: Page, keyword: str) -> list[Post]:
        search_url = (
            f"https://www.linkedin.com/search/results/content/"
            f"?keywords={keyword.replace(' ', '%20')}&sortBy=date_posted"
        )
        await page.goto(search_url, wait_until="domcontentloaded")
        await self._human_delay(2, 3)

        posts: list[Post] = []
        seen_urls: set[str] = set()
        scroll_attempts = 0
        max_scrolls = 10

        while len(posts) < self.max_posts and scroll_attempts < max_scrolls:
            new_posts = await self._extract_posts_from_page(page, keyword, seen_urls)
            posts.extend(new_posts)

            if len(posts) >= self.max_posts:
                break

            # Scroll down to load more results
            await page.evaluate("window.scrollBy(0, 1200)")
            await self._human_delay(1.5, 2.5)
            scroll_attempts += 1

        return posts[: self.max_posts]

    async def _extract_posts_from_page(
        self, page: Page, keyword: str, seen_urls: set[str]
    ) -> list[Post]:
        posts: list[Post] = []

        # LinkedIn renders posts as <div data-urn="..."> cards
        cards = await page.query_selector_all(
            "div.search-results__list li.reusable-search__result-container"
        )
        if not cards:
            # Fallback selector for different LinkedIn layouts
            cards = await page.query_selector_all(
                "li.reusable-search__result-container"
            )

        for card in cards:
            try:
                post = await self._parse_card(card, keyword)
                if post and post.post_url not in seen_urls:
                    seen_urls.add(post.post_url)
                    posts.append(post)
            except Exception as exc:
                logger.debug("Failed to parse card: %s", exc)

        return posts

    async def _parse_card(self, card, keyword: str) -> Optional[Post]:
        # Author name
        author_el = await card.query_selector(
            "span.entity-result__title-text a span[aria-hidden='true']"
        )
        author = (await author_el.inner_text()).strip() if author_el else "Unknown"

        # Author title / headline
        title_el = await card.query_selector("div.entity-result__primary-subtitle")
        author_title = (await title_el.inner_text()).strip() if title_el else ""

        # Post text
        text_el = await card.query_selector(
            "p.attributed-text-segment-list__content, "
            "div.feed-shared-update-v2__description, "
            "span.attributed-text-segment-list__content"
        )
        text = (await text_el.inner_text()).strip() if text_el else ""
        if not text:
            return None  # Skip cards without post text

        # Post URL
        link_el = await card.query_selector("a.app-aware-link")
        post_url = ""
        if link_el:
            href = await link_el.get_attribute("href")
            post_url = href.split("?")[0] if href else ""

        # Social counts (likes / comments) — best-effort
        likes = await self._parse_social_count(
            card, "button[aria-label*='reaction'] span.social-counts-reactions__count"
        )
        comments = await self._parse_social_count(
            card, "button[aria-label*='comment'] span"
        )

        # Timestamp
        time_el = await card.query_selector("time, span.reusable-search-simple-insight")
        timestamp = (await time_el.inner_text()).strip() if time_el else ""

        return Post(
            keyword=keyword,
            author=author,
            author_title=author_title,
            text=text,
            post_url=post_url,
            likes=likes,
            comments=comments,
            timestamp=timestamp,
        )

    async def _parse_social_count(self, card, selector: str) -> int:
        el = await card.query_selector(selector)
        if not el:
            return 0
        raw = (await el.inner_text()).strip().replace(",", "")
        try:
            return int(raw)
        except ValueError:
            return 0

    @staticmethod
    async def _human_delay(min_s: float = 1.0, max_s: float = 3.0) -> None:
        await asyncio.sleep(random.uniform(min_s, max_s))
