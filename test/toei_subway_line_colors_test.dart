import 'package:flutter/cupertino.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:toeigo/models/route_models.dart';
import 'package:toeigo/models/toei_subway_line_colors.dart';

void main() {
  StepSeg step({
    required String kind,
    String? operator,
    String? route,
    String title = '浅草線',
  }) => StepSeg(
    stepId: 'test-step',
    kind: kind,
    title: title,
    operatorId: operator,
    routeId: route,
  );

  test('Asakusa line uses the red-leaning rose selected for the app', () {
    expect(
      ToeiSubwayLineColors.forStep(step(
        kind: 'rail',
        operator: 'toei_subway',
        route: 'odpt.Railway:Toei.Asakusa',
      )),
      const Color(0xFFE8524E),
    );
  });

  test('other three Toei lines keep their existing colors', () {
    const expected = {
      'odpt.Railway:Toei.Mita': Color(0xFF0079C2),
      'odpt.Railway:Toei.Shinjuku': Color(0xFF6CBB5A),
      'odpt.Railway:Toei.Oedo': Color(0xFFB6007A),
    };
    for (final item in expected.entries) {
      expect(
        ToeiSubwayLineColors.forStep(step(
          kind: 'rail',
          operator: 'toei_subway',
          route: item.key,
        )),
        item.value,
      );
    }
  });

  test('bus, Metro, and unidentified rail do not inherit Toei colors', () {
    expect(
      ToeiSubwayLineColors.forStep(step(
        kind: 'bus', route: 'odpt.Railway:Toei.Asakusa',
      )),
      isNull,
    );
    expect(
      ToeiSubwayLineColors.forStep(step(
        kind: 'rail',
        operator: 'tokyo_metro',
        route: 'odpt.Railway:Toei.Asakusa',
      )),
      isNull,
    );
    expect(
      ToeiSubwayLineColors.forStep(step(kind: 'rail', route: null)),
      isNull,
    );
    expect(
      ToeiSubwayLineColors.forStep(step(
        kind: 'rail',
        route: 'unknown',
      )),
      isNull,
    );
  });

  StopPoint station(String id) => StopPoint(
    name: 'not a route name',
    point: const LatLng(35.7, 139.7),
    odptId: id,
  );

  test('GTFS route colors use preserved source station IDs for all four lines', () {
    const expected = {
      'Asakusa': Color(0xFFE8524E),
      'Mita': Color(0xFF0079C2),
      'Shinjuku': Color(0xFF6CBB5A),
      'Oedo': Color(0xFFB6007A),
    };
    for (final entry in expected.entries) {
      final segment = StepSeg(
        stepId: 'gtfs-${entry.key}',
        kind: 'rail',
        title: 'not a route name',
        operatorId: 'toei_subway',
        routeId: '1',
        stops: [
          station('odpt.Station:Toei.${entry.key}.First'),
          station('odpt.Station:Toei.${entry.key}.Second'),
        ],
      );
      expect(ToeiSubwayLineColors.forStep(segment), entry.value);
      expect(segment.routeId, '1');
    }
  });

  test('GTFS rail without source identity is not guessed from its title', () {
    expect(
      ToeiSubwayLineColors.forStep(StepSeg(
        stepId: 'unidentified',
        kind: 'rail',
        title: '浅草線',
        routeId: '1',
        stops: [station('unknown')],
      )),
      isNull,
    );
  });

  test('GTFS rail with contradictory railway identities fails fast', () {
    expect(
      () => ToeiSubwayLineColors.forStep(StepSeg(
        stepId: 'mixed',
        kind: 'rail',
        title: '浅草線',
        routeId: '1',
        stops: [
          station('odpt.Station:Toei.Asakusa.Asakusa'),
          station('odpt.Station:Toei.Oedo.Kuramae'),
        ],
      )),
      throwsStateError,
    );
  });

  test('Metro or bus with Toei station IDs does not inherit Toei colors', () {
    for (final kind in ['rail', 'bus']) {
      expect(
        ToeiSubwayLineColors.forStep(StepSeg(
          stepId: 'other-$kind',
          kind: kind,
          title: '浅草線',
          operatorId: 'tokyo_metro',
          routeId: '1',
          stops: [station('odpt.Station:Toei.Asakusa.Asakusa')],
        )),
        isNull,
      );
    }
  });

  test('non-Toei operator with otherwise matching route is rejected', () {
    expect(
      ToeiSubwayLineColors.forStep(step(
        kind: 'rail',
        operator: 'other_railway',
        route: 'odpt.Railway:Toei.Asakusa',
      )),
      isNull,
    );
  });
}
