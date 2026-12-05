import 'package:google_maps_flutter/google_maps_flutter.dart';

import '../utils/string_utils.dart';
import 'route_map_segment.dart';
import 'transport_scope.dart';

class RouteMeta {
  final String? planningNotice;
  final bool destinationReachable;
  final String destinationLabel;
  final String? fallbackNodeName;
  final String? fallbackNodeNameEn;
  final double? fallbackDistanceM;
  final int? walkLimitM;
  final String? tokyoMetroFeedVersion;
  final String? tokyoMetroFeedStartDate;
  final String? tokyoMetroFeedEndDate;
  final String? tokyoMetroDataObtainedAt;

  RouteMeta({
    this.planningNotice,
    required this.destinationReachable,
    required this.destinationLabel,
    this.fallbackNodeName,
    this.fallbackNodeNameEn,
    this.fallbackDistanceM,
    this.walkLimitM,
    this.tokyoMetroFeedVersion,
    this.tokyoMetroFeedStartDate,
    this.tokyoMetroFeedEndDate,
    this.tokyoMetroDataObtainedAt,
  });

  factory RouteMeta.fromJson(Map<String, dynamic> json) {
    return RouteMeta(
      planningNotice: json['planning_notice']?.toString(),
      destinationReachable: json['destination_reachable'] == true,
      destinationLabel: json['destination_label']?.toString() ?? '目的地',
      fallbackNodeName: json['fallback_node_name']?.toString(),
      fallbackNodeNameEn: json['fallback_node_name_en']?.toString(),
      fallbackDistanceM: (json['fallback_distance_m'] as num?)?.toDouble(),
      walkLimitM: (json['walk_limit_m'] as num?)?.toInt(),
      tokyoMetroFeedVersion: json['tokyo_metro_feed_version']?.toString(),
      tokyoMetroFeedStartDate: json['tokyo_metro_feed_start_date']?.toString(),
      tokyoMetroFeedEndDate: json['tokyo_metro_feed_end_date']?.toString(),
      tokyoMetroDataObtainedAt: json['tokyo_metro_data_obtained_at']
          ?.toString(),
    );
  }

  int? get fallbackWalkMinutes {
    if (fallbackDistanceM == null) return null;
    // Assume about 80m per minute walking speed
    return (fallbackDistanceM! / 80).ceil();
  }
}

class Candidate {
  final String? planningNotice;
  final Map<String, dynamic>? planningJourney;
  final String id;
  final List<String> lines;
  final List<String> linesEn;
  final int rides;
  final int walkingDistanceMeters;
  final int walkingSegmentCount;
  final int boards;
  final int transfers;
  final int total;
  final int totalTime;
  final List<StepSeg> steps;
  final List<LatLng> points;
  final List<RouteMapSegment>? routeGeometry;
  final String? originName;
  final String? destinationName;
  final String? originNameEn;
  final String? originPlaceId;
  final String? destinationPlaceId;
  final String? destinationNameEn;
  final String? preference;
  final DateTime? departureDate;
  final bool isFutureSuggestion;
  final LatLng? originCoords;
  final LatLng? destinationCoords;
  final String? arrivalTime;
  final bool containsEstimatedTransfer;
  final Set<String>? transportScope;
  final bool? acceptExperimentalTransferModel;
  final String? savedRouteMemo;
  final DateTime? savedRouteSavedAt;

