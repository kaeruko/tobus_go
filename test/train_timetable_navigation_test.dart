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

class _MapStub extends maps.GoogleMapsFlutterPlatform {
  @override
  Widget buildViewWithConfiguration(
    int creationId,
    void Function(int) onPlatformViewCreated, {
    required maps.MapWidgetConfiguration widgetConfiguration,
    maps.MapConfiguration mapConfiguration = const maps.MapConfiguration(),
    maps.MapObjects mapObjects = const maps.MapObjects(),
  }) => const SizedBox();
}

const _origin = 'odpt.Station:TokyoMetro.Ginza.Shibuya';
const _middle = 'odpt.Station:TokyoMetro.Ginza.Omotesando';
const _destination = 'odpt.Station:TokyoMetro.Ginza.Asakusa';

StepSeg _railSegment() => StepSeg(
  stepId: 'rail-timetable-fixture',
  kind: 'rail',
  title: '銀座線',
  routeId: 'tokyo_metro:1',
  tripId: 'tokyo_metro:run-1',
  operatorId: 'tokyo_metro',
  fromName: '渋谷',
  toName: '浅草',
  departureTime: '23:59',
  arrivalTime: '24:12',
  minutes: 13,
  stops: [
    StopPoint(
      name: '渋谷',
      nameEn: 'Shibuya',
      point: const LatLng(35.658, 139.702),
      isOrigin: true,
      stopId: 'tokyo_metro:101',
      odptId: _origin,
    ),
    StopPoint(
      name: '表参道',
      nameEn: 'Omote-sando',
      point: const LatLng(35.665, 139.713),
      stopId: 'tokyo_metro:102',
      odptId: _middle,
    ),
    StopPoint(
      name: '浅草',
      nameEn: 'Asakusa',
      point: const LatLng(35.711, 139.798),
      isDestination: true,
      stopId: 'tokyo_metro:103',
      odptId: _destination,
    ),
  ],
);

Widget _app() => CupertinoApp(
  locale: const Locale('ja'),
  localizationsDelegates: AppLocalizations.localizationsDelegates,
  supportedLocales: AppLocalizations.supportedLocales,
  home: SegmentStopsPage(
    segment: _railSegment(),
    referenceTime: DateTime(2026, 11, 29, 23, 50),
  ),
);

void main() {
  setUp(() {
    final old = maps.GoogleMapsFlutterPlatform.instance;
    maps.GoogleMapsFlutterPlatform.instance = _MapStub();
    addTearDown(() => maps.GoogleMapsFlutterPlatform.instance = old);
  });

  testWidgets('rail clock only on stations before the alighting station', (
    tester,
  ) async {
    await tester.pumpWidget(_app());
    expect(find.byKey(const ValueKey('train-timetable-tokyo_metro:101')),
        findsOneWidget);
    expect(find.byKey(const ValueKey('train-timetable-tokyo_metro:102')),
        findsOneWidget);
    expect(find.byKey(const ValueKey('train-timetable-tokyo_metro:103')),
        findsNothing);
    expect(find.byKey(const ValueKey('stop-timetable-tokyo_metro:101')),
        findsNothing);
  });

  testWidgets('rail station timetable keeps destination and exact service date', (
    tester,
  ) async {
    final previous = ApiClient.httpClient;
    configureApiBase(Uri.parse('https://api.example.test'));
    final requests = <Uri>[];
    ApiClient.httpClient = MockClient((request) async {
      expect(request.url.path, '/train/timetable');
      requests.add(request.url);
      final params = request.url.queryParameters;
      expect(params['destination_id'], _destination);
      expect(params['route_id'], 'tokyo_metro:1');
      expect(params['operator_id'], 'tokyo_metro');
      final day = params['date']!;
      expect(day, isIn(['2026-11-29', '2026-11-30']));
      return http.Response(
        jsonEncode({
          'station_id': params['station_id'],
          'destination_id': _destination,
          'route_id': 'tokyo_metro:1',
          'operator_id': 'tokyo_metro',
          'date': day,
          'day_type': day == '2026-11-29' ? 'holiday' : 'weekday',
          'times': day == '2026-11-29'
              ? ['23:59', '24:05']
              : ['12:02'],
        }),
        200,
        headers: const {'content-type': 'application/json; charset=utf-8'},
      );
    });
    addTearDown(() => ApiClient.httpClient = previous);

    await tester.pumpWidget(_app());
    await tester.tap(
      find.byKey(const ValueKey('train-timetable-tokyo_metro:101')),
    );
    await tester.pumpAndSettle();
    expect(find.text('渋谷 → 浅草'), findsOneWidget);
    expect(find.text('2026-11-29'), findsOneWidget);
    expect(find.text('日・祝'), findsOneWidget);
    expect(find.text('23'), findsOneWidget);
    expect(find.text('24'), findsOneWidget);
    expect(requests.single.queryParameters['station_id'], _origin);

    await tester.tap(
      find.byKey(const ValueKey('train-timetable-next-date')),
    );
    await tester.pumpAndSettle();
    expect(find.text('2026-11-30'), findsOneWidget);
    expect(find.text('平日'), findsOneWidget);
    expect(requests, hasLength(2));

    await tester.tap(find.byIcon(CupertinoIcons.xmark_circle_fill));
    await tester.pumpAndSettle();
    await tester.tap(
      find.byKey(const ValueKey('train-timetable-tokyo_metro:102')),
    );
    await tester.pumpAndSettle();
    expect(find.text('表参道 → 浅草'), findsOneWidget);
    expect(requests, hasLength(3));
    expect(requests.last.queryParameters['station_id'], _middle);
    expect(requests.last.queryParameters['destination_id'], _destination);
  });

  testWidgets('train API errors never render as an empty timetable', (
    tester,
  ) async {
    final previous = ApiClient.httpClient;
    configureApiBase(Uri.parse('https://api.example.test'));
    ApiClient.httpClient = MockClient((request) async => http.Response(
      jsonEncode({
        'detail': {
          'code': 'train_timetable_source_missing',
          'message': 'Official source unavailable',
        },
      }),
      503,
      headers: const {'content-type': 'application/json; charset=utf-8'},
    ));
    addTearDown(() => ApiClient.httpClient = previous);
    await tester.pumpWidget(_app());
    await tester.tap(
      find.byKey(const ValueKey('train-timetable-tokyo_metro:101')),
    );
    await tester.pumpAndSettle();
    expect(find.textContaining('train_timetable_source_missing'), findsOneWidget);
    expect(find.text('このあと発車する便はありません'), findsNothing);
  });

  test('rail station official IDs survive route model JSON round trip', () {
    final result = StepSeg.fromJson(_railSegment().toJson());
    expect(result.stops[0].odptId, _origin);
    expect(result.stops[1].odptId, _middle);
    expect(result.stops[2].odptId, _destination);
  });
}
