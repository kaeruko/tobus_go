import 'dart:convert';

import 'package:flutter/cupertino.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:google_maps_flutter_platform_interface/google_maps_flutter_platform_interface.dart'
    as maps;
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/route_models.dart';
import 'package:toeigo/pages/segment_stops_page.dart';

class _MapsForRailTimetable extends maps.GoogleMapsFlutterPlatform {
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
  const first = 'odpt.Station:TokyoMetro.Ginza.Shibuya';
  const middle = 'odpt.Station:TokyoMetro.Ginza.Omotesando';
  const last = 'odpt.Station:TokyoMetro.Ginza.Asakusa';

  testWidgets('rail guide opens only trips to the selected alighting station', (
    tester,
  ) async {
    final previousMaps = maps.GoogleMapsFlutterPlatform.instance;
    maps.GoogleMapsFlutterPlatform.instance = _MapsForRailTimetable();
    addTearDown(() => maps.GoogleMapsFlutterPlatform.instance = previousMaps);
    final previousClient = ApiClient.httpClient;
    configureApiBase(Uri.parse('https://api.example.test'));
    final requests = <Uri>[];
    ApiClient.httpClient = MockClient((request) async {
      expect(request.url.path, '/train/timetable');
      requests.add(request.url);
      expect(request.url.queryParameters['station_id'], first);
      expect(request.url.queryParameters['destination_id'], last);
      expect(request.url.queryParameters['route_id'], 'tokyo_metro:1');
      expect(request.url.queryParameters['operator_id'], 'tokyo_metro');
      expect(request.url.queryParameters['date'], '2026-11-29');
      return http.Response(
        jsonEncode({
          'station_id': first,
          'destination_id': last,
          'route_id': 'tokyo_metro:1',
          'operator_id': 'tokyo_metro',
          'date': '2026-11-29',
          'day_type': 'holiday',
          'times': ['10:00', '10:05', '11:02', '24:10'],
        }),
        200,
        headers: {'content-type': 'application/json; charset=utf-8'},
      );
    });
    addTearDown(() => ApiClient.httpClient = previousClient);

    final segment = StepSeg(
      stepId: 'rail-1',
      kind: 'rail',
      title: '銀座線',
      operatorId: 'tokyo_metro',
      routeId: 'tokyo_metro:1',
      departureTime: '10:00',
      arrivalTime: '10:30',
      stops: [
        StopPoint(
          name: '渋谷',
          point: const LatLng(35.658, 139.702),
          stopId: 'metro-a',
          odptId: first,
          isOrigin: true,
        ),
        StopPoint(
          name: '表参道',
          point: const LatLng(35.665, 139.713),
          stopId: 'metro-b',
          odptId: middle,
        ),
        StopPoint(
          name: '浅草',
          point: const LatLng(35.711, 139.798),
          stopId: 'metro-c',
          odptId: last,
          isDestination: true,
        ),
      ],
    );
    await tester.pumpWidget(
      CupertinoApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: SegmentStopsPage(
          segment: segment,
          referenceTime: DateTime(2026, 11, 29),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('train-timetable-metro-a')), findsOneWidget);
    expect(find.byKey(const ValueKey('train-timetable-metro-b')), findsOneWidget);
    expect(find.byKey(const ValueKey('train-timetable-metro-c')), findsNothing);
    await tester.tap(find.byKey(const ValueKey('train-timetable-metro-a')));
    await tester.pumpAndSettle();
    expect(find.text('渋谷 → 浅草'), findsOneWidget);
    expect(find.text('24'), findsOneWidget);
    expect(find.text('05'), findsOneWidget);
    expect(requests, hasLength(1));
  });

  test('official rail station identity survives save and reload', () {
    final stop = StopPoint.fromJson({
      'name': '本所吾妻橋',
      'id': 'A19',
      'odpt_id': 'odpt.Station:Toei.Asakusa.HonjoAzumabashi',
      'lat': 35.708,
      'lon': 139.804,
    });
    expect(stop.odptId, 'odpt.Station:Toei.Asakusa.HonjoAzumabashi');
    expect(
      StopPoint.fromJson(stop.toJson()).odptId,
      'odpt.Station:Toei.Asakusa.HonjoAzumabashi',
    );
  });
}
