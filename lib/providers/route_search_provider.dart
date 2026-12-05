import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';

import '../logic/expired_route_research.dart';
import '../models/fare_models.dart';
import '../models/route_models.dart';
import '../models/transport_scope.dart';
import '../services/route_search_service.dart';
import '../services/fare_policy_preferences.dart';
import '../core/city_profile.dart';

class RouteSearchState {
  final String from;
  final String to;
  final String fromName;
  final String toName;
  final String fromNameJa;
  final String toNameJa;
  final String fromNameEn;
  final String toNameEn;
  final String? fromPlaceId;
  final String? toPlaceId;
  final String? pref;
  final Set<String> transportScope;
  bool get busOnly =>
      transportScope.length == 1 &&
      transportScope.contains(TransportServiceId.toeiBus);
  final bool acceptExperimentalTransferModel;
  final DateTime? startTime;
  final bool isLoading;
  final bool hasSearched;
  final String? jobId;
  final List<Candidate> candidates;
  final Candidate? savedRouteReference;

  Candidate? get matchingSavedRoute =>
      savedRouteReference == null || meta?.destinationReachable != true
      ? null
      : matchingRefreshedRoute(savedRouteReference!, candidates);
  final Map<String, FareQuote> fareByCandidateId;
  final RouteMeta? meta;
  final String? errorMessage;
  // Keep the original failure for diagnostics; the UI uses localized copy.
  final Object? error;
  final StackTrace? errorStackTrace;

  const RouteSearchState({
    this.from = '',
    this.to = '',
    this.fromName = '',
    this.toName = '',
    this.fromNameJa = '',
    this.toNameJa = '',
    this.fromNameEn = '',
    this.toNameEn = '',
    this.fromPlaceId,
    this.toPlaceId,
    this.pref,
    this.transportScope = TransportServiceId.legacyDefault,
    this.acceptExperimentalTransferModel = false,
    this.startTime,
    this.isLoading = false,
    this.hasSearched = false,
    this.jobId,
    this.candidates = const [],
    this.savedRouteReference,
    this.fareByCandidateId = const {},
    this.meta,
    this.errorMessage,
    this.error,
    this.errorStackTrace,
  });

  RouteSearchState copyWith({
    String? from,
    String? to,
    String? fromName,
    String? toName,
    String? fromNameJa,
    String? toNameJa,
    String? fromNameEn,
    String? toNameEn,
    String? fromPlaceId,
    String? toPlaceId,
    bool clearFromPlaceId = false,
    bool clearToPlaceId = false,
    String? pref,
    bool? busOnly,
    Set<String>? transportScope,
    bool? acceptExperimentalTransferModel,
    DateTime? startTime,
    bool? isLoading,
    bool? hasSearched,
    String? jobId,
    List<Candidate>? candidates,
    Map<String, FareQuote>? fareByCandidateId,
    RouteMeta? meta,
    String? errorMessage,
    Object? error,
    StackTrace? errorStackTrace,
    bool clearStartTime = false,
    bool clearSavedRouteReference = false,
    bool clearMeta = false,
    bool clearErrorMessage = false,
  }) {
    return RouteSearchState(
      from: from ?? this.from,
      to: to ?? this.to,
      fromName: fromName ?? this.fromName,
      toName: toName ?? this.toName,
      fromNameJa: fromNameJa ?? this.fromNameJa,
      toNameJa: toNameJa ?? this.toNameJa,
      fromNameEn: fromNameEn ?? this.fromNameEn,
      toNameEn: toNameEn ?? this.toNameEn,
      fromPlaceId: clearFromPlaceId ? null : (fromPlaceId ?? this.fromPlaceId),
      toPlaceId: clearToPlaceId ? null : (toPlaceId ?? this.toPlaceId),
      pref: pref ?? this.pref,
      transportScope:
          transportScope ??
          (busOnly == null
              ? this.transportScope
              : busOnly
              ? const {TransportServiceId.toeiBus}
              : TransportServiceId.legacyDefault),
      acceptExperimentalTransferModel:
          acceptExperimentalTransferModel ??
          this.acceptExperimentalTransferModel,
      startTime: clearStartTime ? null : (startTime ?? this.startTime),
      isLoading: isLoading ?? this.isLoading,
      hasSearched: hasSearched ?? this.hasSearched,
      jobId: jobId ?? this.jobId,
      candidates: candidates ?? this.candidates,
      savedRouteReference: clearSavedRouteReference ? null : savedRouteReference,
      fareByCandidateId: fareByCandidateId ?? this.fareByCandidateId,
      meta: clearMeta ? null : (meta ?? this.meta),
      errorMessage: clearErrorMessage
          ? null
          : (errorMessage ?? this.errorMessage),
      error: clearErrorMessage ? null : (error ?? this.error),
      errorStackTrace: clearErrorMessage
          ? null
          : (errorStackTrace ?? this.errorStackTrace),
    );
  }
}

