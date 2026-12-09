# Subreddits

## [popular.txt](https://jeffreyca.github.io/subreddits/popular.txt)
List of popular subreddits retrieved using [Reddit's popular subreddits API](https://www.reddit.com/dev/api/#GET_subreddits_{where}). Updated weekly.

<details>
<summary>How to generate</summary>

To generate the list yourself, you'll need a Reddit app client ID and secret, which you can get from https://reddit.com/prefs/apps.

### GitHub Actions
1. Set the following repository secrets ([guide](https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions#creating-secrets-for-a-repository)):
    - `REDDIT_CLIENT_ID`
    - `REDDIT_CLIENT_SECRET`
2. The GitHub Action "Update popular subreddits" runs at 00:00 UTC on Sundays and Wednesdays, and can also be triggered manually.

### Local machine
1. Install Python 3
2. `pip install -r requirements.txt`
3. Set the `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` environment variables
4. `python scripts/gen_popular.py`

</details>

## [trending-gummy-blended.txt](https://jeffreyca.github.io/subreddits/trending-gummy-blended.txt), [trending-gummy-daily.txt](https://jeffreyca.github.io/subreddits/trending-gummy-daily.txt), [trending-gummy-weekly.txt](https://jeffreyca.github.io/subreddits/trending-gummy-weekly.txt)

> [!IMPORTANT]
> [trending-subriff-blended.txt](https://jeffreyca.github.io/subreddits/trending-subriff-blended.txt) now mirrors [trending-gummy-blended.txt](https://jeffreyca.github.io/subreddits/trending-gummy-blended.txt) so existing clients keep working without changing URLs, since [subriff.com](https://subriff.com/) stopped updating in October 2026. The last Subriff snapshot is archived in [trending-subriff-blended-archive.txt](https://jeffreyca.github.io/subreddits/trending-subriff-blended-archive.txt).

List of trending subreddits, sourced from [gummysearch.com](https://gummysearch.com/tools/top-subreddits/) with NSFW and quarantined subreddits filtered out via the Reddit API. Updated daily.

* Growth period: daily, weekly, blended (deduplicated combination of daily and weekly, prioritizing subreddits appearing in both)
* Size: large, huge, massive

<details>
<summary>How to generate</summary>

### GitHub Actions
The GitHub Action "Update trending subreddits (gummysearch)" runs twice a day and can also be triggered manually. Setting `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` repository secrets enables Reddit API NSFW/quarantine filtering.

### Local machine
1. Install Python 3
2. `pip install -r requirements.txt`
3. (Optional) Set the `REDDIT_CLIENT_ID` and `REDDIT_CLIENT_SECRET` environment variables to filter out NSFW/quarantined subreddits via the Reddit API
4. `python scripts/gen_trending_gummy.py <daily|weekly|blended|all>`

</details>

## Archived (no longer updated)

### [trending-subriff-blended-archive.txt](https://jeffreyca.github.io/subreddits/trending-subriff-blended-archive.txt)
Last snapshot of trending subreddits sourced from [subriff.com](https://subriff.com/) (last updated 2026-10-16).

### [trending-reddstats-daily.txt](https://jeffreyca.github.io/subreddits/trending-reddstats-daily.txt), [trending-reddstats-weekly.txt](https://jeffreyca.github.io/subreddits/trending-reddstats-weekly.txt)
Last snapshot of trending subreddits sourced from [reddstats.com](https://reddstats.com/ranking/relative?over18=False&period=daily&subscriber_classification=50001-100000) (last updated 2025-06-23).

### [trending-apollo.txt](https://jeffreyca.github.io/subreddits/trending-apollo.txt)
Original list of trending subreddits used by Apollo iOS app, extracted from `trending-subreddits.plist` (last updated 2023-09-09).
