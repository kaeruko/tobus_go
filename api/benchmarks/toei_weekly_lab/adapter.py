"""Test image only. Replay saved official feeds and direct-invoke the isolated API."""
import os
import re
import shutil
from pathlib import Path
from unittest.mock import patch


def guard(context, kind):
    name = context.function_name
    if not re.fullmatch("toeigo-v3check-[a-f0-9]{12}-" + kind, name):
        raise RuntimeError("not a weekly lab")
    base = name.rsplit("-", 1)[0]
    if (os.environ["S3_BUCKET_NAME"] != base + "-dest" or
            os.environ["S3_GTFS_NATIVE_STAGING_BUCKET"] != base + "-source"):
        raise RuntimeError("foreign bucket")


def build(event, context):
    import toei_gtfs_stage_refresh as stage
    from gtfs_refresh import DownloadResult
    guard(context, "builder")
    feed = os.environ["LAB_FEED"]
    if feed not in ("incident", "current"):
        raise ValueError(feed)

    class Download:
        def download(self, url, headers, destination):
            shutil.copyfile("/var/task/" + feed + ".zip", destination)
            return DownloadResult(200, sha256=stage.sha256_file(destination), size=Path(destination).stat().st_size)

    with patch.object(stage, "UrllibDownloader", Download):
        return stage.lambda_handler(event, context)


def publish(event, context):
    import toei_gtfs_publication as pub
    import toei_publication_invoke
    guard(context, "publisher")
    with patch.object(pub, "lambda_handler", pub.weekly_handler):
        if os.environ.get("LAB_FAIL_PROBE") == "1":
            with patch.object(pub, "_probe", side_effect=RuntimeError("LAB_AFTER_API_UPDATE")):
                return toei_publication_invoke.handler(event, context)
        return toei_publication_invoke.handler(event, context)