final routeSearchServiceProvider = Provider<RouteSearchService>((ref) {
  return const ApiRouteSearchService();
});

class RouteSearchNotifier extends StateNotifier<RouteSearchState> {
  final RouteSearchService _routeSearchService;

  RouteSearchNotifier(this._routeSearchService)
    : super(const RouteSearchState());

  int _generation = 0;

  // An explicit pass change invalidates any in-flight old-pass result.
  void invalidateForFareSelection() => _changeCriteria(state);

  void setExperimentalTransferConsent(bool value) {
    if (state.acceptExperimentalTransferModel == value) return;
    _generation++;
    state = state.copyWith(
      acceptExperimentalTransferModel: value,
      clearSavedRouteReference: true,
      candidates: const [],
      fareByCandidateId: const {},
      hasSearched: false,
      isLoading: false,
      clearMeta: true,
      clearErrorMessage: true,
    );
  }

  void prepareSavedRoute({
    required String from,
    required String to,
    required String fromName,
    required String toName,
    required String fromNameJa,
    required String toNameJa,
    required String fromNameEn,
    required String toNameEn,
    required DateTime startTime,
    Candidate? savedRouteReference,
    String? preference,
    Set<String>? transportScope,
    bool? acceptExperimentalTransferModel,
  }) {
    if (from.trim().isEmpty || to.trim().isEmpty) {
      throw ArgumentError('保存経路の始点・終点座標は空にできません');
    }
    if (fromName.trim().isEmpty || toName.trim().isEmpty) {
      throw ArgumentError('保存経路の表示名は空にできません');
    }

    _generation++;
    state = RouteSearchState(
      from: from,
      to: to,
      fromName: fromName,
      toName: toName,
      fromNameJa: fromNameJa,
      toNameJa: toNameJa,
      fromNameEn: fromNameEn,
      toNameEn: toNameEn,
      fromPlaceId: savedRouteReference?.originPlaceId,
      toPlaceId: savedRouteReference?.destinationPlaceId,
      pref: preference,
      transportScope: normalizeTransportScope(transportScope, busOnly: false),
      acceptExperimentalTransferModel: acceptExperimentalTransferModel ?? false,
      startTime: startTime,
      savedRouteReference: savedRouteReference,
    );
  }

  void setFrom(
    String from, {
    String? name,
    String? nameJa,
    String? nameEn,
    String? placeId,
  }) {
    _generation++;
    state = state.copyWith(
      from: from,
      fromPlaceId: placeId,
      clearFromPlaceId: placeId == null,
      clearSavedRouteReference: from != state.from,
      fromName: name ?? from,
      fromNameJa: nameJa ?? '',
      fromNameEn: nameEn ?? '',
      isLoading: false,
      hasSearched: false,
      candidates: const [],
      fareByCandidateId: const {},
      clearMeta: true,
      clearErrorMessage: true,
    );
  }

  void setTo(
    String to, {
    String? name,
    String? nameJa,
    String? nameEn,
    String? placeId,
  }) {
    _generation++;
    state = state.copyWith(
      to: to,
      toPlaceId: placeId,
      clearToPlaceId: placeId == null,
      clearSavedRouteReference: to != state.to,
      toName: name ?? to,
      toNameJa: nameJa ?? '',
      toNameEn: nameEn ?? '',
      isLoading: false,
      hasSearched: false,
      candidates: const [],
      fareByCandidateId: const {},
      clearMeta: true,
      clearErrorMessage: true,
    );
  }

  void swapEndpoints() {
    _generation++;
    final current = state;
    state = RouteSearchState(
      from: current.to,
      to: current.from,
      fromPlaceId: current.toPlaceId,
      toPlaceId: current.fromPlaceId,
      fromName: current.toName,
      toName: current.fromName,
      fromNameJa: current.toNameJa,
      toNameJa: current.fromNameJa,
      fromNameEn: current.toNameEn,
      toNameEn: current.fromNameEn,
      pref: current.pref,
      transportScope: current.transportScope,
      acceptExperimentalTransferModel: current.acceptExperimentalTransferModel,
      startTime: current.startTime,
      isLoading: false,
      hasSearched: false,
      candidates: const [],
      fareByCandidateId: const {},
    );
  }

  void setPref(String pref) {
    if (state.pref == pref) return;
    _changeCriteria(state.copyWith(pref: pref));
  }

  void setBusOnly(bool busOnly) {
    if (state.busOnly == busOnly) return;
    _changeCriteria(state.copyWith(busOnly: busOnly));
  }

  void setTransportEnabled(String transport, bool enabled) {
    if (!TransportServiceId.all.contains(transport)) {
      throw ArgumentError.value(transport, 'transport');
    }
    final updated = <String>{...state.transportScope};
    enabled ? updated.add(transport) : updated.remove(transport);
    if (updated.length == state.transportScope.length &&
        updated.containsAll(state.transportScope)) {
      return;
    }
    _changeCriteria(state.copyWith(transportScope: Set.unmodifiable(updated)));
  }

