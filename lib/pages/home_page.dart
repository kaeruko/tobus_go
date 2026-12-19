import 'package:flutter/cupertino.dart';
import 'package:flutter/foundation.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';

import '../core/app_clock.dart';
import '../core/city_profile.dart';
import '../core/test_banner_policy.dart';
import '../providers/ad_consent_provider.dart';
import '../l10n/app_localizations.dart';
import '../l10n/transit_name_localizations.dart';
import '../l10n/trip_display_localizations.dart';
import '../models/route_models.dart';
import '../models/transport_scope.dart';
import '../widgets/bus_loading_indicator.dart';
import '../widgets/app_navigation_bar.dart';
import '../widgets/place_field.dart';
import '../widgets/route_card.dart';
import '../widgets/route_date_picker_panel.dart';
import '../widgets/route_search_error_notice.dart';
import '../widgets/test_route_banner.dart';
import 'map_picker_page.dart';
import 'route_detail_page.dart';
import '../providers/effective_location_provider.dart';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../providers/route_search_provider.dart';
import '../providers/active_trip_provider.dart';
import '../providers/city_profile_provider.dart';
import '../providers/navigation_provider.dart';
import '../models/trip_models.dart';
import 'leader_mode_page.dart';
import 'trip_page.dart';

import 'package:flutter/material.dart' show Colors, Icons, Tooltip, TooltipTriggerMode;

// UI enum values differ from backend search modes:
// - 'shortTime' is converted to 'time' on the API side
// - 'fewTransfers' is passed through as-is (comfort/乗換少ない優先)
enum Preference { fewTransfers, shortTime }

class RouteSearchPage extends ConsumerStatefulWidget {
  final String title;
  final ValueListenable<int>? tabIndexListenable;
  const RouteSearchPage({
    super.key,
    required this.title,
    this.tabIndexListenable,
  });

  @override
  ConsumerState<RouteSearchPage> createState() => RouteSearchPageState();
}

class RouteSearchPageState extends ConsumerState<RouteSearchPage> {
  // Controllers removed! State is now purely in providers.

  @override
  void initState() {
    super.initState();
    // Refresh active trip on init
    if (ref.read(cityProfileProvider).capabilities.features.groupTrips) {
      Future.microtask(() => ref.read(activeTripProvider.notifier).refresh());
    }
    widget.tabIndexListenable?.addListener(_handleTabChange);
  }

