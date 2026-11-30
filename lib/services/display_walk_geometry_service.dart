import 'dart:convert';
import 'dart:math' as math;

import 'package:google_maps_flutter/google_maps_flutter.dart';

import '../constants.dart';
import '../core/api_client.dart';
import '../core/city_profile.dart';
import '../models/route_map_segment.dart';

class DisplayWalkLine {
  final String status;
  final List<LatLng>? points;
  const DisplayWalkLine(this.status, [this.points]);
  bool get available => status == 'available' && points != null;
  bool get resolved =>
      available || (status == 'same_ground_node' && points?.length == 1);
}

typedef DisplayWalkFacilitySelection = ({String? startId, String? endId});

class DisplayWalkFacility {
  final String id;
  final String name;
  final List<LatLng> entrances;
  final int radiusMeters;
  const DisplayWalkFacility(
    this.id,
    this.name,
    this.entrances,
    this.radiusMeters,
  );

  factory DisplayWalkFacility.fromJson(Map<String, dynamic> json) {
    final id = json['id'];
    final name = json['name'];
    final radius = json['request_radius_m'];
    final raw = json['entrance_points'];
    if (id is! String ||
        id.length > 100 ||
        !RegExp(
          r'^osm-((stop-area-group|node|way|relation)-[1-9][0-9]*|station-partition-[1-9][0-9]*(-[1-9][0-9]*)+)$',
        ).hasMatch(id) ||
        name is! String ||
        name.trim().isEmpty ||
        radius is! int ||
        radius <= 0 ||
        radius > 1500 ||
        raw is! List ||
        raw.isEmpty) {
      throw const FormatException('Invalid reviewed station group');
    }
    final points = <LatLng>[];
    for (final point in raw) {
      if (point is! List ||
          point.length != 2 ||
          point[0] is! num ||
          point[1] is! num) {
        throw const FormatException('Invalid reviewed entrance');
      }
      final lat = (point[0] as num).toDouble();
      final lon = (point[1] as num).toDouble();
      if (!lat.isFinite || !lon.isFinite || lat.abs() > 90 || lon.abs() > 180) {
        throw const FormatException('Invalid reviewed entrance coordinate');
      }
      points.add(LatLng(lat, lon));
    }
    return DisplayWalkFacility(id, name, List.unmodifiable(points), radius);
  }

  // Suggestions only. Selection is always explicit; distance does not establish identity.
  bool canSelectAt(LatLng point) => entrances.any((entry) {
    final dy = (entry.latitude - point.latitude) * math.pi / 180;
    final dx = (entry.longitude - point.longitude) * math.pi / 180;
    final h =
        math.pow(math.sin(dy / 2), 2) +
        math.cos(entry.latitude * math.pi / 180) *
            math.cos(point.latitude * math.pi / 180) *
            math.pow(math.sin(dx / 2), 2);
    return 12742000 * math.asin(math.sqrt(h.clamp(0, 1))) <= radiusMeters;
  });
}

/// Independent map-only requests. Nothing is written back to a Candidate.
class DisplayWalkGeometryService {
  static final shared = DisplayWalkGeometryService();
  final _cache = <String, (DateTime, DisplayWalkLine)>{};
  final _inflight = <String, Future<DisplayWalkLine>>{};

  /// Each original vertex is a constraint, not a hint for a start/end shortcut.
  Future<DisplayWalkLine> getThrough(
    List<LatLng> points, {
    String? startFacilityId,
    String? endFacilityId,
  }) async {
    if (points.length < 2) return const DisplayWalkLine('unavailable');
    final legs = await Future.wait([
      for (var i = 0; i + 1 < points.length; i++)
        get(
          points[i],
          points[i + 1],
          startFacilityId: i == 0 ? startFacilityId : null,
          endFacilityId: i + 2 == points.length ? endFacilityId : null,
        ),
    ]);
    final joined = <LatLng>[];
    for (final leg in legs) {
      if (!leg.resolved) return DisplayWalkLine(leg.status);
      final line = leg.points!;
      // Do not invent a connector across different projections/map versions.
      if (joined.isNotEmpty && joined.last != line.first) {
        return const DisplayWalkLine('unavailable');
      }
      joined.addAll(joined.isEmpty ? line : line.skip(1));
    }
    return DisplayWalkLine(
      joined.length == 1 ? 'same_ground_node' : 'available',
      List.unmodifiable(joined),
    );
  }

