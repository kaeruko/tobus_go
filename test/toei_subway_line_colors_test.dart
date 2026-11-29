import 'package:flutter/cupertino.dart';
import 'package:flutter_test/flutter_test.dart';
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