  @override
  void didUpdateWidget(covariant RouteSearchPage oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.tabIndexListenable != widget.tabIndexListenable) {
      oldWidget.tabIndexListenable?.removeListener(_handleTabChange);
      widget.tabIndexListenable?.addListener(_handleTabChange);
    }
  }

  void _handleTabChange() {
    if (widget.tabIndexListenable?.value == 0 &&
        ref.read(cityProfileProvider).capabilities.features.groupTrips) {
      ref.read(activeTripProvider.notifier).refresh();
    }
  }

  void _swapRouteEndpoints() {
    final notifier = ref.read(routeSearchProvider.notifier);
    notifier.swapEndpoints();

    final after = ref.read(routeSearchProvider);
    final ok =
        _isCoordinateOrEmpty(after.from) && _isCoordinateOrEmpty(after.to);
    if (ok) {
      notifier.triggerSearch();
    }
  }

  Future<void> _useEffectiveLocation() async {
    try {
      final effective = await ref.read(effectiveLocationProvider.future);
      if (!mounted) return;

      final l10n = AppLocalizations.of(context);
      final displayName = effective.nameJa == '現在地(設定)'
          ? l10n.currentLocationSetLabel
          : l10n.currentLocationLabel;
      final notifier = ref.read(routeSearchProvider.notifier);
      notifier.setFrom(
        effective.loc,
        name: displayName,
        nameJa: effective.nameJa,
        nameEn: effective.nameEn,
      );

      if (_canAutoSearchAfterEditingFrom()) {
        notifier.triggerSearch();
      }
    } catch (e, st) {
      debugPrint('[RouteSearchPage] 現在地取得エラー: $e');
      debugPrintStack(stackTrace: st);

      if (!mounted) return;

      final l10n = AppLocalizations.of(context);
      await showCupertinoDialog<void>(
        context: context,
        builder: (ctx) => CupertinoAlertDialog(
          title: Text(l10n.currentLocationFailed),
          content: Text('$e'),
          actions: [
            CupertinoDialogAction(
              onPressed: () => Navigator.of(ctx).pop(),
              child: Text(l10n.ok),
            ),
          ],
        ),
      );
    }
  }

  Future<void> _openMap(bool forA) async {
    final l10n = AppLocalizations.of(context);
    final res = await Navigator.of(context).push<LatLng>(
      CupertinoPageRoute(
        builder: (_) => MapPickerPage(
          title: l10n.mapPickerTitle,
          initialCenter: ref.read(cityProfileProvider).key == 'sendai'
              ? const LatLng(38.2601, 140.8815)
              : const LatLng(35.681236, 139.767125),
        ),
      ),
    );
    if (res == null || !mounted) return;
    final s = "${res.latitude},${res.longitude}";
    final displayName = AppLocalizations.of(context).mapSelectedPlace;
    final nameJa = lookupAppLocalizations(const Locale('ja')).mapSelectedPlace;
    final nameEn = lookupAppLocalizations(const Locale('en')).mapSelectedPlace;

    final notifier = ref.read(routeSearchProvider.notifier);
    if (forA) {
      notifier.setFrom(s, name: displayName, nameJa: nameJa, nameEn: nameEn);
      if (_canAutoSearchAfterEditingFrom()) {
        notifier.triggerSearch();
      }
    } else {
      notifier.setTo(s, name: displayName, nameJa: nameJa, nameEn: nameEn);
      if (_canAutoSearchAfterEditingTo()) {
        notifier.triggerSearch();
      }
    }
  }

  void _showTimePicker(DateTime current) {
    final l10n = AppLocalizations.of(context);
    showCupertinoModalPopup(
      context: context,
      builder: (ctx) => RouteDatePickerPanel(
        height: 250,
        child: Column(
          children: [
            SizedBox(
              height: 180,
              child: CupertinoDatePicker(
                mode: CupertinoDatePickerMode.dateAndTime,
                initialDateTime: current,
                use24hFormat: true,
                onDateTimeChanged: (val) {
                  ref.read(routeSearchProvider.notifier).setStartTime(val);
                },
              ),
            ),
            CupertinoButton(
              onPressed: () {
                Navigator.pop(ctx);
                ref.read(routeSearchProvider.notifier).triggerSearch();
              },
              child: Text(l10n.done),
            ),
          ],
        ),
      ),
    );
  }

  bool _isCoordinate(String s) {
    if (s.isEmpty) return false;
    final parts = s.split(',');
    if (parts.length != 2) return false;
    final lat = double.tryParse(parts[0].trim());
    final lon = double.tryParse(parts[1].trim());
    return lat != null && lon != null;
  }

  bool _isCoordinateOrEmpty(String s) {
    final t = s.trim();
    if (t.isEmpty) return true;

    final parts = t.split(',');
    if (parts.length != 2) return false;

    final lat = double.tryParse(parts[0].trim());
    final lon = double.tryParse(parts[1].trim());
    if (lat == null || lon == null) return false;

    if (lat < -90 || lat > 90) return false;
    if (lon < -180 || lon > 180) return false;

    return true;
  }

  bool _canAutoSearchAfterEditingFrom() {
    final rs = ref.read(routeSearchProvider);
    return _isCoordinateOrEmpty(rs.to);
  }

  bool _canAutoSearchAfterEditingTo() {
    final rs = ref.read(routeSearchProvider);
    return _isCoordinateOrEmpty(rs.from);
  }

  String _localizedSearchName({
    required Locale locale,
    required String fallback,
    required String japanese,
    required String english,
  }) {
    final l10n = lookupAppLocalizations(locale);
    if (japanese == '現在地') return l10n.currentLocationLabel;
    if (japanese == '現在地(設定)') return l10n.currentLocationSetLabel;
    if (japanese ==
        lookupAppLocalizations(const Locale('ja')).mapSelectedPlace) {
      return l10n.mapSelectedPlace;
    }
    if (isEnglishTransitLocale(locale) && english.trim().isNotEmpty) {
      return english;
    }
    if (!isEnglishTransitLocale(locale) && japanese.trim().isNotEmpty) {
      return japanese;
    }
    return fallback;
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final rs = ref.watch(routeSearchProvider);
    final features = ref.watch(
      cityProfileProvider.select((profile) => profile.capabilities.features),
    );
    final cityKey = ref.watch(
      cityProfileProvider.select((profile) => profile.key),
    );
    final bannerId = configuredBannerUnitId(cityKey);
    final consentAllowsAds = !configuredAdConsentRequired(cityKey) ||
        ref.watch(adConsentProvider).canRequestAds;
    final showBanner = bannerId != null &&
        consentAllowsAds &&
        ref.watch(tabIndexProvider) == 0 &&
        (ModalRoute.isCurrentOf(context) ?? false) &&
        !rs.isLoading &&
        rs.errorMessage == null &&
        rs.candidates.isNotEmpty &&
        MediaQuery.sizeOf(context).width >= 320;
    final showTokyoTransportControl = cityKey == 'tokyo';
    final showLegacyTransportControl =
        cityKey == 'sendai' && sendaiReviewedCoordinatesEnabled;
    final activeTripAsync = features.groupTrips
        ? ref.watch(activeTripProvider)
        : null;
    final notifier = ref.read(routeSearchProvider.notifier);
    final startTime = rs.startTime ?? appClock.now();

    return GestureDetector(
      behavior: HitTestBehavior.translucent,
      onTap: () {
        // 画面タップでフォーカス解除してキーボードを閉じる
        FocusManager.instance.primaryFocus?.unfocus();
      },
      child: CupertinoPageScaffold(
        navigationBar: buildAppNavigationBar(
          middle: cityBrandNavigationTitle(
            city: ref.watch(cityProfileProvider).city,
            fallbackTitle: widget.title,
          ),
        ),
        child: SafeArea(
          child: Column(
            children: [
              Expanded(
                child: CustomScrollView(
                  slivers: [
                    // Active Trip Card
                    if (activeTripAsync?.value != null &&
                        activeTripAsync!.value!.status != TripStatus.completed &&
                        activeTripAsync.value!.status != TripStatus.cancelled)
                      SliverToBoxAdapter(
                        child: Padding(
                          padding: const EdgeInsets.all(16.0),
                          child: _ActiveTripCard(
                            trip: activeTripAsync.value!,
                            onTap: () {
                              Navigator.push(
                                context,
                                CupertinoPageRoute(
                                  builder: (_) => activeTripAsync.value!.isSolo
                                      ? TripPage(tripId: activeTripAsync.value!.id)
                                      : LeaderModePage(
                                          tripId: activeTripAsync.value!.id,
                                        ),
                                ),
                              ).then((_) {
                                ref.read(activeTripProvider.notifier).refresh();
                              });
                            },
                          ),
                        ),
                      ),

                    SliverToBoxAdapter(
                      child: Column(
                        children: [
                          const SizedBox(height: 8),

                          // Date Time
                          Padding(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 16.0,
                              vertical: 8.0,
                            ),
                            child: GestureDetector(
                              onTap: () => _showTimePicker(startTime),
                              child: Container(
                                width: double.infinity,
                                padding: const EdgeInsets.symmetric(
                                  horizontal: 12,
                                  vertical: 12,
                                ),
                                decoration: BoxDecoration(
                                  color: CupertinoDynamicColor.resolve(
                                    CupertinoColors.systemBackground,
                                    context,
                                  ),
                                  borderRadius: BorderRadius.circular(8),
                                  border: Border.all(
                                    color: CupertinoDynamicColor.resolve(
                                      CupertinoColors.separator,
                                      context,
                                    ),
                                  ),
                                ),
                                child: Wrap(
                                  alignment: WrapAlignment.spaceBetween,
                                  crossAxisAlignment: WrapCrossAlignment.center,
                                  spacing: 12,
                                  runSpacing: 4,
                                  children: [
                                    Text(
                                      l10n.departureDateTime,
                                      style: TextStyle(
                                        fontSize: 14,
                                        color: CupertinoDynamicColor.resolve(
                                          CupertinoColors.label,
                                          context,
                                        ),
                                      ),
                                    ),
                                    Text(
                                      '${startTime.month}/${startTime.day} ${startTime.hour.toString().padLeft(2, '0')}:${startTime.minute.toString().padLeft(2, '0')}',
                                      style: TextStyle(
                                        fontSize: 16,
                                        fontWeight: FontWeight.bold,
                                        color: CupertinoDynamicColor.resolve(
                                          CupertinoColors.systemBlue,
                                          context,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                            ),
                          ),
                          const SizedBox(height: 8),

                          // From
                          Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16.0),
                            child: PlaceField(
                              key: const Key('route-origin'),
                              label: l10n.departureSearch,
                              value: rs.from,
                              displayValue: _localizedSearchName(
                                locale: locale,
                                fallback: rs.fromName,
                                japanese: rs.fromNameJa,
                                english: rs.fromNameEn,
                              ),
                              onChanged: (val, desc) {
                                notifier.setFrom(
                                  val,
                                  name: desc.isNotEmpty ? desc : val,
                                );
                                if (_isCoordinate(val) &&
                                    _canAutoSearchAfterEditingFrom()) {
                                  notifier.triggerSearch();
                                }
                              },
                              onPlaceResolved: (val, desc, nameJa, nameEn, placeId) {
                                notifier.setFrom(
                                  val,
                                  name: desc,
                                  nameJa: nameJa,
                                  nameEn: nameEn,
                                  placeId: placeId,
                                );
                                if (_canAutoSearchAfterEditingFrom()) {
                                  notifier.triggerSearch();
                                }
                              },
                              onCurrentLocationPressed: _useEffectiveLocation,
                            ),
                          ),
                          const SizedBox(height: 4),

                          // Swap & Map
                          Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16.0),
                            child: Row(
                              mainAxisAlignment: MainAxisAlignment.spaceBetween,
                              children: [
                                Row(
                                  children: [
                                    CupertinoButton(
                                      padding: const EdgeInsets.all(8),
                                      child: const Icon(
                                        CupertinoIcons.arrow_up_arrow_down,
                                      ),
                                      onPressed: _swapRouteEndpoints,
                                    ),
                                  ],
                                ),
                                CupertinoButton(
                                  key: const Key('route-map-origin'),
                                  padding: const EdgeInsets.all(8),
                                  child: const Icon(CupertinoIcons.map_pin),
                                  onPressed: () => _openMap(true),
                                ),
                              ],
                            ),
                          ),

                          const SizedBox(height: 8),

                          // To
                          Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16.0),
                            child: PlaceField(
                              key: const Key('route-destination'),
                              label: l10n.arrivalSearch,
                              value: rs.to,
                              displayValue: _localizedSearchName(
                                locale: locale,
                                fallback: rs.toName,
                                japanese: rs.toNameJa,
                                english: rs.toNameEn,
                              ),
                              onChanged: (val, desc) {
                                notifier.setTo(
                                  val,
                                  name: desc.isNotEmpty ? desc : val,
                                );
                                if (_isCoordinate(val) &&
                                    _canAutoSearchAfterEditingTo()) {
                                  notifier.triggerSearch();
                                }
                              },
                              onPlaceResolved: (val, desc, nameJa, nameEn, placeId) {
                                notifier.setTo(
                                  val,
                                  name: desc,
                                  nameJa: nameJa,
                                  nameEn: nameEn,
                                  placeId: placeId,
                                );
                                if (_canAutoSearchAfterEditingTo()) {
                                  notifier.triggerSearch();
                                }
                              },
                            ),
                          ),
                          const SizedBox(height: 4),

                          // Map (To)
                          Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16.0),
                            child: Align(
                              alignment: Alignment.centerRight,
                              child: CupertinoButton(
                                key: const Key('route-map-destination'),
                                padding: const EdgeInsets.all(8),
                                child: const Icon(CupertinoIcons.map_pin),
                                onPressed: () => _openMap(false),
                              ),
                            ),
                          ),

                          const SizedBox(height: 8),

                          if (showTokyoTransportControl) ...[
                            Padding(
                              padding: const EdgeInsets.symmetric(horizontal: 16.0),
                              child: RouteTransportControl(
                                selected: rs.transportScope,
                                onChanged: (transport, enabled) {
                                  notifier.setTransportEnabled(transport, enabled);
                                  if (ref
                                      .read(routeSearchProvider)
                                      .transportScope
                                      .isNotEmpty) {
                                    notifier.triggerSearch();
                                  }
                                },
                              ),
                            ),
                            if (rs.transportScope.isEmpty)
                              Padding(
                                padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
                                child: Text(
                                  l10n.transportSelectionRequired,
                                  key: const Key('transport-selection-required'),
                                  style: const TextStyle(
                                    color: CupertinoColors.systemRed,
                                  ),
                                ),
                              ),
                            const SizedBox(height: 8),
                          ],
                          if (showLegacyTransportControl) ...[
                            Padding(
                              padding: const EdgeInsets.symmetric(horizontal: 16.0),
                              child: LegacyRouteTransportControl(
                                busOnly: rs.busOnly,
                                onValueChanged: (value) {
                                  if (value == null) return;
                                  notifier.setBusOnly(value == 'busOnly');
                                  notifier.triggerSearch();
                                },
                              ),
                            ),
                            const SizedBox(height: 8),
                          ],

                          // Preference
                          Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16.0),
                            child: RoutePreferenceControl(
                              groupValue: rs.pref ?? 'fewTransfers',
                              onValueChanged: (v) {
                                if (v == null) return;
                                notifier.setPref(v);
                                notifier.triggerSearch();
                              },
                            ),
                          ),

                          // Search Button (Optional but useful if auto-search fails or purely manual)
                          Padding(
                            padding: const EdgeInsets.symmetric(horizontal: 16.0),
                            child: SizedBox(
                              width: double.infinity,
                              child: CupertinoButton.filled(
                                key: const Key('route-search-submit'),
                                onPressed:
                                    showTokyoTransportControl &&
                                        rs.transportScope.isEmpty
                                    ? null
                                    : () {
                                        notifier.triggerSearch();
                                      },
                                child: Text(l10n.search),
                              ),
                            ),
                          ),

                          const SizedBox(height: 24),
                        ],
                      ),
                    ),

                    if (rs.meta?.destinationReachable == false &&
                        (rs.meta?.planningNotice == null || rs.candidates.isNotEmpty))
                      SliverToBoxAdapter(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 16.0,
                            vertical: 8.0,
                          ),
                          child: _FallbackNotice(meta: rs.meta!),
                        ),
                      ),

                    if (rs.savedRouteReference != null &&
                        rs.hasSearched &&
                        !rs.isLoading &&
                        rs.errorMessage == null)
                      SliverToBoxAdapter(
                        child: Padding(
                          padding: const EdgeInsets.fromLTRB(16, 4, 16, 8),
                          child: Text(
                            rs.matchingSavedRoute != null
                                ? l10n.savedRouteMatchFound
                                : l10n.savedRouteMatchNotFound,
                            style: const TextStyle(fontWeight: FontWeight.w600),
                          ),
                        ),
                      ),

                    // Loading / Results / Error
                    if (rs.isLoading)
                      SliverFillRemaining(
                        hasScrollBody: false,
                        child: Center(
                          child: Container(
                            width: 160,
                            height: 160,
                            decoration: BoxDecoration(
                              color: CupertinoDynamicColor.resolve(
                                CupertinoColors.systemBackground,
                                context,
                              ),
                              borderRadius: BorderRadius.circular(16),
                              boxShadow: [
                                BoxShadow(
                                  color: CupertinoColors.systemGrey.withOpacity(0.2),
                                  blurRadius: 10,
                                  offset: const Offset(0, 4),
                                ),
                              ],
                            ),
                            child: const FittedBox(
                              fit: BoxFit.scaleDown,
                              child: BusLoadingIndicator(),
                            ),
                          ),
                        ),
                      )
                    else if (rs.errorMessage != null)
                      const SliverFillRemaining(
                        hasScrollBody: false,
                        child: RouteSearchErrorNotice(),
                      )
                    else if (rs.candidates.isEmpty)
                      SliverFillRemaining(
                        hasScrollBody: false,
                        child: Center(
                          child: Text(
                            rs.hasSearched
                                ? l10n.routeNotFound
                                : l10n.selectDepartureAndArrival,
                            style: TextStyle(
                              color: rs.hasSearched
                                  ? CupertinoColors.systemRed
                                  : CupertinoColors.systemGrey,
                            ),
                          ),
                        ),
                      )
                    else
                      SliverList(
                        delegate: SliverChildBuilderDelegate((context, i) {
                          final c = rs.candidates[i];
                          return Padding(
                            padding: const EdgeInsets.symmetric(
                              horizontal: 16.0,
                              vertical: 6.0,
                            ),
                            child: GestureDetector(
                              onTap: () {
                                Navigator.of(context).push(
                                  CupertinoPageRoute(
                                    builder: (_) => RouteDetailPage(
                                      candidate: c,
                                      meta: rs.meta,
                                      fare: rs.fareByCandidateId[c.id],
                                    ),
                                  ),
                                );
                              },
                              child: RouteCard(
                                candidate: c,
                                rank: i + 1,
                                meta: rs.meta,
                                titleTrailing: identical(c, rs.matchingSavedRoute)
                                    ? const Icon(CupertinoIcons.check_mark_circled,
                                        color: CupertinoColors.activeGreen)
                                    : null,
                              ),
                            ),
                          );
                        }, childCount: rs.candidates.length),
                      ),

                    const SliverPadding(padding: EdgeInsets.only(bottom: 24)),
                  ],
                ),
              ),
              if (showBanner)
                RouteBannerSlot(child: TestRouteBanner(adUnitId: bannerId!)),
            ],
          ),
        ),
      ),
    );
  }

  @override
  void dispose() {
    widget.tabIndexListenable?.removeListener(_handleTabChange);
    super.dispose();
  }
}

