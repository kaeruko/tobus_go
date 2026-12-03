import 'package:flutter/cupertino.dart';

import 'route_models.dart';
import 'transport_scope.dart';

/// App-specific railway colors, not a claim of exact official color values.
///
/// Unknown identities are not guessed from a stop name or an arbitrary title.
/// GTFS route IDs are opaque; the API preserves each ODPT station identity.
abstract final class ToeiSubwayLineColors {
  static const asakusaRose = Color(0xFFE8524E);
  static const mitaBlue = Color(0xFF0079C2);
  static const shinjukuGreen = Color(0xFF6CBB5A);
  static const oedoMagenta = Color(0xFFB6007A);

  static const _byRailwayId = <String, Color>{
    'odpt.Railway:Toei.Asakusa': asakusaRose,
    'odpt.Railway:Toei.Mita': mitaBlue,
    'odpt.Railway:Toei.Shinjuku': shinjukuGreen,
    'odpt.Railway:Toei.Oedo': oedoMagenta,
  };

  /// Returns null for a bus, Tokyo Metro, or unidentified railway.
  static Color? forStep(StepSeg step) {
    if (step.kind != 'rail' || step.isTokyoMetroRail) return null;

    final operator = step.operatorId;
    if (operator != null &&
        operator != TransportServiceId.toeiSubway &&
        operator != 'odpt.Operator:Toei') {
      return null;
    }

    final routeId = step.routeId?.trim();
    if (routeId == null || routeId.isEmpty) return null;
    if (routeId.startsWith('odpt.Railway:')) {
      return _byRailwayId[routeId];
    }

    // For GTFS routes, use the railway component of the source station IDs,
    // not the GTFS route/stop numbers or localized names.
    String? railwayId;
    for (final stop in step.stops) {
      final match = RegExp(
        r'^odpt\.Station:Toei\.([A-Za-z0-9]+)\.[A-Za-z0-9_.-]+$',
      ).firstMatch(stop.odptId ?? '');
      if (match == null) return null;
      final current = 'odpt.Railway:Toei.${match.group(1)}';
      if (railwayId != null && railwayId != current) {
        throw StateError(
          'Conflicting Toei railway identities: stepId=${step.stepId}, '
          'routeId=$routeId, railwayId=$railwayId, station=${stop.odptId}',
        );
      }
      railwayId = current;
    }
    return _byRailwayId[railwayId];
  }
}