  Future<List<DisplayWalkFacility>> getFacilities() async {
    final json = await ApiClient.get(
      '/display/walk-facilities',
      timeout: const Duration(seconds: 10),
      expectedErrorStatuses: {503},
    );
    if (json['schema'] != 'display_walk_facilities_catalog/v1' ||
        json['source'] != 'openstreetmap' ||
        json['groups'] is! List) {
      throw const FormatException('Unverified station catalog');
    }
    final groups = (json['groups'] as List)
        .map(
          (row) => DisplayWalkFacility.fromJson(
            Map<String, dynamic>.from(row as Map),
          ),
        )
        .toList();
    if (groups.map((g) => g.id).toSet().length != groups.length) {
      throw const FormatException('Duplicate station group');
    }
    return List.unmodifiable(groups);
  }

  Future<DisplayWalkLine> get(
    LatLng start,
    LatLng end, {
    String? startFacilityId,
    String? endFacilityId,
  }) async {
    final key = jsonEncode([
      kApiBase,
      configuredCityKey,
      start.latitude,
      start.longitude,
      end.latitude,
      end.longitude,
      startFacilityId,
      endFacilityId,
    ]);
    final cached = _cache.remove(key);
    if (cached != null && cached.$1.isAfter(DateTime.now())) {
      _cache[key] = cached;
      return cached.$2;
    }
    return _inflight.putIfAbsent(key, () async {
      DisplayWalkLine result;
      try {
        final json = await ApiClient.get(
          '/display/walk-geometry',
          params: {
            'start_lat': '${start.latitude}',
            'start_lon': '${start.longitude}',
            'end_lat': '${end.latitude}',
            'end_lon': '${end.longitude}',
            if (startFacilityId != null) 'start_facility_id': startFacilityId,
            if (endFacilityId != null) 'end_facility_id': endFacilityId,
          },
          // Allow the display-only request to survive a cold Lambda start.
          timeout: const Duration(seconds: 10),
          expectedErrorStatuses: {422, 503},
        );
        final status = json['status'];
        if (status == 'available' || status == 'same_ground_node') {
          if (json['source'] != 'openstreetmap') {
            throw const FormatException('Unverified walking geometry source');
          }
          if (startFacilityId != null || endFacilityId != null) {
            final access = json['endpoint_access'];
            final expected = [startFacilityId, endFacilityId];
            if (access is! List || access.length != 2) {
              throw const FormatException(
                'Station selection was not acknowledged',
              );
            }
            for (var i = 0; i < 2; i++) {
              if (expected[i] != null &&
                  (access[i] is! Map ||
                      access[i]['facility_id'] != expected[i])) {
                throw const FormatException('Station selection mismatch');
              }
            }
          }
          if (status == 'same_ground_node') {
            if ((startFacilityId == null) == (endFacilityId == null)) {
              throw const FormatException('Expected one selected station');
            }
            final access = json['endpoint_access'] as List;
            final facility = access[startFacilityId != null ? 0 : 1];
            final ordinary = access[startFacilityId != null ? 1 : 0];
            final raw = json['points'];
            if (facility is! Map ||
                facility['kind'] != 'reviewed_facility_entrance' ||
                facility['osm_node_id'] is! int ||
                (facility['osm_node_id'] as int) <= 0 ||
                ordinary is! Map ||
                ordinary['kind'] != 'ground_projection' ||
                raw is! List ||
                raw.length != 1) {
              throw const FormatException('Invalid shared ground node');
            }
            final point = raw.single;
            if (point is! List ||
                point.length != 2 ||
                point[0] is! num ||
                point[1] is! num) {
              throw const FormatException('Invalid shared ground coordinate');
            }
            final lat = (point[0] as num).toDouble();
            final lon = (point[1] as num).toDouble();
            if (!lat.isFinite || !lon.isFinite ||
                lat.abs() > 90 || lon.abs() > 180 ||
                (lat == 0 && lon == 0)) {
              throw const FormatException('Invalid shared ground coordinate');
            }
            result = DisplayWalkLine(
              'same_ground_node',
              List.unmodifiable([LatLng(lat, lon)]),
            );
          } else {
            final segment = RouteMapSegment.fromJson({
              'kind': 'walk',
              'source': 'openstreetmap',
              'points': json['points'],
            });
            result = DisplayWalkLine('available', segment.points);
          }
        } else if (const {
          'outside_coverage',
          'no_ground_match',
          'no_walkable_connection',
          'unavailable',
          'unreviewed_facility',
        }.contains(status)) {
          result = DisplayWalkLine(status as String);
        } else {
          throw const FormatException('Unknown walking geometry status');
        }
      } catch (_) {
        result = const DisplayWalkLine('unavailable');
      }
      _cache[key] = (
        DateTime.now().add(Duration(seconds: result.resolved ? 300 : 15)),
        result,
      );
      while (_cache.length > 256) {
        _cache.remove(_cache.keys.first);
      }
      _inflight.remove(key);
      return result;
    });
  }
}
,
        ).hasMatch(id) ||
        name is! String ||
        name.trim().isEmpty ||
        radius is! int ||
        radius <= 0 ||
        radius > 1500 ||
        raw is! List ||
        raw.isEmpty) {
      throw const FormatException('Invalid reviewed station group');
    }
    final points = <LatLng>[];
    for (final point in raw) {
      if (point is! List ||
          point.length != 2 ||
          point[0] is! num ||
          point[1] is! num) {
        throw const FormatException('Invalid reviewed entrance');
      }
      final lat = (point[0] as num).toDouble();
      final lon = (point[1] as num).toDouble();
      if (!lat.isFinite || !lon.isFinite || lat.abs() > 90 || lon.abs() > 180) {
        throw const FormatException('Invalid reviewed entrance coordinate');
      }
      points.add(LatLng(lat, lon));
    }
    return DisplayWalkFacility(id, name, List.unmodifiable(points), radius);
  }

  // Suggestions only. Selection is always explicit; distance does not establish identity.
  bool canSelectAt(LatLng point) => entrances.any((entry) {
    final dy = (entry.latitude - point.latitude) * math.pi / 180;
    final dx = (entry.longitude - point.longitude) * math.pi / 180;
    final h =
        math.pow(math.sin(dy / 2), 2) +
        math.cos(entry.latitude * math.pi / 180) *
            math.cos(point.latitude * math.pi / 180) *
            math.pow(math.sin(dx / 2), 2);
    return 12742000 * math.asin(math.sqrt(h.clamp(0, 1))) <= radiusMeters;
  });
}

