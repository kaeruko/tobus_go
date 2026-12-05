import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/models/route_map_segment.dart';
import 'package:toeigo/models/route_models.dart';
import 'package:toeigo/providers/route_search_provider.dart';
import 'package:toeigo/services/display_walk_geometry_service.dart';
import 'package:toeigo/services/route_search_service.dart';
import 'package:toeigo/services/route_walk_display_controller.dart';

void main() {
  const start = LatLng(35.677192, 139.751773);
  const representative = LatLng(35.674949, 139.752703);
  const arrival = LatLng(35.6752869, 139.7521026);
  final arrivalJson = {
    'kind': 'provider_walk_arrival',
    'source': 'google_places',
    'place_id': 'court',
    'point': [arrival.latitude, arrival.longitude],
    'representative': [representative.latitude, representative.longitude],
    'unverified_connection': true,
  };
  late http.Client previous;
  setUp(() {
    previous = ApiClient.httpClient;
    configureApiBase(Uri.parse('https://arrival.example.test'));
  });
  tearDown(() => ApiClient.httpClient = previous);

  test(
    'selection identity is preserved, swapped, and cleared on coordinate edits',
    () {
      final notifier = RouteSearchNotifier(const ApiRouteSearchService());
      addTearDown(notifier.dispose);
      notifier.setFrom('35,139', placeId: 'origin');
      notifier.setTo('35.1,139.1', placeId: 'court');
      notifier.setPref('fewTransfers');
      expect(notifier.state.toPlaceId, 'court');
      notifier.swapEndpoints();
      expect(notifier.state.fromPlaceId, 'court');
      expect(notifier.state.toPlaceId, 'origin');
      notifier.setFrom('35.2,139.2');
      expect(notifier.state.fromPlaceId, isNull);
      expect(notifier.state.toPlaceId, 'origin');
    },
  );

  test(
    'Place identity changes no route request, ranking, time, distance or fare',
    () async {
      final candidateJson = {
        'id': 'fixture',
        'lines': <String>[],
        'rides': 0,
        'boards': 0,
        'transfers': 0,
        'total': 0,
        'total_time': 0,
        'steps': <Object>[],
        'points': <Object>[],
        'walking_distance_meters': 0,
        'walking_segment_count': 0,
      };
      final bodies = <Object>[];
      ApiClient.httpClient = MockClient((request) async {
        if (request.url.path.endsWith('/warmup')) {
          return http.Response('{}', 200);
        }
        expect(request.url.path, '/route');
        bodies.add(jsonDecode(request.body));
        return http.Response(
          jsonEncode({
            'candidates': [candidateJson],
            'meta': {'destination_reachable': true},
          }),
          200,
        );
      });
      RouteSearchRequest request(String? id) => RouteSearchRequest(
        origin: start,
        destination: representative,
        originName: 'stop',
        destinationName: 'court',
        destinationPlaceId: id,
        startTime: DateTime(2026, 12, 4, 11, 53),
      );
      const service = ApiRouteSearchService(cityKey: 'tokyo');
      final before = await service.search(request(null));
      final after = await service.search(request('court'));
      expect(bodies[0], bodies[1]);
      final saved = after.candidates.single.toJson();
      expect(saved.remove('destination_place_id'), 'court');
      expect(saved, before.candidates.single.toJson());
      expect(after.fareByCandidateId, before.fareByCandidateId);
      expect(
        Candidate.fromJson(after.candidates.single.toJson()).destinationPlaceId,
        'court',
      );
    },
  );

  testWidgets(
    'last walking response reaches controller without a building connector',
    (tester) async {
      var calls = 0;
      ApiClient.httpClient = MockClient((request) async {
        if (request.url.path.endsWith('/warmup')) {
          return http.Response('{}', 200);
        }
        calls++;
        expect(request.url.queryParameters['end_place_id'], 'court');
        expect(
          request.url.queryParameters['end_lat'],
          '${representative.latitude}',
        );
        return http.Response(
          jsonEncode({
            'status': 'available',
            'source': 'openstreetmap',
            'points': [
              [start.latitude, start.longitude],
              [arrival.latitude, arrival.longitude],
            ],
            'place_arrivals': [null, arrivalJson],
          }),
          200,
        );
      });
      final geometry = [
        RouteMapSegment(kind: 'walk', points: [start, representative]),
      ];
      final controller = RouteWalkDisplayController(
        geometry: geometry,
        destinationPlaceId: 'court',
        service: DisplayWalkGeometryService(),
      );
      addTearDown(controller.dispose);
      await tester.pumpAndSettle();
      final line = controller.lines[0]!;
      expect(line.available, isTrue);
      expect(line.points, [start, arrival]);
      expect(line.points, isNot(contains(representative)));
      expect(line.arrivals.last!.placeId, 'court');
      expect(geometry.single.points.last, representative);
      expect(calls, 1);
    },
  );

  test(
    'incorrect provenance and upstream failure never produce a line',
    () async {
      for (final response in [
        http.Response(
          jsonEncode({
            'status': 'available',
            'source': 'openstreetmap',
            'points': [
              [35, 139],
              [35.1, 139.1],
            ],
            'place_arrivals': [
              null,
              {...arrivalJson, 'place_id': 'different'},
            ],
          }),
          200,
        ),
        http.Response('{"status":"unavailable"}', 503),
        http.Response('{"status":"no_walk_arrival","points":[]}', 200),
      ]) {
        ApiClient.httpClient = MockClient((_) async => response);
        final line = await DisplayWalkGeometryService().get(
          start,
          representative,
          endPlaceId: 'court',
        );
        expect(line.available, isFalse);
        expect(line.points, isNull);
      }
    },
  );
}
