import 'dart:convert';

import 'package:flutter/cupertino.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/trip_models.dart';
import 'package:toeigo/pages/home_page.dart';
import 'package:toeigo/providers/active_trip_provider.dart';
import 'package:toeigo/providers/route_search_provider.dart';
import 'package:toeigo/services/route_search_service.dart';
import 'package:toeigo/widgets/route_card.dart';

class _NoActiveTrip extends StateNotifier<AsyncValue<Trip?>>
    implements ActiveTripNotifier {
  _NoActiveTrip() : super(const AsyncData(null));

  @override
  Future<void> refresh() async {}
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late http.Client originalClient;

  setUp(() {
    originalClient = ApiClient.httpClient;
    configureApiBase(Uri.parse('https://api.example.test'));
  });

  tearDown(() {
    ApiClient.httpClient = originalClient;
  });

  RouteSearchRequest request() => RouteSearchRequest(
    origin: const LatLng(35.69, 139.78),
    destination: const LatLng(35.71, 139.80),
    originName: '東日本橋',
    destinationName: '蔵前',
    startTime: DateTime(2026, 8, 15, 16, 0),
  );

  Map<String, dynamic> railCandidate({
    String? tripId,
    String? routeId,
    List<String> stopIds = const ['A15', 'A16', 'A17'],
  }) => {
    'id': 'Fastest',
    'lines': ['浅草線'],
    'lines_en': ['Asakusa Line'],
    'rides': 1,
    'walking_distance_meters': 0,
    'walking_segment_count': 0,
    'boards': 1,
    'transfers': 0,
    'total': 1,
    'total_time': 10,
    'steps': [
      {
        'step_id': 'rail-1',
        'kind': 'rail',
        'title': '浅草線',
        'title_en': 'Asakusa Line',
        'from_': '東日本橋',
        'from_en': 'Higashi-nihombashi',
        'to': '蔵前',
        'to_en': 'Kuramae',
        'minutes': 5,
        'meters': 0,
        'departure_time': '16:25',
        'arrival_time': '16:30',
        'boarding_minutes': 2,
        'route_id': routeId,
        'trip_id': tripId,
        'stops': [
          {
            'name': '東日本橋',
            'lat': 35.69,
            'lon': 139.78,
            'id': stopIds[0],
            'odpt_id': 'odpt.Station:Toei.Asakusa.HigashiNihombashi',
          },
          {
            'name': '浅草橋',
            'lat': 35.70,
            'lon': 139.79,
            'id': stopIds[1],
            'odpt_id': 'odpt.Station:Toei.Asakusa.Asakusabashi',
          },
          {
            'name': '蔵前',
            'lat': 35.71,
            'lon': 139.80,
            'id': stopIds[2],
            'odpt_id': 'odpt.Station:Toei.Asakusa.Kuramae',
          },
        ],
      },
    ],
    'points': [],
  };

  Map<String, dynamic> busCandidate({String? tripId, String? routeId}) => {
    'id': 'BusFastest',
    'lines': ['都01'],
    'rides': 1,
    'walking_distance_meters': 0,
    'walking_segment_count': 0,
    'boards': 1,
    'transfers': 0,
    'total': 1,
    'total_time': 10,
    'departure_date': '2026-08-15T16:00:00',
    'steps': [
      {
        'step_id': 'bus-1',
        'kind': 'bus',
        'title': '都01',
        'from_': '東日本橋',
        'to': '蔵前',
        'minutes': 10,
        'meters': 0,
        'departure_time': '16:00',
        'arrival_time': '16:10',
        'route_id': routeId,
        'trip_id': tripId,
        'stops': const [],
      },
    ],
    'points': const [],
  };

  Map<String, dynamic> meta() => {
    'destination_reachable': true,
    'destination_label': '目的地',
    'walk_limit_m': 1000,
  };

  for (final (locale, width, textScale) in [
    (const Locale('ko'), 409.4, 1.0),
    for (final locale in AppLocalizations.supportedLocales)
      (locale, 320.0, 2.0),
  ]) {
    testWidgets(
      'shows partial rail results in $locale at $width and ${textScale}x',
      (tester) async {
        await tester.binding.setSurfaceSize(Size(width, 800));
        addTearDown(() => tester.binding.setSurfaceSize(null));
        ApiClient.resetWarmUpForTesting();
        addTearDown(ApiClient.resetWarmUpForTesting);
        final paths = <String>[];
        ApiClient.httpClient = MockClient((request) async {
          if (request.method == 'POST') paths.add(request.url.path);
          final body = switch (request.url.path) {
            '/warmup' => {'status': 'ready', 'city': 'tokyo'},
            '/route' => {
              'candidates': [railCandidate()],
              'meta': {
                ...meta(),
                'destination_reachable': false,
                'fallback_node_name': '蔵前',
                'fallback_node_name_en': 'Kuramae',
                'fallback_distance_m': 800,
              },
            },
            '/train/resolve-route-identities' => {
              'candidates': [railCandidate(tripId: '121603T0', routeId: '1')],
              'rejections': [],
            },
            final path => throw StateError('Unexpected request: $path'),
          };
          return http.Response.bytes(utf8.encode(jsonEncode(body)), 200);
        });
        final container = ProviderContainer(
          overrides: [
            activeTripProvider.overrideWith((ref) => _NoActiveTrip()),
          ],
        );
        addTearDown(container.dispose);
        final notifier = container.read(routeSearchProvider.notifier);
        notifier.setFrom('35.69,139.78', name: 'Higashi-nihombashi');
        notifier.setTo('35.71,139.80', name: 'Destination');
        notifier.setStartTime(DateTime(2026, 8, 15, 16));
        await tester.pumpWidget(
          UncontrolledProviderScope(
            container: container,
            child: CupertinoApp(
              locale: locale,
              localizationsDelegates: AppLocalizations.localizationsDelegates,
              supportedLocales: AppLocalizations.supportedLocales,
              builder: (context, child) => MediaQuery(
                data: MediaQuery.of(
                  context,
                ).copyWith(textScaler: TextScaler.linear(textScale)),
                child: child!,
              ),
              home: const RouteSearchPage(title: 'Toei Go'),
            ),
          ),
        );
        final submit = find.byKey(const Key('route-search-submit'));
        await tester.ensureVisible(submit);
        await tester.tap(submit);
        await tester.pumpAndSettle();

        expect(paths, ['/route', '/train/resolve-route-identities']);
        final l10n = lookupAppLocalizations(locale);
        final title = find.text(l10n.fallbackTitle);
        final scrollable = find.byWidgetPredicate(
          (widget) =>
              widget is Scrollable &&
              widget.axisDirection == AxisDirection.down,
        );
        await tester.scrollUntilVisible(title, 240, scrollable: scrollable);
        expect(tester.getRect(title).right, lessThan(width - 16));
        expect(tester.widget<Text>(title).maxLines, isNull);
        final card = find.byType(RouteCard);
        await tester.scrollUntilVisible(card, 240, scrollable: scrollable);
        expect(
          tester.widget<RouteCard>(card).candidate.steps.single.tripId,
          '121603T0',
        );
        expect(tester.takeException(), isNull);
      },
    );
  }

  test(
    'rail candidates are resolved to exact trip_id before route parsing',
    () async {
      final calls = <String>[];
      ApiClient.httpClient = MockClient((request) async {
        calls.add(request.url.path);
        if (request.url.path == '/route') {
          return http.Response(
            jsonEncode({
              'candidates': [railCandidate()],
              'meta': meta(),
            }),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }
        if (request.url.path == '/train/resolve-route-identities') {
          final body = jsonDecode(request.body) as Map<String, dynamic>;
          expect(body['target_date_str'], '2026-08-15');
          return http.Response(
            jsonEncode({
              'candidates': [
                railCandidate(
                  tripId: '121603T0',
                  routeId: '1',
                  stopIds: const ['115', '116', '117'],
                ),
              ],
              'rejections': [],
            }),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }
        return http.Response('not found', 404);
      });

      final result = await const ApiRouteSearchService().search(request());

      expect(calls, ['/route', '/train/resolve-route-identities']);
      expect(result.candidates, hasLength(1));
      expect(result.candidates.single.steps.single.tripId, '121603T0');
      expect(result.candidates.single.steps.single.routeId, '1');
      expect(result.candidates.single.steps.single.boardingMinutes, 2);
      expect(result.candidates.single.transportScope, {
        'toei_bus',
        'toei_subway',
      });
      expect(result.candidates.single.acceptExperimentalTransferModel, isFalse);
      expect(
        result.candidates.single.steps.single.stops.map((stop) => stop.stopId),
        ['115', '116', '117'],
      );
      expect(result.fareByCandidateId, isEmpty);
    },
  );

  test('resolved rail identity without boarding time fails fast', () async {
    ApiClient.httpClient = MockClient((request) async {
      if (request.url.path == '/route') {
        return http.Response(
          jsonEncode({
            'candidates': [railCandidate()],
            'meta': meta(),
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/train/resolve-route-identities') {
        final resolved = railCandidate(tripId: '121603T0', routeId: '1');
        final step = (resolved['steps'] as List).single as Map<String, dynamic>;
        step.remove('boarding_minutes');
        return http.Response(
          jsonEncode({
            'candidates': [resolved],
            'rejections': [],
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      return http.Response('not found', 404);
    });

    await expectLater(
      const ApiRouteSearchService().search(request()),
      throwsA(
        isA<FormatException>().having(
          (error) => error.message,
          'message',
          contains('boarding_minutes'),
        ),
      ),
    );
  });

  test(
    'bus candidate with exact identity is accepted without resolver',
    () async {
      final calls = <String>[];
      ApiClient.httpClient = MockClient((request) async {
        calls.add(request.url.path);
        if (request.url.path == '/route') {
          return http.Response(
            jsonEncode({
              'candidates': [
                busCandidate(tripId: '08501-1-09-170-1600', routeId: '006'),
              ],
              'meta': meta(),
            }),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }
        return http.Response('not found', 404);
      });

      final result = await const ApiRouteSearchService().search(request());

      expect(calls, ['/route']);
      expect(result.candidates, hasLength(1));
      expect(
        result.candidates.single.steps.single.tripId,
        '08501-1-09-170-1600',
      );
      expect(result.candidates.single.steps.single.routeId, '006');
    },
  );

  for (final missingField in ['trip_id', 'route_id']) {
    test('bus candidate missing $missingField fails fast', () async {
      ApiClient.httpClient = MockClient((request) async {
        if (request.url.path == '/route') {
          return http.Response(
            jsonEncode({
              'candidates': [
                busCandidate(
                  tripId: missingField == 'trip_id'
                      ? null
                      : '08501-1-09-170-1600',
                  routeId: missingField == 'route_id' ? null : '006',
                ),
              ],
              'meta': meta(),
            }),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }
        return http.Response('not found', 404);
      });

      await expectLater(
        const ApiRouteSearchService().search(request()),
        throwsA(
          isA<FormatException>().having(
            (error) => error.message,
            'message',
            contains(missingField),
          ),
        ),
      );
    });
  }

  test('all rejected rail identities fail instead of falling back', () async {
    final calls = <String>[];
    ApiClient.httpClient = MockClient((request) async {
      calls.add(request.url.path);
      if (request.url.path == '/route') {
        return http.Response(
          jsonEncode({
            'candidates': [railCandidate()],
            'meta': meta(),
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      if (request.url.path == '/train/resolve-route-identities') {
        return http.Response(
          jsonEncode({
            'candidates': [],
            'rejections': [
              {
                'candidate_id': 'Fastest',
                'code': 'rail_static_trip_ambiguous',
                'message': 'multiple exact static trips',
              },
            ],
          }),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }
      return http.Response('not found', 404);
    });

    await expectLater(
      const ApiRouteSearchService().search(request()),
      throwsA(
        isA<StateError>().having(
          (error) => error.message,
          'message',
          contains('rail_static_trip_ambiguous'),
        ),
      ),
    );
    expect(calls, ['/route', '/train/resolve-route-identities']);
  });
}
