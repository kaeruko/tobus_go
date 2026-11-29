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

  test('timeout completes without waiting for a stalled server', () async {
    ApiClient.httpClient = MockClient((_) => Completer<http.Response>().future);
    expect(
      (await DisplayWalkGeometryService().get(a, b)).status,
      'unavailable',
    );
  }, timeout: const Timeout(Duration(seconds: 6)));
}