class RouteTransportControl extends StatelessWidget {
  const RouteTransportControl({
    super.key,
    required this.selected,
    required this.onChanged,
  });

  final Set<String> selected;
  final void Function(String transport, bool enabled) onChanged;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth <= 0) {
          return const SizedBox(height: 28);
        }

        final l10n = AppLocalizations.of(context);
        return Semantics(
          label: l10n.transportSelectionLabel,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                l10n.transportSelectionLabel,
                key: const Key('transport-selection-label'),
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 4),
              Row(
                children: [
                  Expanded(
                    child: _TransportCheckbox(
                      key: const Key('transport-toei-bus'),
                      label: l10n.transportToeiBus,
                      icon: const Text('🚌', style: TextStyle(fontSize: 27)),
                      value: selected.contains(TransportServiceId.toeiBus),
                      onChanged: (value) =>
                          onChanged(TransportServiceId.toeiBus, value),
                    ),
                  ),
                  Expanded(
                    child: _TransportCheckbox(
                      key: const Key('transport-toei-subway'),
                      label: l10n.transportToeiSubway,
                      icon: const Text('🚇', style: TextStyle(fontSize: 27)),
                      value: selected.contains(TransportServiceId.toeiSubway),
                      onChanged: (value) =>
                          onChanged(TransportServiceId.toeiSubway, value),
                    ),
                  ),
                  Expanded(
                    child: _TransportCheckbox(
                      key: const Key('transport-tokyo-metro'),
                      label: l10n.transportTokyoMetro,
                      icon: Image.asset(
                        'assets/images/tokyo_metro_mark.png',
                        width: 30,
                        height: 30,
                      ),
                      value: selected.contains(TransportServiceId.tokyoMetro),
                      onChanged: (value) =>
                          onChanged(TransportServiceId.tokyoMetro, value),
                    ),
                  ),
                ],
              ),
            ],
          ),
        );
      },
    );
  }
}