/// Independent map-only requests. Nothing is written back to a Candidate.
class DisplayWalkGeometryService {
  static final shared = DisplayWalkGeometryService();
  final _cache = <String, (DateTime, DisplayWalkLine)>{};
  final _inflight = <String, Future<DisplayWalkLine>>{};

  /// Each original vertex is a constraint, not a hint for a start/end shortcut.
  Future<DisplayWalkLine> getThrough(
    List<LatLng> points, {
    String? startFacilityId,
    String? endFacilityId,
  }) async {
    if (points.length < 2) return const DisplayWalkLine('unavailable');
    final legs = await Future.wait([
      for (var i = 0; i + 1 < points.length; i++)
        get(
          points[i],
          points[i + 1],
          startFacilityId: i == 0 ? startFacilityId : null,
          endFacilityId: i + 2 == points.length ? endFacilityId : null,
        ),
    ]);
    final joined = <LatLng>[];
    for (final leg in legs) {
      if (!leg.resolved) return DisplayWalkLine(leg.status);
      final line = leg.points!;
      // Do not invent a connector across different projections/map versions.
      if (joined.isNotEmpty && joined.last != line.first) {
        return const DisplayWalkLine('unavailable');
      }
      joined.addAll(joined.isEmpty ? line : line.skip(1));
    }
    return DisplayWalkLine(
      joined.length == 1 ? 'same_ground_node' : 'available',
      List.unmodifiable(joined),
    );
  }

  Future<List<DisplayWalkFacility>> getFacilities() async {
    final json = await ApiClient.get(
      '/display/walk-facilities',
      timeout: const Duration(seconds: 10),
      expectedErrorStatuses: {503},
    );
    if (json['schema'] != 'display_walk_facilities_catalog/v1' ||
        json['source'] != 'openstreetmap' ||
        json['groups'] is! List) {
      throw const FormatException('Unverified station catalog');
    }
    final groups = (json['groups'] as List)
        .map(
          (row) => DisplayWalkFacility.fromJson(
            Map<String, dynamic>.from(row as Map),
          ),
        )
        .toList();
    if (groups.map((g) => g.id).toSet().length != groups.length) {
      throw const FormatException('Duplicate station group');
    }
    return List.unmodifiable(groups);
  }