  Candidate({
    this.planningNotice,
    this.planningJourney,
    required this.id,
    required this.lines,
    this.linesEn = const [],
    required this.rides,
    int? walkingDistanceMeters,
    int? walkingSegmentCount,
    required this.boards,
    required this.transfers,
    required this.total,
    required this.totalTime,
    required this.steps,
    required this.points,
    this.routeGeometry,
    this.originName,
    this.destinationName,
    this.originNameEn,
    this.originPlaceId,
    this.destinationPlaceId,
    this.destinationNameEn,
    this.preference,
    this.departureDate,
    this.isFutureSuggestion = false,
    this.originCoords,
    this.destinationCoords,
    this.arrivalTime,
    this.containsEstimatedTransfer = false,
    Set<String>? transportScope,
    this.acceptExperimentalTransferModel,
    this.savedRouteMemo,
    this.savedRouteSavedAt,
  }) : transportScope = transportScope == null
           ? null
           : normalizeTransportScope(transportScope, busOnly: false),
       walkingDistanceMeters =
           walkingDistanceMeters ?? _walkingDistanceMetersFrom(steps),
       walkingSegmentCount =
           walkingSegmentCount ?? _walkingSegmentCountFrom(steps) {
    final derivedDistance = _walkingDistanceMetersFrom(steps);
    final derivedCount = _walkingSegmentCountFrom(steps);
    if (this.walkingDistanceMeters != derivedDistance) {
      throw StateError(
        'walking_distance_meters does not match walk steps: '
        '${this.walkingDistanceMeters} != $derivedDistance',
      );
    }
    if (this.walkingSegmentCount != derivedCount) {
      throw StateError(
        'walking_segment_count does not match walk steps: '
        '${this.walkingSegmentCount} != $derivedCount',
      );
    }
  }

  // Display-only data quality: a geometric walk need not have a verified
  // physical walking distance. Unknown distance must not become 0m in UI.
  bool get hasUnknownWalkingDistance =>
      steps.any((step) => step.hasUnknownWalkingDistance);

  // The Sendai profile uses Japan civil clocks. Keep departureDate as the
  // original instant, but give the existing date picker a local wall clock
  // rather than converting the journey to the browser/device time zone.
  DateTime get sendaiPlanningDeparture {
    if (planningJourney?['profile'] != 'sendai_published_minute_v1' ||
        departureDate == null) {
      throw StateError(
        'Sendai planning departure requires the explicit profile and instant',
      );
    }
    final japan = departureDate!.toUtc().add(const Duration(hours: 9));
    return DateTime(
      japan.year,
      japan.month,
      japan.day,
      japan.hour,
      japan.minute,
      japan.second,
    );
  }

  factory Candidate.fromJson(Map<String, dynamic> j) {
    final originName = j['origin_name']?.toString();
    final destinationName = j['destination_name']?.toString();
    final originNameEn = j['origin_name_en']?.toString();
    final destinationNameEn = j['destination_name_en']?.toString();

    final steps = _readSteps(
      j,
      originName,
      destinationName,
      originNameEn,
      destinationNameEn,
    );
    return Candidate(
      planningNotice: j['planning_notice']?.toString(),
      planningJourney: j['planning_journey'] == null
          ? null
          : Map<String, dynamic>.from(j['planning_journey']),
      id: j['id']?.toString() ?? '',
      lines: (j['lines'] is List) ? List<String>.from(j['lines']) : const [],
      linesEn: (j['lines_en'] is List)
          ? List<String>.from(j['lines_en'])
          : const [],
      rides: (j['rides'] as num? ?? 0).toInt(),
      walkingDistanceMeters: _readRequiredNonNegativeInt(
        j,
        'walking_distance_meters',
      ),
      walkingSegmentCount: _readRequiredNonNegativeInt(
        j,
        'walking_segment_count',
      ),
      boards: (j['boards'] as num? ?? 0).toInt(),
      transfers: (j['transfers'] as num? ?? 0).toInt(),
      total: (j['total'] as num? ?? 0).toInt(),
      totalTime: (j['total_time'] as num? ?? 0).toInt(),
      steps: steps,
      points:
          (j['points'] as List?)?.map((e) {
            if (e is List && e.length >= 2) {
              final lat = e[0] as num?;
              final lon = e[1] as num?;
              if (lat != null && lon != null) {
                return LatLng(lat.toDouble(), lon.toDouble());
              }
            }
            return const LatLng(0, 0);
          }).toList() ??
          const [],
      routeGeometry: j.containsKey('route_geometry')
          ? RouteMapSegment.listFromJson(j['route_geometry'])
          : null,
      originName: originName,
      destinationName: destinationName,
      originPlaceId: j['origin_place_id'] as String?,
      destinationPlaceId: j['destination_place_id'] as String?,
      originNameEn: originNameEn,
      destinationNameEn: destinationNameEn,
      preference: j['preference']?.toString(),
      departureDate: j['departure_date'] != null
          ? DateTime.tryParse(j['departure_date'])
          : null,
      isFutureSuggestion: j['is_future_suggestion'] == true,
      originCoords:
          (j['origin_coords'] is List &&
              j['origin_coords'].length >= 2 &&
              j['origin_coords'][0] != null &&
              j['origin_coords'][1] != null)
          ? LatLng(
              (j['origin_coords'][0] as num).toDouble(),
              (j['origin_coords'][1] as num).toDouble(),
            )
          : null,
      destinationCoords:
          (j['destination_coords'] is List &&
              j['destination_coords'].length >= 2 &&
              j['destination_coords'][0] != null &&
              j['destination_coords'][1] != null)
          ? LatLng(
              (j['destination_coords'][0] as num).toDouble(),
              (j['destination_coords'][1] as num).toDouble(),
            )
          : null,
      arrivalTime: j['arrival_time']?.toString(),
      containsEstimatedTransfer: j['contains_estimated_transfer'] == true,
      transportScope: _readOptionalTransportScope(j),
      acceptExperimentalTransferModel: _readOptionalBoolean(
        j,
        'accept_experimental_transfer_model',
      ),
      savedRouteMemo: j['saved_route_memo']?.toString(),
      savedRouteSavedAt: _readOptionalSavedRouteSavedAt(j),
    );
  }

