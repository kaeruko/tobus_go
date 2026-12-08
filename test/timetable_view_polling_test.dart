import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'package:toeigo/constants.dart';
import 'package:toeigo/core/api_client.dart';
import 'package:toeigo/core/app_clock.dart';
import 'package:toeigo/l10n/app_localizations.dart';
import 'package:toeigo/widgets/timetable_view.dart';

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));
  testWidgets(
    'next-bus timetable fetches once and updates locally on minute ticks',
    (tester) async {
      final originalClient = ApiClient.httpClient;
      configureApiBase(Uri.parse('https://api.example.test'));

      var requestCount = 0;
      ApiClient.httpClient = MockClient((request) async {
        requestCount += 1;
        expect(request.url.path, '/bus/next');
        expect(request.url.queryParameters['pole_id'], 'stop-a');
        expect(request.url.queryParameters['route_id'], 'route-a');
        expect(request.url.queryParameters['target_pole_id'], 'stop-b');
        expect(request.url.queryParameters['include_all'], 'true');

        return http.Response(
          '{"day_type":"weekday","destinations":[{"destination_pole_id":"stop-b",'
          '"destination_name":"新橋",'
          '"destination_name_en":"Shimbashi",'
          '"times":["23:58","24:10","24:30"],'
          '"all_times":["00:10","06:00","12:00","18:00","23:58","24:10","24:30"]}]}',
          200,
          headers: const {'content-type': 'application/json; charset=utf-8'},
        );
      });
      addTearDown(() => ApiClient.httpClient = originalClient);

      await tester.pumpWidget(
        MaterialApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: const Scaffold(
            body: TimetableView(
              routeId: 'route-a',
              stopId: 'stop-a',
              targetPoleId: 'stop-b',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();

      expect(requestCount, 1);
      expect(tester.takeException(), isNull);

      await tester.pump(const Duration(minutes: 5));
      await tester.pump();

      expect(requestCount, 1);
      expect(tester.takeException(), isNull);

      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump();
    },
  );
  testWidgets('full-day timetable highlights only the next departure', (
    tester,
  ) async {
    final originalClient = ApiClient.httpClient;
    configureApiBase(Uri.parse('https://api-highlight.example.test'));
    final initialOffset = appClock.offset;
    void setClock(DateTime time) {
      appClock.setOffset(time.difference(DateTime.now()));
    }

    final reference = DateTime(2026, 12, 8, 16);
    setClock(DateTime(2026, 12, 8, 17, 41));
    addTearDown(() {
      ApiClient.httpClient = originalClient;
      appClock.setOffset(initialOffset);
    });
    var requestCount = 0;
    ApiClient.httpClient = MockClient((request) async {
      requestCount++;
      return http.Response(
        '{"day_type":"weekday","destinations":[{'
        '"destination_pole_id":"stop-b","destination_name":"東京駅",'
        '"destination_name_en":"Tokyo Station","times":["17:46"],'
        '"all_times":["16:56","17:16","17:30","17:46","18:02","25:10"]}]}',
        200,
        headers: const {'content-type': 'application/json; charset=utf-8'},
      );
    });

    await tester.pumpWidget(
      MaterialApp(
        locale: const Locale('ja'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Scaffold(
          body: TimetableView(
            routeId: 'route-a',
            stopId: 'stop-a',
            showFullDay: true,
            referenceTime: reference,
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final next = find.byKey(const ValueKey('timetable-next-departure'));

    Color? minuteBackground(Finder minute) {
      DecoratedBox? decoration;
      tester.element(minute).visitAncestorElements((element) {
        final widget = element.widget;
        if (widget is DecoratedBox) {
          decoration = widget;
          return false;
        }
        return true;
      });
      return (decoration!.decoration as BoxDecoration).color;
    }

    void expectNext(String minute) {
      expect(next, findsOneWidget);
      final text = tester.widget<Text>(next);
      expect(text.data, minute);
      expect(text.style?.color, Colors.white);
      expect(minuteBackground(next), const Color(0xFF0A84FF));
    }

    expectNext('46');
    expect(
      tester.widget<Text>(find.text('30')).style?.color,
      const Color(0xFF1C1C1E),
    );
    expect(minuteBackground(find.text('30')), Colors.transparent);

    setClock(DateTime(2026, 12, 8, 17, 47));
    await tester.pump(const Duration(minutes: 1));
    expectNext('02');
    expect(minuteBackground(find.text('46')), Colors.transparent);

    setClock(DateTime(2026, 12, 9, 1, 9));
    await tester.pump(const Duration(minutes: 1));
    expectNext('10');

    setClock(DateTime(2026, 12, 9, 1, 11));
    await tester.pump(const Duration(minutes: 1));
    expect(next, findsNothing);
    expect(requestCount, 1);
    expect(tester.takeException(), isNull);

    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pump();
  });

  for (final showFullDay in [false, true]) {
    testWidgets(
      '${showFullDay ? 'full-day' : 'upcoming'} timetable renders after reopening from saved JSON',
      (tester) async {
        final originalClient = ApiClient.httpClient;
        configureApiBase(Uri.parse('https://api-reopened.example.test'));
        var requestCount = 0;
        ApiClient.httpClient = MockClient((request) async {
          requestCount++;
          expect(request.url.path, '/bus/next');
          expect(request.url.queryParameters['include_all'], 'true');
          return http.Response(
            '{"day_type":"weekday","destinations":[{'
            '"destination_pole_id":"stop-b",'
            '"destination_name":"平井駅前",'
            '"destination_name_en":"Hirai Station",'
            '"times":["15:37","16:08"],'
            '"all_times":["06:12","15:37","16:08","16:37","25:10"]}]}',
            200,
            headers: const {'content-type': 'application/json; charset=utf-8'},
          );
        });
        addTearDown(() => ApiClient.httpClient = originalClient);

        Widget timetable() => MaterialApp(
          locale: const Locale('ja'),
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: Scaffold(
            body: TimetableView(
              routeId: 'route-a',
              stopId: 'stop-a',
              showFullDay: showFullDay,
              referenceTime: DateTime(2026, 10, 15, 15, 23),
            ),
          ),
        );

        await tester.pumpWidget(timetable());
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        expect(requestCount, 1);

        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
        await tester.pumpWidget(timetable());
        await tester.pumpAndSettle();

        expect(tester.takeException(), isNull);
        expect(requestCount, 1);
        if (showFullDay) {
          expect(find.byKey(const ValueKey('timetable-hour-25')), findsOneWidget);
          expect(find.text('25'), findsOneWidget);
        } else {
          expect(find.text('15:37'), findsOneWidget);
          expect(find.text('16:08'), findsOneWidget);
          expect(find.text('16:37'), findsOneWidget);
        }

        await tester.pumpWidget(const SizedBox.shrink());
        await tester.pump();
      },
    );
  }
}
