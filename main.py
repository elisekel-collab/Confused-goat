#!/usr/bin/env python3
"""
LinkedIn Post Digest — Entry Point

Usage:
  python main.py run      # Run the scraper + send digest immediately
  python main.py schedule # Start the daily scheduler (blocking)
"""

import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "schedule"

    if command == "run":
        from scheduler import run_job
        run_job()
    elif command == "schedule":
        from scheduler import start_scheduler
        start_scheduler()
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
