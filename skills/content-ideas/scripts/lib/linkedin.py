"""LinkedIn fetchers via ScrapeCreators.

The profile endpoint returns a person's public profile including
``recentPosts`` — but those entries carry no date or engagement. Each recent
post is therefore enriched with a follow-up ``/v1/linkedin/post`` lookup
(one credit per post), capped at PROFILE_POST_LIMIT to keep credit usage
bounded (a profile fetch costs at most 1 + PROFILE_POST_LIMIT credits).
"""

from . import dates
from .http import sc_get
from .urls import extract_handle_from_url

# Max recentPosts enriched per profile fetch; each enrichment is one credit.
PROFILE_POST_LIMIT = 8
MAX_COMMENTS = 25


def _profile_url(handle):
    """Build a person profile URL from a handle (accepts a full URL too)."""
    if handle.startswith("http"):
        return handle
    return "https://www.linkedin.com/in/%s/" % handle.strip("/@")


def _normalize_post(data, url, fallback_author=""):
    """Map a /v1/linkedin/post response onto the shared post schema."""
    author = (data.get("author") or {}).get("name") or fallback_author
    text = data.get("description") or data.get("headline") or ""
    title = data.get("name") or ""
    if title and title not in text:
        text = ("%s\n%s" % (title, text)).strip()
    return {
        "text": text,
        "url": data.get("url") or url,
        "author": author,
        "date": dates.parse_iso_date(data.get("datePublished")),
        "platform": "linkedin",
        "engagement": {
            "likes": data.get("likeCount", 0) or 0,
            "comments": data.get("commentCount", 0) or 0,
            "reposts": data.get("repostCount", 0) or data.get("shareCount", 0) or 0,
        },
    }


def fetch_profile(handle, api_key):
    """GET /v1/linkedin/profile — recent posts for a person, enriched per post.

    recentPosts entries only carry a preview title and a link, so each one is
    enriched via fetch_post. Posts whose enrichment fails are kept with the
    preview text and empty engagement rather than dropped, so the feed still
    sees them.
    """
    data = sc_get("/v1/linkedin/profile", {"url": _profile_url(handle)}, api_key)
    if not data:
        return []
    posts = []
    for recent in (data.get("recentPosts") or [])[:PROFILE_POST_LIMIT]:
        link = recent.get("link") or ""
        if not link:
            continue
        post = fetch_post(link, api_key, fallback_author=handle)
        if post is None:
            post = {
                "text": recent.get("title", ""),
                "url": link,
                "author": handle,
                "date": None,
                "platform": "linkedin",
                "engagement": {"likes": 0, "comments": 0, "reposts": 0},
            }
        posts.append(post)
    return posts


def fetch_post(url, api_key, fallback_author=""):
    """GET /v1/linkedin/post — a single post or article by URL."""
    data = sc_get("/v1/linkedin/post", {"url": url}, api_key)
    if not data:
        return None
    if not fallback_author:
        fallback_author = extract_handle_from_url(url, "linkedin") or ""
    return _normalize_post(data, url, fallback_author)


def fetch_comments(post_url, api_key):
    """Top comments for a post — included in the /v1/linkedin/post response."""
    data = sc_get("/v1/linkedin/post", {"url": post_url}, api_key)
    if not data:
        return []
    comments = []
    for c in (data.get("comments") or [])[:MAX_COMMENTS]:
        comments.append({
            "author": c.get("author", ""),
            "text": c.get("text", ""),
            "likes": c.get("likeCount", 0) or 0,
        })
    return comments


def fetch_transcript(post_url, api_key):
    """GET /v1/linkedin/post/transcript — spoken content of a video post."""
    data = sc_get("/v1/linkedin/post/transcript", {"url": post_url}, api_key)
    if not data:
        return None
    transcript = data.get("transcript")
    if isinstance(transcript, list):
        transcript = " ".join(
            seg.get("text", "") for seg in transcript if isinstance(seg, dict)
        ).strip()
    return transcript or None
