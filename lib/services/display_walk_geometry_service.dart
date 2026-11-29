import 'dart:convert';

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
}

/// Independent map-only requests. Nothing is written back to a Candidate.
class DisplayWalkGeometryService {
  static final shared = DisplayWalkGeometryService();
  final _cache = <String, (DateTime, DisplayWalkLine)>{};
  final _inflight = <String, Future<DisplayWalkLine>>{};

  /// Each original vertex is a constraint, not a hint for a start/end shortcut.
  Future<DisplayWalkLine> getThrough(List<LatLng> points) async {
    if (points.length < 2) return const DisplayWalkLine('unavailable');
    final legs = await Future.wait([
      for (var i = 0; i + 1 < points.length; i++) get(points[i], points[i + 1]),
    ]);
    final joined = <LatLng>[];
    for (final leg in legs) {
      if (!leg.available) return DisplayWalkLine(leg.status);
      final line = leg.points!;
      // Do not invent a connector across different projections/map versions.
      if (joined.isNotEmpty && joined.last != line.first) {
        return const DisplayWalkLine('unavailable');
      }
      joined.addAll(joined.isEmpty ? line : line.skip(1));
    }
    return DisplayWalkLine('available', List.unmodifiable(joined));
  }

  Future<DisplayWalkLine> get(LatLng start, LatLng end) async {
    final key = jsonEncode([
      kApiBase,
      configuredCityKey,
      start.latitude,
      start.longitude,
      end.latitude,
      end.longitude,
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
          },
          // Allow the display-only request to survive a cold Lambda start.
          timeout: const Duration(seconds: 10),
          expectedErrorStatuses: {503},
        );
        final status = json['status'];
        if (status == 'available') {
          if (json['source'] != 'openstreetmap') {
            throw const FormatException('Unverified walking geometry source');
          }
          final segment = RouteMapSegment.fromJson({
            'kind': 'walk',
            'source': 'openstreetmap',
            'points': json['points'],
          });
          result = DisplayWalkLine('available', segment.points);
        } else if (const {
          'outside_coverage',
          'no_ground_match',
          'no_walkable_connection',
          'unavailable',
        }.contains(status)) {
          result = DisplayWalkLine(status as String);
        } else {
          throw const FormatException('Unknown walking geometry status');
        }
      } catch (_) {
        result = const DisplayWalkLine('unavailable');
      }
      _cache[key] = (
        DateTime.now().add(Duration(seconds: result.available ? 300 : 15)),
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
