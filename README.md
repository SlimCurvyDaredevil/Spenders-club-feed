# Spenders Club Feed

A small, best-effort JSON feed for a Scriptable iOS widget showing recent public posts from **@spenders_club**.

## Feed URL

Once the first successful refresh runs, Scriptable can read:

`https://raw.githubusercontent.com/SlimCurvyDaredevil/Spenders-club-feed/main/feed.json`

The JSON contains the username, refresh timestamp, source, and up to 20 recent posts (text, post URL, timestamp, and image URLs).

## Automatic refresh

GitHub Actions is configured to attempt a refresh every 15 minutes. You can also start one manually:

1. Open the **Actions** tab.
2. Select **Refresh X feed**.
3. Choose **Run workflow** and confirm.

The workflow needs repository Actions enabled and permission for its workflow token to write repository contents.

## Important reliability note

X does not provide a free, guaranteed public timeline API. This project tries the public profile page and X's syndication timeline page without signing in. X may block or rate-limit GitHub's servers, or change the page structure. If a refresh cannot retrieve posts, the script preserves the last successful `feed.json` rather than replacing it with an empty feed. The 15-minute schedule is an attempt interval, not a guarantee that new posts will appear within 15 minutes.

No X password, cookie, or API token is stored in this repository.
