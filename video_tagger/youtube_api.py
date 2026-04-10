import logging
import os

import isodate
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build, Resource

from video_tagger.dataclasses import Playlist, PlaylistVideo, Video
import utils.utils as utils


logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/youtube.readonly"]


# YouTube API Authentication
def get_youtube_service() -> Resource:
    logger.info("API: getting service")
    creds = None

    # Load cached token
    if os.path.exists(utils.project_path("config/yt_token.json")):
        creds = Credentials.from_authorized_user_file(utils.project_path("config/yt_token.json"), SCOPES)

    # Try refreshing expired tokens
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception:
            creds = None # Force new login

    # Full login if no valid credentials
    if not creds:
        flow = InstalledAppFlow.from_client_secrets_file(
            utils.project_path("config/client_secret.json"), SCOPES
        )
        creds = flow.run_local_server()

        with open(utils.project_path("config/yt_token.json"), "w") as token:
            token.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def fetch_playlist_info(service: Resource, playlist_id: str) -> tuple[Playlist, str, int | None]:
    logger.info("API request: fetching playlist info")
    request = service.playlists().list(
        part="snippet,contentDetails",
        id=playlist_id
    )
    response = request.execute()
    
    items = response.get("items")
    if not len(items):
        logger.warning(f"Playlist {playlist_id} not found")
        return
    
    item = items[0]
    snippet = item["snippet"]
    content_details = item["contentDetails"]
    
    playlist = Playlist(
        playlist_id=playlist_id,
        title=snippet.get("title", ""),
        description=snippet.get("description", ""),
        channel=snippet.get("channelTitle", ""),
        published=isodate.parse_datetime(snippet.get("publishedAt", "")),
        thumbnail_url=snippet["thumbnails"]["default"]["url"],
        video_count=int(content_details.get("itemCount", 0))
    )
    
    return playlist, response.get("nextPageToken"), response.get("pageInfo", {}).get("totalResults")


def fetch_playlist_page(service: Resource, playlist_id: str, page_size: int, page_token = None) -> tuple[list[PlaylistVideo], str, int | None]:
    logger.info(f"API request: fetching playlist page - token={page_token}")
    request = service.playlistItems().list(
        part="snippet,contentDetails",
        playlistId=playlist_id,
        maxResults=page_size,
        pageToken=page_token,
    )
    response = request.execute()

    videos = []
    for i, item in enumerate(response.get("items", [])):
        snippet = item["snippet"]
        video_id = snippet["resourceId"]["videoId"]

        # Fetch video details (views, etc)
        video_request = service.videos().list(
            part="snippet,statistics,player,contentDetails",
            id=video_id
        )
        video_data_list = video_request.execute()
        deleted_video = len(video_data_list["items"]) == 0
        
        video_info = None if deleted_video else video_data_list["items"][0]
        
        video = Video(
            video_id=video_id,
            title=
                None if deleted_video
                else snippet.get("title", ""),
            description=
                None if deleted_video
                else snippet.get("description", ""),
            channel=
                None if deleted_video
                else snippet.get("channel", video_info["snippet"].get("channelTitle")),
            published=
                None if deleted_video
                else isodate.parse_datetime(video_info["snippet"].get("publishedAt", None)),
            thumbnail_url=
                None if deleted_video
                else snippet["thumbnails"]["default"]["url"],
            duration=
                None if deleted_video
                else isodate.parse_duration(video_info["contentDetails"].get("duration", "")),
            views=
                None if deleted_video
                else int(video_info["statistics"].get("viewCount", 0)),
            likes=
                None if deleted_video
                else int(video_info["statistics"].get("likeCount", 0)),
            comments=
                None if deleted_video
                else int(video_info["statistics"].get("commentCount", 0)),
            player=
                None if deleted_video
                else video_info["player"].get("embedHtml", ""),
            deleted=deleted_video
        )
        playlist_video = PlaylistVideo(
            video_id=video_id,
            video=video,
            playlist_id=playlist_id,
            playlist_index=snippet.get("position", i),
            added=isodate.parse_datetime(snippet.get("publishedAt", None))
        )
        videos.append(playlist_video)

    return videos, response.get("nextPageToken"), response.get("pageInfo", {}).get("totalResults")