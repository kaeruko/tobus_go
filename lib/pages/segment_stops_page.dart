import 'package:flutter/cupertino.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/app_localizations.dart';
import '../logic/ride_stop_position.dart';
import '../providers/member_mode_provider.dart';
import '../providers/member_nav_progress_provider.dart';
import '../l10n/transit_name_localizations.dart';
import '../models/route_models.dart';
import '../models/toei_subway_line_colors.dart';
import '../utils/stop_map_utils.dart';
import '../widgets/route_map_preview.dart';
import '../widgets/timetable_view.dart';
import '../widgets/train_timetable_view.dart';

class SegmentStopsPage extends StatefulWidget {
  final StepSeg segment;
  final DateTime? referenceTime;
  final bool showLivePosition;

  const SegmentStopsPage({
    super.key,
    required this.segment,
    this.referenceTime,
    this.showLivePosition = false,
  });

  @override
  State<SegmentStopsPage> createState() => _SegmentStopsPageState();
}

class _SegmentStopsPageState extends State<SegmentStopsPage> {
  bool _expanded = true;
  final GlobalKey _currentPositionKey = GlobalKey();
  String? _lastScrollTarget;

  void _popToPreviousAppPage(BuildContext context) {
    final navigator = Navigator.of(context);
    if (!navigator.canPop()) {
      throw StateError(
        'SegmentStopsPage must be pushed onto a Navigator stack with a '
        'previous app route: stepId=${widget.segment.stepId}',
      );
    }
    navigator.pop();
  }

  List<LatLng> get _mapPoints => widget.segment.stops
      .where((stop) => hasUsableTransitCoordinate(stop.lat, stop.lon))
      .map((stop) => LatLng(stop.lat, stop.lon))
      .toList(growable: false);

  List<StopPoint> get _displayStops {
    if (widget.segment.kind == 'bus' && widget.segment.tripStops.isNotEmpty) {
      return widget.segment.tripStops;
    }
    return widget.segment.stops;
  }

  @override
  Widget build(BuildContext context) {
    if (!widget.showLivePosition) {
      return _buildStops(context, position: null, positionUnavailable: false);
    }
    return Consumer(
      builder: (context, ref, _) {
        final navigation = ref.watch(memberNavProgressProvider);
        final realtime = ref.watch(memberModeControllerProvider);
        final position = RideStopPositionResolver.resolve(
          segment: widget.segment,
          displayStops: _displayStops,
          currentStepId: navigation.currentStepId,
          busProgress: navigation.busProgress,
          railProgress: navigation.railProgress,
          memory: realtime.replanTransitMemory,
          realtimeUnavailable: navigation.rideRealtimeUnavailable,
        );
        final positionUnavailable =
            navigation.currentStepId == widget.segment.stepId &&
            realtime.replanTransitMemory.knownOnboardStepId == widget.segment.stepId &&
            position == null;
        return _buildStops(
          context,
          position: position,
          positionUnavailable: positionUnavailable,
        );
      },
    );
  }

