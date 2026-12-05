import 'dart:math' as math;

import 'package:flutter/cupertino.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/app_localizations.dart';
import '../l10n/display_walk_localizations.dart';
import '../models/route_map_segment.dart';
import '../services/display_walk_geometry_service.dart';
import '../services/route_walk_display_controller.dart';
import '../utils/stop_map_utils.dart';

typedef _RouteMapSource = ({
  RouteMapPreview preview,
  RouteWalkDisplayController controller,
});

class RouteMapPreview extends StatefulWidget {
  final List<LatLng> points;
  final String? originPlaceId;
  final String? destinationPlaceId;
  final Color routeColor;
  final List<RouteMapSegment>? routeGeometry;
  final LatLng? vehiclePosition;
  final bool showOpenButton;
  final double height;
  final EdgeInsetsGeometry margin;
  final bool interactive;
  final bool openExternalOnTap;
  final bool rotateGesturesEnabled;
  final bool tiltGesturesEnabled;
  final bool showUserLocation;
  final bool showExpandButton;
  final ValueNotifier<Map<int, DisplayWalkFacilitySelection>>?
  walkingFacilitySelections;
  final RouteWalkDisplayController? walkingDisplayController;

  const RouteMapPreview({
    super.key,
    required this.points,
    this.originPlaceId,
    this.destinationPlaceId,
    this.routeColor = CupertinoColors.activeBlue,
    this.routeGeometry,
    this.vehiclePosition,
    this.showOpenButton = true,
    this.height = 200,
    this.margin = const EdgeInsets.symmetric(horizontal: 16),
    this.interactive = true,
    this.openExternalOnTap = true,
    this.rotateGesturesEnabled = true,
    this.tiltGesturesEnabled = true,
    this.showUserLocation = false,
    this.showExpandButton = true,
    this.walkingFacilitySelections,
    this.walkingDisplayController,
  }) : assert(height > 0);

  @override
  State<RouteMapPreview> createState() => _RouteMapPreviewState();
}

class _RouteMapPreviewState extends State<RouteMapPreview> {
  CameraPosition? _cameraPosition;
  bool _openingMaps = false;
  bool _choosingStationEntrance = false;
  late final ValueNotifier<_RouteMapSource> _expandedSource;
  late RouteWalkDisplayController _walkController;
  late bool _ownsWalkController;
  Map<int, DisplayWalkLine> get _walkLines => _walkController.lines;
  List<RouteMapSegment>? get _routeGeometry => _walkController.geometry;

  void _bindWalkController() {
    _ownsWalkController = widget.walkingDisplayController == null;
    _walkController =
        widget.walkingDisplayController ??
        RouteWalkDisplayController(
          geometry: widget.routeGeometry,
          originPlaceId: widget.originPlaceId,
          destinationPlaceId: widget.destinationPlaceId,
          selections: widget.walkingFacilitySelections,
        );
    _walkController.addListener(_walkDisplayChanged);
  }

  void _walkDisplayChanged() {
    if (!mounted) return;
    setState(() {});
  }

  Future<void> _openOsmAttribution() async {
    final uri = Uri.parse('https://www.openstreetmap.org/copyright');
    if (!await launchUrl(uri, mode: LaunchMode.externalApplication)) {
      throw StateError('Could not open OpenStreetMap attribution: $uri');
    }
  }

  Future<void> _chooseStationEntrance() async {
    if (_choosingStationEntrance) return;
    setState(() => _choosingStationEntrance = true);
    try {
      await _chooseStationEntranceDetails();
    } finally {
      if (mounted) setState(() => _choosingStationEntrance = false);
    }
  }