class LegacyRouteTransportControl extends StatelessWidget {
  const LegacyRouteTransportControl({
    super.key,
    required this.busOnly,
    required this.onValueChanged,
  });

  final bool busOnly;
  final ValueChanged<String?> onValueChanged;

  @override
  Widget build(BuildContext context) {
    return CupertinoSlidingSegmentedControl<String>(
      groupValue: busOnly ? 'busOnly' : 'subwayAndBus',
      children: {
        'subwayAndBus': Text(
          AppLocalizations.of(context).transportSubwayAndBus,
        ),
        'busOnly': Text(AppLocalizations.of(context).transportBusOnly),
      },
      onValueChanged: onValueChanged,
    );
  }
}

class _TransportCheckbox extends StatelessWidget {
  const _TransportCheckbox({
    super.key,
    required this.label,
    required this.icon,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final Widget icon;
  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      label: label,
      checked: value,
      button: true,
      child: Tooltip(
        message: label,
        triggerMode: TooltipTriggerMode.longPress,
        excludeFromSemantics: true,
        child: CupertinoButton(
          padding: EdgeInsets.zero,
          onPressed: () => onChanged(!value),
          child: SizedBox(
            height: 48,
            child: Center(
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Icon(
                    value
                        ? CupertinoIcons.check_mark_circled_solid
                        : CupertinoIcons.circle,
                    size: 22,
                  ),
                  const SizedBox(width: 8),
                  ExcludeSemantics(child: icon),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class RoutePreferenceControl extends StatelessWidget {
  const RoutePreferenceControl({
    super.key,
    required this.groupValue,
    required this.onValueChanged,
  });

  final String groupValue;
  final ValueChanged<String?> onValueChanged;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        if (constraints.maxWidth <= 0) {
          return const SizedBox(height: 28);
        }

        return CupertinoSlidingSegmentedControl<String>(
          groupValue: groupValue,
          // NOTE: Backend expects 'time'/'fast' for fastest route; see
          // RouteSearchNotifier._normalizePreferenceForApi for the mapping
          // from this UI value to the API parameter.
          children: {
            'fewTransfers': Text(
              AppLocalizations.of(context).preferFewTransfers,
            ),
            'shortTime': Text(AppLocalizations.of(context).preferShortTime),
          },
          onValueChanged: onValueChanged,
        );
      },
    );
  }
}

class _FallbackNotice extends StatelessWidget {
  final RouteMeta meta;
  const _FallbackNotice({required this.meta});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final fallbackName = meta.fallbackNodeName;
    final stopName = fallbackName == null
        ? l10n.nearestStop
        : localizedOptionalTransitName(
            locale,
            japanese: fallbackName,
            english: meta.fallbackNodeNameEn,
            field: 'fallback_node_name_en',
            identity: 'route search fallback',
          );
    final walkMinutes = meta.fallbackWalkMinutes;
    final distance = meta.fallbackDistanceM;
    String walkText;
    if (walkMinutes != null) {
      walkText = l10n.walkAboutMinutes(walkMinutes);
    } else if (distance != null) {
      final formatted = distance >= 1000
          ? '${(distance / 1000).toStringAsFixed(1)}km'
          : '${distance.toStringAsFixed(0)}m';
      walkText = l10n.walkAboutDistance(formatted);
    } else {
      walkText = l10n.walkWithinRange;
    }

    final limitText = meta.walkLimitM != null
        ? l10n.walkLimitNotice(meta.walkLimitM!)
        : '';

    return Container(
      decoration: BoxDecoration(
        color: CupertinoColors.systemYellow.withOpacity(0.15),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: CupertinoColors.systemYellow),
      ),
      padding: const EdgeInsets.all(12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(
                CupertinoIcons.exclamationmark_triangle_fill,
                color: CupertinoColors.systemOrange,
              ),
              const SizedBox(width: 8),
              Flexible(
                child: Text(
                  l10n.fallbackTitle,
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    color: CupertinoColors.activeOrange,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 6),
          Text(
            l10n.fallbackBody(l10n.destinationFallback, stopName, walkText),
            style: const TextStyle(fontSize: 14),
          ),
          const SizedBox(height: 4),
          Text(
            l10n.fallbackQuestion(limitText),
            style: const TextStyle(
              color: CupertinoColors.inactiveGray,
              fontSize: 13,
            ),
          ),
        ],
      ),
    );
  }
}

// ★ 追加: ホーム画面に表示する「進行中の旅」カード
class _ActiveTripCard extends StatelessWidget {
  final Trip trip;
  final VoidCallback onTap;

  const _ActiveTripCard({required this.trip, required this.onTap});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final displayTitle = localizedTripTitle(locale, trip);

    return GestureDetector(
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          // 目立つようにグラデーションや色をつける
          gradient: LinearGradient(
            colors: [Colors.orange.shade400, Colors.deepOrange.shade400],
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
          ),
          borderRadius: BorderRadius.circular(16),
          boxShadow: [
            BoxShadow(
              color: Colors.orange.withOpacity(0.3),
              blurRadius: 8,
              offset: const Offset(0, 4),
            ),
          ],
        ),
        child: Row(
          children: [
            const Icon(
              Icons.directions_bus_filled,
              color: Colors.white,
              size: 32,
            ),
            const SizedBox(width: 16),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    trip.isSolo ? l10n.activeSoloTrip : l10n.activeGroupTrip,
                    style: const TextStyle(
                      color: Colors.white70,
                      fontSize: 12,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    displayTitle,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 18,
                      fontWeight: FontWeight.bold,
                    ),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  const SizedBox(height: 4),
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 2,
                        ),
                        decoration: BoxDecoration(
                          color: Colors.white.withOpacity(0.2),
                          borderRadius: BorderRadius.circular(4),
                        ),
                        child: Text(
                          trip.status == TripStatus.planning
                              ? l10n.statusPlanning
                              : l10n.statusTraveling,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 10,
                          ),
                        ),
                      ),
                      if (!trip.isSolo) ...[
                        const SizedBox(width: 8),
                        Text(
                          l10n.participantsActive(trip.participants.length),
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ],
                  ),
                ],
              ),
            ),
            const Icon(
              Icons.arrow_forward_ios,
              color: Colors.white54,
              size: 16,
            ),
          ],
        ),
      ),
    );
  }
}
