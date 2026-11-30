// Review-only reproduction. Run from the repository root:
// flutter test --no-pub api/benchmarks/osm_display_review_2026_11_30/replan_repro_test.dart
// Preserve output under .automation/osm-station-review-2026-11-30/.
// Test-only fixture imported by the active regression suite.
// ignore_for_file: invalid_use_of_visible_for_testing_member
import 'dart:convert';
import 'dart:io';
import 'package:flutter/cupertino.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/services.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:google_maps_flutter_platform_interface/google_maps_flutter_platform_interface.dart'
    as maps;
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/route_map_segment.dart';
import 'package:toeigo/services/display_walk_geometry_service.dart';
import 'package:toeigo/widgets/route_map_preview.dart';

class ReviewMaps extends maps.GoogleMapsFlutterPlatform {
  @override
  Widget buildViewWithConfiguration(
    int id,
    void Function(int) onCreated, {
    required maps.MapWidgetConfiguration widgetConfiguration,
    maps.MapConfiguration mapConfiguration = const maps.MapConfiguration(),
    maps.MapObjects mapObjects = const maps.MapObjects(),
  }) => const SizedBox();
}

void main() {
  testWidgets(
    'station selection and external map controls do not overlap on a narrow phone',
    (tester) async {
      tester.view.physicalSize = const Size(320, 640);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final oldMaps = maps.GoogleMapsFlutterPlatform.instance;
      final oldClient = ApiClient.httpClient;
      maps.GoogleMapsFlutterPlatform.instance = ReviewMaps();
      addTearDown(() {
        maps.GoogleMapsFlutterPlatform.instance = oldMaps;
        ApiClient.httpClient = oldClient;
      });
      configureApiBase(Uri.parse('http://127.0.0.1:8797'));
      ApiClient.httpClient = MockClient(
        (_) async => http.Response('{"status":"no_ground_match"}', 200),
      );
      const reviewFont = String.fromEnvironment('REVIEW_FONT');
      if (reviewFont.isNotEmpty) {
        await tester.runAsync(() async {
          final bytes = await File(reviewFont).readAsBytes();
          for (final family in [
            'CupertinoSystemText',
            'CupertinoSystemDisplay',
          ]) {
            await (FontLoader(
              family,
            )..addFont(Future.value(ByteData.sublistView(bytes)))).load();
          }
        });
      }
      const points = [LatLng(35.1, 139.1), LatLng(35.101, 139.101)];
      await tester.pumpWidget(
        CupertinoApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: CupertinoPageScaffold(
            child: Center(
              child: RouteMapPreview(
                points: points,
                routeGeometry: [RouteMapSegment(kind: 'walk', points: points)],
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final station = tester.getRect(
        find.byKey(const ValueKey('walk-station-entrances')),
      );
      final external = tester.getRect(
        find.byKey(const ValueKey('route-map-open-external')),
      );
      debugPrint(
        'station=$station external=$external overlap=${station.overlaps(external)}',
      );
      expect(station.overlaps(external), isFalse);
    },
  );

  testWidgets(
    'expanded selected station survives a route replan without build errors',
    (tester) async {
      final oldMaps = maps.GoogleMapsFlutterPlatform.instance;
      final oldClient = ApiClient.httpClient;
      maps.GoogleMapsFlutterPlatform.instance = ReviewMaps();
      addTearDown(() {
        maps.GoogleMapsFlutterPlatform.instance = oldMaps;
        ApiClient.httpClient = oldClient;
      });
      configureApiBase(Uri.parse('http://127.0.0.1:8798'));
      ApiClient.httpClient = MockClient((request) async {
        final q = request.url.queryParameters;
        return http.Response(
          jsonEncode({
            'status': 'available',
            'source': 'openstreetmap',
            'points': [
              [double.parse(q['start_lat']!), double.parse(q['start_lon']!)],
              [double.parse(q['end_lat']!), double.parse(q['end_lon']!)],
            ],
            'endpoint_access': [
              {'facility_id': q['start_facility_id']},
              {'facility_id': q['end_facility_id']},
            ],
          }),
          200,
        );
      });
      final geometry = ValueNotifier([
        RouteMapSegment(
          kind: 'walk',
          points: const [LatLng(35, 139), LatLng(35.001, 139.001)],
        ),
      ]);
      final selections = ValueNotifier<Map<int, DisplayWalkFacilitySelection>>({
        0: (startId: null, endId: 'osm-stop-area-group-99'),
      });
      addTearDown(geometry.dispose);
      addTearDown(selections.dispose);
      await tester.pumpWidget(
        CupertinoApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: CupertinoPageScaffold(
            child: ValueListenableBuilder<List<RouteMapSegment>>(
              valueListenable: geometry,
              builder: (context, value, _) => RouteMapPreview(
                points: value.first.points,
                routeGeometry: value,
                walkingFacilitySelections: selections,
                showOpenButton: false,
                openExternalOnTap: false,
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('route-map-expand')));
      await tester.pumpAndSettle();
      geometry.value = [
        RouteMapSegment(
          kind: 'walk',
          points: const [LatLng(35, 139), LatLng(35.002, 139.002)],
        ),
      ];
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(selections.value, isEmpty);
    },
  );
}
