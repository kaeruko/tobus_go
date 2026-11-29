import '../models/bus_progress.dart';
import '../models/rail_progress.dart';
import '../models/route_models.dart';
import 'replan_transit_memory.dart';

/// Verified, stop-relative vehicle position for the active ride.
///
/// This is *not* device GPS or proof of the passenger's precise location.
class RideStopPosition {
  final int markerAfterIndex;
  final int passedThroughIndex;
  final int nextStopIndex;
  final bool atStop;

  const RideStopPosition({
    required this.markerAfterIndex,
    required this.passedThroughIndex,
    required this.nextStopIndex,
    required this.atStop,
  });
}

class RideStopPositionResolver {
  const RideStopPositionResolver._();

  static RideStopPosition? resolve({
    required StepSeg segment,
    required List<StopPoint> displayStops,
    required String? currentStepId,
    required BusProgress? busProgress,
    required RailProgress? railProgress,
    required ReplanTransitMemory memory,
    required bool realtimeUnavailable,
  }) {
    if (!segment.isRide) {
      throw StateError('乗車位置を表示する対象が乗車stepではありません: ${segment.stepId}');
    }
    if (busProgress != null && railProgress != null) {
      throw StateError('バスと鉄道の進捗が同時に存在します');
    }

    // A timetable, another service's vehicle, or a stale realtime sample
    // must never become a "you are here" marker.
    if (currentStepId != segment.stepId ||
        realtimeUnavailable ||
        memory.knownOnboardStepId != segment.stepId ||
        memory.ridingTransit?.stepId != segment.stepId) {
      return null;
    }

    if (segment.kind == 'bus') {
      final progress = busProgress;
      if (railProgress != null) {
        throw StateError('バスstepに鉄道の進捗が渡されました: ${segment.stepId}');
      }
      if (progress == null || progress.phase != BusProgressPhase.riding) {
        return null;
      }
      if (progress.stepId != segment.stepId) {
        throw StateError('別のバスの位置が渡されました: ${progress.stepId}');
      }
      final stopId = progress.fromStopId;
      if (stopId == null || stopId.isEmpty) {
        throw StateError('乗車中のバスに直前停留所IDがありません: ${segment.stepId}');
      }
      final matches = <int>[];
      for (var i = 0; i < displayStops.length; i++) {
        if (displayStops[i].stopId == stopId) matches.add(i);
      }
      if (matches.length != 1) {
        throw StateError(
          'バスの直前停留所を表示用停留所列で一意に特定できません: '
          'stepId=${segment.stepId}, stopId=$stopId, matches=${matches.length}',
        );
      }
      final index = matches.single;
      if (!displayStops[index].isInRideRange ||
          index + 1 >= displayStops.length ||
          !displayStops[index + 1].isInRideRange) {
        return null;
      }
      return _fromStatus(index, progress.currentStatus);
    }

    if (segment.kind == 'rail') {
      final progress = railProgress;
      if (busProgress != null) {
        throw StateError('鉄道stepにバスの進捗が渡されました: ${segment.stepId}');
      }
      if (progress == null || progress.phase != RailProgressPhase.riding) {
        return null;
      }
      if (progress.stepId != segment.stepId) {
        throw StateError('別の列車の位置が渡されました: ${progress.stepId}');
      }
      final current = progress.currentStopName?.trim();
      final next = progress.nextStopName?.trim();
      if (current == null || current.isEmpty || next == null || next.isEmpty) {
        return null;
      }

      // Rail stop sequences are not display indices. Match the actual names
      // uniquely; if the two sources disagree, do not guess a position.
      final currentMatches = <int>[];
      final nextMatches = <int>[];
      for (var i = 0; i < displayStops.length; i++) {
        if (displayStops[i].name == current) currentMatches.add(i);
        if (displayStops[i].name == next) nextMatches.add(i);
      }
      if (currentMatches.length != 1 || nextMatches.length != 1 ||
          nextMatches.single != currentMatches.single + 1) {
        return null;
      }
      final index = currentMatches.single;
      if (!displayStops[index].isInRideRange ||
          !displayStops[index + 1].isInRideRange) {
        return null;
      }
      return _fromStatus(index, progress.currentStatus);
    }

    throw StateError('未対応の乗車step種別です: ${segment.kind}');
  }

  static RideStopPosition? _fromStatus(int index, String? status) {
    switch (status) {
      case 'STOPPED_AT':
        return RideStopPosition(
          markerAfterIndex: index,
          passedThroughIndex: index - 1,
          nextStopIndex: index + 1,
          atStop: true,
        );
      case 'IN_TRANSIT_TO':
      case 'INCOMING_AT':
        return RideStopPosition(
          markerAfterIndex: index,
          passedThroughIndex: index,
          nextStopIndex: index + 1,
          atStop: false,
        );
      case null:
        return null;
      default:
        throw StateError('未対応の車両位置statusです: $status');
    }
  }
}