  Future<void> _chooseStationEntranceDetails() async {
    final geometry = _routeGeometry;
    if (geometry == null) return;
    final geometryKey = _walkController.geometryKey;
    final l10n = AppLocalizations.of(context);
    final endpoint =
        await showCupertinoModalPopup<({int index, bool start, LatLng point})>(
          context: context,
          builder: (sheetContext) => CupertinoActionSheet(
            title: Text(l10n.stationGroundEntrances),
            message: Text(l10n.walkGeometryReference),
            actions: [
              for (var i = 0, walk = 0; i < geometry.length; i++)
                if (geometry[i].kind == 'walk' &&
                    geometry[i].source != 'openstreetmap') ...[
                  CupertinoActionSheetAction(
                    onPressed: () => Navigator.of(sheetContext).pop((
                      index: i,
                      start: true,
                      point: geometry[i].points.first,
                    )),
                    child: Text(l10n.walkFacilityEndpoint(++walk, true)),
                  ),
                  CupertinoActionSheetAction(
                    onPressed: () => Navigator.of(sheetContext).pop((
                      index: i,
                      start: false,
                      point: geometry[i].points.last,
                    )),
                    child: Text(l10n.walkFacilityEndpoint(walk, false)),
                  ),
                ],
            ],
            cancelButton: CupertinoActionSheetAction(
              onPressed: () => Navigator.of(sheetContext).pop(),
              child: Text(l10n.cancel),
            ),
          ),
        );
    if (endpoint == null ||
        !mounted ||
        _walkController.geometryKey != geometryKey) {
      return;
    }
    List<DisplayWalkFacility> facilities;
    try {
      facilities = (await DisplayWalkGeometryService.shared.getFacilities())
          .where((g) => g.canSelectAt(endpoint.point))
          .toList();
    } catch (_) {
      if (!mounted) return;
      await showCupertinoDialog<void>(
        context: context,
        builder: (dialogContext) => CupertinoAlertDialog(
          content: Text(l10n.walkGeometryUnavailable),
          actions: [
            CupertinoDialogAction(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: Text(l10n.ok),
            ),
          ],
        ),
      );
      return;
    }
    if (!mounted || _walkController.geometryKey != geometryKey) return;
    final old = _walkController.selections[endpoint.index];
    final selected = endpoint.start ? old?.startId : old?.endId;
    final choice = await showCupertinoModalPopup<String>(
      context: context,
      builder: (sheetContext) => CupertinoActionSheet(
        title: Text(l10n.stationGroundEntrances),
        message: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              facilities.isEmpty
                  ? l10n.noReviewedStation
                  : l10n.walkGeometryReference,
            ),
            CupertinoButton(
              padding: EdgeInsets.zero,
              onPressed: _openOsmAttribution,
              child: const Text(
                '© OpenStreetMap contributors',
                style: TextStyle(fontSize: 12),
              ),
            ),
          ],
        ),
        actions: [
          for (final facility in facilities)
            CupertinoActionSheetAction(
              isDefaultAction: selected == facility.id,
              onPressed: () => Navigator.of(sheetContext).pop(facility.id),
              child: Text(facility.name),
            ),
          if (selected != null)
            CupertinoActionSheetAction(
              onPressed: () => Navigator.of(sheetContext).pop(''),
              child: Text(l10n.clearStationSelection),
            ),
        ],
        cancelButton: CupertinoActionSheetAction(
          onPressed: () => Navigator.of(sheetContext).pop(),
          child: Text(l10n.cancel),
        ),
      ),
    );
    if (choice == null ||
        !mounted ||
        _walkController.geometryKey != geometryKey) {
      return;
    }
    final updated = Map<int, DisplayWalkFacilitySelection>.of(
      _walkController.selections,
    );
    final id = choice.isEmpty ? null : choice;
    final selection = (
      startId: endpoint.start ? id : old?.startId,
      endId: endpoint.start ? old?.endId : id,
    );
    if (selection.startId == null && selection.endId == null) {
      updated.remove(endpoint.index);
    } else {
      updated[endpoint.index] = selection;
    }
    _walkController.setSelections(updated);
  }

  List<RouteMapSegment>? get _displayGeometry =>
      _routeGeometry?.asMap().entries.expand((entry) {
        final segment = entry.value;
        if (segment.kind != 'walk' || segment.source == 'openstreetmap') {
          return [segment];
        }
        final line = _walkLines[entry.key];
        return line?.available == true
            ? [
                RouteMapSegment(
                  kind: 'walk',
                  source: 'openstreetmap',
                  points: line!.points!,
                ),
              ]
            : <RouteMapSegment>[];
      }).toList();

  Set<Marker> _stationEntranceMarkers(AppLocalizations l10n) {
    final markers = <Marker>{};
    for (final entry in _walkController.selections.entries) {
      final line = _walkLines[entry.key];
      if (line?.resolved != true) continue;
      for (final side in [
        (id: entry.value.startId, name: 'start', point: line!.points!.first),
        (id: entry.value.endId, name: 'end', point: line.points!.last),
      ]) {
        if (side.id == null) continue;
        markers.add(
          Marker(
            markerId: MarkerId('walk-facility-${entry.key}-${side.name}'),
            position: side.point,
            infoWindow: InfoWindow(title: l10n.stationGroundEntrances),
            icon: BitmapDescriptor.defaultMarkerWithHue(
              BitmapDescriptor.hueGreen,
            ),
          ),
        );
      }
    }
    return markers;
  }

  @override
  void initState() {
    super.initState();
    _bindWalkController();
    _expandedSource = ValueNotifier((
      preview: widget,
      controller: _walkController,
    ));
  }

  @override
  void didUpdateWidget(covariant RouteMapPreview oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.walkingDisplayController != widget.walkingDisplayController) {
      _walkController.removeListener(_walkDisplayChanged);
      if (_ownsWalkController) _walkController.dispose();
      _bindWalkController();
    }
    if (_ownsWalkController) {
      if (oldWidget.walkingFacilitySelections !=
          widget.walkingFacilitySelections) {
        _walkController.bindSelections(widget.walkingFacilitySelections);
      }
      _walkController.updateGeometry(
        widget.routeGeometry,
        originPlaceId: widget.originPlaceId,
        destinationPlaceId: widget.destinationPlaceId,
      );
    }
    // Keep route geometry and live vehicle positions current while expanded.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) {
        _expandedSource.value = (preview: widget, controller: _walkController);
      }
    });
  }

  @override
  void dispose() {
    _walkController.removeListener(_walkDisplayChanged);
    if (_ownsWalkController) _walkController.dispose();
    _expandedSource.dispose();
    super.dispose();
  }

  void _expandMap() {
    Navigator.of(context).push<void>(
      CupertinoPageRoute<void>(
        builder: (_) => _ExpandedRouteMapPage(source: _expandedSource),
      ),
    );
  }

  Future<void> _openGoogleMapsCoordinate(LatLng point) => _openGoogleMapsUri(
    buildGoogleMapsCoordinateUri(
      latitude: point.latitude,
      longitude: point.longitude,
    ),
  );

  Future<void> _openGoogleMapsView(CameraPosition camera) => _openGoogleMapsUri(
    buildGoogleMapsMapViewUri(
      latitude: camera.target.latitude,
      longitude: camera.target.longitude,
      zoom: camera.zoom.round(),
    ),
  );

  Future<void> _openGoogleMapsUri(Uri uri) async {
    if (_openingMaps) return;
    setState(() => _openingMaps = true);
    try {
      final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
      if (!opened) {
        throw StateError('Google Maps launch returned false: uri=$uri');
      }
    } catch (error, stackTrace) {
      FlutterError.reportError(
        FlutterErrorDetails(
          exception: error,
          stack: stackTrace,
          library: 'route_map_preview',
          context: ErrorDescription('opening Google Maps: uri=$uri'),
        ),
      );
      if (!mounted) return;
      final l10n = AppLocalizations.of(context);
      await showCupertinoDialog<void>(
        context: context,
        builder: (dialogContext) => CupertinoAlertDialog(
          title: Text(l10n.googleMapsOpenFailed),
          content: Text('$error\n$uri'),
          actions: [
            CupertinoDialogAction(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: Text(l10n.close),
            ),
          ],
        ),
      );
    } finally {
      if (mounted) setState(() => _openingMaps = false);
    }
  }

  LatLng _centerOf(List<LatLng> values) {
    var minLat = values.first.latitude;
    var maxLat = values.first.latitude;
    var minLon = values.first.longitude;
    var maxLon = values.first.longitude;

    for (final point in values.skip(1)) {
      minLat = math.min(minLat, point.latitude);
      maxLat = math.max(maxLat, point.latitude);
      minLon = math.min(minLon, point.longitude);
      maxLon = math.max(maxLon, point.longitude);
    }

    return LatLng((minLat + maxLat) / 2, (minLon + maxLon) / 2);
  }

  double _zoomFor(List<LatLng> values) {
    if (values.length == 1) return 15;

    var minLat = values.first.latitude;
    var maxLat = values.first.latitude;
    var minLon = values.first.longitude;
    var maxLon = values.first.longitude;

    for (final point in values.skip(1)) {
      minLat = math.min(minLat, point.latitude);
      maxLat = math.max(maxLat, point.latitude);
      minLon = math.min(minLon, point.longitude);
      maxLon = math.max(maxLon, point.longitude);
    }

    final span = math.max(maxLat - minLat, maxLon - minLon);
    if (span <= 0.003) return 16;
    if (span <= 0.008) return 15;
    if (span <= 0.02) return 14;
    if (span <= 0.05) return 13;
    if (span <= 0.10) return 12;
    if (span <= 0.20) return 11;
    if (span <= 0.40) return 10;
    return 9;
  }

  Set<Polyline> _routePolylines(List<LatLng> points) {
    final geometry = _displayGeometry;
    if (geometry == null) {
      // Untyped callers include ride-only stop maps. Preserve their legacy line;
      // only explicitly typed walking legs participate in geometry enrichment.
      return points.length >= 2
          ? {
              Polyline(
                polylineId: const PolylineId('route'),
                points: points,
                color: widget.routeColor,
                width: 5,
              ),
            }
          : const {};
    }
    if (_routeGeometry!.isEmpty && points.length >= 2) {
      throw StateError('Provided route_geometry cannot be empty for a route');
    }
    return {
      for (var index = 0; index < geometry.length; index++)
        Polyline(
          polylineId: PolylineId('route_leg_$index'),
          points: geometry[index].points,
          color: widget.routeColor,
          width: geometry[index].kind == 'walk' ? 4 : 5,
          patterns: geometry[index].kind == 'walk'
              ? <PatternItem>[PatternItem.dash(12), PatternItem.gap(8)]
              : const <PatternItem>[],
        ),
    };
  }

  String? _walkStatusText(AppLocalizations l10n) {
    final geometry = _routeGeometry;
    if (geometry == null) return l10n.walkGeometrySchematic;
    final pending = geometry.asMap().entries.where(
      (e) => e.value.kind == 'walk' && e.value.source != 'openstreetmap',
    );
    if (pending.any((e) => !_walkLines.containsKey(e.key))) {
      return l10n.walkGeometryLoading;
    }
    if (pending.any((e) => _walkLines[e.key]?.resolved != true)) {
      // Temporary presentation-only mitigation: an unavailable walking line
      // must not cover the map. Keep the original unavailable state and omit
      // unverified geometry; do not substitute a straight line.
      return null;
    }
    if (_walkLines.values.any((line) => line.arrivals.any((a) => a != null))) {
      // Keep the explanation on the outdoor-arrival marker, not over the map.
      // The destination marker and map/source attribution remain visible.
      return null;
    }
    return l10n.walkGeometryReference;
  }

  Widget _toolbar(AppLocalizations l10n, LatLng center, double zoom) {
    const automaticTrial = bool.fromEnvironment('OSM_AUTO_STATION_ENTRANCES');
    final hasAutomaticIdentity = _routeGeometry?.any(
      (s) => s.startStationId != null || s.endStationId != null,
    ) ?? false;
    final station =
        !automaticTrial && !hasAutomaticIdentity && widget.interactive &&
        (_routeGeometry?.any(
              (s) => s.kind == 'walk' && s.source != 'openstreetmap',
            ) ??
            false);
    final external = widget.showOpenButton && widget.interactive;
    final color = CupertinoColors.systemBackground.resolveFrom(context);
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxWidth < 400;
        return Row(
          key: const ValueKey('route-map-toolbar'),
          children: [
            if (widget.showExpandButton) ...[
              Semantics(
                label: l10n.routeMapExpand,
                button: true,
                child: CupertinoButton(
                  key: const ValueKey('route-map-expand'),
                  color: color,
                  padding: const EdgeInsets.all(10),
                  onPressed: _expandMap,
                  child: const Icon(
                    CupertinoIcons.arrow_up_left_arrow_down_right,
                  ),
                ),
              ),
              if (station || external) const SizedBox(width: 8),
            ],
            if (station)
              Expanded(
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: CupertinoButton(
                    key: const ValueKey('walk-station-entrances'),
                    color: color,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 8,
                    ),
                    onPressed: _choosingStationEntrance
                        ? null
                        : _chooseStationEntrance,
                    child: Text(
                      l10n.stationGroundEntrances,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 12),
                    ),
                  ),
                ),
              )
            else
              const Spacer(),
            if (external) ...[
              if (station) const SizedBox(width: 8),
              ConstrainedBox(
                constraints: BoxConstraints(
                  maxWidth: compact ? 44 : constraints.maxWidth * .6,
                ),
                child: Semantics(
                  label: compact ? l10n.openInGoogleMaps : null,
                  button: true,
                  child: CupertinoButton(
                    key: const ValueKey('route-map-open-external'),
                    color: color,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 8,
                    ),
                    onPressed: _openingMaps
                        ? null
                        : () => _openGoogleMapsView(
                            _cameraPosition ??
                                CameraPosition(target: center, zoom: zoom),
                          ),
                    child: compact
                        ? const Icon(
                            CupertinoIcons.arrow_up_right_square,
                            size: 18,
                          )
                        : Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Icon(
                                CupertinoIcons.arrow_up_right_square,
                                size: 18,
                              ),
                              const SizedBox(width: 6),
                              Flexible(
                                child: Text(
                                  l10n.openInGoogleMaps,
                                  maxLines: 1,
                                  overflow: TextOverflow.ellipsis,
                                ),
                              ),
                            ],
                          ),
                  ),
                ),
              ),
            ],
          ],
        );
      },
    );
  }

  Widget _overlay(AppLocalizations l10n, LatLng center, double zoom) {
    final hasWalk = _routeGeometry?.any((s) => s.kind == 'walk') ?? false;
    final walkStatus = hasWalk ? _walkStatusText(l10n) : null;
    return Positioned.fill(
      child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(
          children: [
            _toolbar(l10n, center, zoom),
            const SizedBox(height: 4),
            Expanded(
              child: walkStatus != null
                  ? Align(
                      alignment: Alignment.bottomCenter,
                      child: SingleChildScrollView(
                        child: Container(
                          key: const ValueKey('walk-geometry-status'),
                          width: double.infinity,
                          color: CupertinoColors.systemBackground.resolveFrom(
                            context,
                          ),
                          padding: const EdgeInsets.all(6),
                          child: Text(
                            walkStatus,
                            style: const TextStyle(fontSize: 12),
                          ),
                        ),
                      ),
                    )
                  : const SizedBox(),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final points = widget.points;
    final vehiclePosition = widget.vehiclePosition;
    final decoration = BoxDecoration(
      color: CupertinoColors.systemGrey6,
      borderRadius: BorderRadius.circular(12),
    );

    if (points.isEmpty) {
      return Container(
        height: widget.height,
        margin: widget.margin,
        decoration: decoration,
        alignment: Alignment.center,
        child: Text(
          l10n.routeMapUnavailable,
          style: const TextStyle(color: CupertinoColors.systemGrey),
        ),
      );
    }

    final osmWalks =
        _displayGeometry?.where(
          (segment) => segment.source == 'openstreetmap',
        ) ??
        const <RouteMapSegment>[];
    final cameraPoints = <LatLng>[
      ...points,
      for (final segment in osmWalks) ...segment.points,
      if (vehiclePosition != null) vehiclePosition,
    ];
    final center = _centerOf(cameraPoints);
    final zoom = _zoomFor(cameraPoints);

    final map = ClipRRect(
      borderRadius: BorderRadius.circular(12),
      child: Stack(
        fit: StackFit.expand,
        children: [
          GoogleMap(
            gestureRecognizers: widget.interactive
                ? <Factory<OneSequenceGestureRecognizer>>{
                    Factory<EagerGestureRecognizer>(EagerGestureRecognizer.new),
                  }
                : const <Factory<OneSequenceGestureRecognizer>>{},
            onCameraMove: widget.interactive
                ? (position) => _cameraPosition = position
                : null,
            onTap: widget.interactive && widget.openExternalOnTap
                ? _openGoogleMapsCoordinate
                : null,
            mapToolbarEnabled: false,
            myLocationEnabled: widget.showUserLocation,
            myLocationButtonEnabled: widget.showUserLocation,
            scrollGesturesEnabled: widget.interactive,
            zoomGesturesEnabled: widget.interactive,
            rotateGesturesEnabled:
                widget.interactive && widget.rotateGesturesEnabled,
            tiltGesturesEnabled:
                widget.interactive && widget.tiltGesturesEnabled,
            initialCameraPosition: CameraPosition(target: center, zoom: zoom),
            polylines: _routePolylines(points),
            markers: {
              ..._stationEntranceMarkers(l10n),
              for (final entry in _walkLines.entries)
                if (entry.value.available)
                  for (var side = 0; side < 2; side++)
                    if (entry.value.arrivals[side] != null)
                      Marker(
                        markerId: MarkerId('walk-arrival-${entry.key}-$side'),
                        position: side == 0
                            ? entry.value.points!.first
                            : entry.value.points!.last,
                        infoWindow: InfoWindow(title: l10n.walkOutdoorArrival),
                        icon: BitmapDescriptor.defaultMarkerWithHue(
                          BitmapDescriptor.hueAzure,
                        ),
                      ),
              Marker(
                markerId: const MarkerId('start'),
                position: points.first,
                onTap: widget.interactive && widget.openExternalOnTap
                    ? () => _openGoogleMapsCoordinate(points.first)
                    : null,
                consumeTapEvents:
                    widget.interactive && widget.openExternalOnTap,
                infoWindow: InfoWindow(title: l10n.routeMapStart),
              ),
              if (points.length >= 2)
                Marker(
                  markerId: const MarkerId('end'),
                  position: points.last,
                  onTap: widget.interactive && widget.openExternalOnTap
                      ? () => _openGoogleMapsCoordinate(points.last)
                      : null,
                  consumeTapEvents:
                      widget.interactive && widget.openExternalOnTap,
                  infoWindow: InfoWindow(title: l10n.routeMapEnd),
                ),
              if (vehiclePosition != null)
                Marker(
                  markerId: const MarkerId('realtime_vehicle'),
                  position: vehiclePosition,
                  onTap: widget.interactive && widget.openExternalOnTap
                      ? () => _openGoogleMapsCoordinate(vehiclePosition)
                      : null,
                  consumeTapEvents:
                      widget.interactive && widget.openExternalOnTap,
                  infoWindow: InfoWindow(title: l10n.busCurrentPosition),
                  icon: BitmapDescriptor.defaultMarkerWithHue(
                    BitmapDescriptor.hueAzure,
                  ),
                ),
            },
          ),
          _overlay(l10n, center, zoom),
        ],
      ),
    );

    return Container(
      height: widget.height,
      margin: widget.margin,
      child: Column(
        children: [
          Expanded(
            child: DecoratedBox(decoration: decoration, child: map),
          ),
          if (osmWalks.isNotEmpty)
            Align(
              alignment: Alignment.centerRight,
              child: CupertinoButton(
                key: const ValueKey('osm-attribution-footer'),
                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 4),
                minimumSize: const Size(0, 32),
                onPressed: _openOsmAttribution,
                child: Text(
                  '© OpenStreetMap contributors',
                  textAlign: TextAlign.right,
                  style: TextStyle(
                    fontSize: 12,
                    color: CupertinoColors.activeBlue.resolveFrom(context),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _ExpandedRouteMapPage extends StatelessWidget {
  final ValueListenable<_RouteMapSource> source;

  const _ExpandedRouteMapPage({required this.source});

  @override
  Widget build(BuildContext context) {
    return CupertinoPageScaffold(
      navigationBar: CupertinoNavigationBar(
        automaticallyImplyLeading: false,
        leading: CupertinoNavigationBarBackButton(
          key: const ValueKey('expanded-route-map-back'),
          onPressed: () => Navigator.of(context).pop(),
        ),
        middle: Text(AppLocalizations.of(context).segmentGuideTitle),
      ),
      child: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) =>
              ValueListenableBuilder<_RouteMapSource>(
                valueListenable: source,
                builder: (context, snapshot, _) => RouteMapPreview(
                  key: const ValueKey('expanded-route-map'),
                  points: snapshot.preview.points,
                  routeColor: snapshot.preview.routeColor,
                  routeGeometry: snapshot.preview.routeGeometry,
                  originPlaceId: snapshot.preview.originPlaceId,
                  destinationPlaceId: snapshot.preview.destinationPlaceId,
                  walkingDisplayController: snapshot.controller,
                  vehiclePosition: snapshot.preview.vehiclePosition,
                  height: constraints.maxHeight,
                  margin: EdgeInsets.zero,
                  showOpenButton: false,
                  showExpandButton: false,
                  openExternalOnTap: false,
                  showUserLocation: snapshot.preview.showUserLocation,
                  rotateGesturesEnabled: snapshot.preview.rotateGesturesEnabled,
                  tiltGesturesEnabled: snapshot.preview.tiltGesturesEnabled,
                ),
              ),
        ),
      ),
    );
  }
}
