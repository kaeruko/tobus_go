import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/services/display_walk_geometry_service.dart';

void main() {
  test(
    'generic OSM transport identities are accepted without nearest-name merging',
    () {
      for (final kind in ['node', 'way', 'relation']) {
        final row = <String, dynamic>{
          'id': 'osm-$kind-123',
          'name': 'Transport facility',
          'request_radius_m': 500,
          'entrance_points': [
            [35.0, 139.0],
          ],
        };
        expect(DisplayWalkFacility.fromJson(row).id, 'osm-$kind-123');
        row['id'] = 'nearest-station-123';
        expect(() => DisplayWalkFacility.fromJson(row), throwsFormatException);
      }
    },
  );

  test('partition ids are explicit and respect request length', () {
    final row = <String, dynamic>{
      'id': 'osm-station-partition-123-456-789',
      'name': 'Station A',
      'request_radius_m': 500,
      'entrance_points': [
        [35.0, 139.0],
      ],
    };
    expect(DisplayWalkFacility.fromJson(row).id, row['id']);
    for (final invalid in [
      'osm-station-partition-123',
      'osm-station-partition-123-0',
      'osm-station-partition-123-${List.filled(30, '999').join('-')}',
    ]) {
      row['id'] = invalid;
      expect(() => DisplayWalkFacility.fromJson(row), throwsFormatException);
    }
  });

  const a = LatLng(35, 139);
  const b = LatLng(35.001, 139.001);
  http.Response available() => http.Response(
    jsonEncode({
      'status': 'available',
      'source': 'openstreetmap',
      'points': [
        [35, 139],
        [35, 139.001],
        [35.001, 139.001],
      ],
    }),
    200,
  );

  setUp(() {
    configureApiBase(Uri.parse('http://127.0.0.1:8768'));
  });

  test(
    'transport exception and original stack survive getThrough and cache',
    () async {
      final error = TimeoutException('fixed diagnostic timeout');
      final stack = StackTrace.fromString('original walking transport stack');
      ApiClient.httpClient = MockClient(
        (request) => Future<http.Response>.error(error, stack),
      );
      final service = DisplayWalkGeometryService();
      final line = await service.getThrough([a, b]);
      expect(line.status, 'unavailable');
      expect(line.points, isNull);
      expect(line.error, same(error));
      expect(
        line.stackTrace.toString(),
        contains('original walking transport stack'),
      );
      expect(await service.get(a, b), same(line));
    },
  );

  test('HTTP error details survive unavailable conversion', () async {
    ApiClient.httpClient = MockClient(
      (request) async => http.Response(
        jsonEncode({
          'detail': {
            'code': 'walk_failed',
            'message': 'fixture',
            'diagnostic': {'request_id': 'fixture-id'},
          },
        }),
        500,
      ),
    );
    final line = await DisplayWalkGeometryService().get(a, b);
    expect(line.error, isA<ApiException>());
    final error = line.error! as ApiException;
    expect(error.statusCode, 500);
    expect(error.code, 'walk_failed');
    expect(error.diagnostic, {'request_id': 'fixture-id'});
    expect(line.stackTrace, isNotNull);
    expect(line.points, isNull);
  });

  test('same directed endpoints share inflight and cached results', () async {
    final pending = Completer<http.Response>();
    var requests = 0;
    ApiClient.httpClient = MockClient((request) {
      requests++;
      return pending.future;
    });
    final service = DisplayWalkGeometryService();
    final first = service.get(a, b);
    final second = service.get(a, b);
    await Future<void>.delayed(Duration.zero);
    expect(requests, 1);
    pending.complete(available());
    expect((await first).available, isTrue);
    expect((await second).points, hasLength(3));
    expect((await service.get(a, b)).available, isTrue);
    expect(requests, 1);
    await service.get(b, a);
    expect(requests, 2);
  });

  test(
    'explicit station identity is in request and cache, and must be acknowledged',
    () async {
      final requests = <Uri>[];
      const group = 'osm-stop-area-group-99';
      ApiClient.httpClient = MockClient((request) async {
        requests.add(request.url);
        final selected = request.url.queryParameters['end_facility_id'];
        if (selected == null) {
          return http.Response('{"status":"no_ground_match"}', 200);
        }
        return http.Response(
          jsonEncode({
            'status': 'available',
            'source': 'openstreetmap',
            'points': [
              [35, 139],
              [35.0008, 139.0008],
            ],
            'endpoint_access': [
              {'kind': 'ground_projection'},
              {'facility_id': selected},
            ],
          }),
          200,
        );
      });
      final service = DisplayWalkGeometryService();
      expect((await service.get(a, b)).status, 'no_ground_match');
      final selected = await service.get(a, b, endFacilityId: group);
      expect(selected.available, isTrue);
      expect(selected.points!.last, isNot(b));
      expect((await service.get(a, b)).status, 'no_ground_match');
      expect(requests, hasLength(2));
      expect(requests.last.queryParameters['end_facility_id'], group);
      // An older server ignoring the selection may return a valid ordinary line.
      // It must not be accepted as a verified station access result.
      ApiClient.httpClient = MockClient((_) async => available());
      expect(
        (await DisplayWalkGeometryService().get(
          a,
          b,
          endFacilityId: group,
        )).available,
        isFalse,
      );
    },
  );

  test('shared ground node is resolved without a drawable line', () async {
    const group = 'osm-stop-area-group-99';
    final body = {
      'status': 'same_ground_node',
      'source': 'openstreetmap',
      'points': [
        [35, 139],
      ],
      'endpoint_access': [
        {'kind': 'ground_projection'},
        {
          'kind': 'reviewed_facility_entrance',
          'facility_id': group,
          'osm_node_id': 1,
        },
      ],
    };
    ApiClient.httpClient = MockClient(
      (_) async => http.Response(jsonEncode(body), 200),
    );
    final service = DisplayWalkGeometryService();
    final line = await service.getThrough([a, b], endFacilityId: group);
    expect(line.resolved, isTrue);
    expect(line.available, isFalse);
    expect(line.status, 'same_ground_node');
    expect(line.points, [a]);
    final unselected = await service.get(a, b);
    expect(unselected.resolved, isFalse);
    final wrong = await service.get(a, b, endFacilityId: 'osm-way-99');
    expect(wrong.resolved, isFalse);
  });

  test(
    'multi-edge station selection applies only at the outer endpoints',
    () async {
      const via = LatLng(35.002, 139.003);
      final calls = <Map<String, String>>[];
      ApiClient.httpClient = MockClient((request) async {
        final q = request.url.queryParameters;
        calls.add(q);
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
      final result = await DisplayWalkGeometryService().getThrough(
        [a, via, b],
        startFacilityId: 'osm-stop-area-group-98',
        endFacilityId: 'osm-stop-area-group-99',
      );
      expect(result.points, [a, via, b]);
      expect(calls[0]['start_facility_id'], 'osm-stop-area-group-98');
      expect(calls[0].containsKey('end_facility_id'), isFalse);
      expect(calls[1].containsKey('start_facility_id'), isFalse);
      expect(calls[1]['end_facility_id'], 'osm-stop-area-group-99');
    },
  );

  test(
    'catalog suggestions require verified source and are not automatic selection',
    () async {
      ApiClient.httpClient = MockClient(
        (_) async => http.Response(
          jsonEncode({
            'schema': 'display_walk_facilities_catalog/v1',
            'source': 'openstreetmap',
            'groups': [
              {
                'id': 'osm-stop-area-group-99',
                'name': 'Test station',
                'entrance_points': [
                  [35, 139],
                ],
                'request_radius_m': 500,
              },
            ],
          }),
          200,
        ),
      );
      final catalog = await DisplayWalkGeometryService().getFacilities();
      expect(catalog.single.canSelectAt(a), isTrue);
      expect(catalog.single.canSelectAt(const LatLng(36, 140)), isFalse);
      ApiClient.httpClient = MockClient(
        (_) async => http.Response(
          '{"schema":"unknown","source":"google","groups":[]}',
          200,
        ),
      );
      await expectLater(
        DisplayWalkGeometryService().getFacilities(),
        throwsFormatException,
      );
    },
  );

  test(
    'HTTP failure is explicit and short-lived negative cache is shared',
    () async {
      var requests = 0;
      ApiClient.httpClient = MockClient((_) async {
        requests++;
        return http.Response('unavailable', 503);
      });
      final service = DisplayWalkGeometryService();
      final result = await service.get(a, b);
      expect(result.available, isFalse);
      expect(result.points, isNull);
      expect((await service.get(a, b)).status, 'unavailable');
      expect(requests, 1);
    },
  );

  test(
    'missing path and malformed geometry never supply a straight fallback',
    () async {
      for (final body in [
        {'status': 'no_walkable_connection'},
        {
          'status': 'available',
          'source': 'unknown',
          'points': [
            [35, 139],
            [35.001, 139.001],
          ],
        },
        {
          'status': 'available',
          'source': 'openstreetmap',
          'points': [
            [0, 0],
          ],
        },
      ]) {
        ApiClient.httpClient = MockClient(
          (_) async => http.Response(jsonEncode(body), 200),
        );
        final result = await DisplayWalkGeometryService().get(a, b);
        expect(result.available, isFalse);
        expect(result.points, isNull);
      }
    },
  );

  testWidgets('a walking response after five seconds is still accepted', (
    tester,
  ) async {
    final pending = Completer<http.Response>();
    ApiClient.httpClient = MockClient((_) => pending.future);
    DisplayWalkLine? result;
    final request = DisplayWalkGeometryService().get(a, b).then((line) {
      result = line;
    });
    await tester.pump();
    await tester.pump(const Duration(seconds: 5));
    expect(result, isNull);

    pending.complete(available());
    await tester.pump();
    await request;
    expect(result?.available, isTrue);
    expect(result?.points, hasLength(3));
  });

  testWidgets('a stalled walking request times out at ten seconds', (
    tester,
  ) async {
    final pending = Completer<http.Response>();
    ApiClient.httpClient = MockClient((_) => pending.future);
    DisplayWalkLine? result;
    final request = DisplayWalkGeometryService().get(a, b).then((line) {
      result = line;
    });
    await tester.pump();
    await tester.pump(const Duration(seconds: 9));
    expect(result, isNull);

    await tester.pump(const Duration(seconds: 1));
    expect(result?.status, 'unavailable');
    expect(result?.points, isNull);
    await request;

    // A late reply must not replace the already completed result.
    pending.complete(available());
    await tester.pump();
    expect(result?.status, 'unavailable');
  });

  test(
    'connected walk edges retain every confirmed intermediate vertex',
    () async {
      const via = LatLng(35.002, 139.003);
      final requests = <List<double>>[];
      ApiClient.httpClient = MockClient((request) async {
        final q = request.url.queryParameters;
        final start = [
          double.parse(q['start_lat']!),
          double.parse(q['start_lon']!),
        ];
        final end = [double.parse(q['end_lat']!), double.parse(q['end_lon']!)];
        requests.add([...start, ...end]);
        return http.Response(
          jsonEncode({
            'status': 'available',
            'source': 'openstreetmap',
            'points': [start, end],
          }),
          200,
        );
      });
      final service = DisplayWalkGeometryService();
      final line = await service.getThrough([a, via, b]);
      expect(line.points, [a, via, b]);
      expect(requests, [
        [35, 139, 35.002, 139.003],
        [35.002, 139.003, 35.001, 139.001],
      ]);
      await service.getThrough([a, via, b]);
      expect(requests, hasLength(2));
    },
  );

  test(
    'failed or mismatched middle leg cannot be bypassed or joined by a straight line',
    () async {
      const via = LatLng(35.002, 139.003);
      for (final failure in [true, false]) {
        ApiClient.httpClient = MockClient((request) async {
          final q = request.url.queryParameters;
          final start = [
            double.parse(q['start_lat']!),
            double.parse(q['start_lon']!),
          ];
          final end = [
            double.parse(q['end_lat']!),
            double.parse(q['end_lon']!),
          ];
          if (start[0] == via.latitude) {
            if (failure) {
              return http.Response('{"status":"no_walkable_connection"}', 200);
            }
            start[0] += 0.00001;
          }
          return http.Response(
            jsonEncode({
              'status': 'available',
              'source': 'openstreetmap',
              'points': [start, end],
            }),
            200,
          );
        });
        final line = await DisplayWalkGeometryService().getThrough([a, via, b]);
        expect(line.available, isFalse);
        expect(line.points, isNull);
      }
    },
  );
}