  static DateTime? _readOptionalSavedRouteSavedAt(Map<String, dynamic> json) {
    final value = json['saved_route_saved_at'];
    if (value == null) return null;
    if (value is! String || value.trim().isEmpty) {
      throw FormatException(
        'saved route has invalid saved_route_saved_at: $value',
      );
    }
    final parsed = DateTime.tryParse(value);
    if (parsed == null) {
      throw FormatException(
        'saved route has invalid saved_route_saved_at: $value',
      );
    }
    return parsed.toUtc();
  }

  static Set<String>? _readOptionalTransportScope(Map<String, dynamic> json) {
    if (!json.containsKey('transport_scope')) return null;
    final value = json['transport_scope'];
    if (value is! List || value.any((entry) => entry is! String)) {
      throw const FormatException(
        'saved route transport_scope must be a list of strings',
      );
    }
    final entries = value.cast<String>();
    if (entries.length != entries.toSet().length) {
      throw const FormatException(
        'saved route transport_scope must not contain duplicates',
      );
    }
    try {
      return normalizeTransportScope(entries.toSet(), busOnly: false);
    } on ArgumentError catch (error) {
      throw FormatException('saved route has invalid transport_scope: $error');
    }
  }

  static bool? _readOptionalBoolean(Map<String, dynamic> json, String key) {
    if (!json.containsKey(key)) return null;
    final value = json[key];
    if (value is! bool) {
      throw FormatException('saved route $key must be a boolean');
    }
    return value;
  }

  static int _readRequiredNonNegativeInt(
    Map<String, dynamic> json,
    String key,
  ) {
    final value = json[key];
    if (value is! num || !value.isFinite || value != value.roundToDouble()) {
      throw FormatException('route candidate is missing valid $key');
    }
    final parsed = value.toInt();
    if (parsed < 0) {
      throw FormatException('route candidate has negative $key: $parsed');
    }
    return parsed;
  }

  static int _walkingDistanceMetersFrom(List<StepSeg> steps) {
    var distance = 0.0;
    for (final step in steps) {
      if (step.kind != 'walk') continue;
      if (!step.meters.isFinite || step.meters < 0) {
        throw StateError(
          'walk step has invalid meters: '
          'stepId=${step.stepId}, meters=${step.meters}',
        );
      }
      distance += step.meters;
    }
    return distance.round();
  }

  static int _walkingSegmentCountFrom(List<StepSeg> steps) =>
      steps.where((step) => step.kind == 'walk').length;

