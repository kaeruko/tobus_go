import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/cupertino.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:google_maps_flutter_platform_interface/google_maps_flutter_platform_interface.dart'
    as maps;
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/route_map_segment.dart';
import 'package:toeigo/widgets/route_map_preview.dart';

import '../api/benchmarks/osm_display_review_2026_11_30/replan_repro_test.dart'
    as review;

void main() {
  const sizes = {
    'small-phone': Size(320, 640),
    'phone': Size(390, 844),
    'tablet': Size(768, 1024),
    'landscape-phone': Size(844, 390),
    'landscape-tablet': Size(1024, 768),
  };
  for (final entry in sizes.entries) {
    for (final language in ['ja', 'en']) {
      for (final scale in [1.0, 1.5]) {
        testWidgets(
          '${entry.key} $language text $scale compact and expanded layout',
          (tester) async {
            tester.view.physicalSize = entry.value;
            tester.view.devicePixelRatio = 1;
            addTearDown(tester.view.resetPhysicalSize);
            addTearDown(tester.view.resetDevicePixelRatio);
            final oldMaps = maps.GoogleMapsFlutterPlatform.instance;
            final oldClient = ApiClient.httpClient;
            maps.GoogleMapsFlutterPlatform.instance = review.ReviewMaps();
            ApiClient.httpClient = MockClient(
              (_) async => http.Response('{"status":"no_ground_match"}', 200),
            );
            addTearDown(() {
              maps.GoogleMapsFlutterPlatform.instance = oldMaps;
              ApiClient.httpClient = oldClient;
            });
            configureApiBase(Uri.parse('http://127.0.0.1:8796'));
            const font = String.fromEnvironment('MAP_REVIEW_FONT');
            if (font.isNotEmpty) {
              await tester.runAsync(() async {
                final bytes = await File(font).readAsBytes();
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
              RepaintBoundary(
                key: const ValueKey('responsive-screen'),
                child: CupertinoApp(
                  locale: Locale(language),
                  localizationsDelegates:
                      AppLocalizations.localizationsDelegates,
                  supportedLocales: AppLocalizations.supportedLocales,
                  builder: (context, child) => MediaQuery(
                    data: MediaQuery.of(
                      context,
                    ).copyWith(textScaler: TextScaler.linear(scale)),
                    child: child!,
                  ),
                  home: CupertinoPageScaffold(
                    child: Center(
                      child: RouteMapPreview(
                        points: points,
                        routeGeometry: [
                          RouteMapSegment(kind: 'walk', points: points),
                        ],
                      ),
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
            final expand = tester.getRect(
              find.byKey(const ValueKey('route-map-expand')),
            );
            final map = tester.getRect(find.byType(GoogleMap));
            expect(station.overlaps(external), isFalse);
            expect(station.overlaps(expand), isFalse);
            expect(external.overlaps(expand), isFalse);
            for (final rect in [station, external, expand]) {
              expect(map.contains(rect.topLeft), isTrue);
              expect(map.contains(rect.bottomRight), isTrue);
              expect(rect.width, greaterThanOrEqualTo(44));
              expect(rect.height, greaterThanOrEqualTo(44));
            }
            Future<void> capture(String suffix) async {
              const folder = String.fromEnvironment('MAP_REVIEW_SCREENS');
              if (folder.isEmpty || language != 'ja' || scale != 1) return;
              await tester.runAsync(() async {
                final boundary = tester.renderObject<RenderRepaintBoundary>(
                  find.byKey(const ValueKey('responsive-screen')),
                );
                final image = await boundary.toImage(pixelRatio: 1);
                final bytes = await image.toByteData(
                  format: ui.ImageByteFormat.png,
                );
                await Directory(folder).create(recursive: true);
                await File(
                  '$folder/${entry.key}-$suffix.png',
                ).writeAsBytes(bytes!.buffer.asUint8List());
                image.dispose();
              });
            }

            await capture('compact');
            await tester.tap(find.byKey(const ValueKey('route-map-expand')));
            await tester.pumpAndSettle();
            expect(
              find.byKey(const ValueKey('walk-station-entrances')),
              findsOneWidget,
            );
            expect(
              find.byKey(const ValueKey('route-map-open-external')),
              findsNothing,
            );
            final expandedMap = tester.getRect(find.byType(GoogleMap));
            final expandedStation = tester.getRect(
              find.byKey(const ValueKey('walk-station-entrances')),
            );
            expect(expandedMap.contains(expandedStation.topLeft), isTrue);
            expect(expandedMap.contains(expandedStation.bottomRight), isTrue);
            await capture('expanded');
            expect(tester.takeException(), isNull);
          },
        );
      }
    }
  }
}