  Future<DisplayWalkLine> get(
    LatLng start,
    LatLng end, {
    String? startFacilityId,
    String? endFacilityId,
  }) async {
    final key = jsonEncode([
      kApiBase,
      configuredCityKey,
      start.latitude,
      start.longitude,
      end.latitude,
      end.longitude,
      startFacilityId,
      endFacilityId,
    ]);
    final cached = _cache.remove(key);
    if (cached != null && cached.$1.isAfter(DateTime.now())) {
      _cache[key] = cached;
      return cached.$2;
    }
    return _inflight.putIfAbsent(key, () async {
      DisplayWalkLine result;
      try {
        final json = await ApiClient.get(
          '/display/walk-geometry',
          params: {
            'start_lat': '${start.latitude}',
            'start_lon': '${start.longitude}',
            'end_lat': '${end.latitude}',
            'end_lon': '${end.longitude}',
            if (startFacilityId != null) 'start_facility_id': startFacilityId,
            if (endFacilityId != null) 'end_facility_id': endFacilityId,
          },
          // Allow the display-only request to survive a cold Lambda start.
          timeout: const Duration(seconds: 10),
          expectedErrorStatuses: {422, 503},
        );
        final status = json['status'];
        if (status == 'available' || status == 'same_ground_node') {
          if (json['source'] != 'openstreetmap') {
            throw const FormatException('Unverified walking geometry source');
          }
          if (startFacilityId != null || endFacilityId != null) {
            final access = json['endpoint_access'];
            final expected = [startFacilityId, endFacilityId];
            if (access is! List || access.length != 2) {
              throw const FormatException(
                'Station selection was not acknowledged',
              );
            }
            for (var i = 0; i < 2; i++) {
              if (expected[i] != null &&
                  (access[i] is! Map ||
                      access[i]['facility_id'] != expected[i])) {
                throw const FormatException('Station selection mismatch');
              }
            }
          }
          if (status == 'same_ground_node') {
            if ((startFacilityId == null) == (endFacilityId == null)) {
              throw const FormatException('Expected one selected station');
            }
            final access = json['endpoint_access'] as List;
            final facility = access[startFacilityId != null ? 0 : 1];
            final ordinary = access[startFacilityId != null ? 1 : 0];
            final raw = json['points'];
            if (facility is! Map ||
                facility['kind'] != 'reviewed_facility_entrance' ||
                facility['osm_node_id'] is! int ||
                (facility['osm_node_id'] as int) <= 0 ||
                ordinary is! Map ||
                ordinary['kind'] != 'ground_projection' ||
                raw is! List ||
                raw.length != 1) {
              throw const FormatException('Invalid shared ground node');
            }
            final point = raw.single;
            if (point is! List ||
                point.length != 2 ||
                point[0] is! num ||
                point[1] is! num) {
              throw const FormatException('Invalid shared ground coordinate');
            }
            final lat = (point[0] as num).toDouble();
            final lon = (point[1] as num).toDouble();
            if (!lat.isFinite || !lon.isFinite ||
                lat.abs() > 90 || lon.abs() > 180 ||
                (lat == 0 && lon == 0)) {
              throw const FormatException('Invalid shared ground coordinate');
            }
            result = DisplayWalkLine(
              'same_ground_node',
              List.unmodifiable([LatLng(lat, lon)]),
            );
          } else {
            final segment = RouteMapSegment.fromJson({
              'kind': 'walk',
              'source': 'openstreetmap',
              'points': json['points'],
            });
            result = DisplayWalkLine('available', segment.points);
          }
        } else if (const {
          'outside_coverage',
          'no_ground_match',
          'no_walkable_connection',
          'unavailable',
          'unreviewed_facility',
        }.contains(status)) {
          result = DisplayWalkLine(status as String);
        } else {
          throw const FormatException('Unknown walking geometry status');
        }
      } catch (_) {
        result = const DisplayWalkLine('unavailable');
      }
      _cache[key] = (
        DateTime.now().add(Duration(seconds: result.resolved ? 300 : 15)),
        result,
      );
      while (_cache.length > 256) {
        _cache.remove(_cache.keys.first);
      }
      _inflight.remove(key);
      return result;
    });
  }
}
