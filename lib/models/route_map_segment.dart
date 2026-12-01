import 'package:google_maps_flutter/google_maps_flutter.dart';

/// Geometry for one walking or transit leg. OSM walks carry source attribution.
class RouteMapSegment {
  final String kind; // walk, bus, rail
  final List<LatLng> points;
  final String? source;
  final String? startStationId;
  final String? endStationId;
  final String? startFacilityId;
  final String? endFacilityId;

  RouteMapSegment({
    required this.kind,
    required List<LatLng> points,
    this.source,
    this.startStationId,
    this.endStationId,
    this.startFacilityId,
    this.endFacilityId,
  })
      : points = List<LatLng>.unmodifiable(points) {
    if (kind != 'walk' && kind != 'bus' && kind != 'rail') {
      throw FormatException('Unknown route geometry kind: $kind');
    }
    if (source != null && (source != 'openstreetmap' || kind != 'walk')) {
      throw FormatException('Invalid route geometry source for $kind: $source');
    }
    for (final side in [
      (station: startStationId, facility: startFacilityId),
      (station: endStationId, facility: endFacilityId),
    ]) {
      if (side.station == null && side.facility == null) continue;
      if (kind != 'walk' || source != null ||
          side.station == null ||
          !RegExp(r'^odpt\.Station:[A-Za-z0-9_.-]+$').hasMatch(side.station!) ||
          (side.facility != null &&
              !RegExp(r'^osm-((stop-area-group|node|way|relation)-[1-9][0-9]*|station-partition-[1-9][0-9]*(-[1-9][0-9]*)+)$').hasMatch(side.facility!))) {
        throw const FormatException('Invalid automatic walking station identity');
      }
    }
    if (points.length < 2) {
      throw FormatException(
        'Route geometry requires at least two coordinates: kind=$kind',
      );
    }
    for (final point in points) {
      final latitude = point.latitude;
      final longitude = point.longitude;
      if (!latitude.isFinite ||
          !longitude.isFinite ||
          latitude < -90 ||
          latitude > 90 ||
          longitude < -180 ||
          longitude > 180 ||
          (latitude == 0 && longitude == 0)) {
        throw FormatException(
          'Invalid route geometry coordinate: kind=$kind point=$point',
        );
      }
    }
  }

  factory RouteMapSegment.fromJson(Object? raw) {
    if (raw is! Map) {
      throw FormatException('route_geometry entry must be an object: $raw');
    }
    final kind = raw['kind'];
    final rawPoints = raw['points'];
    final source = raw['source'];
    if (source != null && source is! String) {
      throw FormatException('Invalid route geometry source: $source');
    }
    if (kind is! String || rawPoints is! List) {
      throw FormatException('route_geometry requires kind and points: $raw');
    }
    final points = <LatLng>[];
    for (final rawPoint in rawPoints) {
      if (rawPoint is! List ||
          rawPoint.length != 2 ||
          rawPoint[0] is! num ||
          rawPoint[1] is! num) {
        throw FormatException('route_geometry contains invalid point: $rawPoint');
      }
      points.add(
        LatLng(
          (rawPoint[0] as num).toDouble(),
          (rawPoint[1] as num).toDouble(),
        ),
      );
    }
    String? identity(String key) {
      final value = raw[key];
      if (value != null && value is! String) {
        throw FormatException('Invalid route geometry identity: $key');
      }
      return value as String?;
    }
    return RouteMapSegment(
      kind: kind,
      points: points,
      source: source as String?,
      startStationId: identity('start_station_id'),
      endStationId: identity('end_station_id'),
      startFacilityId: identity('start_facility_id'),
      endFacilityId: identity('end_facility_id'),
    );
  }

  static List<RouteMapSegment> listFromJson(Object? raw) {
    if (raw is! List) {
      throw FormatException('route_geometry must be a list: $raw');
    }
    return List<RouteMapSegment>.unmodifiable(
      raw.map(RouteMapSegment.fromJson),
    );
  }

  Map<String, Object> toJson() => {
        'kind': kind,
        if (source != null) 'source': source!,
        if (startStationId != null) 'start_station_id': startStationId!,
        if (endStationId != null) 'end_station_id': endStationId!,
        if (startFacilityId != null) 'start_facility_id': startFacilityId!,
        if (endFacilityId != null) 'end_facility_id': endFacilityId!,
        'points': points
            .map((point) => <double>[point.latitude, point.longitude])
            .toList(),
      };
}