  static List<StepSeg> _readSteps(
    Map<String, dynamic> j,
    String? originName,
    String? destinationName,
    String? originNameEn,
    String? destinationNameEn,
  ) {
    final out = <StepSeg>[];
    final raw = j['steps'];

    final simpleOrigin = originName != null
        ? StringUtils.extractSimpleName(originName)
        : null;
    final simpleDest = destinationName != null
        ? StringUtils.extractSimpleName(destinationName)
        : null;
    final simpleOriginEn = originNameEn?.trim();
    final simpleDestEn = destinationNameEn?.trim();

    if (raw is List) {
      for (var index = 0; index < raw.length; index++) {
        final item = raw[index];
        if (item is Map) {
          final map = Map<String, dynamic>.from(item);
          // "現在地" / "目的地" の置換ロジック
          if ((map['from_'] == '現在地' || map['from'] == '現在地') &&
              simpleOrigin != null) {
            map['from_'] = simpleOrigin;
            map['from'] = simpleOrigin;
          }
          if (map['to'] == '目的地' && simpleDest != null) {
            map['to'] = simpleDest;
          }

          if (index == 0 &&
              simpleOrigin != null &&
              simpleOriginEn != null &&
              simpleOriginEn.isNotEmpty &&
              (map['from_'] == simpleOrigin || map['from'] == simpleOrigin) &&
              (map['from_en'] == null ||
                  map['from_en'].toString().trim().isEmpty)) {
            map['from_en'] = simpleOriginEn;
          }
          if (index == raw.length - 1 &&
              simpleDest != null &&
              simpleDestEn != null &&
              simpleDestEn.isNotEmpty &&
              map['to'] == simpleDest &&
              (map['to_en'] == null ||
                  map['to_en'].toString().trim().isEmpty)) {
            map['to_en'] = simpleDestEn;
          }

          out.add(StepSeg.fromJson(map));
        }
      }
    }
    return _moveLeadingWaitBeforeWalk(out);
  }

  static List<StepSeg> _moveLeadingWaitBeforeWalk(List<StepSeg> steps) {
    // Estimate-aware municipal journeys retain the server's exact scheduled
    // event order; Tokyo's existing departure-before-wait presentation stays.
    if (steps.any((step) => step.planningDetails != null)) return steps;
    if (steps.length < 3) return steps;

    final walk = steps[0];
    final wait = steps[1];
    final ride = steps[2];
    if (walk.kind != 'walk' || wait.kind != 'wait' || !ride.isRide) {
      return steps;
    }
    if (wait.minutes == 0) return steps;
    if (walk.minutes <= 0) {
      throw StateError(
        '先頭徒歩区間の所要時間が不正です: stepId=${walk.stepId}, minutes=${walk.minutes}',
      );
    }
    if (wait.minutes < 0) {
      throw StateError(
        '先頭待ち時間が負です: stepId=${wait.stepId}, minutes=${wait.minutes}',
      );
    }

    final waitDeparture = _clockToMinutes(wait.departureTime);
    final waitArrival = _clockToMinutes(wait.arrivalTime);
    final boarding = _clockToMinutes(ride.departureTime);
    if (waitDeparture == null || waitArrival == null || boarding == null) {
      throw StateError(
        '先頭の待ち時間を出発前へ移動するための時刻情報がありません: '
        'wait=${wait.departureTime}-${wait.arrivalTime}, '
        'rideDeparture=${ride.departureTime}',
      );
    }

    final waitDuration = _forwardMinutes(waitDeparture, waitArrival);
    // The route backend keeps walking time as a fractional minute internally,
    // but serializes departure/arrival clocks at whole-minute precision. The
    // wait `minutes` field is truncated from that fractional duration, so its
    // serialized clock span can be exactly one minute longer. Normalize only
    // that known precision gap; any other inconsistency remains fail-fast.
    final waitMinutePrecisionGap = waitDuration - wait.minutes;
    if (waitMinutePrecisionGap < 0 || waitMinutePrecisionGap > 1) {
      throw StateError(
        '待ち時間の時刻差とminutesが一致しません: '
        'stepId=${wait.stepId}, clock=$waitDuration, minutes=${wait.minutes}',
      );
    }
    final normalizedWaitMinutes = waitDuration;
    if ((waitArrival % (24 * 60)) != (boarding % (24 * 60))) {
      throw StateError(
        '待ち終了時刻と乗車時刻が一致しません: '
        'waitArrival=${wait.arrivalTime}, rideDeparture=${ride.departureTime}',
      );
    }

    final walkStart = boarding - walk.minutes;
    final waitStart = walkStart - waitDuration;
    final origin = walk.fromName;
    if (origin == null || origin.isEmpty) {
      throw StateError('先頭待ち時間の待機場所に使う徒歩出発地点がありません: stepId=${walk.stepId}');
    }

    final normalizedWait = StepSeg(
      stepId: wait.stepId,
      kind: wait.kind,
      title: wait.title,
      titleEn: wait.titleEn,
      fromName: origin,
      fromNameEn: walk.fromNameEn,
      toName: origin,
      toNameEn: walk.fromNameEn,
      stops: wait.stops,
      minutes: normalizedWaitMinutes,
      meters: wait.meters,
      fareYen: wait.fareYen,
      departureTime: _formatClock(waitStart),
      arrivalTime: _formatClock(walkStart),
      boardingMinutes: wait.boardingMinutes,
      startLabel: wait.startLabel,
      endLabel: wait.endLabel,
      place: origin,
      placeEn: walk.fromNameEn,
      routeId: wait.routeId,
      tripId: wait.tripId,
      directionId: wait.directionId,
      edges: wait.edges,
      departureStopId: wait.departureStopId,
      arrivalPoleId: wait.arrivalPoleId,
    );
    final normalizedWalk = StepSeg(
      stepId: walk.stepId,
      kind: walk.kind,
      title: walk.title,
      titleEn: walk.titleEn,
      fromName: walk.fromName,
      fromNameEn: walk.fromNameEn,
      toName: walk.toName,
      toNameEn: walk.toNameEn,
      stops: walk.stops,
      minutes: walk.minutes,
      meters: walk.meters,
      fareYen: walk.fareYen,
      departureTime: _formatClock(walkStart),
      arrivalTime: _formatClock(boarding),
      boardingMinutes: walk.boardingMinutes,
      startLabel: walk.startLabel,
      endLabel: walk.endLabel,
      place: walk.place,
      placeEn: walk.placeEn,
      routeId: walk.routeId,
      tripId: walk.tripId,
      directionId: walk.directionId,
      edges: walk.edges,
      departureStopId: walk.departureStopId,
      arrivalPoleId: walk.arrivalPoleId,
    );

    return [normalizedWait, normalizedWalk, ...steps.skip(2)];
  }

