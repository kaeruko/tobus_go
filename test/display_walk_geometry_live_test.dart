// Actual loopback HTTP API -> production Flutter service -> GoogleMap polylines.
// Platform view is replaced by a deterministic painter; no Google credentials or
// external tiles are needed to verify the geometry passed to the map renderer.
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;
import 'dart:ui' as ui;

import 'package:flutter/cupertino.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:google_maps_flutter_platform_interface/google_maps_flutter_platform_interface.dart'
    as maps;
import 'package:http/http.dart' as http;
import 'package:http/io_client.dart';
import 'package:http/testing.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/route_map_segment.dart';
import 'package:toeigo/services/route_walk_display_controller.dart';
import 'package:toeigo/widgets/route_map_preview.dart';

class _RealHttp extends HttpOverrides {}

class _MapPlatform extends maps.GoogleMapsFlutterPlatform {
  @override
  Widget buildViewWithConfiguration(
    int creationId,
    void Function(int) onPlatformViewCreated, {
    required maps.MapWidgetConfiguration widgetConfiguration,
    maps.MapConfiguration mapConfiguration = const maps.MapConfiguration(),
    maps.MapObjects mapObjects = const maps.MapObjects(),
  }) => CustomPaint(painter: _LinePainter(mapObjects.polylines));
}

class _LinePainter extends CustomPainter {
  final Set<Polyline> lines;
  _LinePainter(this.lines);
  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawColor(const Color(0xffeeeeee), BlendMode.src);
    final points = lines.expand((line) => line.points).toList();
    if (points.isEmpty) return;
    final west = points.map((p) => p.longitude).reduce(math.min);
    final east = points.map((p) => p.longitude).reduce(math.max);
    final south = points.map((p) => p.latitude).reduce(math.min);
    final north = points.map((p) => p.latitude).reduce(math.max);
    for (final line in lines) {
      final path = Path();
      for (var i = 0; i < line.points.length; i++) {
        final point = line.points[i];
        final x =
            40 +
            (point.longitude - west) /
                math.max(0.0001, east - west) *
                (size.width - 80);
        final y =
            40 +
            (north - point.latitude) /
                math.max(0.0001, north - south) *
                (size.height - 80);
        if (i == 0) {
          path.moveTo(x, y);
        } else {
          path.lineTo(x, y);
        }
      }
      final paint = Paint()
        ..color = line.color
        ..strokeWidth = line.width.toDouble()
        ..style = PaintingStyle.stroke;
      if (line.patterns.isEmpty) {
        canvas.drawPath(path, paint);
      } else {
        for (final metric in path.computeMetrics()) {
          for (double offset = 0; offset < metric.length; offset += 20) {
            canvas.drawPath(
              metric.extractPath(offset, math.min(offset + 12, metric.length)),
              paint,
            );
          }
        }
      }
    }
  }

  @override
  bool shouldRepaint(_LinePainter oldDelegate) => true;
}

