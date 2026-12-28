import re
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs
from xml.etree.ElementTree import Element

import httpx

from app.features.tasks.definitions.results import HandleTask, TaskFailure, TaskItem, TaskResult
from app.features.ytdlp.utils import get_archive_id
from app.library.config import Config
from app.library.logging import get_logger

from ._base_handler import BaseHandler

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

LOG = get_logger()


class YoutubeHandler(BaseHandler):
    FEED: str = "https://www.youtube.com/feeds/videos.xml?{type}={id}"
    TAB_PREFIXES = {"videos": "UULF", "shorts": "UUSH", "streams": "UULV"}

    CHANNEL_REGEX: re.Pattern[str] = re.compile(
        r"^https?://(?:www\.)?youtube\.com/channel/(?P<id>UC[0-9A-Za-z_-]{22})"
        r"(?:/(?P<tab>[a-z]+))?/?(?:[?#].*)?$"
    )

    PLAYLIST_REGEX: re.Pattern[str] = re.compile(
        r"^https?://(?:www\.)?youtube\.com/(?:playlist|watch)\?(?P<query>[^#]*)"
    )

    @staticmethod
    async def can_handle(task: HandleTask) -> bool:
        LOG.debug(
            "Checking if task '%s' uses a parsable YouTube URL.",
            task.name,
            extra={"task_name": task.name, "url": task.url},
        )
        return YoutubeHandler.parse(task.url) is not None

    @staticmethod
    async def _get(task: HandleTask, params: dict, parsed: dict[str, str]) -> tuple[str, list[dict[str, str]], int]:
        """
        Fetch the feed and return raw entries.

        Args:
            task (Task): The task containing the YouTube URL.
            params (dict): The ytdlp options.
            parsed (dict): The parsed URL components.

        Returns:
            tuple[str, list[dict[str, str]], int]: The feed URL, list of

        """
        from defusedxml.ElementTree import fromstring

        feed_url: str = YoutubeHandler.FEED.format(type=parsed["type"], id=parsed["id"])
        LOG.debug("'%s': Fetching feed.", task.name, extra={"task_name": task.name, "feed_url": feed_url})

        response = await YoutubeHandler.request(url=feed_url, ytdlp_opts=params)
        response.raise_for_status()

        root: Element[str] = fromstring(response.text)
        ns: dict[str, str] = {
            "atom": "http://www.w3.org/2005/Atom",
            "yt": "http://www.youtube.com/xml/schemas/2015",
            "media": "http://search.yahoo.com/mrss/",
        }

        items: list[dict[str, str]] = []
        real_count = 0

        for entry in root.findall("atom:entry", ns):
            vid_elem: Element[str] | None = entry.find("yt:videoId", ns)
            vid: str = vid_elem.text if vid_elem is not None and vid_elem.text else ""
            if not vid:
                LOG.warning(
                    "'%s': Entry in the feed is missing a video ID. Skipping.",
                    task.name,
                    extra={"task_name": task.name, "feed_url": feed_url},
                )
                continue

            url: str = f"https://www.youtube.com/watch?v={vid}"

            id_dict: dict[str, str | None] = get_archive_id(url)
            archive_id: str | None = id_dict.get("archive_id")
            if not archive_id:
                LOG.warning(
                    "Task '%s' could not compute an archive ID for a YouTube video. Skipping item.",
                    task.name,
                    extra={"task_name": task.name, "video_id": vid, "url": url},
                )
                continue

            title_elem: Element[str] | None = entry.find("atom:title", ns)
            title: str = title_elem.text if title_elem is not None and title_elem.text else ""
            description_elem = entry.find("media:group/media:description", ns)
            description: str = description_elem.text if description_elem is not None and description_elem.text else ""
            thumbnail_elem = entry.find("media:group/media:thumbnail", ns)
            thumbnail = thumbnail_elem.get("url", "") if thumbnail_elem is not None else ""

            pub_elem: Element[str] | None = entry.find("atom:published", ns)
            published: str = pub_elem.text if pub_elem is not None and pub_elem.text else ""

            real_count += 1

            items.append(
                {
                    "id": vid,
                    "url": url,
                    "title": title,
                    "description": description,
                    "published": published,
                    "archive_id": archive_id,
                    "thumbnail": thumbnail,
                }
            )

        return feed_url, items, real_count

    @staticmethod
    async def extract(task: HandleTask, config: Config | None = None) -> TaskResult | TaskFailure:
        _ = config
        parsed: dict[str, str] | None = YoutubeHandler.parse(task.url)
        if not parsed:
            return TaskFailure(message="Unrecognized YouTube channel or playlist URL.")

        params: dict = task.get_ytdlp_opts().get_all()

        try:
            feed_url, items, real_count = await YoutubeHandler._get(task, params, parsed)
        except httpx.HTTPError as exc:
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 404:
                match = YoutubeHandler.CHANNEL_REGEX.match(task.url)
                if match and (tab := match.group("tab")):
                    return TaskFailure(message=f"YouTube returned 404 for this channel's /{tab} feed.", error=str(exc))
            return TaskFailure(message="Failed to fetch YouTube feed.", error=str(exc))
        except Exception as exc:
            LOG.exception(
                "Failed to fetch YouTube feed for task '%s'.",
                task.name,
                extra={
                    "task_id": task.id,
                    "task_name": task.name,
                    "url": task.url,
                    "exception_type": type(exc).__name__,
                },
            )
            return TaskFailure(message="Failed to fetch YouTube feed.", error=str(exc))

        task_items: list[TaskItem] = []

        for entry in items:
            if not (url := entry.get("url")):
                continue

            archive_id: str | None = entry.get("archive_id")
            metadata: dict[str, Any] = {"published": entry.get("published")}

            task_items.append(
                TaskItem(
                    url=url,
                    title=entry.get("title"),
                    archive_id=archive_id,
                    thumbnail=entry.get("thumbnail"),
                    description=entry.get("description"),
                    metadata=metadata,
                )
            )

        return TaskResult(items=task_items, metadata={"feed_url": feed_url, "entry_count": real_count})

    @staticmethod
    def parse(url: str) -> dict[str, str] | None:
        if m := YoutubeHandler.CHANNEL_REGEX.match(url):
            channel_id = m.group("id")
            if not (tab := m.group("tab")):
                return {"type": "channel_id", "id": channel_id}

            if prefix := YoutubeHandler.TAB_PREFIXES.get(tab):
                return {"type": "playlist_id", "id": prefix + channel_id[2:]}
            return None

        if m := YoutubeHandler.PLAYLIST_REGEX.match(url):
            playlist_id = parse_qs(m.group("query")).get("list", [""])[0]
            if re.fullmatch(r"[A-Za-z0-9_-]+", playlist_id):
                return {"type": "playlist_id", "id": playlist_id}

        return None

    @staticmethod
    def tests() -> list[tuple[str, bool]]:
        """
        Test cases for the URL parser.

        Returns:
            list[tuple[str, bool]]: A list of tuples containing the URL and expected result.

        """
        return [
            ("https://www.youtube.com/channel/UCabcdefghijklmnopqrstuv", True),
            ("https://youtube.com/channel/UCabcdefghijklmnopqrstuv/videos", True),
            ("https://youtube.com/channel/UCabcdefghijklmnopqrstuv/shorts", True),
            ("https://youtube.com/channel/UCabcdefghijklmnopqrstuv/streams", True),
            ("https://youtube.com/channel/UCabcdefghijklmnopqrstuv/playlists", False),
            ("https://youtube.com/channel/UCabc123/videos", False),
            ("https://youtube.com/c/MyCustomName", False),
            ("https://youtube.com/user/SomeUser123", False),
            ("https://youtube.com/@SomeHandle", False),
            ("https://youtube.com/playlist?list=PLxyz789ABCDEFGHIJ", True),
            ("https://youtube.com/watch?v=foo&list=PLxyz789ABCDEFGHIJ", True),
            ("https://youtube.com/watch?list=PLxyz789ABCDEFGHIJ&v=foo", True),
            ("https://youtube.com/watch?v=foo#&list=PLxyz789ABCDEFGHIJ", False),
            ("https://youtube.com/playlist?list=PLabc%26index%3D2", False),
            ("https://youtube.com/watch?v=foo", False),
        ]
