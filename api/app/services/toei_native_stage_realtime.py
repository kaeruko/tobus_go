"""Explicit staging-only GTFS-RT cache, bound to a verified static generation."""
from __future__ import annotations

import asyncio
import os
import time

import httpx
from toei_gtfs_realtime import CALENDAR_WINDOW_5_30, parse_native_vehicle_positions


async def fetch_native_realtime_bytes():
    token = os.environ.get("ODPT_API_TOKEN")
    if not token:
        raise RuntimeError("ODPT_API_TOKEN not set")
    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get("https://api-public.odpt.org/api/v4/gtfs/realtime/ToeiBus",
                                    params={"acl:consumerKey": token})
    if response.status_code != 200:
        raise RuntimeError(f"GTFS-RT HTTP {response.status_code}")
    return response.content


class NativeStageRealtimeRefresh:
    def __init__(self, assets, fetch_bytes=fetch_native_realtime_bytes):
        self.manager = assets.data["TM"]
        self.repo = assets.repository
        self.source_sha = assets.stage.draft.data["sha256"]
        self.manifest_sha = assets.stage.sha256
        self.fetch_bytes = fetch_bytes
        self.lock = asyncio.Lock()
        self.last_error = None
        self._invalidate(None)

    def _invalidate(self, detail):
        self.manager.latest_bus_positions = []
        self.manager.latest_bus_positions_refreshed_at = 0.0
        self.manager.latest_bus_positions_fetched_at = 0.0
        self.manager.latest_bus_positions_error = detail

    async def __call__(self, tm, max_age_seconds=45):
        if tm is not self.manager:
            raise RuntimeError("GTFS-RT stage manager generation mismatch")
        async with self.lock:
            refreshed = tm.latest_bus_positions_refreshed_at
            if refreshed and time.monotonic() - refreshed < max_age_seconds:
                return True
            try:
                rows = parse_native_vehicle_positions(await self.fetch_bytes(), self.repo,
                                                       observation_policy=CALENDAR_WINDOW_5_30)
            except Exception as error:
                # Preserve the exception for diagnostics, but don't expose token-bearing URLs
                # or serve any previous snapshot after a failed refresh.
                self.last_error = error
                self._invalidate(f"Native GTFS-RT refresh failed: {type(error).__name__}")
                return False
            self.last_error = None
            tm.latest_bus_positions = [
                {**row, "static_source_sha256": self.source_sha,
                 "static_manifest_sha256": self.manifest_sha} for row in rows]
            tm.latest_bus_positions_refreshed_at = time.monotonic()
            tm.latest_bus_positions_fetched_at = time.time()
            tm.latest_bus_positions_error = None
            return True
