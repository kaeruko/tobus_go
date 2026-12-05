import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import '../models/route_map_segment.dart';
import 'display_walk_geometry_service.dart';

/// One display-only state shared by the compact and expanded maps.
/// Geometry changes invalidate requests immediately; UI/adapter notifications
/// are published after the frame, never while another route is building.
class RouteWalkDisplayController extends ChangeNotifier {
  RouteWalkDisplayController({
    List<RouteMapSegment>? geometry,
    String? originPlaceId,
    String? destinationPlaceId,
    ValueNotifier<Map<int, DisplayWalkFacilitySelection>>? selections,
    DisplayWalkGeometryService? service,
  }) : _service = service ?? DisplayWalkGeometryService.shared {
    bindSelections(selections);
    updateGeometry(
      geometry,
      originPlaceId: originPlaceId,
      destinationPlaceId: destinationPlaceId,
    );
  }

  final DisplayWalkGeometryService _service;
  late ValueNotifier<Map<int, DisplayWalkFacilitySelection>> _adapter;
  bool _hasAdapter = false;
  bool _ownsAdapter = false;
  bool _publishingAdapter = false;
  bool _disposed = false;
  bool _notificationPending = false;
  bool _hasGeometry = false;
  int _generation = 0;
  String _geometryKey = '';
  String? _originPlaceId;
  String? _destinationPlaceId;
  List<RouteMapSegment>? _geometry;
  Map<int, DisplayWalkFacilitySelection> _selections = const {};
  final Map<int, DisplayWalkLine> _lines = {};

  String get geometryKey => _geometryKey;
  List<RouteMapSegment>? get geometry => _geometry;
  Map<int, DisplayWalkFacilitySelection> get selections => _selections;
  Map<int, DisplayWalkLine> get lines => Map.unmodifiable(_lines);

  void bindSelections(
    ValueNotifier<Map<int, DisplayWalkFacilitySelection>>? selections,
  ) {
    if (_disposed || (_hasAdapter && identical(selections, _adapter))) return;
    if (_hasAdapter) {
      _adapter.removeListener(_adapterChanged);
      if (_ownsAdapter) _adapter.dispose();
    }
    _ownsAdapter = selections == null;
    _adapter = selections ?? ValueNotifier({});
    _hasAdapter = true;
    _selections = Map.unmodifiable(_adapter.value);
    _adapter.addListener(_adapterChanged);
    if (_hasGeometry) _restart();
  }

  void _adapterChanged() {
    if (_disposed || _publishingAdapter) return;
    _selections = Map.unmodifiable(_adapter.value);
    _restart();
  }

  void setSelections(Map<int, DisplayWalkFacilitySelection> selections) {
    if (_disposed) return;
    _selections = Map.unmodifiable(selections);
    _restart();
  }

  void updateGeometry(
    List<RouteMapSegment>? geometry, {
    String? originPlaceId,
    String? destinationPlaceId,
  }) {
    if (_disposed) return;
    final key = jsonEncode([
      geometry?.map((g) => g.toJson()).toList(),
      originPlaceId,
      destinationPlaceId,
    ]);
    if (_hasGeometry && key == _geometryKey) return;
    if (_hasGeometry) _selections = const {};
    _originPlaceId = originPlaceId;
    _destinationPlaceId = destinationPlaceId;
    _geometry = geometry == null ? null : List.unmodifiable(geometry);
    _geometryKey = key;
    _hasGeometry = true;
    _restart();
  }

  void _restart() {
    final generation = ++_generation;
    _lines.clear();
    final geometry = _geometry;
    // Recompute exact server identities from the current geometry.
    final resolvedSelections = Map<int, DisplayWalkFacilitySelection>.of(
      _selections,
    );
    if (geometry != null) {
      for (var i = 0; i < geometry.length; i++) {
        final segment = geometry[i];
        if (segment.startStationId != null || segment.endStationId != null) {
          if (segment.startFacilityId == null &&
              segment.endFacilityId == null) {
            resolvedSelections.remove(i);
          } else {
            resolvedSelections[i] = (
              startId: segment.startFacilityId,
              endId: segment.endFacilityId,
            );
          }
        }
      }
    }
    _selections = Map.unmodifiable(resolvedSelections);
    final selections = _selections;
    _notifyAfterFrame();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_disposed || generation != _generation) return;
      // Consumers of the legacy adapter may also be other routes. Publish it
      // here rather than synchronously inside updateGeometry/didUpdateWidget.
      if (!mapEquals(_adapter.value, selections)) {
        _publishingAdapter = true;
        try {
          _adapter.value = selections;
        } finally {
          _publishingAdapter = false;
        }
      }
      if (geometry == null) return;
      for (var i = 0; i < geometry.length; i++) {
        final segment = geometry[i];
        if (segment.kind == 'walk' && segment.source != 'openstreetmap') {
          _fetch(i, segment, selections[i], generation);
        }
      }
    });
    WidgetsBinding.instance.ensureVisualUpdate();
  }

  Future<void> _fetch(
    int index,
    RouteMapSegment segment,
    DisplayWalkFacilitySelection? selection,
    int generation,
  ) async {
    if ((segment.startStationId != null && segment.startFacilityId == null) ||
        (segment.endStationId != null && segment.endFacilityId == null)) {
      // Do not retry an unresolved station as an ordinary coordinate request.
      if (!_disposed && generation == _generation) {
        _lines[index] = const DisplayWalkLine('unavailable');
        _notifyAfterFrame();
      }
      return;
    }
    DisplayWalkLine line;
    try {
      line = await _service.getThrough(
        segment.points,
        startFacilityId: selection?.startId,
        endFacilityId: selection?.endId,
        startPlaceId:
            index == 0 &&
                segment.startStationId == null &&
                selection?.startId == null
            ? _originPlaceId
            : null,
        endPlaceId:
            index == _geometry!.length - 1 &&
                segment.endStationId == null &&
                selection?.endId == null
            ? _destinationPlaceId
            : null,
      );
    } catch (error, stackTrace) {
      line = DisplayWalkLine.failed(
        error,
        stackTrace,
        operation: 'RouteWalkDisplayController.getThrough',
      );
    }
    if (_disposed || generation != _generation) return;
    _lines[index] = line;
    _notifyAfterFrame();
  }

  void _notifyAfterFrame() {
    if (_disposed || _notificationPending) return;
    _notificationPending = true;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _notificationPending = false;
      if (!_disposed) notifyListeners();
    });
    WidgetsBinding.instance.ensureVisualUpdate();
  }

  @override
  void dispose() {
    _disposed = true;
    _generation++;
    _adapter.removeListener(_adapterChanged);
    if (_ownsAdapter) _adapter.dispose();
    super.dispose();
  }
}