  static int? _clockToMinutes(String? value) {
    if (value == null || !value.contains(':')) return null;
    final parts = value.split(':');
    if (parts.length < 2) return null;
    final hour = int.tryParse(parts[0]);
    final minute = int.tryParse(parts[1]);
    if (hour == null ||
        minute == null ||
        hour < 0 ||
        minute < 0 ||
        minute >= 60) {
      return null;
    }
    return hour * 60 + minute;
  }

  static int _forwardMinutes(int from, int to) {
    var adjustedTo = to;
    while (adjustedTo < from) {
      adjustedTo += 24 * 60;
    }
    return adjustedTo - from;
  }

  static String _formatClock(int totalMinutes) {
    final minutesPerDay = 24 * 60;
    final normalized =
        ((totalMinutes % minutesPerDay) + minutesPerDay) % minutesPerDay;
    final hour = normalized ~/ 60;
    final minute = normalized % 60;
    return '${hour.toString().padLeft(2, '0')}:${minute.toString().padLeft(2, '0')}';
  }

  Candidate withSavedRouteMemo(String? memo) {
    return _copySavedRouteMetadata(memo: memo, savedAt: savedRouteSavedAt);
  }

  Candidate withSavedRouteSavedAt(DateTime savedAt) {
    return _copySavedRouteMetadata(
      memo: savedRouteMemo,
      savedAt: savedAt.toUtc(),
    );
  }

  Candidate _copySavedRouteMetadata({
    required String? memo,
    required DateTime? savedAt,
  }) {
    return Candidate(
      id: id,
      lines: lines,
      linesEn: linesEn,
      rides: rides,
      walkingDistanceMeters: walkingDistanceMeters,
      walkingSegmentCount: walkingSegmentCount,
      boards: boards,
      transfers: transfers,
      total: total,
      totalTime: totalTime,
      steps: steps,
      points: points,
      routeGeometry: routeGeometry,
      originName: originName,
      destinationName: destinationName,
      originPlaceId: originPlaceId,
      destinationPlaceId: destinationPlaceId,
      originNameEn: originNameEn,
      destinationNameEn: destinationNameEn,
      preference: preference,
      departureDate: departureDate,
      isFutureSuggestion: isFutureSuggestion,
      originCoords: originCoords,
      destinationCoords: destinationCoords,
      arrivalTime: arrivalTime,
      containsEstimatedTransfer: containsEstimatedTransfer,
      transportScope: transportScope,
      acceptExperimentalTransferModel: acceptExperimentalTransferModel,
      savedRouteMemo: memo,
      savedRouteSavedAt: savedAt,
    );
  }

