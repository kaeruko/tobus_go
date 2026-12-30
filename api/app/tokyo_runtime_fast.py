from __future__ import annotations

import asyncio
import logging
import os
import time

from gtfs_loader import GtfsRepository, gtfs_repo
from gtfs_state import (
    download_compiled_lambda_assets,
    load_compiled_state,
    publish_compiled_repository,
)
from toei_engine import SpatialIndex, ensure_train_run_metadata
from toei_gtfs_topology import rebuild_toei_bus_topology
from tokyo_route_engine import TokyoRouteEngine
from tokyo_osm_walk import loaded_network, network_required
from tokyo_static_compatibility import load_tokyo_prebuilt, validate_toei_bus_graph_gtfs
from tokyo_time_bounds import prepare_static_time_index

from .runtime import LAMBDA_TMP_DIR, fetch_realtime_data_loop, refresh_realtime_bus_positions
from .runtime import setup_on_startup as setup_legacy_on_startup
from .services.tokyo_realtime_provider import TokyoRealtimeProvider


logger = logging.getLogger(__name__)


async def setup_on_startup(app, mode: str) -> None:
    if mode != "lambda":
        if "TOEI_GTFS_NATIVE_MODE" in os.environ:
            raise RuntimeError("Native GTFS staging requires lambda runtime mode")
        await setup_legacy_on_startup(app, mode)
        if getattr(app.state, "route_engine", None) is None:
            app.state.route_engine = TokyoRouteEngine(app)
        app.state.realtime_provider = TokyoRealtimeProvider(
            app.state.TM, refresh_realtime_bus_positions
        )
        return

    status = getattr(app.state, "loading_status", None)
    if status == "ready":
        return
    if status == "failed":
        error, first_traceback = app.state.startup_failure
        raise error.with_traceback(first_traceback)
    if status == "starting":
        raise RuntimeError("Tokyo Lambda initialization is already in progress")

    app.state.loading_status = "starting"
    app.state.gtfs_source_sha256 = os.getenv("GTFS_DATA_VERSION")
    try:
        _initialize_lambda(app)
    except Exception as error:
        app.state.startup_failure = (error, error.__traceback__)
        app.state.loading_status = "failed"
        logger.exception(
            "Tokyo Lambda initialization failed: gtfs_source_sha256=%s",
            app.state.gtfs_source_sha256,
        )
        raise


def _initialize_lambda(app) -> None:
    if "TOEI_GTFS_NATIVE_MODE" in os.environ:
        from toei_gtfs_publication import PRODUCTION_MODE, load_production
        if os.environ["TOEI_GTFS_NATIVE_MODE"] == PRODUCTION_MODE:
            import tempfile
            import boto3
            data_dir = os.getenv("DATA_DIR", LAMBDA_TMP_DIR)
            os.makedirs(data_dir, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="toei-production-", dir=data_dir) as tmp:
                assets = load_production(boto3.client("s3"), os.environ, tmp)
            _activate_native_stage(app, assets)
            app.state.gtfs_release_sha256 = assets.stage.sha256
            return
        _initialize_native_stage(app)
        return
    start_time = time.monotonic()
    data_dir = os.getenv("DATA_DIR", LAMBDA_TMP_DIR)
    os.environ["DATA_DIR"] = data_dir
    assets = download_compiled_lambda_assets(data_dir)
    app.state.gtfs_source_sha256 = assets.source_sha256

    print(f"[INFO] Loading prebuilt data from {assets.prebuilt_path}...")
    data = load_tokyo_prebuilt(assets.prebuilt_path)
    graph, manager = data["G"], data["TM"]
    loaded_network(graph, required=network_required())
    ensure_train_run_metadata(
        manager,
        os.getenv("TRAIN_TBL", os.path.join(data_dir, "odpt_TrainTimetable.json")),
    )
    spatial_index = data.get("SI")
    if spatial_index is None:
        spatial_index = SpatialIndex(graph)

    print(f"[INFO] Loading compiled GTFS state from {assets.compiled_state_path}...")
    staged = GtfsRepository(gtfs_repo.feed_id)
    load_compiled_state(
        staged,
        assets.compiled_state_path,
        expected_source_sha256=assets.source_sha256,
    )
    if assets.rebuild_bus_topology:
        started = time.monotonic()
        counts = rebuild_toei_bus_topology(graph, manager, staged)
        print(f"[INFO] Toei Bus GTFS topology generated in {time.monotonic() - started:.3f}s: {counts}")
    compatibility = validate_toei_bus_graph_gtfs(graph, manager, staged)
    print(
        "[INFO] Toei Bus ODPT/GTFS topology validated: "
        f"adjacencies={compatibility.graph_adjacencies}"
    )

    prepare_static_time_index(manager, staged)
    route_engine = TokyoRouteEngine(app)
    realtime_provider = TokyoRealtimeProvider(manager, refresh_realtime_bus_positions)

    publish_compiled_repository(gtfs_repo, staged)
    app.state.G = graph
    app.state.TM = manager
    app.state.SI = spatial_index
    app.state.WALK_RAD = data.get("WALK_RAD", 300)
    app.state.route_engine = route_engine
    app.state.realtime_provider = realtime_provider
    # Keep periodic maintenance outside the synchronous static data load.
    asyncio.create_task(fetch_realtime_data_loop(manager))
    app.state.validated_gtfs_sha256 = assets.source_sha256
    app.state.loading_status = "ready"
    print(f"[INFO] Tokyo static data ready in {time.monotonic() - start_time:.2f}s")


