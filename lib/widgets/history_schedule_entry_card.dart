import 'package:flutter/cupertino.dart';

import '../l10n/app_localizations.dart';
import '../l10n/transit_name_localizations.dart';
import '../l10n/trip_display_localizations.dart';
import '../models/group_models.dart';
import '../models/trip_models.dart';
import '../pages/ride_stops_navigation.dart';
import 'route_detail_widgets.dart';

/// Keep both kinds of completed trip history on the same schedule UI.
class HistoryScheduleEntryCard extends StatelessWidget {
  final Trip trip;
  final ScheduleEntry entry;

  const HistoryScheduleEntryCard({
    super.key,
    required this.trip,
    required this.entry,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final canOpen = canOpenScheduleEntryDetails(trip: trip, entry: entry);
    final description = trip.isSolo
        ? _localizedDescription(l10n, locale, entry)
        : localizedGroupScheduleEntryDescription(
            locale, trip: trip, entry: entry,
          );
    final card = RouteDetailStepCard(
      icon: _entryIcon(entry),
      title: trip.isSolo
          ? localizedSoloScheduleEntryLabel(locale, trip: trip, entry: entry)
          : localizedGroupScheduleEntryLabel(locale, trip: trip, entry: entry),
      time: _formatTime(entry.plannedAt),
      subtitle: description == null || description.isEmpty ? null : description,
      showChevron: canOpen,
    );
    if (!canOpen) return card;
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: () => openScheduleEntryDetails(
        context: context,
        trip: trip,
        entry: entry,
      ),
      child: card,
    );
  }

  static String _formatTime(DateTime value) =>
      '${value.hour.toString().padLeft(2, '0')}:${value.minute.toString().padLeft(2, '0')}';

  static String? _localizedDescription(
    AppLocalizations l10n,
    Locale locale,
    ScheduleEntry entry,
  ) {
    if (entry.description.isEmpty) return null;
    if (isEnglishTransitLocale(locale) &&
        entry.generatedBy == ScheduleEntrySource.route &&
        entry.itemKind == ScheduleEntryKind.goal) {
      return l10n.navTripEndedSub;
    }
    return entry.description;
  }

  Widget _entryIcon(ScheduleEntry entry) {
    final stepId = entry.routeStepId;
    if (entry.generatedBy == ScheduleEntrySource.route && stepId != null) {
      final step = trip.stepsById[stepId];
      if (step == null) {
        throw StateError(
          'History entry references an unknown step: '
          'entryId=${entry.id}, stepId=$stepId',
        );
      }
      return RouteStepIcon(kind: step.kind);
    }
    final (icon, color) = switch (entry.itemKind) {
      ScheduleEntryKind.meeting =>
        (CupertinoIcons.person_2, CupertinoColors.systemGrey),
      ScheduleEntryKind.departure =>
        (CupertinoIcons.location_solid, CupertinoColors.activeBlue),
      ScheduleEntryKind.ride =>
        (CupertinoIcons.bus, CupertinoColors.activeBlue),
      ScheduleEntryKind.walk =>
        (CupertinoIcons.paw_solid, CupertinoColors.activeOrange),
      ScheduleEntryKind.arrival =>
        (CupertinoIcons.check_mark_circled, CupertinoColors.activeGreen),
      ScheduleEntryKind.goal =>
        (CupertinoIcons.flag_fill, CupertinoColors.activeGreen),
      ScheduleEntryKind.event =>
        (CupertinoIcons.calendar, CupertinoColors.systemGrey),
    };
    return Container(
      width: 36,
      height: 36,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.15),
        shape: BoxShape.circle,
      ),
      child: Icon(icon, color: color),
    );
  }
}