  Map<String, dynamic> toJson({
    bool includePoints = true,
    bool includeSavedRouteMemo = false,
  }) {
    return {
      'id': id,
      'lines': lines,
      'lines_en': linesEn,
      'rides': rides,
      'walking_distance_meters': walkingDistanceMeters,
      'walking_segment_count': walkingSegmentCount,
      'boards': boards,
      'transfers': transfers,
      'total': total,
      'total_time': totalTime,
      'steps': steps.map((e) => e.toJson()).toList(),
      'points': includePoints
          ? points.map((e) => [e.latitude, e.longitude]).toList()
          : [],
      if (includePoints && routeGeometry != null)
        'route_geometry': routeGeometry!
            .map((segment) => segment.toJson())
            .toList(),
      'origin_name': originName,
      'destination_name': destinationName,
      if (originPlaceId != null) 'origin_place_id': originPlaceId,
      if (destinationPlaceId != null)
        'destination_place_id': destinationPlaceId,
      'origin_name_en': originNameEn,
      'destination_name_en': destinationNameEn,
      'preference': preference,
      'departure_date': departureDate?.toIso8601String(),
      'is_future_suggestion': isFutureSuggestion,
      'origin_coords': originCoords != null
          ? [originCoords!.latitude, originCoords!.longitude]
          : null,
      'destination_coords': destinationCoords != null
          ? [destinationCoords!.latitude, destinationCoords!.longitude]
          : null,
      'arrival_time': arrivalTime,
      'contains_estimated_transfer': containsEstimatedTransfer,
      if (transportScope != null)
        'transport_scope': transportScope!.toList()..sort(),
      if (acceptExperimentalTransferModel != null)
        'accept_experimental_transfer_model': acceptExperimentalTransferModel,
      if (includeSavedRouteMemo) 'saved_route_memo': savedRouteMemo,
      if (includeSavedRouteMemo)
        'saved_route_saved_at': savedRouteSavedAt?.toUtc().toIso8601String(),
    };
  }
}

void validatePersistableRailIdentity(Candidate candidate) {
  for (final step in candidate.steps) {
    if (step.kind != 'rail') continue;

    final tripId = step.tripId?.trim();
    if (tripId == null || tripId.isEmpty) {
      throw StateError(
        '保存する鉄道stepにGTFS tripIdがありません: '
        'candidateId=${candidate.id}, stepId=${step.stepId}',
      );
    }

    final routeId = step.routeId?.trim();
    if (routeId == null || routeId.isEmpty) {
      throw StateError(
        '保存する鉄道stepにGTFS routeIdがありません: '
        'candidateId=${candidate.id}, stepId=${step.stepId}',
      );
    }
  }
}

void validatePersistableBusIdentity(Candidate candidate) {
  for (final step in candidate.steps) {
    if (step.kind != 'bus') continue;

    final tripId = step.tripId?.trim();
    if (tripId == null || tripId.isEmpty) {
      throw StateError(
        '保存するバスstepにGTFS tripIdがありません: '
        'candidateId=${candidate.id}, stepId=${step.stepId}',
      );
    }

    final routeId = step.routeId?.trim();
    if (routeId == null || routeId.isEmpty) {
      throw StateError(
        '保存するバスstepにGTFS routeIdがありません: '
        'candidateId=${candidate.id}, stepId=${step.stepId}',
      );
    }
  }
}

class StepSeg {
  static const _toeiRealtimeOperatorIds = {
    TransportServiceId.toeiSubway,
    'odpt.Operator:Toei',
  };