void main() {
  const live = bool.fromEnvironment('LIVE_DISPLAY_GEOMETRY');
  const evidenceDir = String.fromEnvironment('DISPLAY_EVIDENCE_DIR',
    defaultValue: '.automation/osm-display-implementation-2026-11-29');
  const base = String.fromEnvironment(
    'DISPLAY_API_BASE',
    defaultValue: 'http://127.0.0.1:8768',
  );
  late maps.GoogleMapsFlutterPlatform oldPlatform;
  final boundaryKey = GlobalKey();
  setUpAll(() async {
    // Widget tests otherwise use Ahem, which cannot render Japanese labels.
    final font = File('C:/Windows/Fonts/meiryo.ttc');
    if (Platform.isWindows && font.existsSync()) {
      await (FontLoader('DisplayTest')..addFont(
            Future.value(ByteData.sublistView(font.readAsBytesSync())),
          ))
          .load();
    }
  });
  setUp(() {
    oldPlatform = maps.GoogleMapsFlutterPlatform.instance;
    maps.GoogleMapsFlutterPlatform.instance = _MapPlatform();
    configureApiBase(Uri.parse(base));
  });
  tearDown(() {
    maps.GoogleMapsFlutterPlatform.instance = oldPlatform;
  });

  Future<void> mount(
    WidgetTester tester,
    String id,
    List<RouteMapSegment> geometry, {
    RouteWalkDisplayController? controller,
  }) async {
    await tester.pumpWidget(
      CupertinoApp(
        theme: const CupertinoThemeData(
          textTheme: CupertinoTextThemeData(
            textStyle: TextStyle(
              fontFamily: 'DisplayTest',
              color: Color(0xff111111),
            ),
            actionTextStyle: TextStyle(fontFamily: 'DisplayTest'),
          ),
        ),
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CupertinoPageScaffold(
          child: Center(
            child: RepaintBoundary(
              key: boundaryKey,
              child: RouteMapPreview(
                key: ValueKey(id),
                points: [
                  geometry.first.points.first,
                  geometry.last.points.last,
                ],
                routeGeometry: geometry,
                walkingDisplayController: controller,
                height: 350,
                showOpenButton: false,
                showExpandButton: false,
              ),
            ),
          ),
        ),
      ),
    );
  }

  testWidgets('four Shimbashi endpoint cases over live API, cache and missing path', (
    tester,
  ) async {
    final client = HttpOverrides.runWithHttpOverrides(
      // A pooled connection would leave an idle timer in the fake test clock.
      () => IOClient(HttpClient()..idleTimeout = Duration.zero),
      _RealHttp(),
    );
    ApiClient.httpClient = client;
    addTearDown(client.close);
    final cases =
        jsonDecode(
              File(
                '$evidenceDir/fixed-case-responses.json',
              ).readAsStringSync(),
            )
            as List;
    final evidence = <Map<String, Object?>>[];
    for (var i = 0; i < cases.length; i++) {
      final row = cases[i] as Map;
      final a = (row['start'] as List).cast<num>();
      final b = (row['end'] as List).cast<num>();
      final geometry = [
        RouteMapSegment(
          kind: 'walk',
          points: [
            LatLng(a[0].toDouble(), a[1].toDouble()),
            LatLng(b[0].toDouble(), b[1].toDouble()),
          ],
        ),
      ];
      final original = jsonEncode(geometry.map((s) => s.toJson()).toList());
      final controller = RouteWalkDisplayController(geometry: geometry);
      addTearDown(controller.dispose);
      await mount(tester, 'case-$i', geometry, controller: controller);
      // First frame does not wait for the API or draw the old straight walk.
      expect(
        tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines,
        isEmpty,
      );
      for (var attempt = 0; attempt < 80; attempt++) {
        await tester.runAsync(
          () => Future<void>.delayed(const Duration(milliseconds: 25)),
        );
        await tester.pump();
        if (controller.lines.containsKey(0)) break;
      }
      expect(controller.lines.containsKey(0), isTrue,
          reason: 'Walking API request did not finish');
      // The controller posts a frame callback when the real HTTP request
      // completes. Flush that notification and the resulting widget rebuild.
      await tester.pumpAndSettle();
      expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
      final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
      final available = row['response']['status'] == 'available';
      if (available) {
        final line = controller.lines[0]!;
        expect(line.error, isNull, reason: '${line.stackTrace}');
        expect(line.status, 'available');
        expect(map.polylines, hasLength(1));
        final expected = (row['response']['points'] as List)
            .map(
              (p) => LatLng((p[0] as num).toDouble(), (p[1] as num).toDouble()),
            )
            .toList();
        expect(map.polylines.single.points, expected);
        expect(map.polylines.single.patterns, isNotEmpty);
        expect(find.text('© OpenStreetMap contributors'), findsOneWidget);
      } else {
        expect(map.polylines, isEmpty);
        expect(find.text('徒歩経路未取得：線は表示していません'), findsNothing);
        expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
      }
      expect(jsonEncode(geometry.map((s) => s.toJson()).toList()), original);
      await tester.pump();
      final boundary = tester.renderObject<RenderRepaintBoundary>(
        find.byKey(boundaryKey),
      );
      await tester.runAsync(() async {
        final image = await boundary.toImage(pixelRatio: 1.5);
        final bytes = await image.toByteData(format: ui.ImageByteFormat.png);
        File(
          '$evidenceDir/flutter-case-$i.png',
        ).writeAsBytesSync(bytes!.buffer.asUint8List());
        image.dispose();
      });
      evidence.add({
        'case': row['case'],
        'polylines': map.polylines.length,
        'points': map.polylines.isEmpty
            ? 0
            : map.polylines.single.points.length,
        'input_unchanged': true,
      });
    }
    File(
      '$evidenceDir/flutter-live-results.json',
    ).writeAsStringSync(jsonEncode(evidence));
  }, skip: !live);

  testWidgets('merged walking map follows each fixed intermediate vertex', (
    tester,
  ) async {
    const points = [
      LatLng(35.61, 139.11),
      LatLng(35.62, 139.12),
      LatLng(35.63, 139.13),
    ];
    final requested = <List<LatLng>>[];
    ApiClient.httpClient = MockClient((request) async {
      final q = request.url.queryParameters;
      final a = LatLng(
        double.parse(q['start_lat']!),
        double.parse(q['start_lon']!),
      );
      final b = LatLng(
        double.parse(q['end_lat']!),
        double.parse(q['end_lon']!),
      );
      requested.add([a, b]);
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
    });
    final segment = RouteMapSegment(kind: 'walk', points: points);
    final original = jsonEncode(segment.toJson());
    await mount(tester, 'merged-walk', [segment]);
    await tester.pumpAndSettle();
    expect(requested, [
      [points[0], points[1]],
      [points[1], points[2]],
    ]);
    expect(
      tester.widget<GoogleMap>(find.byType(GoogleMap)).polylines.single.points,
      points,
    );
    expect(jsonEncode(segment.toJson()), original);
  });

  testWidgets('HTTP failure leaves rides visible and never draws the walk', (
    tester,
  ) async {
    ApiClient.httpClient = MockClient(
      (_) async => http.Response('unavailable', 503),
    );
    final walk = RouteMapSegment(
      kind: 'walk',
      points: const [LatLng(35.5, 139.1), LatLng(35.5, 139.2)],
    );
    final ride = RouteMapSegment(
      kind: 'bus',
      points: const [LatLng(35.5, 139.2), LatLng(35.5, 139.3)],
    );
    final original = jsonEncode([walk.toJson(), ride.toJson()]);
    await mount(tester, 'http-failure', [walk, ride]);
    await tester.pumpAndSettle();
    final map = tester.widget<GoogleMap>(find.byType(GoogleMap));
    expect(map.polylines, hasLength(1));
    expect(map.polylines.single.points, ride.points);
    expect(map.polylines.single.patterns, isEmpty);
    expect(find.text('徒歩経路未取得：線は表示していません'), findsNothing);
    expect(find.byKey(const ValueKey('walk-geometry-status')), findsNothing);
    expect(jsonEncode([walk.toJson(), ride.toJson()]), original);
  });

  testWidgets('old async response cannot overwrite a newly selected geometry', (
    tester,
  ) async {
    final first = Completer<http.Response>();
    final second = Completer<http.Response>();
    ApiClient.httpClient = MockClient(
      (r) => r.url.queryParameters['start_lat'] == '35.6'
          ? first.future
          : second.future,
    );
    Future<void> select(double lat) => mount(tester, 'same-map', [
      RouteMapSegment(
        kind: 'walk',
        points: [LatLng(lat, 139.1), LatLng(lat, 139.2)],
      ),
    ]);
    http.Response response(double lat) => http.Response(
      jsonEncode({
        'status': 'available',
        'source': 'openstreetmap',
        'points': [
          [lat, 139.1],
          [lat + 0.001, 139.15],
          [lat, 139.2],
        ],
      }),
      200,
    );
    await select(35.6);
    await select(35.7);
    second.complete(response(35.7));
    await tester.pumpAndSettle();
    first.complete(response(35.6));
    await tester.pumpAndSettle();
    expect(
      tester
          .widget<GoogleMap>(find.byType(GoogleMap))
          .polylines
          .single
          .points
          .first
          .latitude,
      35.7,
    );
  });
}
