import '../core/app_clock.dart';
import 'route_models.dart';

// 経路の方向
enum LegDirection { outbound, inbound, other, unknown }

// 経路の状態
enum LegStatus { draft, confirmed }

List<double>? _readCoordinatePair(dynamic raw) {
  if (raw is! List || raw.length < 2) return null;
  final lat = raw[0];
  final lon = raw[1];
  if (lat is! num || lon is! num) return null;
  return [lat.toDouble(), lon.toDouble()];
}

void _appendUniquePoint(List<List<double>> points, List<double> next) {
  if (points.isNotEmpty) {
    final previous = points.last;
    if (previous[0] == next[0] && previous[1] == next[1]) {
      return;
    }
  }
  points.add(next);
}

void _restorePersistedCandidatePoints(Map<String, dynamic> candidateJson) {
  final rawPoints = candidateJson['points'];
  if (rawPoints is List && rawPoints.isNotEmpty) return;

  final origin = _readCoordinatePair(candidateJson['origin_coords']);
  final destination = _readCoordinatePair(candidateJson['destination_coords']);
  if (origin == null || destination == null) return;

  final restored = <List<double>>[];
  _appendUniquePoint(restored, origin);

  final rawSteps = candidateJson['steps'];
  if (rawSteps is List) {
    for (final rawStep in rawSteps) {
      if (rawStep is! Map) continue;
      final step = Map<String, dynamic>.from(rawStep);
      final rawStops = step['stops'];
      if (rawStops is! List) continue;

      for (final rawStop in rawStops) {
        if (rawStop is! Map) continue;
        final stop = Map<String, dynamic>.from(rawStop);
        final lat = stop['lat'];
        final lon = stop['lon'];
        if (lat is num && lon is num) {
          _appendUniquePoint(restored, [lat.toDouble(), lon.toDouble()]);
        }
      }
    }
  }

  _appendUniquePoint(restored, destination);
  candidateJson['points'] = restored;
}

class Leg {
  final LegDirection direction;
  final LegStatus status;
  final Candidate candidate;
  final DateTime? confirmedAt;
  /// Legacy trips and retained replan prefixes only have schematic geometry.
  final bool routeGeometryIsApproximate;

  const Leg({
    required this.direction,
    required this.status,
    required this.candidate,
    this.confirmedAt,
    this.routeGeometryIsApproximate = false,
  });

