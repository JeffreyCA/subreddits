#!/usr/bin/env python3
"""
Retrieves trending subreddits from gummysearch.com and filters out NSFW/quarantined
subreddits using the Reddit API when credentials are available.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set, Tuple

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/91.0.4472.114 Safari/537.36"
)

URLS = (
    "https://gummysearch.com/page-data/tools/top-subreddits/size-large/page-data.json",
    "https://gummysearch.com/page-data/tools/top-subreddits/size-huge/page-data.json",
    "https://gummysearch.com/page-data/tools/top-subreddits/size-massive/page-data.json",
)

# gummysearch.com is behind Cloudflare, which challenges some TLS fingerprints (e.g. curl_chrome142)
# from datacenter IPs such as GitHub Actions runners. Try several curl-impersonate wrappers in order,
# falling back to plain curl (which works from residential IPs).
DEFAULT_CURL_CMDS = ("curl_chrome154", "curl_firefox160", "curl_safari270", "curl")

LIMIT_PER_BIN = 7


def _extract_names(items: object) -> List[str]:
    if not isinstance(items, list):
        return []
    return [item["name"] for item in items if isinstance(item, dict) and item.get("name")]


def fetch_bin_lists(url: str, curl_cmds: Sequence[str]) -> Tuple[List[str], List[str]]:
    """Fetch daily and weekly subreddit lists for one GummySearch size bin."""
    for cmd in curl_cmds:
        if shutil.which(cmd) is None:
            continue
        try:
            result = subprocess.run(
                [cmd, "-sf", url],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if result.returncode == 0 and result.stdout:
                data = json.loads(result.stdout)
                lists = data["result"]["pageContext"]["lists"]
                daily = _extract_names(lists.get("growth_daily"))
                weekly = _extract_names(lists.get("growth_weekly"))
                if daily and weekly:
                    return daily, weekly
        except (subprocess.TimeoutExpired, json.JSONDecodeError, KeyError, TypeError, OSError):
            pass
        print(f"Failed to fetch {url} with {cmd}", file=sys.stderr)

    raise RuntimeError(f"Failed to download or process {url}")


def find_nsfw_subreddits(names: Iterable[str]) -> Set[str]:
    """Return lowercase names of subreddits explicitly flagged over18 or quarantined by Reddit.

    Fails open on missing credentials or any Reddit API error so failed API calls
    never exclude valid subreddits.
    """
    client_id = os.getenv("REDDIT_CLIENT_ID")
    client_secret = os.getenv("REDDIT_CLIENT_SECRET")
    if not client_id or not client_secret:
        print(
            "Warning: REDDIT_CLIENT_ID/REDDIT_CLIENT_SECRET not set; skipping Reddit NSFW filter",
            file=sys.stderr,
        )
        return set()

    try:
        import praw
        from prawcore.exceptions import (
            InvalidToken,
            OAuthException,
            ResponseException,
            TooManyRequests,
        )
    except ImportError as e:
        print(f"Warning: praw unavailable ({e}); skipping Reddit NSFW filter", file=sys.stderr)
        return set()

    try:
        reddit = praw.Reddit(
            client_id=client_id,
            client_secret=client_secret,
            user_agent=USER_AGENT,
        )
    except Exception as e:
        print(
            f"Warning: Failed to initialize Reddit client ({type(e).__name__}: {e}); skipping Reddit NSFW filter",
            file=sys.stderr,
        )
        return set()

    excluded: Set[str] = set()
    seen: Set[str] = set()

    for name in names:
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)

        try:
            subreddit = reddit.subreddit(name)
            over18 = bool(getattr(subreddit, "over18", False))
            quarantine = bool(getattr(subreddit, "quarantine", False))
            if over18 or quarantine:
                print(
                    f"Excluding r/{name} (over18={over18}, quarantine={quarantine})",
                    file=sys.stderr,
                )
                excluded.add(key)
        except (OAuthException, InvalidToken, TooManyRequests) as e:
            print(
                f"Warning: Reddit API check aborted ({type(e).__name__}: {e}); keeping remaining subreddits",
                file=sys.stderr,
            )
            break
        except ResponseException as e:
            if getattr(e.response, "status_code", None) == 401:
                print(
                    f"Warning: Reddit API check aborted ({type(e).__name__}: {e}); keeping remaining subreddits",
                    file=sys.stderr,
                )
                break
            print(
                f"Warning: Reddit API check failed for r/{name} ({type(e).__name__}: {e}); keeping it",
                file=sys.stderr,
            )
        except Exception as e:
            print(
                f"Warning: Reddit API check failed for r/{name} ({type(e).__name__}: {e}); keeping it",
                file=sys.stderr,
            )

    return excluded


def build_lists(
    bins: Sequence[Tuple[List[str], List[str]]],
    excluded: Set[str],
) -> Tuple[List[str], List[str], List[str]]:
    """Apply exclusion set before slicing LIMIT_PER_BIN so dropped entries backfill."""
    daily: List[str] = []
    weekly: List[str] = []

    for bin_daily, bin_weekly in bins:
        daily.extend([n for n in bin_daily if n.lower() not in excluded][:LIMIT_PER_BIN])
        weekly.extend([n for n in bin_weekly if n.lower() not in excluded][:LIMIT_PER_BIN])

    # Prioritize subreddits trending in both daily and weekly, then remaining daily and weekly, deduplicated
    weekly_set = set(weekly)
    both = [n for n in daily if n in weekly_set]
    blended = list(dict.fromkeys(both + daily + weekly))
    return daily, weekly, blended


def write_list_atomic(path: Path, subreddits: Sequence[str]) -> None:
    if not subreddits:
        raise RuntimeError(f"Refusing to write empty list to {path}")
    tmp_path = path.with_name(path.name + ".tmp")
    tmp_path.write_text("\n".join(subreddits) + "\n", encoding="utf-8")
    tmp_path.replace(path)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate trending subreddit lists from gummysearch.com."
    )
    parser.add_argument(
        "period",
        choices=("daily", "weekly", "blended", "all"),
        help="List to output to stdout, or 'all' to write all three trending-gummy-*.txt files.",
    )
    parser.add_argument(
        "curl_wrapper",
        nargs="?",
        default=None,
        help="Optional curl wrapper command (e.g., curl_chrome154).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
        help="Output directory when period is 'all' (default: current directory).",
    )
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    curl_cmds = (args.curl_wrapper,) if args.curl_wrapper else DEFAULT_CURL_CMDS

    try:
        bins = [fetch_bin_lists(url, curl_cmds) for url in URLS]
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1

    if args.period == "daily":
        candidates = [n for d, _ in bins for n in d]
    elif args.period == "weekly":
        candidates = [n for _, w in bins for n in w]
    else:
        candidates = [n for d, w in bins for n in (*d, *w)]

    excluded = find_nsfw_subreddits(candidates)
    daily, weekly, blended = build_lists(bins, excluded)

    outputs = {
        "daily": daily,
        "weekly": weekly,
        "blended": blended,
    }

    if args.period == "all":
        for name, subreddits in outputs.items():
            if not subreddits:
                print(f"Aborting: {name} list is empty", file=sys.stderr)
                return 1
        for name, subreddits in outputs.items():
            write_list_atomic(args.output_dir / f"trending-gummy-{name}.txt", subreddits)
    else:
        subreddits = outputs[args.period]
        if not subreddits:
            print(f"Aborting: {args.period} list is empty", file=sys.stderr)
            return 1
        for subreddit in subreddits:
            print(subreddit)

    return 0


if __name__ == "__main__":
    sys.exit(main())
