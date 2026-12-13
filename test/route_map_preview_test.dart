import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:google_maps_flutter_platform_interface/google_maps_flutter_platform_interface.dart'
    as maps;
import 'package:url_launcher_platform_interface/link.dart' as launcher_link;
import 'package:url_launcher_platform_interface/url_launcher_platform_interface.dart'
    as launcher;
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/route_map_segment.dart';
import 'package:toeigo/logic/trip_navigator.dart';
import 'package:toeigo/widgets/active_trip_navigation_view.dart';
import 'package:toeigo/widgets/route_map_preview.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';

class TestMaps extends maps.GoogleMapsFlutterPlatform {
  @override
  Widget buildViewWithConfiguration(
    int creationId,
    void Function(int) onPlatformViewCreated, {
    required maps.MapWidgetConfiguration widgetConfiguration,
    maps.MapConfiguration mapConfiguration = const maps.MapConfiguration(),
    maps.MapObjects mapObjects = const maps.MapObjects(),
  }) => const SizedBox();
}

class TestLauncher extends launcher.UrlLauncherPlatform {
  @override
  launcher_link.LinkDelegate? get linkDelegate => null;

  final urls = <Uri>[];
  final modes = <launcher.PreferredLaunchMode>[];
  bool result = true;
  Object? error;

  @override
  Future<bool> launchUrl(String url, launcher.LaunchOptions options) async {
    urls.add(Uri.parse(url));
    modes.add(options.mode);
    if (error != null) throw error!;
    return result;
  }
}

