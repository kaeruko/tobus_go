import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:toeigo/models/route_map_segment.dart';
import 'package:toeigo/services/display_walk_geometry_service.dart';
import 'package:toeigo/services/route_walk_display_controller.dart';

class PendingWalkService extends DisplayWalkGeometryService {
  final requests =
      <
        ({
          List<LatLng> points,
          String? endId,
          Completer<DisplayWalkLine> result,
        })
      >[];
  @override
  Future<DisplayWalkLine> getThrough(
    List<LatLng> points, {
    String? startFacilityId,
    String? endFacilityId,
    String? startPlaceId,
    String? endPlaceId,
  }) {
    final result = Completer<DisplayWalkLine>();
    requests.add((points: points, endId: endFacilityId, result: result));
    return result.future;
  }
}

void main() {
  testWidgets(
    'unexpected service failure retains exception and stack without a line',
    (tester) async {
      final service = PendingWalkService();
      final controller = RouteWalkDisplayController(
        service: service,
        geometry: [
          RouteMapSegment(
            kind: 'walk',
            points: const [LatLng(35, 139), LatLng(35.001, 139.001)],
          ),
        ],
      );
      await tester.pump();
      final error = StateError('walking fixture failure');
      final stack = StackTrace.fromString('original controller walking stack');
      service.requests.single.result.completeError(error, stack);
      await tester.pumpAndSettle();
      final line = controller.lines[0]!;
      expect(line.status, 'unavailable');
      expect(line.points, isNull);
      expect(line.error, same(error));
      expect(
        line.stackTrace.toString(),
        contains('original controller walking stack'),
      );
      controller.dispose();
    },
  );

  testWidgets('route and station generations reject old asynchronous responses', (
    tester,
  ) async {
    final service = PendingWalkService();
    final adapter = ValueNotifier<Map<int, DisplayWalkFacilitySelection>>({
      0: (startId: null, endId: 'osm-stop-area-group-99'),
    });
    const oldPoints = [LatLng(35, 139), LatLng(35.001, 139.001)];
    const newPoints = [LatLng(35, 139), LatLng(35.002, 139.002)];
    final controller = RouteWalkDisplayController(
      service: service,
      selections: adapter,
      geometry: [RouteMapSegment(kind: 'walk', points: oldPoints)],
    );
    await tester.pump();
    expect(service.requests, hasLength(1));
    controller.updateGeometry([
      RouteMapSegment(kind: 'walk', points: newPoints),
    ]);
    // Invalidate old state synchronously, but publish shared notifications safely.
    expect(controller.selections, isEmpty);
    await tester.pump();
    expect(adapter.value, isEmpty);
    expect(service.requests, hasLength(2));
    controller.setSelections({
      0: (startId: null, endId: 'osm-stop-area-group-98'),
    });
    await tester.pump();
    expect(service.requests, hasLength(3));
    service.requests[2].result.complete(
      const DisplayWalkLine('available', newPoints),
    );
    await tester.pumpAndSettle();
    service.requests[0].result.complete(
      const DisplayWalkLine('available', oldPoints),
    );
    service.requests[1].result.complete(
      const DisplayWalkLine('no_ground_match'),
    );
    await tester.pumpAndSettle();
    expect(controller.lines[0]!.points, newPoints);
    expect(controller.selections[0]!.endId, 'osm-stop-area-group-98');
    controller.dispose();
    adapter.dispose();
    await tester.pump();
    expect(tester.takeException(), isNull);
  });

  testWidgets('disposed display does not publish a pending response', (
    tester,
  ) async {
    final service = PendingWalkService();
    final controller = RouteWalkDisplayController(
      service: service,
      geometry: [
        RouteMapSegment(
          kind: 'walk',
          points: const [LatLng(35, 139), LatLng(35.001, 139.001)],
        ),
      ],
    );
    await tester.pump();
    controller.dispose();
    service.requests.single.result.complete(
      const DisplayWalkLine('no_ground_match'),
    );
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });
}