def _initialize_native_stage(app) -> None:
    """Explicit opt-in; never run the legacy downloader/rebuilder on failure."""
    import tempfile
    from pathlib import Path

    from toei_gtfs_native_stage import load_native_stage, staging_bucket
    from .services.toei_native_stage_realtime import NativeStageRealtimeRefresh

    bucket = staging_bucket(os.environ)
    import boto3

    pins = {key: os.environ[key] for key in (
        "S3_PREBUILT_KEY", "S3_GTFS_STATE_KEY", "GTFS_DATA_VERSION")}
    data_dir = Path(os.getenv("DATA_DIR", LAMBDA_TMP_DIR))
    data_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="toei-native-stage-", dir=data_dir) as tmp:
        assets = load_native_stage(boto3.client("s3"), bucket, pins, Path(tmp) / "assets",
                                   mode=os.environ["TOEI_GTFS_NATIVE_MODE"])
    _activate_native_stage(app, assets)
    print(f"[INFO] Native GTFS staging ready: manifest={assets.stage.sha256}")


def _activate_native_stage(app, assets, *, realtime_fetch=None, start_maintenance=True):
    """Activate only after the stage loader has validated all checksums."""
    from .services.toei_native_stage_realtime import NativeStageRealtimeRefresh

    graph, manager = assets.data["G"], assets.data["TM"]
    staged = assets.repository
    if gtfs_repo.is_loaded or gtfs_repo.feed_id != staged.feed_id or staged.schema_version != 3 or not staged.is_loaded:
        raise RuntimeError("Native GTFS stage requires an unloaded matching singleton and a loaded v3 repository")
    loaded_network(graph, required=network_required())
    ensure_train_run_metadata(manager, os.getenv("TRAIN_TBL", os.path.join(
        os.getenv("DATA_DIR", LAMBDA_TMP_DIR), "odpt_TrainTimetable.json")))
    prepare_static_time_index(manager, staged)
    route_engine = TokyoRouteEngine(app)
    refresh = (NativeStageRealtimeRefresh(assets) if realtime_fetch is None
               else NativeStageRealtimeRefresh(assets, fetch_bytes=realtime_fetch))
    provider = TokyoRealtimeProvider(manager, refresh)
    # Explicitly authorized schema transition in the staging branch only. The
    # singleton identity must stay stable for API modules that imported it.
    gtfs_repo.__dict__ = vars(staged).copy()
    app.state.G, app.state.TM, app.state.SI = graph, manager, assets.data["SI"]
    app.state.WALK_RAD = assets.data["WALK_RAD"]
    app.state.route_engine = route_engine
    app.state.realtime_provider = provider
    app.state.native_explore = assets.explore
    app.state.gtfs_stage_manifest_sha256 = assets.stage.sha256
    app.state.gtfs_source_sha256 = assets.stage.draft.data["sha256"]
    app.state.validated_gtfs_sha256 = assets.stage.draft.data["sha256"]
    if start_maintenance:
        asyncio.create_task(fetch_realtime_data_loop(manager, bus_refresh=refresh))
    app.state.loading_status = "ready"
