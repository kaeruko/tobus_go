import 'dart:math' as math;
import 'dart:convert';

import 'package:flutter/cupertino.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/gestures.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/app_localizations.dart';
import '../models/route_map_segment.dart';
import '../services/display_walk_geometry_service.dart';
import '../utils/stop_map_utils.dart';

class RouteMapPreview extends StatefulWidget {
  final List<LatLng> points;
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

  const RouteMapPreview({
    super.key,
    required this.points,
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
  }) : assert(height > 0);

  @override
  State<RouteMapPreview> createState() => _RouteMapPreviewState();
}

class _RouteMapPreviewState extends State<RouteMapPreview> {
  CameraPosition? _cameraPosition;
  bool _openingMaps = false;
  late final ValueNotifier<RouteMapPreview> _expandedSource;
  int _walkGeneration = 0;
  final _walkLines = <int, DisplayWalkLine>{};

  String _geometryKey(RouteMapPreview preview) => jsonEncode(
    preview.routeGeometry?.map((segment) => segment.toJson()).toList(),
  );

  void _scheduleWalkGeometry() {
    final generation = ++_walkGeneration;
    _walkLines.clear();
    final geometry = widget.routeGeometry;
    if (geometry == null) return;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!mounted || generation != _walkGeneration) return;
      for (var i = 0; i < geometry.length; i++) {
        final segment = geometry[i];
        if (segment.kind == 'walk' && segment.source != 'openstreetmap') {
          _fetchWalk(i, segment, generation);
        }
      }
    });
  }

  Future<void> _fetchWalk(
    int index,
    RouteMapSegment segment,
    int generation,
  ) async {
    DisplayWalkLine line;
    try {
      line = await DisplayWalkGeometryService.shared.get(
        segment.points.first,
        segment.points.last,
      );
    } catch (_) {
      line = const DisplayWalkLine('unavailable');
    }
    if (!mounted || generation != _walkGeneration) return;
    setState(() {
      _walkLines[index] = line;
    });
  }

  List<RouteMapSegment>? get _displayGeometry =>
      widget.routeGeometry?.asMap().entries.expand((entry) {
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

  @override
  void initState() {
    super.initState();
    _expandedSource = ValueNotifier(widget);
    _scheduleWalkGeometry();
  }

  @override
  void didUpdateWidget(covariant RouteMapPreview oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (_geometryKey(oldWidget) != _geometryKey(widget)) {
      _scheduleWalkGeometry();
    }
    // Keep route geometry and live vehicle positions current while expanded.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _expandedSource.value = widget;
    });
  }

  @override
  void dispose() {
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
      // Without typed legs this is a schematic, never a verified walk.
      return points.length >= 2
          ? {
              Polyline(
                polylineId: const PolylineId('route'),
                points: points,
                color: CupertinoColors.secondaryLabel,
                width: 5,
                patterns: [PatternItem.dash(4), PatternItem.gap(8)],
              ),
            }
          : const {};
    }
    if (widget.routeGeometry!.isEmpty && points.length >= 2) {
      throw StateError('Provided route_geometry cannot be empty for a route');
    }
    return {
      for (var index = 0; index < geometry.length; index++)
        Polyline(
          polylineId: PolylineId('route_leg_$index'),
          points: geometry[index].points,
          color: CupertinoColors.activeBlue,
          width: geometry[index].kind == 'walk' ? 4 : 5,
          patterns: geometry[index].kind == 'walk'
              ? <PatternItem>[PatternItem.dash(12), PatternItem.gap(8)]
              : const <PatternItem>[],
        ),
    };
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

    return Container(
      height: widget.height,
      margin: widget.margin,
      decoration: decoration,
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: Stack(
          fit: StackFit.expand,
          children: [
            GoogleMap(
              gestureRecognizers: widget.interactive
                  ? <Factory<OneSequenceGestureRecognizer>>{
                      Factory<EagerGestureRecognizer>(
                        EagerGestureRecognizer.new,
                      ),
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
            if (widget.routeGeometry == null ||
                widget.routeGeometry!.any((segment) => segment.kind == 'walk'))
              Positioned(
                bottom: 56,
                left: 8,
                right: 8,
                child: Container(
                  key: const ValueKey('walk-geometry-status'),
                  color: CupertinoColors.systemBackground.resolveFrom(context),
                  padding: const EdgeInsets.all(6),
                  child: Text(
                    widget.routeGeometry == null
                        ? l10n.walkGeometrySchematic
                        : widget.routeGeometry!.asMap().entries.any(
                            (entry) =>
                                entry.value.kind == 'walk' &&
                                entry.value.source != 'openstreetmap' &&
                                !_walkLines.containsKey(entry.key),
                          )
                        ? l10n.walkGeometryLoading
                        : widget.routeGeometry!.asMap().entries.any(
                            (entry) =>
                                entry.value.kind == 'walk' &&
                                entry.value.source != 'openstreetmap' &&
                                _walkLines[entry.key]?.available != true,
                          )
                        ? l10n.walkGeometryUnavailable
                        : l10n.walkGeometrySurfaceOnly,
                    style: const TextStyle(fontSize: 12),
                  ),
                ),
              ),
            if (osmWalks.isNotEmpty)
              Positioned(
                bottom: 16,
                right: 8,
                child: CupertinoButton(
                  color: CupertinoColors.systemBackground.resolveFrom(context),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  onPressed: () async {
                    final uri = Uri.parse(
                      'https://www.openstreetmap.org/copyright',
                    );
                    if (!await launchUrl(
                      uri,
                      mode: LaunchMode.externalApplication,
                    )) {
                      throw StateError(
                        'Could not open OpenStreetMap attribution: $uri',
                      );
                    }
                  },
                  child: Text(
                    '© OpenStreetMap contributors',
                    style: TextStyle(
                      fontSize: 12,
                      color: CupertinoColors.activeBlue.resolveFrom(context),
                    ),
                  ),
                ),
              ),
            if (widget.showExpandButton)
              Positioned(
                top: 8,
                left: 8,
                child: Semantics(
                  label: l10n.routeMapExpand,
                  button: true,
                  child: CupertinoButton(
                    key: const ValueKey('route-map-expand'),
                    color: CupertinoColors.systemBackground.resolveFrom(
                      context,
                    ),
                    padding: const EdgeInsets.all(10),
                    onPressed: _expandMap,
                    child: const Icon(
                      CupertinoIcons.arrow_up_left_arrow_down_right,
                    ),
                  ),
                ),
              ),
            if (widget.showOpenButton && widget.interactive)
              Positioned(
                top: 8,
                right: 8,
                child: CupertinoButton(
                  color: CupertinoColors.systemBackground.resolveFrom(context),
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
                  child: Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      const Icon(
                        CupertinoIcons.arrow_up_right_square,
                        size: 18,
                      ),
                      const SizedBox(width: 6),
                      Text(l10n.openInGoogleMaps),
                    ],
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class _ExpandedRouteMapPage extends StatelessWidget {
  final ValueListenable<RouteMapPreview> source;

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
              ValueListenableBuilder<RouteMapPreview>(
                valueListenable: source,
                builder: (context, preview, _) => RouteMapPreview(
                  key: const ValueKey('expanded-route-map'),
                  points: preview.points,
                  routeGeometry: preview.routeGeometry,
                  vehiclePosition: preview.vehiclePosition,
                  height: constraints.maxHeight,
                  margin: EdgeInsets.zero,
                  showOpenButton: false,
                  showExpandButton: false,
                  openExternalOnTap: false,
                  showUserLocation: preview.showUserLocation,
                  rotateGesturesEnabled: preview.rotateGesturesEnabled,
                  tiltGesturesEnabled: preview.tiltGesturesEnabled,
                ),
              ),
        ),
      ),
    );
  }
}