  final Map<String, dynamic>? planningDetails;
  final String stepId;
  final String kind; // 'walk', 'bus', 'rail', 'wait'
  final String title;
  final String? titleEn;
  final String? fromName;
  final String? fromNameEn;
  final String? toName;
  final String? toNameEn;
  final List<StopPoint> stops;
  final List<StopPoint> tripStops;
  final int minutes;
  final double meters;
  final int? fareYen; // keep existing optional fields
  final String? departureTime;
  final String? arrivalTime;
  final int? boardingMinutes;
  final String? startLabel;
  final String? endLabel;
  final String? place;
  final String? placeEn;

  final String? routeId; // 系統ID
  final String? tripId; // 便ID (GTFS-RTとの紐付け用)
  final String? directionId; // 方向ID
  final String? operatorId;

  // Compatibility / Legacy fields
  final int edges;
  final String departureStopId;
  final String arrivalPoleId;

  StepSeg({
    this.planningDetails,
    required this.stepId,
    required this.kind,
    required this.title,
    this.titleEn,
    this.fromName,
    this.fromNameEn,
    this.toName,
    this.toNameEn,
    this.stops = const [],
    this.tripStops = const [],
    this.minutes = 0,
    this.meters = 0.0,
    this.fareYen,
    this.departureTime,
    this.arrivalTime,
    this.boardingMinutes,
    this.startLabel,
    this.endLabel,
    this.place,
    this.placeEn,
    this.routeId, // ★
    this.tripId, // ★
    this.directionId, // ★
    this.operatorId,
    this.edges = 0,
    this.departureStopId = '',
    this.arrivalPoleId = '',
  });

  // An unmeasured physical path can still have a displayable geometric
  // estimate. Only suppress a misleading 0m for a timed, distance-less walk.
  bool get hasUnknownWalkingDistance =>
      kind == 'walk' &&
      minutes > 0 &&
      meters == 0 &&
      planningDetails?.containsKey('physical_walk_meters') == true &&
      planningDetails?['physical_walk_meters'] == null;

  bool get isRide => kind == 'bus' || kind == 'rail';

  bool get isTokyoMetroRail =>
      kind == 'rail' &&
      (operatorId == TransportServiceId.tokyoMetro ||
          tripId?.startsWith('${TransportServiceId.tokyoMetro}:') == true ||
          routeId?.startsWith('${TransportServiceId.tokyoMetro}:') == true);

  bool get supportsRealtimeVehiclePosition {
    if (kind != 'rail' || isTokyoMetroRail) return false;
    // Existing Toei route payloads predate operator_id. Preserve that wire
    // contract, but fail closed when a newer payload names another operator.
    return operatorId == null || _toeiRealtimeOperatorIds.contains(operatorId);
  }

  // Keep getters for compatibility if needed, or rely on public fields
  String? get from => fromName;
  String? get to => toName;

  factory StepSeg.fromJson(Map<String, dynamic> json) {
    final stepId = json['step_id']?.toString();
    if (stepId == null || stepId.isEmpty) {
      throw const FormatException('route step is missing required step_id');
    }
    var rawStops = json['stops'] as List? ?? [];
    var parsedStops = rawStops
        .map((e) => StopPoint.fromJson(Map<String, dynamic>.from(e)))
        .toList();
    final rawTripStops = json['trip_stops'] as List? ?? const [];
    final parsedTripStops = rawTripStops
        .map((e) => StopPoint.fromJson(Map<String, dynamic>.from(e)))
        .toList();

    return StepSeg(
      planningDetails: json['planning_details'] == null
          ? null
          : Map<String, dynamic>.from(json['planning_details']),
      stepId: stepId,
      kind: json['kind'] ?? 'walk',
      title: json['title'] ?? '',
      titleEn: json['title_en']?.toString(),
      fromName: json['from_'] ?? json['from'],
      fromNameEn: json['from_en']?.toString(),
      toName: json['to'],
      toNameEn: json['to_en']?.toString(),
      stops: parsedStops,
      tripStops: parsedTripStops,
      minutes: json['minutes'] ?? 0,
      meters: (json['meters'] as num?)?.toDouble() ?? 0.0,
      fareYen: (json['fareYen'] as num?)?.toInt(),
      departureTime: json['departure_time'],
      arrivalTime: json['arrival_time'],
      boardingMinutes: _readOptionalBoardingMinutes(json),
      startLabel: json['startLabel'],
      endLabel: json['endLabel'],
      place: json['place'],
      placeEn: json['place_en']?.toString(),

      // ★追加: IDパース
      routeId:
          json['route_id'] ??
          json['routeId'], // Handle both snake and camel if possible, user snippet used snake
      tripId: json['trip_id'],
      directionId: json['direction_id'],
      operatorId: json['operator_id']?.toString(),

      // Legacy
      edges: (json['edges'] as num? ?? 0).toInt(),
      departureStopId: json['departureStopId']?.toString() ?? '',
      arrivalPoleId: json['arrivalPoleId']?.toString() ?? '',
    );
  }