void main() {
  late TestLauncher urlLauncher;
  setUp(() {
    final oldMaps = maps.GoogleMapsFlutterPlatform.instance;
    final oldLauncher = launcher.UrlLauncherPlatform.instance;
    maps.GoogleMapsFlutterPlatform.instance = TestMaps();
    urlLauncher = TestLauncher();
    launcher.UrlLauncherPlatform.instance = urlLauncher;
    addTearDown(() {
      maps.GoogleMapsFlutterPlatform.instance = oldMaps;
      launcher.UrlLauncherPlatform.instance = oldLauncher;
    });
  });

  testWidgets('walking map has no status banner while loading or after success', (
    tester,
  ) async {
    final previous = ApiClient.httpClient;
    addTearDown(() => ApiClient.httpClient = previous);
    configureApiBase(Uri.parse('https://map-no-banner.example.test'));
    const a = LatLng(35.071, 139.071);
    const b = LatLng(35.072, 139.072);
    final pending = Completer<http.Response>();
    var requests = 0;
    ApiClient.httpClient = MockClient((_) {
      requests++;
      return pending.future;
    });
    await tester.pumpWidget(CupertinoApp(
      locale: const Locale('ja'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: CupertinoPageScaffold(child: RouteMapPreview(
        points: const [a, b],
        routeGeometry: [RouteMapSegment(kind: 'walk', points: const [a, b])],
      )),
    ));
    await tester.pump();
    expect(requests, 1);
    void expectNoBanner() {
      expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
      expect(find.text('徒歩経路を取得中…'), findsNothing);
      expect(find.textContaining('徒歩経路の参考表示'), findsNothing);
    }
    expectNoBanner();
    expect(tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines, isEmpty);
    await tester.tap(find.byKey(const ValueKey('route-map-expand')));
    await tester.pumpAndSettle();
    expectNoBanner();
    pending.complete(http.Response(jsonEncode({
      'status': 'available',
      'source': 'openstreetmap',
      'points': [[a.latitude, a.longitude], [b.latitude, b.longitude]],
    }), 200));
    await tester.pumpAndSettle();
    expectNoBanner();
    expect(tester.widget<GoogleMap>(find.byType(GoogleMap).last).polylines.single.points, [a, b]);
    await tester.tap(find.byKey(const ValueKey('expanded-route-map-back')));
    await tester.pumpAndSettle();
    expectNoBanner();
    expect(tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines.single.points, [a, b]);
    expect(requests, 1);
    expect(tester.takeException(), isNull);
  });

  testWidgets('outdoor arrival keeps the dotted line and marker without a map overlay', (tester) async {
    final previous = ApiClient.httpClient;
    addTearDown(() => ApiClient.httpClient = previous);
    configureApiBase(Uri.parse('https://map-arrival.example.test'));
    const start = LatLng(35, 139);
    const representative = LatLng(35.001, 139.001);
    const arrival = LatLng(35.0008, 139.0008);
    ApiClient.httpClient = MockClient((request) async => http.Response(jsonEncode({
      'status': 'available', 'source': 'openstreetmap',
      'points': [[35,139],[35.0008,139.0008]],
      'place_arrivals': [null, {
        'kind': 'provider_walk_arrival', 'source': 'google_places', 'place_id': 'court',
        'point': [35.0008,139.0008], 'representative': [35.001,139.001],
        'unverified_connection': true,
      }],
    }), 200));
    await tester.pumpWidget(CupertinoApp(
      locale: const Locale('ja'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: CupertinoPageScaffold(child: RouteMapPreview(
        points: const [start,representative], destinationPlaceId: 'court',
        routeGeometry: [RouteMapSegment(kind: 'walk', points: const [start,representative])],
      )),
    ));
    await tester.pumpAndSettle();
    void verifyMap() {
      final map = tester.widget<GoogleMap>(find.byType(GoogleMap).last);
      expect(map.polylines.single.points.last, arrival);
      expect(map.polylines.single.points, isNot(contains(representative)));
      expect(map.polylines.single.patterns, isNotEmpty);
      expect(map.markers.singleWhere((m) => m.markerId.value == 'end').position, representative);
      final marker = map.markers.singleWhere((m) => m.markerId.value == 'walk-arrival-0-1');
      expect(marker.position, arrival);
      expect(marker.infoWindow.title, contains('屋外到達点'));
      expect(marker.infoWindow.title, contains('Google Maps'));
      expect(marker.infoWindow.title, contains('入口までの接続は未確認'));
      expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
      expect(find.text('© OpenStreetMap contributors'), findsWidgets);
      expect(map.markers.any((m) => m.markerId.value.startsWith('walk-facility')), isFalse);
    }
    verifyMap();
    await tester.tap(find.byKey(const ValueKey('route-map-expand')));
    await tester.pumpAndSettle();
    verifyMap();
  });

  testWidgets(
    'station selection is explicit, survives expansion, and can be cleared',
    (tester) async {
      tester.view.physicalSize = const Size(390, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      const screenshotPath = String.fromEnvironment('OSM_FACILITY_SCREENSHOTS');
      const reviewFont = String.fromEnvironment('OSM_FACILITY_REVIEW_FONT');
      if (reviewFont.isNotEmpty) {
        await tester.runAsync(() async {
          final bytes = await File(reviewFont).readAsBytes();
          for (final family in [
            'CupertinoSystemText',
            'CupertinoSystemDisplay',
          ]) {
            final loader = FontLoader(family)
              ..addFont(Future.value(ByteData.sublistView(bytes)));
            await loader.load();
          }
        });
      }
      Future<void> capture(String name) async {
        if (screenshotPath.isEmpty) return;
        await tester.runAsync(() async {
          final boundary = tester.renderObject<RenderRepaintBoundary>(
            find.byKey(const ValueKey('facility-screen')),
          );
          final image = await boundary.toImage(pixelRatio: 1);
          final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
          await Directory(screenshotPath).create(recursive: true);
          await File(
            '$screenshotPath/$name.png',
          ).writeAsBytes(bytes!.buffer.asUint8List());
          image.dispose();
        });
      }

      final previousClient = ApiClient.httpClient;
      addTearDown(() {
        ApiClient.httpClient = previousClient;
      });
      configureApiBase(Uri.parse('http://127.0.0.1:8779'));
      const start = LatLng(35.001, 139.001), end = LatLng(35.002, 139.0005);
      const entrance = LatLng(35.0009, 139.0008);
      final requests = <Uri>[];
      ApiClient.httpClient = MockClient((request) async {
        requests.add(request.url);
        if (request.url.path.endsWith('walk-facilities')) {
          return http.Response(
            jsonEncode({
              'schema': 'display_walk_facilities_catalog/v1',
              'source': 'openstreetmap',
              'groups': [
                {
                  'id': 'osm-stop-area-group-99',
                  'name': 'テスト駅',
                  'request_radius_m': 500,
                  'entrance_points': [
                    [entrance.latitude, entrance.longitude],
                  ],
                },
              ],
            }),
            200,
            headers: {'content-type': 'application/json; charset=utf-8'},
          );
        }
        final group = request.url.queryParameters['end_facility_id'];
        if (group == null) {
          return http.Response('{"status":"no_ground_match"}', 200);
        }
        return http.Response(
          jsonEncode({
            'status': 'available',
            'source': 'openstreetmap',
            'points': [
              [start.latitude, start.longitude],
              [entrance.latitude, entrance.longitude],
            ],
            'endpoint_access': [
              {'kind': 'ground_projection'},
              {'facility_id': group},
            ],
          }),
          200,
        );
      });
      final segment = RouteMapSegment(kind: 'walk', points: const [start, end]);
      final original = jsonEncode(segment.toJson());
      await tester.pumpWidget(
        RepaintBoundary(
          key: const ValueKey('facility-screen'),
          child: CupertinoApp(
            locale: const Locale('ja'),
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            supportedLocales: AppLocalizations.supportedLocales,
            home: CupertinoPageScaffold(
              child: Center(
                child: RouteMapPreview(
                  points: const [start, end],
                  routeGeometry: [segment],
                  showOpenButton: false,
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(requests.any((r) => r.path.endsWith('walk-facilities')), isFalse);
      expect(
        tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines,
        isEmpty,
      );
      await tester.tap(find.byKey(const ValueKey('walk-station-entrances')));
      await tester.pumpAndSettle();
      await capture('choose-walk-endpoint');
      await tester.tap(find.text('徒歩1：到着側'));
      await tester.pumpAndSettle();
      await capture('choose-station');
      await tester.tap(find.text('テスト駅'));
      await tester.pumpAndSettle();
      expect(
        tester
            .widget<GoogleMap>(find.byType(GoogleMap))
            .markers
            .singleWhere((m) => m.markerId.value == 'walk-facility-0-end')
            .position,
        entrance,
      );
      expect(
        requests.last.queryParameters['end_facility_id'],
        'osm-stop-area-group-99',
      );
      expect(
        tester
            .widget<GoogleMap>(find.byType(GoogleMap))
            .polylines
            .single
            .points
            .last,
        entrance,
      );
      await tester.tap(find.byKey(const ValueKey('route-map-expand')));
      await tester.pumpAndSettle();
      expect(
        tester
            .widget<GoogleMap>(find.byType(GoogleMap))
            .polylines
            .single
            .points
            .last,
        entrance,
      );
      await tester.tap(find.byKey(const ValueKey('expanded-route-map-back')));
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('walk-station-entrances')));
      await tester.pumpAndSettle();
      await tester.tap(find.text('徒歩1：到着側'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('駅の指定を解除'));
      await tester.pumpAndSettle();
      expect(
        tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines,
        isEmpty,
      );
      expect(jsonEncode(segment.toJson()), original);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('automatic station identity requests a facility without manual UI', (tester) async {
    final previous = ApiClient.httpClient;
    addTearDown(() { ApiClient.httpClient = previous; });
    configureApiBase(Uri.parse('http://127.0.0.1:8795'));
    const a = LatLng(35.01, 139), b = LatLng(35.011, 139);
    final requests = <Uri>[];
    ApiClient.httpClient = MockClient((request) async {
      requests.add(request.url);
      return http.Response(jsonEncode({
        'status': 'available', 'source': 'openstreetmap',
        'points': [[a.latitude, a.longitude], [b.latitude, b.longitude]],
        'endpoint_access': [{'kind': 'ground_projection'}, {'facility_id': 'osm-relation-99'}],
      }), 200);
    });
    final segment = RouteMapSegment.fromJson({
      'kind': 'walk', 'points': [[a.latitude, a.longitude], [b.latitude, b.longitude]],
      'end_station_id': 'odpt.Station:Toei.Mita.Otemachi',
      'end_facility_id': 'osm-relation-99',
    });
    await tester.pumpWidget(CupertinoApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: CupertinoPageScaffold(child: RouteMapPreview(
        points: const [a, b], routeGeometry: [segment],
      )),
    ));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('walk-station-entrances')), findsNothing);
    expect(requests.single.queryParameters['end_facility_id'], 'osm-relation-99');
    expect(tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines, hasLength(1));
    expect(tester.widget<GoogleMap>(find.byType(GoogleMap)).markers.any(
      (m) => m.markerId.value == 'walk-facility-0-end'), isTrue);
    await tester.tap(find.byKey(const ValueKey('route-map-expand')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('walk-station-entrances')), findsNothing);
    expect(requests, hasLength(1));
  });

  testWidgets(
    'partial walking availability keeps retrieved lines without an error overlay',
    (tester) async {
      final previous = ApiClient.httpClient;
      addTearDown(() {
        ApiClient.httpClient = previous;
      });
      configureApiBase(Uri.parse('http://127.0.0.1:8780'));
      const a = LatLng(35.01, 139),
          b = LatLng(35.011, 139),
          c = LatLng(35.012, 139),
          d = LatLng(35.013, 139);
      ApiClient.httpClient = MockClient((request) async {
        if (request.url.queryParameters['start_lat'] == '35.01') {
          return http.Response(
            jsonEncode({
              'status': 'available',
              'source': 'openstreetmap',
              'points': [
                [a.latitude, a.longitude],
                [b.latitude, b.longitude],
              ],
            }),
            200,
          );
        }
        return http.Response('{"status":"no_ground_match"}', 200);
      });
      final geometry = [
        RouteMapSegment(kind: 'walk', points: const [a, b]),
        RouteMapSegment(kind: 'bus', points: const [b, c]),
        RouteMapSegment(kind: 'walk', points: const [c, d]),
      ];
      final original = jsonEncode(geometry.map((g) => g.toJson()).toList());
      await tester.pumpWidget(
        CupertinoApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: CupertinoPageScaffold(
            child: RouteMapPreview(
              points: const [a, d],
              routeGeometry: geometry,
              showOpenButton: false,
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
      expect(find.text('一部の徒歩経路を取得できません。取得できた区間だけ表示しています。'), findsNothing);
      expect(find.text('徒歩経路未取得：線は表示していません'), findsNothing);
      expect(
        tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines,
        hasLength(2),
      );
      expect(jsonEncode(geometry.map((g) => g.toJson()).toList()), original);
    },
  );

  for (final response in [
    (body: '{"status":"no_ground_match"}', code: 200),
    (body: '{"detail":"walk unavailable"}', code: 503),
  ]) {
    testWidgets(
      'walking failure ${response.code} preserves transit map and expansion',
      (tester) async {
        final previous = ApiClient.httpClient;
        addTearDown(() { ApiClient.httpClient = previous; });
        configureApiBase(Uri.parse('http://127.0.0.1:8796'));
        // Distinct cache keys across scenarios.
        final a = LatLng(35.02 + response.code / 100000, 139);
        final b = LatLng(a.latitude + .001, 139);
        final c = LatLng(a.latitude + .002, 139);
        var requests = 0;
        ApiClient.httpClient = MockClient((request) async {
          requests++;
          return http.Response(response.body, response.code);
        });
        final geometry = [
          RouteMapSegment(kind: 'walk', points: [a, b]),
          RouteMapSegment(kind: 'bus', points: [b, c]),
        ];
        await tester.pumpWidget(CupertinoApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: CupertinoPageScaffold(child: RouteMapPreview(
            points: [a, b, c], routeGeometry: geometry,
            showOpenButton: false,
          )),
        ));
        await tester.pumpAndSettle();
        expect(requests, 1);
        expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
        final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
        expect(map.polylines.single.points, [b, c]);
        expect(map.markers.map((m) => m.markerId.value), containsAll(['start', 'end']));
        await tester.tap(find.byKey(const ValueKey('route-map-expand')));
        await tester.pumpAndSettle();
        expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
        expect(tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines.single.points,
            [b, c]);
        expect(requests, 1);
        expect(tester.takeException(), isNull);
      },
    );
  }

  Future<void> showMap(
    WidgetTester tester, {
    String language = 'ja',
    List<LatLng> points = const [LatLng(35, 139), LatLng(36, 140)],
  }) async {
    await tester.pumpWidget(
      CupertinoApp(
        locale: Locale(language),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CupertinoPageScaffold(
          child: Center(child: RouteMapPreview(points: points)),
        ),
      ),
    );
    await tester.pumpAndSettle();
  }

  for (final language in ['ja', 'en']) {
    testWidgets('$language button opens the visible map without a center pin', (
      tester,
    ) async {
      await showMap(tester, language: language);
      final label = language == 'ja' ? 'Google Mapsで開く' : 'Open in Google Maps';
      await tester.tap(find.text(label));
      await tester.pumpAndSettle();
      expect(urlLauncher.urls.single.host, 'www.google.com');
      expect(urlLauncher.urls.single.path, '/maps/@');
      expect(urlLauncher.urls.single.queryParameters, {
        'api': '1',
        'map_action': 'map',
        'center': '35.5,139.5',
        'zoom': '9',
      });
      expect(
        urlLauncher.modes.single,
        launcher.PreferredLaunchMode.externalApplication,
      );

      final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
      map.onCameraMove!(
        const CameraPosition(target: LatLng(35.7, 139.8), zoom: 14),
      );
      await tester.tap(find.text(label));
      await tester.pumpAndSettle();
      expect(urlLauncher.urls.last.path, '/maps/@');
      expect(urlLauncher.urls.last.queryParameters, {
        'api': '1',
        'map_action': 'map',
        'center': '35.7,139.8',
        'zoom': '14',
      });
    });
  }

  testWidgets('map tap and endpoint pins open their exact locations', (
    tester,
  ) async {
    await showMap(tester);
    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    map.onTap!(const LatLng(35.123456, 139.654321));
    await tester.pumpAndSettle();
    expect(
      urlLauncher.urls.last.queryParameters['query'],
      '35.123456,139.654321',
    );
    for (final marker in map.markers) {
      expect(marker.consumeTapEvents, isTrue);
      marker.onTap!();
      await tester.pumpAndSettle();
      expect(
        urlLauncher.urls.last.queryParameters['query'],
        '${marker.position.latitude},${marker.position.longitude}',
      );
    }
    expect(urlLauncher.urls, hasLength(3));
  });

  testWidgets('compact map allows pan and zoom without external navigation', (
    tester,
  ) async {
    await tester.pumpWidget(
      CupertinoApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const CupertinoPageScaffold(
          child: RouteMapPreview(
            points: [LatLng(35, 139), LatLng(36, 140)],
            showOpenButton: false,
            height: 150,
            margin: EdgeInsets.zero,
            interactive: true,
            openExternalOnTap: false,
            rotateGesturesEnabled: false,
            tiltGesturesEnabled: false,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(tester.getSize(find.byType(RouteMapPreview)).height, 150);
    expect(find.text('Google Mapsで開く'), findsNothing);

    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(map.onTap, isNull);
    expect(map.scrollGesturesEnabled, isTrue);
    expect(map.gestureRecognizers, hasLength(1));
    expect(map.zoomGesturesEnabled, isTrue);
    expect(map.rotateGesturesEnabled, isFalse);
    expect(map.tiltGesturesEnabled, isFalse);
    for (final marker in map.markers) {
      expect(marker.consumeTapEvents, isFalse);
      expect(marker.onTap, isNull);
    }
    expect(urlLauncher.urls, isEmpty);
  });

  testWidgets('current location layer is opt-in', (tester) async {
    await tester.pumpWidget(
      CupertinoApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const CupertinoPageScaffold(
          child: RouteMapPreview(
            points: [LatLng(35, 139), LatLng(36, 140)],
            showUserLocation: true,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(map.myLocationEnabled, isTrue);
    expect(map.myLocationButtonEnabled, isTrue);
  });

  testWidgets('compact route expands with geometry and live vehicle updates', (
    tester,
  ) async {
    final vehicle = ValueNotifier(const LatLng(35.001, 139.0));
    addTearDown(vehicle.dispose);
    final geometry = [
      RouteMapSegment(
        kind: 'walk',
        points: const [LatLng(35, 139), LatLng(35.001, 139)],
      ),
      RouteMapSegment(
        kind: 'bus',
        points: const [LatLng(35.001, 139), LatLng(35.01, 139)],
      ),
      RouteMapSegment(
        kind: 'rail',
        points: const [LatLng(35.01, 139), LatLng(35.02, 139)],
      ),
    ];
    await tester.pumpWidget(
      CupertinoApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CupertinoPageScaffold(
          child: Center(
            child: ValueListenableBuilder<LatLng>(
              valueListenable: vehicle,
              builder: (context, position, _) => RouteMapPreview(
                points: const [LatLng(35, 139), LatLng(35.02, 139)],
                routeGeometry: geometry,
                vehiclePosition: position,
                height: 150,
                showOpenButton: false,
                openExternalOnTap: false,
                rotateGesturesEnabled: false,
                tiltGesturesEnabled: false,
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final miniMap = tester.widget<GoogleMap>(find.byType(GoogleMap));
    final semantics = tester.ensureSemantics();
    try {
      await tester.pump();
      expect(find.bySemanticsLabel('地図を拡大'), findsOneWidget);
    } finally {
      semantics.dispose();
    }
    await tester.tap(find.byKey(const ValueKey('route-map-expand')));
    await tester.pumpAndSettle();

    final expandedFinder = find.byKey(const ValueKey('expanded-route-map'));
    final expanded = tester.widget<RouteMapPreview>(expandedFinder);
    expect(expanded.routeGeometry, same(geometry));
    expect(expanded.height, greaterThan(150));
    expect(expanded.margin, EdgeInsets.zero);
    expect(expanded.showExpandButton, isFalse);
    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(
      map.polylines.map((line) => line.toJson()).toList(),
      miniMap.polylines.map((line) => line.toJson()).toList(),
    );
    expect(
      map.markers.map((marker) => marker.toJson()).toList(),
      miniMap.markers.map((marker) => marker.toJson()).toList(),
    );
    expect(map.scrollGesturesEnabled, isTrue);
    expect(map.zoomGesturesEnabled, isTrue);
    expect(map.rotateGesturesEnabled, isFalse);
    expect(map.tiltGesturesEnabled, isFalse);
    expect(map.myLocationEnabled, isFalse);
    expect(map.onTap, isNull);
    expect(map.markers.every((marker) => marker.onTap == null), isTrue);
    expect(find.byKey(const ValueKey('route-map-expand')), findsNothing);

    vehicle.value = const LatLng(35.009, 139.0);
    await tester.pumpAndSettle();
    final updatedMap = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(
      updatedMap.markers
          .singleWhere((marker) => marker.markerId.value == 'realtime_vehicle')
          .position,
      vehicle.value,
    );

    await tester.tap(find.byKey(const ValueKey('expanded-route-map-back')));
    await tester.pumpAndSettle();
    expect(expandedFinder, findsNothing);
    expect(find.byKey(const ValueKey('route-map-expand')), findsOneWidget);
    expect(
      tester.widget<RouteMapPreview>(find.byType(RouteMapPreview)).height,
      150,
    );
    expect(urlLauncher.urls, isEmpty);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'static preview can expand without enabling external navigation',
    (tester) async {
      await tester.pumpWidget(
        CupertinoApp(
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: const CupertinoPageScaffold(
            child: Center(
              child: RouteMapPreview(
                points: [LatLng(35, 139)],
                interactive: false,
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.byKey(const ValueKey('route-map-expand')));
      await tester.pumpAndSettle();
      final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
      expect(map.zoomGesturesEnabled, isTrue);
      expect(map.markers, hasLength(1));
      expect(map.polylines, isEmpty);
      expect(map.onTap, isNull);
      expect(urlLauncher.urls, isEmpty);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('expand action can be explicitly disabled', (tester) async {
    await tester.pumpWidget(
      CupertinoApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const CupertinoPageScaffold(
          child: RouteMapPreview(
            points: [LatLng(35, 139)],
            showExpandButton: false,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('route-map-expand')), findsNothing);
    expect(find.byType(GoogleMap), findsOneWidget);
  });

  testWidgets('no geometry means no external map action', (tester) async {
    await showMap(tester, points: const []);
    expect(find.byType(GoogleMap), findsNothing);
    expect(find.text('Google Mapsで開く'), findsNothing);
    expect(find.byKey(const ValueKey('route-map-expand')), findsNothing);
    expect(urlLauncher.urls, isEmpty);
  });

  for (final throwsException in [false, true]) {
    testWidgets(
      'launch failure is reported without another URL or mode ($throwsException)',
      (tester) async {
        final original = PlatformException(
          code: 'launch_failed',
          message: 'diagnostic',
        );
        if (throwsException) {
          urlLauncher.error = original;
        } else {
          urlLauncher.result = false;
        }
        await showMap(tester);
        final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
        map.onTap!(const LatLng(35.7, 139.8));
        await tester.pumpAndSettle();
        expect(
          tester.takeException(),
          throwsException ? same(original) : isA<StateError>(),
        );
        expect(find.text('Google Mapsを開けませんでした'), findsOneWidget);
        expect(
          find.textContaining('https://www.google.com/maps/search/'),
          findsOneWidget,
        );
        expect(urlLauncher.urls, hasLength(1));
        expect(urlLauncher.modes, [
          launcher.PreferredLaunchMode.externalApplication,
        ]);
      },
    );
  }

  testWidgets('Tokyo mode geometry paints walk dashed and rides solid', (
    tester,
  ) async {
    final geometry = <RouteMapSegment>[
      RouteMapSegment(
        kind: 'walk',
        source: 'openstreetmap',
        points: const [
          LatLng(35.0, 139.0),
          LatLng(35.0, 139.03),
          LatLng(35.001, 139.0),
        ],
      ),
      RouteMapSegment(
        kind: 'bus',
        points: const [LatLng(35.001, 139.0), LatLng(35.005, 139.0)],
      ),
      RouteMapSegment(
        kind: 'rail',
        points: const [LatLng(35.005, 139.0), LatLng(35.01, 139.0)],
      ),
    ];
    await tester.pumpWidget(
      CupertinoApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CupertinoPageScaffold(
          child: RouteMapPreview(
            points: const [LatLng(35.0, 139.0), LatLng(35.01, 139.0)],
            routeGeometry: geometry,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(map.initialCameraPosition.target.longitude, closeTo(139.015, 1e-8));
    final attribution = find.byKey(const ValueKey('osm-attribution-footer'));
    expect(attribution, findsOneWidget);
    expect(
      tester.getRect(attribution).top,
      greaterThanOrEqualTo(tester.getRect(find.byType(GoogleMap)).bottom),
    );
    await tester.tap(find.text('© OpenStreetMap contributors'));
    await tester.pumpAndSettle();
    expect(
      urlLauncher.urls.single.toString(),
      'https://www.openstreetmap.org/copyright',
    );
    expect(map.polylines, hasLength(3));
    final segments = {
      for (final line in map.polylines) line.polylineId.value: line,
    };
    final walking = segments['route_leg_0']!;
    final bus = segments['route_leg_1']!;
    final rail = segments['route_leg_2']!;
    expect(walking.points, geometry[0].points);
    expect(walking.patterns.map((pattern) => pattern.toJson()).toList(), [
      PatternItem.dash(12).toJson(),
      PatternItem.gap(8).toJson(),
    ]);
    expect(bus.patterns, isEmpty);
    expect(rail.patterns, isEmpty);
    expect(bus.points, geometry[1].points);
    expect(rail.points, geometry[2].points);
    expect(map.markers, hasLength(2));
    expect(tester.takeException(), isNull);
  });

  testWidgets('active trip overview renders walking legs dashed', (
    tester,
  ) async {
    final geometry = [
      RouteMapSegment(
        kind: 'walk',
        source: 'openstreetmap',
        points: const [LatLng(35.0, 139.0), LatLng(35.001, 139.0)],
      ),
      RouteMapSegment(
        kind: 'bus',
        points: const [LatLng(35.001, 139.0), LatLng(35.005, 139.0)],
      ),
    ];
    await tester.pumpWidget(
      MaterialApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Scaffold(
          body: SingleChildScrollView(
            child: ActiveTripRouteOverview(
              navState: const NavigationState(
                mainText: '出発前',
                subText: '15:23 出発予定',
                color: Colors.white,
                statusLabel: '出発前',
              ),
              tripTitle: '徒歩とバス',
              originLabel: '出発地',
              originPlace: '現在地',
              destinationLabel: '目的地',
              destinationPlace: '駅前',
              routePoints: const [LatLng(35.0, 139.0), LatLng(35.005, 139.0)],
              routeGeometry: geometry,
              onTapStops: () {},
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(map.polylines, hasLength(2));
    final walking = map.polylines.singleWhere(
      (line) => line.polylineId.value == 'route_leg_0',
    );
    expect(walking.patterns, isNotEmpty);
    expect(
      map.polylines
          .singleWhere((line) => line.polylineId.value == 'route_leg_1')
          .patterns,
      isEmpty,
    );
  });

  testWidgets('untyped ride maps keep the legacy blue solid line', (
    tester,
  ) async {
    await showMap(tester);
    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(map.polylines, hasLength(1));
    expect(map.polylines.single.polylineId.value, 'route');
    expect(map.polylines.single.patterns, isEmpty);
    expect(map.polylines.single.color, CupertinoColors.activeBlue);
    expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
  });

  testWidgets('explicit empty route geometry cannot silently use old line', (
    tester,
  ) async {
    await tester.pumpWidget(
      CupertinoApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: const CupertinoPageScaffold(
          child: RouteMapPreview(
            points: [LatLng(35, 139), LatLng(36, 140)],
            routeGeometry: [],
          ),
        ),
      ),
    );
    final error = tester.takeException();
    expect(error, isA<StateError>());
    expect(error.toString(), contains('route_geometry'));
  });
}
