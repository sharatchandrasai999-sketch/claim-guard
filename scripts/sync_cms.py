"""Design stub for a live CMS Coverage API sync. Not wired to CMS yet.

Why this file exists: it records the sync design so the next step
starts from the right shape. Running it prints the design and exits
without calling any CMS endpoint, because the live sync needs a
license token and the shipped pack is seeded.

Design, from the verified research in research/cms.md:
1. Fetch a fresh license token per run from /v1/metadata/license-agreement/.
   The token lasts 1 hour, so it is never stored.
2. Pull LCDs from /v1/data/lcd/, articles from /v1/data/article/,
   and NCDs from /v1/data/ncd/ on https://api.coverage.cms.gov/.
3. Store each document with its policy id, MAC, jurisdiction,
   effective date, and the date it was fetched.
4. Stamp the policy as-of date on every audit, and warn when the
   pack is older than the API's current update period
   (/v1/metadata/update-period/).
5. Keep retired policies as archived records, never as live rules.
"""

from __future__ import annotations


def main() -> None:
    """Print the sync design. This stub calls nothing."""
    print("ClaimGuard CMS sync is a design stub, not a live sync.")
    print("Steps: fresh 1-hour license token per run, then LCD, article,")
    print("and NCD pulls from https://api.coverage.cms.gov/, then store")
    print("each document with its as-of date. See docs/ARCHITECTURE.md.")


if __name__ == "__main__":
    main()
