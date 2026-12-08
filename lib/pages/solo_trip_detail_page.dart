import 'package:flutter/cupertino.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/app_clock.dart';
import '../l10n/app_localizations.dart';
import '../l10n/transit_name_localizations.dart';
import '../l10n/trip_display_localizations.dart';
import '../models/route_models.dart';
import '../models/trip_models.dart';
import '../providers/navigation_provider.dart';
import '../providers/route_search_provider.dart';
import '../widgets/app_navigation_bar.dart';
import '../widgets/history_schedule_entry_card.dart';
import '../widgets/route_detail_widgets.dart';
import '../widgets/route_map_preview.dart';

class SoloTripDetailPage extends ConsumerWidget {
  final Trip trip;

  const SoloTripDetailPage({super.key, required this.trip});

  void _planAgain(BuildContext context, WidgetRef ref, Candidate candidate) {
    final origin = candidate.originCoords;
    final destination = candidate.destinationCoords;
    if (origin == null || destination == null) {
      throw StateError(
        '履歴経路に再検索用の始点・終点座標がありません: '
        'candidateId=${candidate.id}, '
        'originCoords=$origin, destinationCoords=$destination',
      );
    }

    final originJa = candidate.originName?.trim();
    final destinationJa = candidate.destinationName?.trim();
    if (originJa == null || originJa.isEmpty) {
      throw StateError('履歴経路に出発地名がありません: candidateId=${candidate.id}');
    }
    if (destinationJa == null || destinationJa.isEmpty) {
      throw StateError('履歴経路に到着地名がありません: candidateId=${candidate.id}');
    }

    final originEn = candidate.originNameEn?.trim();
    final destinationEn = candidate.destinationNameEn?.trim();
    final english = isEnglishTransitLocale(Localizations.localeOf(context));
    final originDisplay = english && originEn != null && originEn.isNotEmpty
        ? originEn
        : originJa;
    final destinationDisplay =
        english && destinationEn != null && destinationEn.isNotEmpty
        ? destinationEn
        : destinationJa;
    final preference = candidate.preference?.trim();

    ref
        .read(routeSearchProvider.notifier)
        .prepareSavedRoute(
          from: '${origin.latitude},${origin.longitude}',
          to: '${destination.latitude},${destination.longitude}',
          fromName: originDisplay,
          toName: destinationDisplay,
          fromNameJa: originJa,
          toNameJa: destinationJa,
          fromNameEn: originEn ?? '',
          toNameEn: destinationEn ?? '',
          startTime: appClock.now(),
          savedRouteReference: candidate,
          preference: preference == null || preference.isEmpty
              ? null
              : preference,
          transportScope: candidate.transportScope,
          acceptExperimentalTransferModel:
              candidate.acceptExperimentalTransferModel,
        );

    Navigator.of(context).popUntil((route) => route.isFirst);
    requestSearchTabRoot(ref);
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final tripTitle = localizedSoloTripTitle(locale, trip);
    if (!trip.isSolo || trip.legs.length != 1) {
      throw StateError(
        'SoloTripDetailPage requires a single-leg solo trip: '
        'tripId=${trip.id}, type=${trip.tripType.name}, legs=${trip.legs.length}',
      );
    }
    final candidate = trip.legs.single.candidate;
    final routePoints = candidate.points;

    return CupertinoPageScaffold(
      navigationBar: buildAppNavigationBar(
        middle: Text(l10n.soloTripDetailTitle),
      ),
      child: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.symmetric(vertical: 8),
                children: [
                  RouteEndpointSummary(candidate: candidate),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          tripTitle,
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${_formatDate(trip.date)} · '
                          '${_phaseLabel(l10n, trip.travelPhase)}',
                          style: const TextStyle(
                            fontSize: 13,
                            color: CupertinoColors.systemGrey,
                          ),
                        ),
                      ],
                    ),
                  ),
                  if (routePoints.isNotEmpty)
                    RouteMapPreview(
                      key: ValueKey(Object.hashAll(routePoints)),
                      points: routePoints,
                      routeGeometry: trip.legs.single.routeGeometryIsApproximate
                          ? null
                          : candidate.routeGeometry,
                      showOpenButton: false,
                      interactive: true,
                      openExternalOnTap: false,
                      rotateGesturesEnabled: false,
                      tiltGesturesEnabled: false,
                    ),
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
                    child: Text(
                      l10n.soloTripRouteAndSchedule,
                      style: const TextStyle(
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: Column(
                      children: [
                        for (final entry in trip.schedule)
                          HistoryScheduleEntryCard(trip: trip, entry: entry),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
              child: CupertinoButton.filled(
                key: const ValueKey('history-plan-route-button'),
                onPressed: () => _planAgain(context, ref, candidate),
                child: Text(l10n.planSavedRoute),
              ),
            ),
          ],
        ),
      ),
    );
  }

  static String _formatDate(DateTime value) =>
      '${value.year}/${value.month}/${value.day}';

  static String _phaseLabel(AppLocalizations l10n, TravelPhase phase) {
    switch (phase) {
      case TravelPhase.planning:
        return l10n.travelPhasePlanning;
      case TravelPhase.active:
        return l10n.travelPhaseActive;
      case TravelPhase.completed:
        return l10n.travelPhaseCompleted;
      case TravelPhase.cancelled:
        return l10n.travelPhaseCancelled;
    }
  }
}