  factory Leg.fromJson(Map<String, dynamic> json) {
    final rawCandidate = json['candidate'];
    if (rawCandidate is! Map) {
      throw const FormatException('leg is missing required candidate data');
    }

    final candidateJson = Map<String, dynamic>.from(rawCandidate);
    // A Firestore-safe list of typed legs, each with a flat coordinates array.
    // Legacy routePoints remains unchanged for backward compatibility.
    if (json.containsKey('routeGeometrySegments')) {
      if (candidateJson.containsKey('route_geometry')) {
        throw const FormatException('conflicting route geometry representations');
      }
      final rawSegments = json['routeGeometrySegments'];
      if (rawSegments is! List) {
        throw const FormatException('routeGeometrySegments must be a list');
      }
      final decoded = <Map<String, dynamic>>[];
      for (final segment in rawSegments) {
        if (segment is! Map ||
            segment['kind'] is! String ||
            segment['coordinates'] is! List) {
          throw const FormatException('invalid routeGeometrySegments entry');
        }
        final coordinates = segment['coordinates'] as List;
        if (coordinates.length < 4 || coordinates.length.isOdd) {
          throw const FormatException('incomplete routeGeometrySegments pairs');
        }
        final points = <List<double>>[];
        for (var i = 0; i < coordinates.length; i += 2) {
          final lat = coordinates[i];
          final lon = coordinates[i + 1];
          if (lat is! num || lon is! num ||
              !lat.isFinite || !lon.isFinite ||
              lat < -90 || lat > 90 || lon < -180 || lon > 180 ||
              (lat == 0 && lon == 0)) {
            throw FormatException('invalid segment coordinate at index $i');
          }
          points.add([lat.toDouble(), lon.toDouble()]);
        }
        decoded.add({
          'kind': segment['kind'],
          'points': points,
          if (segment.containsKey('source')) 'source': segment['source'],
          for (final key in ['start_station_id', 'end_station_id',
            'start_facility_id', 'end_facility_id'])
            if (segment.containsKey(key)) key: segment[key],
        });
      }
      candidateJson['route_geometry'] = decoded;
    }
    final rawGeometry = json['routePoints'];
    final rawApproximate = json['routeGeometryIsApproximate'];
    if (rawApproximate != null && rawApproximate is! bool) {
      throw const FormatException('leg routeGeometryIsApproximate must be bool');
    }
    var approximate = rawApproximate == true;
    if (json.containsKey('routePoints')) {
      // Firestore cannot store arrays inside arrays. Keep the coordinates flat
      // on disk, without rounding or losing non-stop points along the route.
      if (rawGeometry is! List || rawGeometry.length.isOdd) {
        throw const FormatException('leg routePoints must contain lat/lon pairs');
      }
      final points = <List<double>>[];
      for (var i = 0; i < rawGeometry.length; i += 2) {
        final lat = rawGeometry[i];
        final lon = rawGeometry[i + 1];
        if (lat is! num || lon is! num ||
            !lat.isFinite || !lon.isFinite ||
            lat < -90 || lat > 90 || lon < -180 || lon > 180) {
          throw FormatException('invalid leg routePoints pair at index $i');
        }
        points.add([lat.toDouble(), lon.toDouble()]);
      }
      candidateJson['points'] = points;
    } else {
      final points = candidateJson['points'];
      if (points == null || (points is List && points.isEmpty)) {
        approximate = true;
        _restorePersistedCandidatePoints(candidateJson);
      }
    }

    return Leg(
      direction: LegDirection.values.firstWhere(
        (e) => e.name == (json['direction'] as String?),
        orElse: () => LegDirection.unknown,
      ),
      status: LegStatus.values.firstWhere(
        (e) => e.name == (json['status'] as String?),
        orElse: () => LegStatus.confirmed,
      ),
      candidate: Candidate.fromJson(candidateJson),
      routeGeometryIsApproximate: approximate,
      confirmedAt: json['confirmedAt'] != null
          ? DateTime.tryParse(json['confirmedAt'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson({bool includePoints = true}) {
    return {
      'direction': direction.name,
      'status': status.name,
      'candidate': candidate.toJson(includePoints: includePoints),
      'confirmedAt': confirmedAt?.toIso8601String(),
      'routeGeometryIsApproximate': routeGeometryIsApproximate,
    };
  }

  Map<String, dynamic> toFirestore() {
    validatePersistableBusIdentity(candidate);
    validatePersistableRailIdentity(candidate);

    final coordinates = <double>[];
    for (final point in candidate.points) {
      if (!point.latitude.isFinite || !point.longitude.isFinite) {
        throw FormatException('non-finite route point: candidate=${candidate.id}');
      }
      coordinates.addAll([point.latitude, point.longitude]);
    }
    return {
      ...toJson(includePoints: false),
      'routePoints': coordinates,
      if (candidate.routeGeometry != null)
        'routeGeometrySegments': [
          for (final segment in candidate.routeGeometry!)
            {
              'kind': segment.kind,
              if (segment.source != null) 'source': segment.source,
              if (segment.startStationId != null) 'start_station_id': segment.startStationId,
              if (segment.endStationId != null) 'end_station_id': segment.endStationId,
              if (segment.startFacilityId != null) 'start_facility_id': segment.startFacilityId,
              if (segment.endFacilityId != null) 'end_facility_id': segment.endFacilityId,
              'coordinates': [
                for (final point in segment.points)
                  ...[point.latitude, point.longitude],
              ],
            },
        ],
    };
  }
}

class LegDraft {
  LegDirection direction;
  Candidate candidate;
  LegStatus status;

  LegDraft({
    required this.direction,
    required this.candidate,
    this.status = LegStatus.draft,
  });

  Leg toLeg() {
    return Leg(
      direction: direction,
      status: status == LegStatus.draft ? LegStatus.confirmed : status,
      candidate: candidate,
      confirmedAt: appClock.now(),
    );
  }
}
