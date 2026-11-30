import 'package:flutter/cupertino.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/city_profile.dart';
import '../l10n/app_localizations.dart';
import '../l10n/city_localizations.dart';
import '../l10n/transit_name_localizations.dart';
import '../providers/city_profile_provider.dart';
import '../providers/trip_provider.dart';
import '../widgets/app_navigation_bar.dart';
import '../widgets/route_detail_widgets.dart';
import '../widgets/route_map_preview.dart';

/// Read-only overview for both solo and group navigation. It follows the
/// selected trip and leg, and never changes progress or starts a trip.
class TripRouteOverviewPage extends ConsumerWidget {
  final String tripId;
  final int? groupLegIndex;

  const TripRouteOverviewPage({
    super.key,
    required this.tripId,
    this.groupLegIndex,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final city = ref.watch(cityProfileProvider).city;
    final tripAsync = ref.watch(tripRouteProvider(tripId));

    Widget navigationTitle(String title) => city == AppCity.tokyo
        ? cityBrandNavigationTitle(
            city: city,
            fallbackTitle: localizedCityAppName(l10n, city),
          )
        : Text(title);

    return tripAsync.when(
      skipLoadingOnRefresh: false,
      skipLoadingOnReload: false,
      data: (trip) {
        final index = groupLegIndex;
        if (trip.id != tripId ||
            (index == null && (!trip.isSolo || trip.legs.length != 1)) ||
            (index != null &&
                (trip.isSolo || index < 0 || index >= trip.legs.length))) {
          throw StateError(
            'Route overview requires the requested trip and leg: '
            'requested=$tripId, actual=${trip.id}, '
            'type=${trip.tripType}, legs=${trip.legs.length}, legIndex=$index',
          );
        }
        final leg = index == null ? trip.legs.single : trip.legs[index];
        final candidate = leg.candidate;
        return CupertinoPageScaffold(
          navigationBar: buildAppNavigationBar(
            middle: navigationTitle(
              localizedCandidateLines(locale, candidate).join(' → '),
            ),
          ),
          child: SafeArea(
            child: CustomScrollView(
              slivers: [
                const SliverToBoxAdapter(child: SizedBox(height: 8)),
                SliverToBoxAdapter(
                  child: RouteEndpointSummary(candidate: candidate),
                ),
                // Keep Tokyo's overview consistent with the search detail:
                // endpoints, map and individual steps, without duplicate totals.
                if (city != AppCity.tokyo)
                  SliverToBoxAdapter(child: RouteSummary(candidate: candidate)),
                const SliverToBoxAdapter(child: SizedBox(height: 12)),
                if (leg.routeGeometryIsApproximate && candidate.points.isNotEmpty)
                  SliverToBoxAdapter(
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
                      child: Text(l10n.routeGeometryApproximate),
                    ),
                  ),
                SliverToBoxAdapter(
                  child: RouteMapPreview(
                    // Recreate the map camera when a replan changes geometry.
                    key: ValueKey(Object.hashAll(candidate.points)),
                    points: candidate.points,
                    routeGeometry: leg.routeGeometryIsApproximate
                        ? null
                        : candidate.routeGeometry,
                  ),
                ),
                const SliverToBoxAdapter(child: SizedBox(height: 12)),
                SliverPadding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                  sliver: SliverList(
                    delegate: SliverChildBuilderDelegate(
                      (context, index) {
                        if (index.isOdd) {
                          return const SizedBox(height: 8);
                        }
                        final segment = candidate.steps[index ~/ 2];
                        final showTimetable =
                            city == AppCity.tokyo && segment.kind == 'bus';
                        return RouteStepTile.forRoute(
                          context: context,
                          candidate: candidate,
                          stepIndex: index ~/ 2,
                          showTimetable: showTimetable,
                        );
                      },
                      childCount: candidate.steps.isEmpty
                          ? 0
                          : candidate.steps.length * 2 - 1,
                    ),
                  ),
                ),
              ],
            ),
          ),
        );
      },
      loading: () => CupertinoPageScaffold(
        navigationBar: buildAppNavigationBar(
          middle: navigationTitle(l10n.viewFullRoute),
        ),
        child: const Center(child: CupertinoActivityIndicator()),
      ),
      error: (error, stackTrace) => CupertinoPageScaffold(
        navigationBar: buildAppNavigationBar(
          middle: navigationTitle(l10n.viewFullRoute),
        ),
        child: SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Text('tripId=$tripId\n$error'),
          ),
        ),
      ),
    );
  }
}

/// Preserve the existing solo entry point while sharing the implementation.
class SoloTripRoutePage extends TripRouteOverviewPage {
  const SoloTripRoutePage({super.key, required super.tripId});
}