  void setStartTime(DateTime? startTime) {
    if (state.startTime == startTime) return;
    _changeCriteria(
      state.copyWith(startTime: startTime, clearStartTime: startTime == null),
      preserveSavedRoute: true,
    );
  }

  void _changeCriteria(
    RouteSearchState updated, {
    bool preserveSavedRoute = false,
  }) {
    // Invalidate a pending result as soon as the user edits a condition,
    // including while the time picker is still open before another search.
    _generation++;
    state = updated.copyWith(
      clearSavedRouteReference: !preserveSavedRoute,
      isLoading: false,
      hasSearched: false,
      candidates: const [],
      fareByCandidateId: const {},
      clearMeta: true,
      clearErrorMessage: true,
    );
  }

  Future<void> triggerSearch() async {
    _generation++;
    final currentGen = _generation;

    if (state.from.trim().isEmpty ||
        state.to.trim().isEmpty ||
        state.transportScope.isEmpty) {
      state = state.copyWith(
        isLoading: false,
        hasSearched: false,
        candidates: const [],
        fareByCandidateId: const {},
        clearMeta: true,
        clearErrorMessage: true,
      );
      return;
    }

    state = state.copyWith(
      isLoading: true,
      hasSearched: true,
      candidates: const [],
      fareByCandidateId: const {},
      clearMeta: true,
      clearErrorMessage: true,
    );

    try {
      final origin = _parsePoint(state.from, label: '出発地');
      final destination = _parsePoint(state.to, label: '到着地');
      final searchTime = state.startTime ?? DateTime.now();
      final farePolicy =
          sendaiReviewedCoordinatesEnabled && configuredCityKey == 'sendai'
          ? await FarePolicyPreferences.load(configuredCityProfile)
          : null;
      if (_generation != currentGen) return;
      // Pass ownership is never inferred from a missing/old normal setting.
      if (sendaiReviewedCoordinatesEnabled &&
          configuredCityKey == 'sendai' &&
          farePolicy != 'sendai_fureai_pass' &&
          farePolicy != 'sendai_keiro_pass') {
        throw StateError('ふれあい・敬老の乗車証を選択してください');
      }

      final result = await _routeSearchService.search(
        RouteSearchRequest(
          origin: origin,
          destination: destination,
          originName: state.fromNameJa.trim().isNotEmpty
              ? state.fromNameJa
              : state.fromName,
          destinationName: state.toNameJa.trim().isNotEmpty
              ? state.toNameJa
              : state.toName,
          originNameEn: state.fromNameEn,
          originPlaceId: state.fromPlaceId,
          destinationPlaceId: state.toPlaceId,
          destinationNameEn: state.toNameEn,
          startTime: searchTime,
          preference: state.pref ?? 'fewTransfers',
          busOnly: state.busOnly,
          transportScope: state.transportScope,
          farePolicyId: farePolicy,
          // Tokyo has no estimated-transfer toggle. Include its officially
          // connected but unreviewed Metro interchanges using the existing
          // 15-minute allowance; keep the legacy and Sendai scope unchanged.
          acceptExperimentalTransferModel:
              configuredCityKey == 'tokyo' &&
                  state.transportScope.contains(TransportServiceId.tokyoMetro)
              ? true
              : state.acceptExperimentalTransferModel,
        ),
      );

      if (_generation != currentGen) return;

      final reference = state.savedRouteReference;
      final match = reference != null && result.meta.destinationReachable
          ? matchingRefreshedRoute(reference, result.candidates)
          : null;
      final ordered = match == null
          ? result.candidates
          : [match, ...result.candidates.where((c) => !identical(c, match))];
      state = state.copyWith(
        isLoading: false,
        meta: result.meta,
        candidates: ordered,
        fareByCandidateId: result.fareByCandidateId,
        clearErrorMessage: true,
      );
    } catch (e, st) {
      if (_generation != currentGen) return;
      state = state.copyWith(
        isLoading: false,
        candidates: const [],
        fareByCandidateId: const {},
        clearMeta: true,
        errorMessage: e.toString(),
        error: e,
        errorStackTrace: st,
      );
      print('[RouteSearch] Error executing search: $e $st');
    }
  }

  LatLng _parsePoint(String value, {required String label}) {
    final parts = value.split(',');
    if (parts.length != 2) {
      throw FormatException('$labelが不正です (lat,lon形式である必要があります): $value');
    }
    final lat = double.tryParse(parts[0].trim());
    final lon = double.tryParse(parts[1].trim());
    if (lat == null || lon == null) {
      throw FormatException('$labelの座標をパースできません: $value');
    }
    if (lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      throw RangeError('$labelの座標が範囲外です: $value');
    }
    return LatLng(lat, lon);
  }
}

final routeSearchProvider =
    StateNotifierProvider<RouteSearchNotifier, RouteSearchState>((ref) {
      return RouteSearchNotifier(ref.watch(routeSearchServiceProvider));
    });