  void _scrollToPosition(RideStopPosition? position) {
    if (position == null || !_expanded) return;
    final target = '${widget.segment.stepId}:${position.markerAfterIndex}:${position.atStop}';
    if (_lastScrollTarget == target) return;
    _lastScrollTarget = target;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final targetContext = _currentPositionKey.currentContext;
      if (!mounted || !_expanded || targetContext == null) return;
      Scrollable.ensureVisible(
        targetContext,
        alignment: 0.35,
        duration: const Duration(milliseconds: 350),
        curve: Curves.easeInOut,
      );
    });
  }

  Widget _buildStops(
    BuildContext context, {
    required RideStopPosition? position,
    required bool positionUnavailable,
  }) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final displayStops = _displayStops;
    _scrollToPosition(position);

    return CupertinoPageScaffold(
      navigationBar: CupertinoNavigationBar(
        automaticallyImplyLeading: false,
        leading: CupertinoNavigationBarBackButton(
          key: const ValueKey('segment-stops-back'),
          onPressed: () => _popToPreviousAppPage(context),
        ),
        middle: Text(l10n.segmentGuideTitle),
      ),
      child: SafeArea(
        child: ListView(
          padding: const EdgeInsets.only(bottom: 24),
          children: [
            CupertinoButton(
              key: const ValueKey('segment-guide-toggle'),
              padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
              onPressed: () => setState(() {
                _expanded = !_expanded;
                if (_expanded) _lastScrollTarget = null;
              }),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      localizedRideTitle(locale, widget.segment),
                      style: TextStyle(
                        fontSize: 17,
                        fontWeight: FontWeight.w700,
                        color: CupertinoColors.label.resolveFrom(context),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Icon(
                    _expanded
                        ? CupertinoIcons.chevron_up
                        : CupertinoIcons.chevron_down,
                    size: 20,
                    color: CupertinoColors.secondaryLabel.resolveFrom(context),
                  ),
                ],
              ),
            ),
            Container(
              height: 0.5,
              color: CupertinoColors.separator.resolveFrom(context),
            ),
            if (_expanded) ...[
              const SizedBox(height: 12),
              KeyedSubtree(
                key: const ValueKey('segment-route-map'),
                child: RouteMapPreview(
                  points: _mapPoints,
                  routeColor: ToeiSubwayLineColors.forStep(widget.segment) ??
                      CupertinoColors.activeBlue,
                  showOpenButton: false,
                  showUserLocation: true,
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 14, 16, 14),
                child: _SegmentSummary(segment: widget.segment),
              ),
              Container(
                height: 0.5,
                margin: const EdgeInsets.symmetric(horizontal: 16),
                color: CupertinoColors.separator.resolveFrom(context),
              ),
              if (positionUnavailable)
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 12, 16, 0),
                  child: Text(
                    l10n.ridePositionNotConfirmed,
                    style: TextStyle(
                      color: CupertinoColors.secondaryLabel.resolveFrom(context),
                      fontSize: 13,
                    ),
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 14, 16, 0),
                child: Column(
                  children: [
                    for (var index = 0; index < displayStops.length; index++) ...[
                      _StopRow(
                        segment: widget.segment,
                        referenceTime: widget.referenceTime,
                        stop: displayStops[index],
                        isFirst: index == 0,
                        isLast: index == displayStops.length - 1,
                        passed: position != null &&
                            index <= position.passedThroughIndex &&
                            displayStops[index].isInRideRange,
                        next: position?.nextStopIndex == index,
                      ),
                      if (position?.markerAfterIndex == index)
                        KeyedSubtree(
                          key: _currentPositionKey,
                          child: _LiveVehiclePositionRow(atStop: position!.atStop),
                        ),
                    ],
                  ],
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}


class _LiveVehiclePositionRow extends StatelessWidget {
  final bool atStop;

  const _LiveVehiclePositionRow({required this.atStop});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Row(
        children: [
          SizedBox(
            width: 30,
            child: Center(
              child: Container(
                width: 21,
                height: 21,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: CupertinoColors.activeBlue.resolveFrom(context),
                  border: Border.all(
                    color: CupertinoColors.white,
                    width: 2,
                  ),
                ),
                child: const Icon(
                  CupertinoIcons.location_solid,
                  size: 12,
                  color: CupertinoColors.white,
                ),
              ),
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: CupertinoColors.activeBlue.resolveFrom(context)
                    .withValues(alpha: 0.10),
                borderRadius: BorderRadius.circular(10),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.rideVehiclePosition,
                    style: const TextStyle(
                      color: CupertinoColors.activeBlue,
                      fontWeight: FontWeight.w700,
                      fontSize: 13,
                    ),
                  ),
                  Text(
                    atStop ? l10n.rideVehicleStopped : l10n.rideVehicleMoving,
                    style: TextStyle(
                      color: CupertinoColors.secondaryLabel.resolveFrom(context),
                      fontSize: 12,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SegmentSummary extends StatelessWidget {
  final StepSeg segment;

  const _SegmentSummary({required this.segment});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final departure = segment.departureTime?.trim();
    final arrival = segment.arrivalTime?.trim();
    final hasDeparture = departure != null && departure.isNotEmpty;
    final hasArrival = arrival != null && arrival.isNotEmpty;

    return Row(
      children: [
        if (hasDeparture)
          Text(
            l10n.segmentDepartureAt(departure),
            style: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
        Expanded(
          child: Text(
            l10n.segmentRideSummary(segment.minutes, segment.stops.length),
            textAlign: TextAlign.center,
            style: TextStyle(
              fontSize: 13,
              color: CupertinoColors.secondaryLabel.resolveFrom(context),
            ),
          ),
        ),
        if (hasArrival)
          Text(
            l10n.segmentArrivalAt(arrival),
            style: const TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w600,
            ),
          ),
      ],
    );
  }
}

class _StopRow extends StatelessWidget {
  final StepSeg segment;
  final DateTime? referenceTime;
  final StopPoint stop;
  final bool isFirst;
  final bool isLast;
  final bool passed;
  final bool next;

  const _StopRow({
    required this.segment,
    this.referenceTime,
    required this.stop,
    required this.isFirst,
    required this.isLast,
    this.passed = false,
    this.next = false,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final stopName = localizedStopName(locale, stop);
    final hasMap = hasUsableTransitCoordinate(stop.lat, stop.lon);
    final routeId = segment.routeId?.trim();
    final stopId = stop.stopId?.trim();
    final hasTimetable =
        segment.kind == 'bus' &&
        routeId != null &&
        routeId.isNotEmpty &&
        stopId != null &&
        stopId.isNotEmpty;
    final hasFullTripStops =
        segment.kind == 'bus' && segment.tripStops.isNotEmpty;
    final isBoardingStop =
        stop.isOrigin || (!hasFullTripStops && isFirst);
    final isAlightingStop =
        stop.isDestination || (!hasFullTripStops && isLast);
    final isEndpoint = isBoardingStop || isAlightingStop;
    final railwayColor = ToeiSubwayLineColors.forStep(segment);
    final lineColor = railwayColor ??
        CupertinoColors.activeGreen.resolveFrom(context);
    final iconColor = railwayColor ??
        CupertinoColors.activeBlue.resolveFrom(context);
    final isOutsideRide = hasFullTripStops && !stop.isInRideRange;
    final railDestination = segment.stops.isEmpty ? null : segment.stops.last;
    final hasRailTimetable =
        segment.kind == 'rail' &&
        !isLast &&
        !stop.isDestination &&
        (stop.odptId?.isNotEmpty ?? false) &&
        (railDestination?.odptId?.isNotEmpty ?? false) &&
        (routeId?.isNotEmpty ?? false);
    final endpointTime = isBoardingStop
        ? segment.departureTime?.trim()
        : (isAlightingStop ? segment.arrivalTime?.trim() : null);
    final endpointTimeLabel =
        endpointTime == null || endpointTime.isEmpty
            ? null
            : (isBoardingStop
                  ? l10n.segmentDepartureAt(endpointTime)
                  : l10n.segmentArrivalAt(endpointTime));

    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            width: 30,
            child: Stack(
              alignment: Alignment.topCenter,
              children: [
                if (!isFirst)
                  Positioned(
                    top: 0,
                    height: 10,
                    child: SizedBox(
                      width: 2,
                      child: ColoredBox(
                        color: isOutsideRide
                            ? CupertinoColors.systemGrey4.resolveFrom(context)
                            : lineColor,
                      ),
                    ),
                  ),
                if (!isLast)
                  Positioned(
                    top: 10,
                    bottom: 0,
                    child: SizedBox(
                      width: 2,
                      child: ColoredBox(
                        color: isOutsideRide
                            ? CupertinoColors.systemGrey4.resolveFrom(context)
                            : lineColor,
                      ),
                    ),
                  ),
                Positioned(
                  top: 1,
                  child: Container(
                    width: isEndpoint ? 20 : 14,
                    height: isEndpoint ? 20 : 14,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      border: Border.all(
                        color: isOutsideRide
                            ? CupertinoColors.systemGrey3.resolveFrom(context)
                            : lineColor,
                        width: 2,
                      ),
                      color: isEndpoint || passed
                          ? lineColor
                          : CupertinoColors.systemBackground.resolveFrom(context),
                    ),
                    child: passed
                        ? const Icon(
                            CupertinoIcons.check_mark,
                            size: 9,
                            color: CupertinoColors.white,
                          )
                        : null,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: Padding(
              padding: EdgeInsets.only(bottom: isLast ? 0 : 16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  if (isEndpoint) ...[
                    Row(
                      children: [
                        Container(
                          width: 22,
                          height: 22,
                          decoration: BoxDecoration(
                            color: iconColor.withValues(alpha: 0.12),
                            borderRadius: BorderRadius.circular(5),
                          ),
                          alignment: Alignment.center,
                          child: Icon(
                            segment.kind == 'rail'
                                ? CupertinoIcons.tram_fill
                                : CupertinoIcons.bus,
                            size: 15,
                            color: iconColor,
                          ),
                        ),
                        const SizedBox(width: 7),
                        Text(
                          isBoardingStop ? l10n.boarding : l10n.alighting,
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w600,
                            color: CupertinoColors.secondaryLabel.resolveFrom(context),
                          ),
                        ),
                        const Spacer(),
                        if (endpointTimeLabel != null)
                          Text(
                            endpointTimeLabel,
                            style: TextStyle(
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                              color: CupertinoColors.label.resolveFrom(context),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 4),
                  ],
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                          stopName,
                          style: TextStyle(
                            fontSize: isEndpoint ? 17 : 15,
                            fontWeight:
                                isEndpoint ? FontWeight.w700 : FontWeight.w400,
                            color: isOutsideRide
                                ? CupertinoColors.secondaryLabel.resolveFrom(context)
                                : CupertinoColors.label.resolveFrom(context),
                          ),
                            ),
                            if (next)
                              Text(
                                l10n.rideNextStop,
                                style: TextStyle(
                                  color: lineColor,
                                  fontSize: 12,
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                          ],
                        ),
                      ),
                      if (hasTimetable)
                        CupertinoButton(
                          key: ValueKey('stop-timetable-${stop.stopId}'),
                          minSize: 30,
                          padding: const EdgeInsets.symmetric(
                            horizontal: 5,
                            vertical: 2,
                          ),
                          onPressed: () => _showStopTimetable(
                            context,
                            segment: segment,
                            stop: stop,
                            referenceTime: referenceTime,
                          ),
                          child: const Icon(
                            CupertinoIcons.clock,
                            size: 18,
                            color: CupertinoColors.systemGrey,
                          ),
                        ),
                      if (hasRailTimetable)
                        CupertinoButton(
                          key: ValueKey('train-timetable-${stop.stopId ?? stop.name}'),
                          minSize: 30,
                          padding: const EdgeInsets.symmetric(
                            horizontal: 5,
                            vertical: 2,
                          ),
                          onPressed: () => _showRailTimetable(
                            context,
                            segment: segment,
                            stop: stop,
                            referenceTime: referenceTime,
                          ),
                          child: const Icon(
                            CupertinoIcons.clock,
                            size: 18,
                            color: CupertinoColors.systemGrey,
                          ),
                        ),
                      if (hasMap)
                        CupertinoButton(
                          key: ValueKey(
                            'stop-map-${stop.stopId ?? stop.name}',
                          ),
                          minSize: 30,
                          padding: const EdgeInsets.symmetric(
                            horizontal: 5,
                            vertical: 2,
                          ),
                          onPressed: () => _showStopMap(context, stop),
                          child: const Icon(
                            CupertinoIcons.map,
                            size: 18,
                            color: CupertinoColors.systemGrey,
                          ),
                        ),
                    ],
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

Future<void> _showStopTimetable(
  BuildContext context, {
  required StepSeg segment,
  required StopPoint stop,
  DateTime? referenceTime,
}) {
  final routeId = segment.routeId?.trim();
  final tripId = segment.tripId?.trim();
  final stopId = stop.stopId?.trim();
  if (segment.kind != 'bus' ||
      routeId == null ||
      routeId.isEmpty ||
      tripId == null ||
      tripId.isEmpty ||
      stopId == null ||
      stopId.isEmpty) {
    throw StateError(
      'Cannot show stop timetable without bus route/stop IDs: '
      'stepId=${segment.stepId}, routeId=${segment.routeId}, '
      'tripId=${segment.tripId}, stopId=${stop.stopId}',
    );
  }

  return showCupertinoModalPopup<void>(
    context: context,
    builder: (context) => _StopTimetableSheet(
      stop: stop,
      routeId: routeId,
      tripId: tripId,
      stopId: stopId,
      referenceTime: referenceTime,
    ),
  );
}

class _StopTimetableSheet extends StatelessWidget {
  final StopPoint stop;
  final String routeId;
  final String tripId;
  final String stopId;
  final DateTime? referenceTime;

  const _StopTimetableSheet({
    required this.stop,
    required this.routeId,
    required this.tripId,
    required this.stopId,
    this.referenceTime,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final stopName = localizedStopName(locale, stop);

    return CupertinoPopupSurface(
      isSurfacePainted: true,
      child: SafeArea(
        top: false,
        child: SizedBox(
          height: MediaQuery.sizeOf(context).height * 0.78,
          child: Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 12, 8, 8),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            l10n.timetableAtStop(stopName),
                            style: const TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                    ),
                    CupertinoButton(
                      padding: const EdgeInsets.all(8),
                      onPressed: () => Navigator.of(context).pop(),
                      child: const Icon(CupertinoIcons.xmark_circle_fill),
                    ),
                  ],
                ),
              ),
              Container(
                height: 0.5,
                color: CupertinoColors.separator.resolveFrom(context),
              ),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
                  child: TimetableView(
                    routeId: routeId,
                    stopId: stopId,
                    preferredPatternTripId: tripId,
                    includeStopCluster: true,
                    limit: 3,
                    showEmptyState: true,
                    showFullDay: true,
                    referenceTime: referenceTime,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

Future<void> _showRailTimetable(
  BuildContext context, {
  required StepSeg segment,
  required StopPoint stop,
  DateTime? referenceTime,
}) {
  final routeId = segment.routeId?.trim();
  final stationId = stop.odptId?.trim();
  final destination = segment.stops.isEmpty ? null : segment.stops.last;
  final destinationId = destination?.odptId?.trim();
  if (segment.kind != 'rail' ||
      stop.isDestination ||
      destination == null ||
      identical(stop, destination) ||
      routeId == null ||
      routeId.isEmpty ||
      stationId == null ||
      stationId.isEmpty ||
      destinationId == null ||
      destinationId.isEmpty ||
      stationId == destinationId) {
    throw StateError(
      'Cannot display a station-to-destination rail timetable: '
      'stepId=${segment.stepId}, station=${stop.odptId}, '
      'destination=${destination?.odptId}, routeId=${segment.routeId}',
    );
  }
  final operatorId = segment.isTokyoMetroRail ? 'tokyo_metro' : 'toei_subway';
  return showCupertinoModalPopup<void>(
    context: context,
    builder: (context) {
      final locale = Localizations.localeOf(context);
      final stationName = localizedStopName(locale, stop);
      final destinationName = localizedStopName(locale, destination);
      return CupertinoPopupSurface(
        isSurfacePainted: true,
        child: SafeArea(
          top: false,
          child: SizedBox(
            height: MediaQuery.sizeOf(context).height * 0.78,
            child: Column(
              children: [
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 12, 8, 8),
                  child: Row(
                    children: [
                      Expanded(
                        child: Text(
                          '$stationName → $destinationName',
                          style: const TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                      CupertinoButton(
                        padding: const EdgeInsets.all(8),
                        onPressed: () => Navigator.of(context).pop(),
                        child: const Icon(CupertinoIcons.xmark_circle_fill),
                      ),
                    ],
                  ),
                ),
                Container(
                  height: 0.5,
                  color: CupertinoColors.separator.resolveFrom(context),
                ),
                Expanded(
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
                    child: TrainTimetableView(
                      stationId: stationId,
                      destinationId: destinationId,
                      routeId: routeId,
                      operatorId: operatorId,
                      referenceTime: referenceTime,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      );
    },
  );
}

Future<void> _showStopMap(BuildContext context, StopPoint stop) {
  if (!hasUsableTransitCoordinate(stop.lat, stop.lon)) {
    throw StateError(
      'Cannot show stop map without a valid coordinate: '
      'stop=${stop.name}, lat=${stop.lat}, lon=${stop.lon}',
    );
  }

  return showCupertinoModalPopup<void>(
    context: context,
    builder: (context) => _StopMapSheet(stop: stop),
  );
}

class _StopMapSheet extends StatelessWidget {
  final StopPoint stop;

  const _StopMapSheet({required this.stop});

  Future<void> _openGoogleMaps(BuildContext context) async {
    final uri = buildGoogleMapsCoordinateUri(
      latitude: stop.lat,
      longitude: stop.lon,
    );
    final opened = await launchUrl(uri, mode: LaunchMode.externalApplication);
    if (opened || !context.mounted) return;

    await showCupertinoDialog<void>(
      context: context,
      builder: (dialogContext) {
        final l10n = AppLocalizations.of(dialogContext);
        return CupertinoAlertDialog(
          title: Text(l10n.googleMapsOpenFailed),
          content: Text(uri.toString()),
          actions: [
            CupertinoDialogAction(
              onPressed: () => Navigator.of(dialogContext).pop(),
              child: Text(l10n.close),
            ),
          ],
        );
      },
    );
  }

  @override
  Widget build(BuildContext context) {
    final locale = Localizations.localeOf(context);
    final stopName = localizedStopName(locale, stop);
    final target = LatLng(stop.lat, stop.lon);

    return CupertinoPopupSurface(
      isSurfacePainted: true,
      child: SafeArea(
        top: false,
        child: SizedBox(
          height: 430,
          child: Column(
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 8, 8),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        stopName,
                        style: const TextStyle(
                          fontSize: 18,
                          fontWeight: FontWeight.w600,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ),
                    CupertinoButton(
                      padding: const EdgeInsets.all(8),
                      onPressed: () => Navigator.of(context).pop(),
                      child: const Icon(CupertinoIcons.xmark_circle_fill),
                    ),
                  ],
                ),
              ),
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(12),
                    child: GoogleMap(
                      initialCameraPosition: CameraPosition(
                        target: target,
                        zoom: 17,
                      ),
                      markers: {
                        Marker(
                          markerId: MarkerId(stop.stopId ?? stop.name),
                          position: target,
                          infoWindow: InfoWindow(title: stopName),
                        ),
                      },
                      myLocationEnabled: false,
                      myLocationButtonEnabled: false,
                      mapToolbarEnabled: false,
                      zoomControlsEnabled: false,
                    ),
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 16),
                child: SizedBox(
                  width: double.infinity,
                  child: CupertinoButton.filled(
                    onPressed: () => _openGoogleMaps(context),
                    child: Text(AppLocalizations.of(context).openInGoogleMaps),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
