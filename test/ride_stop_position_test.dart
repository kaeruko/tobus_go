import 'package:flutter_test/flutter_test.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:toeigo/logic/replan_anchor.dart';
import 'package:toeigo/logic/replan_transit_memory.dart';
import 'package:toeigo/logic/ride_stop_position.dart';
import 'package:toeigo/models/bus_progress.dart';
import 'package:toeigo/models/rail_progress.dart';
import 'package:toeigo/models/route_models.dart';

void main() {
  StopPoint stop(String name, String id, {bool inRide = true}) => StopPoint(
    name: name,
    stopId: id,
    point: const LatLng(35.7, 139.8),
    isInRideRange: inRide,
  );

  final fullStops = [
    stop('outside-before', 'outside-before', inRide: false),
    stop('A', 'a'),
    stop('B', 'b'),
    stop('C', 'c'),
    stop('outside-after', 'outside-after', inRide: false),
  ];
  final bus = StepSeg(
    stepId: 'bus-1',
    kind: 'bus',
    title: 'test bus',
    stops: [fullStops[1], fullStops[2], fullStops[3]],
    tripStops: fullStops,
  );
  final railStops = [
    stop('A', 'rail-a'),
    stop('B', 'rail-b'),
    stop('C', 'rail-c'),
  ];
  final rail = StepSeg(
    stepId: 'rail-1',
    kind: 'rail',
    title: 'test rail',
    stops: railStops,
  );

  ReplanTransitMemory onboard(String stepId) => ReplanTransitMemory(
    knownOnboardStepId: stepId,
    ridingTransit: RidingTransitObservation(
      stepId: stepId,
      motion: RidingTransitMotion.inTransit,
      nextPlace: ReplanTransitPlace(
        name: 'C',
        point: const LatLng(35.7, 139.8),
      ),
    ),
  );

  BusProgress busProgress(String? status, {String stepId = 'bus-1'}) =>
      BusProgress(
        stepId: stepId,
        fromStopId: 'b',
        fromStopIndex: 1,
        nextStopId: 'c',
        nextStopIndex: 2,
        phase: BusProgressPhase.riding,
        currentStatus: status,
      );

  RailProgress railProgress(String status, {String currentName = 'B'}) =>
      RailProgress(
        stepId: 'rail-1',
        tripId: 'service-1',
        tripHeadsign: 'test',
        phase: RailProgressPhase.riding,
        boardingSequence: 10,
        destinationSequence: 30,
        lastReachedSequence: 20,
        remainingStops: 1,
        currentStopName: currentName,
        nextStopName: 'C',
        currentStatus: status,
      );

  RideStopPosition? resolveBus({
    BusProgress? progress,
    ReplanTransitMemory? memory,
    String? activeStep = 'bus-1',
    bool unavailable = false,
  }) => RideStopPositionResolver.resolve(
    segment: bus,
    displayStops: fullStops,
    currentStepId: activeStep,
    busProgress: progress ?? busProgress('IN_TRANSIT_TO'),
    railProgress: null,
    memory: memory ?? onboard('bus-1'),
    realtimeUnavailable: unavailable,
  );

  test('moving bus: marker between stops and passed count excludes outside', () {
    final position = resolveBus()!;
    expect(position.markerAfterIndex, 2);
    expect(position.passedThroughIndex, 2);
    expect(position.nextStopIndex, 3);
    expect(position.atStop, isFalse);
    expect(fullStops[0].isInRideRange, isFalse);
    expect(fullStops[4].isInRideRange, isFalse);
  });

  test('bus stopped at a stop does not mark that stop as passed', () {
    final position = resolveBus(progress: busProgress('STOPPED_AT'))!;
    expect(position.markerAfterIndex, 2);
    expect(position.passedThroughIndex, 1);
    expect(position.nextStopIndex, 3);
    expect(position.atStop, isTrue);
  });

  test('no vehicle marker before actual onboard observation', () {
    expect(resolveBus(memory: const ReplanTransitMemory()), isNull);
    expect(resolveBus(activeStep: 'another-ride'), isNull);
    expect(resolveBus(unavailable: true), isNull);
    expect(resolveBus(
      memory: const ReplanTransitMemory(knownOnboardStepId: 'bus-1'),
    ), isNull);
  });

  test('another bus progress is rejected instead of remapped', () {
    expect(() => resolveBus(progress: busProgress(
      'IN_TRANSIT_TO', stepId: 'another-service',
    )), throwsStateError);
  });

  test('rail uses named adjacent stops rather than sequence arithmetic', () {
    final position = RideStopPositionResolver.resolve(
      segment: rail,
      displayStops: railStops,
      currentStepId: 'rail-1',
      busProgress: null,
      railProgress: railProgress('STOPPED_AT'),
      memory: onboard('rail-1'),
      realtimeUnavailable: false,
    )!;
    expect(position.markerAfterIndex, 1);
    expect(position.passedThroughIndex, 0);
    expect(position.nextStopIndex, 2);
    expect(position.atStop, isTrue);
  });

  test('rail stop name mismatch is not guessed from an ordinal', () {
    final position = RideStopPositionResolver.resolve(
      segment: rail,
      displayStops: railStops,
      currentStepId: 'rail-1',
      busProgress: null,
      railProgress: railProgress('IN_TRANSIT_TO', currentName: 'not-in-route'),
      memory: onboard('rail-1'),
      realtimeUnavailable: false,
    );
    expect(position, isNull);
  });

  test('unknown vehicle status fails fast', () {
    expect(() => resolveBus(progress: busProgress('UNKNOWN')), throwsStateError);
  });
}