  static int? _readOptionalBoardingMinutes(Map<String, dynamic> json) {
    final value = json['boarding_minutes'];
    if (value == null) return null;
    if (value is! num ||
        !value.isFinite ||
        value != value.roundToDouble() ||
        value < 0) {
      throw FormatException('route step has invalid boarding_minutes: $value');
    }
    return value.toInt();
  }

  String get mainTitle => kind == 'walk' ? '徒歩' : title;
  String? get subTitle {
    if (kind == 'wait') {
      if (startLabel != null || endLabel != null) {
        return place ?? fromName ?? '待機場所';
      }
      if (fromName != null) return '$fromName で待機';
    }
    if (fromName != null && toName != null) {
      return '$fromName → $toName';
    }
    if (kind == 'walk') {
      if (meters > 0) return '徒歩 約${meters.toInt()}m';
      if (minutes > 0) return '徒歩 約$minutes分';
      return '徒歩';
    }
    return null;
  }

  Map<String, dynamic> toJson() {
    return {
      if (planningDetails != null) 'planning_details': planningDetails,
      'step_id': stepId,
      'kind': kind,
      'title': title,
      'title_en': titleEn,
      'from_': fromName,
      'from_en': fromNameEn,
      'to': toName,
      'to_en': toNameEn,
      'stops': stops.map((e) => e.toJson()).toList(),
      'trip_stops': tripStops.map((e) => e.toJson()).toList(),
      'minutes': minutes,
      'meters': meters,
      'fareYen': fareYen,
      'departure_time': departureTime,
      'arrival_time': arrivalTime,
      'boarding_minutes': boardingMinutes,
      'startLabel': startLabel,
      'endLabel': endLabel,
      'place': place,
      'place_en': placeEn,
      'route_id': routeId,
      'trip_id': tripId,
      'direction_id': directionId,
      'operator_id': operatorId,
      'edges': edges,
      'departureStopId': departureStopId,
      'arrivalPoleId': arrivalPoleId,
    };
  }
}

class StopPoint {
  final String name;
  final String? nameEn;
  final LatLng point;
  final bool isOrigin;
  final bool isDestination;
  final bool isInRideRange;
  final String? stopId; // ★追加: 停留所ID (odpt:BusstopPole:...)
  final String? odptId; // Source station identity for exact rail timetable selection.

  StopPoint({
    required this.name,
    this.nameEn,
    required this.point,
    this.isOrigin = false,
    this.isDestination = false,
    this.isInRideRange = true,
    this.stopId, // ★追加
    this.odptId,
  });

  factory StopPoint.fromJson(Map<String, dynamic> json) {
    return StopPoint(
      name: json['name'] ?? '',
      nameEn: json['name_en']?.toString(),
      point: LatLng(
        (json['lat'] as num?)?.toDouble() ?? 0.0,
        (json['lon'] as num?)?.toDouble() ?? 0.0,
      ),
      isOrigin: json['is_origin'] ?? false,
      isDestination: json['is_destination'] ?? false,
      isInRideRange: json['is_in_ride_range'] ?? true,
      stopId: json['stop_id'] ?? json['id'], // ★追加: バックエンドが返すJSONのキーに合わせて調整
      odptId: json['odpt_id']?.toString(),
    );
  }

  // Compatibility getters
  double get lat => point.latitude;
  double get lon => point.longitude;

  Map<String, dynamic> toJson() {
    return {
      'name': name,
      'name_en': nameEn,
      'is_origin': isOrigin,
      'is_destination': isDestination,
      'is_in_ride_range': isInRideRange,
      'lat': point.latitude,
      'lon': point.longitude,
      'id': stopId,
      if (odptId != null) 'odpt_id': odptId,
    };
  }
}
