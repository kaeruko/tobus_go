import 'package:flutter/cupertino.dart';

import '../l10n/app_localizations.dart';
import '../l10n/trip_display_localizations.dart';
import '../models/leg_models.dart';
import '../models/trip_models.dart';
import '../services/user_service.dart';
import '../widgets/app_navigation_bar.dart';
import '../widgets/history_schedule_entry_card.dart';
import '../widgets/route_detail_widgets.dart';
import '../widgets/route_map_preview.dart';
import 'trip_report_page.dart';

class GroupTripDetailPage extends StatelessWidget {
  final Trip trip;

  const GroupTripDetailPage({super.key, required this.trip});

  @override
  Widget build(BuildContext context) {
    if (trip.isSolo || trip.travelPhase != TravelPhase.completed) {
      throw StateError(
        'GroupTripDetailPage requires a completed group trip: ${trip.id}',
      );
    }
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final isLeader = UserService().currentUserId == trip.leaderId;
    final start = trip.actualDepartureAt ?? trip.plannedDepartureAt;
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
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 4, 16, 12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          localizedTripTitle(locale, trip),
                          style: const TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${trip.date.year}/${trip.date.month}/${trip.date.day} · '
                          '${l10n.travelPhaseCompleted}',
                          style: const TextStyle(
                            fontSize: 13,
                            color: CupertinoColors.systemGrey,
                          ),
                        ),
                        const SizedBox(height: 8),
                        Text(l10n.navTripEndedSub),
                        if (start != null) ...[
                          const SizedBox(height: 8),
                          Text('${l10n.groupReportStart}: ${_time(start)}'),
                        ],
                        const SizedBox(height: 8),
                        Text(
                          l10n.historyParticipants(trip.participants.length),
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                        Text(trip.participants.map((p) => p.name).join('、')),
                      ],
                    ),
                  ),
                  for (var index = 0; index < trip.legs.length; index++) ...[
                    if (trip.legs[index].direction == LegDirection.outbound ||
                        trip.legs[index].direction == LegDirection.inbound)
                      Padding(
                        padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
                        child: Text(
                          trip.legs[index].direction == LegDirection.outbound
                              ? l10n.groupOutbound
                              : l10n.groupInbound,
                          style: const TextStyle(fontWeight: FontWeight.w600),
                        ),
                      ),
                    RouteEndpointSummary(
                      candidate: trip.legs[index].candidate,
                    ),
                    if (trip.legs[index].candidate.points.isNotEmpty)
                      RouteMapPreview(
                        key: ValueKey('history-group-map:$index'),
                        points: trip.legs[index].candidate.points,
                        routeGeometry: trip.legs[index].routeGeometryIsApproximate
                            ? null
                            : trip.legs[index].candidate.routeGeometry,
                        showOpenButton: false,
                        interactive: true,
                        openExternalOnTap: false,
                        rotateGesturesEnabled: false,
                        tiltGesturesEnabled: false,
                      ),
                    const SizedBox(height: 12),
                  ],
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
                  if (isLeader)
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      child: CupertinoButton(
                        key: const ValueKey('group-trip-open-report'),
                        onPressed: () => Navigator.of(context).push(
                          CupertinoPageRoute(
                            builder: (_) => TripReportPage(trip: trip),
                          ),
                        ),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Icon(CupertinoIcons.doc_text),
                            const SizedBox(width: 8),
                            Flexible(child: Text(l10n.groupReportTitle)),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 12),
              child: CupertinoButton.filled(
                key: const ValueKey('group-history-close-button'),
                onPressed: () => Navigator.of(context).pop(),
                child: Text(l10n.close),
              ),
            ),
          ],
        ),
      ),
    );
  }

  static String _time(DateTime value) =>
      '${value.hour.toString().padLeft(2, '0')}:${value.minute.toString().padLeft(2, '0')}';
}
