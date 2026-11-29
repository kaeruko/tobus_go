import 'package:flutter/cupertino.dart';

import 'route_models.dart';
import 'transport_scope.dart';

/// App-specific railway colors, not a claim of exact official color values.
///
/// Unknown identities are not guessed from a stop name or an arbitrary title.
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
    return _byRailwayId[routeId];
  }
}
