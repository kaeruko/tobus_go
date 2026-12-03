import 'package:flutter/cupertino.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:google_maps_flutter_platform_interface/google_maps_flutter_platform_interface.dart'
    as maps;
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/route_models.dart';
import 'package:toeigo/models/toei_subway_line_colors.dart';
import 'package:toeigo/pages/segment_stops_page.dart';

class _Maps extends maps.GoogleMapsFlutterPlatform {
  @override
  Widget buildViewWithConfiguration(
    int creationId,
    void Function(int) onPlatformViewCreated, {
    required maps.MapWidgetConfiguration widgetConfiguration,
    maps.MapConfiguration mapConfiguration = const maps.MapConfiguration(),
    maps.MapObjects mapObjects = const maps.MapObjects(),
  }) => const SizedBox();
}

void main() {
  setUp(() {
    final previous = maps.GoogleMapsFlutterPlatform.instance;
    maps.GoogleMapsFlutterPlatform.instance = _Maps();
    addTearDown(() => maps.GoogleMapsFlutterPlatform.instance = previous);
  });
  for (final kind in ['bus', 'rail']) {
    testWidgets('SegmentStopsPage $kind preserves blue solid boarding route', (
      tester,
    ) async {
      final segment = StepSeg(
        stepId: 'test-$kind',
        kind: kind,
        title: '乗車区間',
        stops: [
          StopPoint(name: 'A', point: const LatLng(35.666, 139.758)),
          StopPoint(name: 'B', point: const LatLng(35.667, 139.759)),
          StopPoint(name: 'C', point: const LatLng(35.668, 139.758)),
        ],
      );
      await tester.pumpWidget(
        CupertinoApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: SegmentStopsPage(segment: segment),
        ),
      );
      await tester.pumpAndSettle();
      final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
      expect(map.polylines, hasLength(1));
      expect(map.polylines.single.color, CupertinoColors.activeBlue);
      expect(map.polylines.single.patterns, isEmpty);
      expect(
        find.byIcon(kind == 'rail' ? CupertinoIcons.tram_fill : CupertinoIcons.bus),
        findsNWidgets(2),
      );
      expect(
        map.polylines.single.points,
        segment.stops.map((p) => p.point).toList(),
      );
      expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
      expect(find.text('© OpenStreetMap contributors'), findsNothing);
    });
  }

  for (final entry in const {
    'Asakusa': ToeiSubwayLineColors.asakusaRose,
    'Mita': ToeiSubwayLineColors.mitaBlue,
    'Shinjuku': ToeiSubwayLineColors.shinjukuGreen,
    'Oedo': ToeiSubwayLineColors.oedoMagenta,
  }.entries) {
    testWidgets('GTFS ${entry.key} guide uses its line color throughout', (
      tester,
    ) async {
      final segment = StepSeg(
        stepId: 'gtfs-${entry.key}',
        kind: 'rail',
        title: 'rail',
        routeId: '1',
        operatorId: 'toei_subway',
        stops: [
          StopPoint(
            name: 'First',
            point: const LatLng(35.666, 139.758),
            odptId: 'odpt.Station:Toei.${entry.key}.First',
          ),
          StopPoint(
            name: 'Second',
            point: const LatLng(35.667, 139.759),
            odptId: 'odpt.Station:Toei.${entry.key}.Second',
          ),
        ],
      );
      await tester.pumpWidget(
        CupertinoApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: SegmentStopsPage(segment: segment),
        ),
      );
      await tester.pumpAndSettle();
      expect(
        tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines.single.color,
        entry.value,
      );
      final circles = tester.widgetList<Container>(find.byType(Container))
          .where((container) {
            final decoration = container.decoration;
            return decoration is BoxDecoration &&
                decoration.shape == BoxShape.circle &&
                decoration.color == entry.value;
          });
      expect(circles, hasLength(2));
      expect(
        tester.widgetList<ColoredBox>(find.byType(ColoredBox))
            .where((box) => box.color == entry.value),
        hasLength(2),
      );
      final icons = tester.widgetList<Icon>(find.byIcon(CupertinoIcons.tram_fill));
      expect(icons, hasLength(2));
      expect(icons.every((icon) => icon.color == entry.value), isTrue);
      expect(find.byIcon(CupertinoIcons.bus), findsNothing);
      await tester.tap(find.byKey(const ValueKey('route-map-expand')));
      await tester.pumpAndSettle();
      expect(
        tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines.single.color,
        entry.value,
      );
      expect(tester.takeException(), isNull);
    });
  }

}
