import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/models/toei_subway_map_data.dart';
import 'package:toeigo/pages/toei_subway_map_page.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  Future<ToeiSubwayMapData> loadVerifiedMap() async {
    final json = await rootBundle.loadString(
      'assets/data/toei_subway_stations.json',
    );
    return ToeiSubwayMapData.parse(json);
  }

  late ToeiSubwayMapData widgetFixture;
  setUpAll(() async {
    widgetFixture = await loadVerifiedMap();
  });

  test('four lines, all 106 numbered stations, validated in order', () async {
    final map = await loadVerifiedMap();
    expect(map.lines.map((line) => line.code), ['A', 'I', 'S', 'E']);
    expect(
      map.lines.map((line) => line.stations.length),
      [20, 27, 21, 38],
    );
    expect(
      map.lines.expand((line) => line.stations).length,
      106,
    );
    expect(map.lines[0].hexColor, '#E8524E');
    expect(map.lines[0].stations.first.id, 'A01');
    expect(map.lines[0].stations.first.name, '西馬込');
    expect(map.lines[0].stations.last.name, '押上');
    expect(map.lines[1].stations.last.id, 'I27');
    expect(map.lines[1].stations.last.name, '西高島平');
    expect(map.lines[2].stations.last.id, 'S21');
    expect(map.lines[2].stations.last.name, '本八幡');
    expect(map.lines[3].stations.last.id, 'E38');
    expect(map.lines[3].stations.last.name, '光が丘');
  });

  test('same-name Toei transfers are tagged on both lines', () async {
    final map = await loadVerifiedMap();
    final transfers = {
      '三田': ['A08', 'I04'],
      '大門': ['A09', 'E20'],
      '蔵前': ['A17', 'E11'],
      '神保町': ['I10', 'S06'],
      '春日': ['I12', 'E07'],
      '森下': ['S11', 'E13'],
      '新宿': ['S01', 'E27'],
    };
    for (final entry in transfers.entries) {
      expect(map.stationCodes(entry.key), entry.value);
    }
    expect(map.stationCodes('東日本橋'), ['A15']);
    expect(map.stationCodes('馬喰横山'), ['S09']);
  });

  test('invalid station number does not produce a guessed map', () {
    const invalid = '''
{
  "schema": "toei_subway_station_order/v1",
  "lines": [
    {
      "code": "A", "name": "浅草線", "color": "#E85298",
      "stations": [{"id": "A00", "name": "西馬込"}]
    }
  ]
}
''';
    expect(() => ToeiSubwayMapData.parse(invalid), throwsFormatException);
  });

  test('offline asset and public settings route are wired', () async {
    final settings = File('lib/pages/settings_page.dart').readAsStringSync();
    expect(settings, contains("configuredCityKey == 'tokyo'"));
    expect(settings, contains("ValueKey('toei-subway-map-entry')"));
    expect(settings, contains('const ToeiSubwayMapPage()'));
    final source = File('lib/pages/toei_subway_map_page.dart').readAsStringSync();
    expect(source, contains('assets/data/toei_subway_stations.json'));
    expect(source, isNot(contains('http.get(')));
  });

  testWidgets('zoomable full map and individual line selection', (tester) async {
    await tester.pumpWidget(MaterialApp(
      locale: const Locale('ja'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: ToeiSubwayMapPage(initialData: widgetFixture),
    ));
    await tester.pumpAndSettle();
    expect(find.text('都営地下鉄路線図'), findsOneWidget);
    expect(find.byKey(const ValueKey('toei-map-all')), findsOneWidget);
    expect(find.byKey(const ValueKey('toei-map-viewer-all')), findsOneWidget);
    expect(find.byType(InteractiveViewer), findsOneWidget);
    expect(find.byKey(const ValueKey('toei-map-paint')), findsOneWidget);
    await tester.tap(find.byKey(const ValueKey('toei-map-A')));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('toei-map-viewer-A')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
