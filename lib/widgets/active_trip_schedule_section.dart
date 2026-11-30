import 'package:flutter/material.dart';

import '../l10n/app_localizations.dart';
import '../l10n/trip_display_localizations.dart';
import '../logic/active_trip_navigation_schedule.dart';
import '../models/trip_models.dart';
import '../pages/ride_stops_navigation.dart';
import '../pages/solo_trip_route_page.dart';
import '../providers/member_mode_provider.dart';
import 'trip_schedule_window_card.dart';

/// Shared navigation schedule: identical layout and detail affordances for
/// solo and group. Progress and lifecycle remain owned by the caller.
class ActiveTripScheduleSection extends StatelessWidget {
  final Trip trip;
  final MemberUiState uiState;
  final bool completed;

  const ActiveTripScheduleSection({
    super.key,
    required this.trip,
    required this.uiState,
    this.completed = false,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final totalCount = navigationScheduleForTrip(trip).length;
    final activeLabel = switch (uiState.activeLabel) {
      'いま' => l10n.scheduleNow,
      'つぎ' => l10n.scheduleNext,
      'そのうち' => l10n.scheduleLater,
      _ => throw StateError(
        'Unsupported schedule active label: ${uiState.activeLabel}',
      ),
    };
    return TripScheduleWindowCard(
      title: l10n.currentRoute,
      resolvedEntry: uiState.resolvedEntry,
      entries: uiState.windowEntries,
      completedCount: completed ? totalCount : uiState.completedCount,
      totalCount: totalCount,
      activeLabel: activeLabel,
      counterLabelBuilder: (completedCount, totalCount) {
        if (totalCount == null) {
          throw StateError('予定ウィンドウにtotalCountがありません');
        }
        return l10n.stepCounter(completedCount, totalCount);
      },
      appearance: TripScheduleWindowAppearance.listTiles,
      entryLabelBuilder: (entry) => trip.isSolo
          ? localizedSoloScheduleEntryCompactLabel(
              locale, trip: trip, entry: entry,
            )
          : localizedGroupScheduleEntryLabel(
              locale, trip: trip, entry: entry,
            ),
      emptyLabel: trip.isSolo ? null : l10n.groupScheduleAllCompleted,
      entryTapEnabled: (entry) => canOpenScheduleEntryDetails(
        trip: trip,
        entry: entry,
      ),
      onTapEntry: (entry) => openScheduleEntryDetails(
        context: context,
        trip: trip,
        entry: entry,
      ),
    );
  }
}

/// Opens the current leg only. The group guide remains the separate overview
/// of the whole outing (including the return leg and non-route events).
class ActiveTripFullRouteButton extends StatelessWidget {
  final Trip trip;

  const ActiveTripFullRouteButton({super.key, required this.trip});

  @override
  Widget build(BuildContext context) {
    return OutlinedButton.icon(
      key: const ValueKey('active-trip-full-route'),
      onPressed: () {
        final Widget page;
        if (trip.isSolo) {
          page = SoloTripRoutePage(tripId: trip.id);
        } else {
          resolveGroupActiveLeg(trip);
          page = TripRouteOverviewPage(
            tripId: trip.id,
            groupLegIndex: trip.activeLegIndex,
          );
        }
        Navigator.of(context).push(MaterialPageRoute(builder: (_) => page));
      },
      icon: const Icon(Icons.route),
      label: Text(AppLocalizations.of(context).viewFullRoute),
    );
  }
}
