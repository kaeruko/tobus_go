import 'package:flutter/cupertino.dart';
import '../widgets/route_date_picker_panel.dart';
import 'package:google_maps_flutter/google_maps_flutter.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../core/app_clock.dart';
import '../core/city_profile.dart';
import '../core/usage_analytics.dart';
import '../logic/solo_trip_factory.dart';
import '../logic/expired_route_research.dart';
import '../l10n/app_localizations.dart';
import '../l10n/city_localizations.dart';
import '../l10n/transit_name_localizations.dart';
import '../l10n/trip_display_localizations.dart';
import '../models/route_models.dart';
import '../models/fare_models.dart';
import '../models/transport_scope.dart';
import '../providers/city_profile_provider.dart';
import '../providers/navigation_provider.dart';
import '../providers/route_search_provider.dart';
import '../providers/saved_routes_provider.dart';
import '../models/leg_models.dart';
import '../models/group_models.dart';
import '../providers/trip_draft_provider.dart';
import '../services/trip_service.dart';
import '../models/trip_models.dart';
import 'leader_mode_page.dart';
import '../services/route_search_service.dart';
import '../services/fare_policy_preferences.dart';
import '../widgets/bus_loading_indicator.dart';
import '../widgets/app_navigation_bar.dart';
import '../widgets/route_map_preview.dart';
import '../widgets/route_detail_widgets.dart';
import '../widgets/route_card.dart';
import 'trip_page.dart';
import 'active_route_page.dart';

// --- メインの画面 ---
class RouteDetailPage extends ConsumerStatefulWidget {
  final Candidate candidate;
  final bool isReturnSelection;
  final bool fromSavedRoute;
  final RouteMeta? meta;
  final FareQuote? fare;

  const RouteDetailPage({
    super.key,
    required this.candidate,
    this.isReturnSelection = false,
    this.fromSavedRoute = false,
    this.meta,
    this.fare,
  });

  @override
  ConsumerState<RouteDetailPage> createState() => _RouteDetailPageState();
}

class _RouteDetailPageState extends ConsumerState<RouteDetailPage> {
  // 再検索用の日時
  DateTime _searchTime = appClock.now();
  // 帰り検索用の日時 (デフォルトは現在時刻だが、ユーザー操作で変更可能)
  DateTime _returnSearchTime = appClock.now();
  // TripDraftService removed
  late final TripService _tripService;

  Trip? _activeTrip; // アクティブな旅の情報
  Trip? _conflictingTrip; // 期間が重複する旅
  bool _isLoadingTrip = true;
  bool _isCreatingSolo = false;

  // 帰り検索フォームの表示フラグ
  bool _isReturnSearchVisible = false;

  bool get _isReturnSelection => widget.isReturnSelection;

  @override
  void initState() {
    super.initState();
    UsageAnalytics.trackRouteDetail();
    if (widget.candidate.planningJourney != null) {
      _searchTime = widget.candidate.sendaiPlanningDeparture;
    }
    if (widget.fromSavedRoute) {
      _isLoadingTrip = false;
    } else if (ref.read(cityProfileProvider).capabilities.features.groupTrips) {
      _tripService = TripService();
      _checkActiveTrip();
    } else {
      _isLoadingTrip = false;
    }
  }

  Future<void> _checkActiveTrip() async {
    try {
      final activeTrip = await _tripService.getActiveTrip();
      final futureTrips = await _tripService.getFutureTrips();

      Trip? overlap;

      // お出かけグループ作成直前（帰りの選択中）の場合のみ重複チェックを行う
      if (widget.isReturnSelection) {
        final draft = ref.read(tripDraftProvider);
        final outbound = draft.outbound;

        if (outbound != null && outbound.departureDate != null) {
          final start = outbound.departureDate!;
          // 帰りの到着時刻（または出発+所要時間）を終了時刻とする
          final returnArrival =
              widget.candidate.departureDate?.add(
                Duration(minutes: widget.candidate.totalTime),
              ) ??
              start.add(const Duration(hours: 3)); // フォールバック

          final end = returnArrival;

          // 自分以外のTripとの重複を確認 (activeTripと同じIDなら除外したいが、activeTripは既に別枠で表示されるため、ここでは「active以外」もチェックすべき)
          // ただし _activeTrip != null の場合はUI側でそちらが優先表示されるため、実質的には activeTrip == null のケースで overlap が効く

          for (final trip in futureTrips) {
            // 既に完了・キャンセル済みは除外 (getFutureTripsは planning/active のみ返すはずだが念のため)
            if (trip.status == TripStatus.completed ||
                trip.status == TripStatus.cancelled)
              continue;

            if (_isOverlap(trip, start, end)) {
              overlap = trip;
              break;
            }
          }
        }
      }

      if (mounted) {
        setState(() {
          _activeTrip = activeTrip;
          _conflictingTrip = overlap;
          _isLoadingTrip = false;
        });
      }
    } catch (e) {
      print("Error checking active trip: $e");
      if (mounted) {
        setState(() {
          _isLoadingTrip = false;
        });
      }
    }
  }

  bool _isOverlap(Trip trip, DateTime newStart, DateTime newEnd) {
    final tripStart = trip.plannedDepartureAt ?? trip.date;
    final tripEnd = _getTripEndTime(trip);

    // Overlap logic: (StartA < EndB) and (EndA > StartB)
    return newStart.isBefore(tripEnd) && newEnd.isAfter(tripStart);
  }

  DateTime _getTripEndTime(Trip trip) {
    // スケジュールの最後
    if (trip.schedule.isNotEmpty) {
      // 最後の予定 + 余裕を見て30分?
      // 厳密にはスケジュールのdurationが不明な場合が多いが、plannedAtを基準にする
      final last = trip.schedule
          .map((e) => e.plannedAt)
          .reduce((a, b) => a.isAfter(b) ? a : b);
      return last.add(const Duration(minutes: 60)); // 仮で1時間
    }

    // 経路情報から推測
    if (trip.legs.isNotEmpty) {
      // 最後のLeg
      // LegにはCandidateがあるはず
      // しかしTripモデルのLeg構造を要確認。
      // ここでは簡易的に、出発 + 3時間としておく、もしくは
      // 正確には trip.legs.last.candidate... だがデータ構造が深い
    }

    return (trip.plannedDepartureAt ?? trip.date).add(
      const Duration(hours: 3),
    ); // デフォルト3時間
  }

  // 保存状態の判定ロジック (helper)
  bool _checkIsSaved(List<Candidate> savedRoutes) {
    return savedRoutes.any((e) => _isSameRoute(e, widget.candidate));
  }

  String _originLabel(Candidate candidate) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final direct = candidate.originName?.trim();
    if (direct != null && direct.isNotEmpty && direct != '出発地') {
      return direct;
    }
    if (candidate.steps.isNotEmpty) {
      final first = candidate.steps.first;
      if (first.isRide) return localizedRideFromName(locale, first);
      final english = first.fromNameEn?.trim();
      if (isEnglishTransitLocale(locale) &&
          english != null &&
          english.isNotEmpty) {
        return english;
      }
      final value = first.fromName?.trim();
      if (value != null && value.isNotEmpty && value != '出発地') return value;
    }
    return l10n.originFallback;
  }

  String _destinationLabel(Candidate candidate) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final direct = candidate.destinationName?.trim();
    if (direct != null && direct.isNotEmpty && direct != '目的地') {
      return direct;
    }
    if (candidate.steps.isNotEmpty) {
      final last = candidate.steps.last;
      if (last.isRide) return localizedRideToName(locale, last);
      final english = last.toNameEn?.trim();
      if (isEnglishTransitLocale(locale) &&
          english != null &&
          english.isNotEmpty) {
        return english;
      }
      final value = last.toName?.trim();
      if (value != null && value.isNotEmpty && value != '目的地') return value;
    }
    return l10n.destinationFallback;
  }

  // 経路が同じか判定するヘルパー
  bool _isSameRoute(Candidate a, Candidate b) {
    if (a.id != b.id) return false;
    if (a.points.isEmpty || b.points.isEmpty) return false;
    final sameStart =
        a.points.first.latitude == b.points.first.latitude &&
        a.points.first.longitude == b.points.first.longitude;
    final sameEnd =
        a.points.last.latitude == b.points.last.latitude &&
        a.points.last.longitude == b.points.last.longitude;
    return sameStart && sameEnd;
  }

  void _toggleBookmark(bool isSaved) {
    if (isSaved) {
      _showDeleteDialog();
    } else {
      ref.read(savedRoutesProvider.notifier).add(widget.candidate);
      _showSavedDialog();
    }
  }

  void _showDeleteDialog() {
    final l10n = AppLocalizations.of(context);
    showCupertinoDialog(
      context: context,
      builder: (ctx) => CupertinoAlertDialog(
        title: Text(l10n.deleteBookmarkTitle),
        content: Text(l10n.deleteBookmarkMessage),
        actions: [
          CupertinoDialogAction(
            child: Text(l10n.cancel),
            onPressed: () => Navigator.pop(ctx),
          ),
          CupertinoDialogAction(
            isDestructiveAction: true,
            child: Text(l10n.delete),
            onPressed: () {
              Navigator.pop(ctx);
              ref
                  .read(savedRoutesProvider.notifier)
                  .removeWhere((e) => _isSameRoute(e, widget.candidate));
            },
          ),
        ],
      ),
    );
  }

  void _showSavedDialog() {
    final l10n = AppLocalizations.of(context);
    showCupertinoDialog(
      context: context,
      builder: (ctx) => CupertinoAlertDialog(
        title: Text(l10n.savedTitle),
        content: Text(l10n.savedToMyRoute),
        actions: [
          CupertinoDialogAction(
            child: Text(l10n.ok),
            onPressed: () => Navigator.pop(ctx),
          ),
        ],
      ),
    );
  }

  void _setDirection(LegDirection direction) {
    try {
      ref
          .read(tripDraftProvider.notifier)
          .setRoute(direction, widget.candidate);
    } on StateError catch (e) {
      _showDuplicateRouteAlert(e.message);
    }
  }

  String _routeLabel(Candidate? candidate) {
    if (candidate == null) return AppLocalizations.of(context).notSelected;
    return localizedCandidateLines(
      Localizations.localeOf(context),
      candidate,
    ).join(' → ');
  }

  void _showDuplicateRouteAlert(String message) {
    final l10n = AppLocalizations.of(context);
    showCupertinoDialog(
      context: context,
      builder: (ctx) => CupertinoAlertDialog(
        title: Text(l10n.chooseDifferentRoute),
        content: Text(message),
        actions: [
          CupertinoDialogAction(
            child: Text(l10n.ok),
            onPressed: () => Navigator.pop(ctx),
          ),
        ],
      ),
    );
  }

  void _planSavedRoute() {
    if (!widget.fromSavedRoute) {
      throw StateError('保存経路以外から保存経路検索が呼ばれました');
    }

    final candidate = widget.candidate;
    final origin = candidate.originCoords;
    final destination = candidate.destinationCoords;
    if (origin == null || destination == null) {
      throw StateError(
        '保存経路に検索用の始点・終点座標がありません: '
        'candidateId=${candidate.id}, '
        'originCoords=$origin, destinationCoords=$destination',
      );
    }

    final originJa = candidate.originName?.trim();
    final destinationJa = candidate.destinationName?.trim();
    if (originJa == null || originJa.isEmpty) {
      throw StateError('保存経路に出発地名がありません: candidateId=${candidate.id}');
    }
    if (destinationJa == null || destinationJa.isEmpty) {
      throw StateError('保存経路に到着地名がありません: candidateId=${candidate.id}');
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

  Widget _roundTripComposer() {
    final l10n = AppLocalizations.of(context);
    final draftState = ref.watch(tripDraftProvider);
    final outbound = draftState.outbound;
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16.0, vertical: 8.0),
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: CupertinoColors.systemGroupedBackground,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (_isReturnSelection && outbound != null) ...[
              _selectedOutboundSummary(outbound),
              const SizedBox(height: 12),
            ],
            if (widget.fromSavedRoute) ...[
              SizedBox(
                width: double.infinity,
                child: CupertinoButton.filled(
                  onPressed: _planSavedRoute,
                  child: Text(
                    l10n.planSavedRoute,
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                ),
              ),
            ] else if (_isReturnSelection) ...[
              if (_isLoadingTrip)
                const Center(child: CupertinoActivityIndicator())
              else if (_activeTrip != null) ...[
                // アクティブな旅がある場合
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: CupertinoColors.activeGreen.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: CupertinoColors.activeGreen),
                  ),
                  child: Column(
                    children: [
                      Text(
                        l10n.activeGroupExists,
                        style: const TextStyle(
                          color: CupertinoColors.activeGreen,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 8),
                      SizedBox(
                        width: double.infinity,
                        child: CupertinoButton.filled(
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          onPressed: () {
                            Navigator.push(
                              context,
                              CupertinoPageRoute(
                                builder: (_) =>
                                    TripPage(tripId: _activeTrip!.id),
                              ),
                            );
                          },
                          child: Text(l10n.viewGroupDetails),
                        ),
                      ),
                    ],
                  ),
                ),
              ] else if (_conflictingTrip != null) ...[
                // ★追加: 期間が重複する旅がある場合
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: CupertinoColors.systemRed.withValues(alpha: 0.1),
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: CupertinoColors.systemRed),
                  ),
                  child: Column(
                    children: [
                      Text(
                        l10n.overlappingTrip(_conflictingTrip!.title),
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                          color: CupertinoColors.systemRed,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const SizedBox(height: 8),
                      SizedBox(
                        width: double.infinity,
                        child: CupertinoButton(
                          color: CupertinoColors.systemGrey,
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          onPressed: null, // Disabled
                          child: Text(
                            l10n.cannotCreate,
                            style: const TextStyle(fontWeight: FontWeight.bold),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ] else ...[
                // 通常の作成ボタン
                SizedBox(
                  width: double.infinity,
                  child: CupertinoButton(
                    onPressed: () {
                      _setDirection(LegDirection.inbound);
                      if (ref.read(tripDraftProvider).isComplete) {
                        _showCreateTripDialog();
                      }
                    },
                    child: Text(
                      l10n.createGroup,
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        decoration: TextDecoration.underline,
                      ),
                    ),
                  ),
                ),
              ],
            ] else ...[
              // 帰り検索フォーム（初期状態は隠す）
              SizedBox(
                width: double.infinity,
                child: CupertinoButton.filled(
                  onPressed: _isLoadingTrip || _isCreatingSolo
                      ? null
                      : _startSoloTrip,
                  child: Text(
                    _isCreatingSolo ? l10n.preparingTrip : l10n.startRoute,
                    style: const TextStyle(fontWeight: FontWeight.bold),
                  ),
                ),
              ),
              const SizedBox(height: 12),
              if (!_isReturnSearchVisible)
                Center(
                  child: CupertinoButton(
                    onPressed: () {
                      final returnWindow = buildGroupReturnSearchWindow(
                        widget.candidate,
                      );
                      setState(() {
                        _isReturnSearchVisible = true;
                        _returnSearchTime =
                            returnWindow.defaultReturnDepartureAt;
                      });
                    },
                    padding: const EdgeInsets.symmetric(
                      horizontal: 24,
                      vertical: 12,
                    ),
                    color: CupertinoColors.activeBlue,
                    borderRadius: BorderRadius.circular(24),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Icon(
                          CupertinoIcons.arrow_2_circlepath,
                          color: CupertinoColors.white,
                          size: 20,
                        ),
                        const SizedBox(width: 8),
                        Text(
                          l10n.searchReturnTrip,
                          style: const TextStyle(
                            color: CupertinoColors.white,
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                )
              else ...[
                // 閉じるボタンを行の右端に配置
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(
                      l10n.returnDepartureTime,
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                      ),
                    ),
                    CupertinoButton(
                      padding: EdgeInsets.zero,
                      minSize: 0,
                      child: const Icon(
                        CupertinoIcons.xmark_circle_fill,
                        color: CupertinoColors.systemGrey,
                      ),
                      onPressed: () {
                        setState(() {
                          _isReturnSearchVisible = false;
                        });
                      },
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                // 経路反転の表示
                Container(
                  padding: const EdgeInsets.symmetric(
                    vertical: 8,
                    horizontal: 12,
                  ),
                  decoration: BoxDecoration(
                    color: CupertinoColors.systemGrey6,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Row(
                    children: [
                      const Icon(
                        CupertinoIcons.arrow_swap,
                        color: CupertinoColors.systemGrey,
                        size: 16,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          '${_destinationLabel(widget.candidate)} → ${_originLabel(widget.candidate)}',
                          style: const TextStyle(
                            fontWeight: FontWeight.w500,
                            fontSize: 13,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 12),
                // 時刻選択行
                GestureDetector(
                  onTap: _showReturnTimePicker,
                  child: Container(
                    padding: const EdgeInsets.symmetric(
                      vertical: 12,
                      horizontal: 16,
                    ),
                    decoration: BoxDecoration(
                      color: CupertinoColors.systemBackground,
                      borderRadius: BorderRadius.circular(8),
                      border: Border.all(color: CupertinoColors.systemGrey4),
                    ),
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Text(
                          l10n.departureTime,
                          style: const TextStyle(color: CupertinoColors.label),
                        ),
                        Text(
                          '${_returnSearchTime.month}/${_returnSearchTime.day} ${_returnSearchTime.hour.toString().padLeft(2, '0')}:${_returnSearchTime.minute.toString().padLeft(2, '0')}',
                          style: const TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w500,
                            color: CupertinoColors.activeBlue,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                SizedBox(
                  width: double.infinity,
                  child: CupertinoButton.filled(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 12,
                    ),
                    onPressed: _startReturnSearch,
                    child: Text(
                      l10n.searchWithConditions,
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                  ),
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  Widget _selectedOutboundSummary(Candidate candidate) {
    final l10n = AppLocalizations.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: CupertinoColors.systemGrey6,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const SizedBox(height: 4),
          Text(
            localizedCandidateLines(
              Localizations.localeOf(context),
              candidate,
            ).join(' → '),
            style: const TextStyle(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 4),
          Text(
            l10n.outboundSummary(candidate.totalTime, candidate.transfers),
            style: const TextStyle(
              fontSize: 12,
              color: CupertinoColors.systemGrey,
            ),
          ),
        ],
      ),
    );
  }

  // --- 再検索機能 (既存維持) ---
  void _showReSearchPicker() {
    final l10n = AppLocalizations.of(context);
    if (widget.candidate.planningJourney == null) _searchTime = appClock.now();
    showCupertinoModalPopup(
      context: context,
      builder: (ctx) => RouteDatePickerPanel(
        height: 280,
        child: Column(
          children: [
            Container(
              alignment: Alignment.centerRight,
              child: CupertinoButton(
                child: Text(l10n.runSearch),
                onPressed: () {
                  Navigator.pop(ctx);
                  _executeReSearch(startReturnFlow: _isReturnSelection);
                },
              ),
            ),
            SizedBox(
              height: 200,
              child: CupertinoDatePicker(
                mode: CupertinoDatePickerMode.dateAndTime,
                initialDateTime: _searchTime,
                use24hFormat: true,
                onDateTimeChanged: (val) {
                  _searchTime = val;
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  // 置き換え
  Future<void> _showReturnTimePicker() async {
    final l10n = AppLocalizations.of(context);
    FocusManager.instance.primaryFocus?.unfocus();
    await Future.delayed(const Duration(milliseconds: 200));

    final returnWindow = buildGroupReturnSearchWindow(widget.candidate);
    final minimumReturnTime = returnWindow.minimumReturnDepartureAt;
    if (_returnSearchTime.isBefore(minimumReturnTime)) {
      throw StateError(
        '帰り検索時刻が最短時刻より前です: '
        'selected=$_returnSearchTime, minimum=$minimumReturnTime',
      );
    }

    if (!mounted) return;

    showCupertinoModalPopup(
      context: context,
      builder: (ctx) => RouteDatePickerPanel(
        height: 280,
        child: Column(
          children: [
            Container(
              alignment: Alignment.centerRight,
              child: CupertinoButton(
                child: Text(l10n.confirm),
                onPressed: () {
                  Navigator.pop(ctx);
                  setState(() {});
                },
              ),
            ),
            SizedBox(
              height: 200,
              child: CupertinoDatePicker(
                mode: CupertinoDatePickerMode.dateAndTime,
                initialDateTime: _returnSearchTime,
                minimumDate: minimumReturnTime,
                use24hFormat: true,
                onDateTimeChanged: (val) {
                  _returnSearchTime = val;
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _startReturnSearch() async {
    if (widget.candidate.points.length < 2) return;
    if (widget.candidate.points.length < 2) return;

    // Reset and set outbound
    final notifier = ref.read(tripDraftProvider.notifier);
    notifier.reset();
    notifier.setRoute(LegDirection.outbound, widget.candidate);

    // 帰りの検索は _returnSearchTime を使用
    await _executeReSearch(
      reverse: true,
      startReturnFlow: true,
      overrideTime: _returnSearchTime,
    );
  }

  Future<void> _showExpiredRouteDialog() async {
    final l10n = AppLocalizations.of(context);
    final research = await showCupertinoDialog<bool>(
      context: context,
      builder: (ctx) => CupertinoAlertDialog(
        title: Text(l10n.expiredRouteTitle),
        content: Text(l10n.expiredRouteMessage),
        actions: [
          CupertinoDialogAction(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(l10n.cancel),
          ),
          CupertinoDialogAction(
            isDefaultAction: true,
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(l10n.expiredRouteResearch),
          ),
        ],
      ),
    );
    if (research == true && mounted) {
      await _executeReSearch(
        overrideTime: appClock.now(),
        preserveSelectedRoute: true,
      );
    }
  }

  Future<void> _startSoloTrip() async {
    if (_isCreatingSolo) return;
    setState(() => _isCreatingSolo = true);
    try {
      validateSoloRouteStart(widget.candidate, appClock.now());
      final existing = await _tripService.getActiveTrip();
      if (!mounted) return;
      if (existing != null) {
        await _showActiveTripDialog(existing);
        return;
      }
      final tripId = await _tripService.createSoloTrip(widget.candidate);
      if (!mounted) return;
      await Navigator.of(
        context,
      ).push(CupertinoPageRoute(builder: (_) => TripPage(tripId: tripId)));
      await _checkActiveTrip();
    } on SoloRouteExpiredException {
      if (mounted) await _showExpiredRouteDialog();
    } on ActiveTripExistsException catch (error) {
      final activeTrip = await _tripService.getTrip(error.tripId);
      if (mounted && activeTrip != null) {
        await _showActiveTripDialog(activeTrip);
      }
    } catch (error) {
      if (mounted) {
        final l10n = AppLocalizations.of(context);
        showCupertinoDialog(
          context: context,
          builder: (context) => CupertinoAlertDialog(
            title: Text(l10n.tripStartFailed),
            content: Text('$error'),
            actions: [
              CupertinoDialogAction(
                onPressed: () => Navigator.pop(context),
                child: Text(l10n.close),
              ),
            ],
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _isCreatingSolo = false);
    }
  }

  Future<void> _showActiveTripDialog(Trip trip) {
    final l10n = AppLocalizations.of(context);
    final title = localizedTripTitle(Localizations.localeOf(context), trip);
    return showCupertinoDialog<void>(
      context: context,
      builder: (dialogContext) => CupertinoAlertDialog(
        title: Text(l10n.activeTripExists),
        content: Text(l10n.activeTripMessage(title)),
        actions: [
          CupertinoDialogAction(
            onPressed: () => Navigator.pop(dialogContext),
            child: Text(l10n.close),
          ),
          CupertinoDialogAction(
            onPressed: () {
              Navigator.pop(dialogContext);
              Navigator.of(context).push(
                CupertinoPageRoute(builder: (_) => TripPage(tripId: trip.id)),
              );
            },
            child: Text(l10n.openActiveTrip),
          ),
        ],
      ),
    );
  }

  Future<void> _executeReSearch({
    bool reverse = false,
    bool startReturnFlow = false,
    bool preserveSelectedRoute = false,
    DateTime? overrideTime,
  }) async {
    final l10n = AppLocalizations.of(context);
    final original = widget.candidate;
    if (preserveSelectedRoute && (reverse || startReturnFlow)) {
      throw StateError('Selected-route refresh requires the original direction');
    }
    if (original.points.isEmpty) return;

    final originLabel = reverse
        ? _destinationLabel(original)
        : _originLabel(original);
    final destinationLabel = reverse
        ? _originLabel(original)
        : _destinationLabel(original);

    showCupertinoDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => Center(
        child: Container(
          width: 160,
          height: 160,
          decoration: BoxDecoration(
            color: CupertinoColors.systemBackground,
            borderRadius: BorderRadius.circular(16),
          ),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const BusLoadingIndicator(),
              const SizedBox(height: 16),
              Text(l10n.researching, style: const TextStyle(fontSize: 14)),
            ],
          ),
        ),
      ),
    );

    try {
      final start = reverse
          ? (original.destinationCoords ?? original.points.last)
          : (original.originCoords ?? original.points.first);
      final end = reverse
          ? (original.originCoords ?? original.points.first)
          : (original.destinationCoords ?? original.points.last);

      print(
        '[DEBUG] startReturnFlow=$startReturnFlow reverse=$reverse fromDesc=$originLabel toDesc=$destinationLabel fromCoord=${start.latitude},${start.longitude} toCoord=${end.latitude},${end.longitude}',
      );

      final targetTime = overrideTime ?? _searchTime;
      final cityKey = ref.read(cityProfileProvider).key;
      final developmentScope =
          sendaiReviewedCoordinatesEnabled && cityKey == 'sendai';
      final currentSearch = ref.read(routeSearchProvider);
      final routeScope =
          original.transportScope ??
          (widget.fromSavedRoute
              ? TransportServiceId.legacyDefault
              : currentSearch.transportScope);
      final estimatedTransfers =
          original.acceptExperimentalTransferModel ??
          (widget.fromSavedRoute
              ? false
              : currentSearch.acceptExperimentalTransferModel);
      final policyId = developmentScope
          ? await FarePolicyPreferences.load(ref.read(cityProfileProvider))
          : null;
      final result = await ref
          .read(routeSearchServiceProvider)
          .search(
            RouteSearchRequest(
              origin: start,
              destination: end,
              originName: originLabel,
              destinationName: destinationLabel,
              originPlaceId: reverse ? original.destinationPlaceId : original.originPlaceId,
              destinationPlaceId: reverse ? original.originPlaceId : original.destinationPlaceId,
              startTime: targetTime,
              preference: original.preference ?? 'fewTransfers',
              farePolicyId: policyId,
              acceptExperimentalTransferModel:
                  (cityKey == 'tokyo' || developmentScope) &&
                  estimatedTransfers,
              busOnly: cityKey == 'tokyo'
                  ? routeScope.length == 1 &&
                        routeScope.contains(TransportServiceId.toeiBus)
                  : developmentScope && currentSearch.busOnly,
              transportScope: cityKey == 'tokyo' ? routeScope : null,
            ),
          );
      final list = result.candidates;
      final meta = result.meta;

      if (!mounted) return;
      Navigator.of(context, rootNavigator: true).pop(); // Close loading

      if (list.isNotEmpty) {
        // Only the expired-route flow preserves the user's selected route.
        // Other research/return flows keep their existing behavior.
        final selected = preserveSelectedRoute
            ? (meta.destinationReachable &&
                    widget.meta?.destinationReachable != false
                ? matchingRefreshedRoute(original, list)
                : null)
            : list.first;
        if (selected != null) {
          Navigator.of(context).push(
            CupertinoPageRoute(
              builder: (_) => RouteDetailPage(
                candidate: selected,
                isReturnSelection: startReturnFlow,
                meta: meta,
                fare: result.fareByCandidateId[selected.id],
              ),
            ),
          );
        } else {
          Navigator.of(context).push(
            CupertinoPageRoute(
              builder: (_) => _RefreshedRouteChoices(result: result),
            ),
          );
        }
      } else {
        showCupertinoDialog(
          context: context,
          builder: (ctx) => CupertinoAlertDialog(
            content: Text(l10n.routeAtTimeNotFound),
            actions: [
              CupertinoDialogAction(
                child: Text(l10n.ok),
                onPressed: () => Navigator.pop(ctx),
              ),
            ],
          ),
        );
      }
    } catch (e) {
      if (!mounted) return;
      Navigator.of(context, rootNavigator: true).pop(); // Close loading
      showCupertinoDialog(
        context: context,
        builder: (ctx) => CupertinoAlertDialog(
          title: Text(l10n.errorTitle),
          content: Text(l10n.researchFailed(e.toString())),
          actions: [
            CupertinoDialogAction(
              child: Text(l10n.ok),
              onPressed: () => Navigator.pop(ctx),
            ),
          ],
        ),
      );
    }
  }

  // --- お出かけグループ作成機能 (行き・帰りが揃った時だけ表示) ---
  void _showCreateTripDialog() {
    final l10n = AppLocalizations.of(context);
    final draftState = ref.read(tripDraftProvider);
    if (!draftState.isComplete) {
      showCupertinoDialog(
        context: context,
        builder: (ctx) => CupertinoAlertDialog(
          title: Text(l10n.chooseReturnRouteTitle),
          content: Text(l10n.chooseReturnRouteMessage),
          actions: [
            CupertinoDialogAction(
              child: Text(l10n.ok),
              onPressed: () => Navigator.pop(ctx),
            ),
          ],
        ),
      );
      return;
    }

    showCupertinoDialog(
      context: context,
      builder: (ctx) => CupertinoAlertDialog(
        title: Text(l10n.createRoundTripTitle),
        content: Text(
          l10n.roundTripSummary(
            _routeLabel(draftState.outbound),
            _routeLabel(draftState.inbound),
          ),
        ),
        actions: [
          CupertinoDialogAction(
            child: Text(l10n.cancel),
            onPressed: () => Navigator.pop(ctx),
          ),
          CupertinoDialogAction(
            child: Text(l10n.create),
            onPressed: () {
              Navigator.pop(ctx);
              _createTrip();
            },
          ),
        ],
      ),
    );
  }

  Future<void> _createTrip() async {
    print('[DEBUG] _createTrip called. Widget mounted: $mounted');
    try {
      final tripId = await ref.read(tripDraftProvider.notifier).createTrip();
      print('[DEBUG] Trip created. ID: $tripId');

      if (!mounted) {
        print(
          '[DEBUG] Widget not mounted after createTrip. Aborting navigation.',
        );
        return;
      }

      // 3. リーダー画面へ遷移
      print('[DEBUG] Navigating to LeaderModePage...');
      Navigator.push(
        context,
        CupertinoPageRoute(
          builder: (_) {
            print('[DEBUG] Building LeaderModePage route...');
            return LeaderModePage(tripId: tripId);
          },
        ),
      );
      print('[DEBUG] Navigation pushed.');
    } on ActiveTripExistsException catch (error) {
      final activeTrip = await _tripService.getTrip(error.tripId);
      if (mounted && activeTrip != null) {
        await _showActiveTripDialog(activeTrip);
      }
    } catch (e, stack) {
      print('[DEBUG] Error in _createTrip: $e\n$stack');
      if (!mounted) return;
      final l10n = AppLocalizations.of(context);
      showCupertinoDialog(
        context: context,
        builder: (ctx) => CupertinoAlertDialog(
          title: Text(l10n.errorTitle),
          content: Text(l10n.createFailed(e.toString())),
          actions: [
            CupertinoDialogAction(
              child: Text(l10n.ok),
              onPressed: () => Navigator.pop(ctx),
            ),
          ],
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    final locale = Localizations.localeOf(context);
    final profile = ref.watch(cityProfileProvider);
    final features = profile.capabilities.features;
    final savedRoutes = features.savedRoutes
        ? ref.watch(savedRoutesProvider)
        : const <Candidate>[];
    final isSaved = _checkIsSaved(savedRoutes);

    return CupertinoPageScaffold(
      navigationBar: buildAppNavigationBar(
        middle: profile.city == AppCity.tokyo
            ? cityBrandNavigationTitle(
                city: profile.city,
                fallbackTitle: localizedCityAppName(l10n, profile.city),
              )
            : Text(localizedCandidateLines(locale, widget.candidate).join(' → ')),
        trailing: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            // 再検索ボタン
            CupertinoButton(
              key: const Key('route-detail-research'),
              padding: EdgeInsets.zero,
              onPressed: _showReSearchPicker,
              child: const Icon(CupertinoIcons.clock),
            ),
            // My Routeボタン
            if (features.savedRoutes)
              CupertinoButton(
                padding: EdgeInsets.zero,
                child: Icon(
                  isSaved
                      ? CupertinoIcons.bookmark_fill
                      : CupertinoIcons.bookmark,
                ),
                onPressed: () => _toggleBookmark(isSaved),
              ),
          ],
        ),
      ),
      child: GestureDetector(
        behavior: HitTestBehavior.translucent,
        onTap: () => FocusManager.instance.primaryFocus?.unfocus(),
        child: SafeArea(
          child: CustomScrollView(
            keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
            slivers: [
              const SliverToBoxAdapter(child: SizedBox(height: 8)),

              if (widget.candidate.isFutureSuggestion)
                SliverToBoxAdapter(
                  child: RouteFutureSuggestionAlert(
                    date: widget.candidate.departureDate,
                  ),
                ),

              if (widget.meta?.destinationReachable == false)
                SliverToBoxAdapter(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16.0),
                    child: RouteFallbackDestinationNotice(meta: widget.meta!),
                  ),
                ),

              SliverToBoxAdapter(
                child: RouteEndpointSummary(
                  candidate: widget.candidate,
                  meta: widget.meta,
                ),
              ),

              if (configuredCityKey != 'tokyo' &&
                  !(configuredCityKey == 'sendai' &&
                      sendaiReviewedCoordinatesEnabled))
                SliverToBoxAdapter(child: FareSummary(fare: widget.fare)),
              const SliverToBoxAdapter(child: SizedBox(height: 12)),

              SliverToBoxAdapter(
                child: RouteMapPreview(
                  points: widget.candidate.points,
                  routeGeometry: widget.candidate.routeGeometry,
                  originPlaceId: widget.candidate.originPlaceId,
                  destinationPlaceId: widget.candidate.destinationPlaceId,
                ),
              ),

              const SliverToBoxAdapter(child: SizedBox(height: 12)),

              SliverPadding(
                padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
                sliver: SliverList(
                  delegate: SliverChildBuilderDelegate(
                    (context, index) {
                      final itemIndex = index ~/ 2;
                      if (index.isEven) {
                        final segment = widget.candidate.steps[itemIndex];
                        final showTimetable =
                            profile.city == AppCity.tokyo &&
                            segment.kind == 'bus';
                        return RouteStepTile.forRoute(
                          context: context,
                          candidate: widget.candidate,
                          stepIndex: itemIndex,
                          showTimetable: showTimetable,
                        );
                      }
                      return const SizedBox(height: 8);
                    },
                    childCount: widget.candidate.steps.isEmpty
                        ? 0
                        : (widget.candidate.steps.length * 2) - 1,
                  ),
                ),
              ),
              if (features.groupTrips)
                SliverToBoxAdapter(child: _roundTripComposer())
              else if (profile.capabilities.realtime.vehiclePosition &&
                  widget.candidate.planningJourney == null)
                SliverToBoxAdapter(
                  child: Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 16),
                    child: CupertinoButton.filled(
                      onPressed: () => Navigator.of(context).push(
                        CupertinoPageRoute(
                          builder: (_) =>
                              ActiveRoutePage(candidate: widget.candidate),
                        ),
                      ),
                      child: Text(l10n.startRoute),
                    ),
                  ),
                ),
              const SliverToBoxAdapter(child: SizedBox(height: 48)),
            ],
          ),
        ),
      ),
    );
  }
}

class BusStopMapPage extends StatelessWidget {
  final StopPoint stop;

  const BusStopMapPage({super.key, required this.stop});

  @override
  Widget build(BuildContext context) {
    print(
      '[DEBUG] Viewing map for: ${stop.name}, lat=${stop.lat}, lon=${stop.lon}',
    );
    final target = LatLng(stop.lat ?? 35.681236, stop.lon ?? 139.767125);

    return CupertinoPageScaffold(
      navigationBar: CupertinoNavigationBar(middle: Text(stop.name)),
      child: Stack(
        children: [
          GoogleMap(
            initialCameraPosition: CameraPosition(target: target, zoom: 16),
            markers: {
              Marker(
                markerId: MarkerId(stop.name),
                position: target,
                infoWindow: InfoWindow(title: stop.name),
              ),
            },
            myLocationEnabled: true,
            myLocationButtonEnabled: true,
            zoomGesturesEnabled: true,
            scrollGesturesEnabled: true,
            rotateGesturesEnabled: true,
            tiltGesturesEnabled: true,
          ),
          // 下部に住所や情報を出すパネルがあればここに配置
        ],
      ),
    );
  }
}


/// An expired selection has no verified match in the fresh search results.
/// Never choose an unrelated candidate on behalf of the user.
class _RefreshedRouteChoices extends StatelessWidget {
  final RouteSearchResult result;

  const _RefreshedRouteChoices({required this.result});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return CupertinoPageScaffold(
      navigationBar: CupertinoNavigationBar(
        middle: Text(l10n.chooseDifferentRoute),
      ),
      child: SafeArea(
        child: ListView.separated(
          padding: const EdgeInsets.all(16),
          itemCount: result.candidates.length,
          separatorBuilder: (_, __) => const SizedBox(height: 12),
          itemBuilder: (context, index) {
            final candidate = result.candidates[index];
            final fare = result.fareByCandidateId[candidate.id];
            return GestureDetector(
              behavior: HitTestBehavior.opaque,
              onTap: () => Navigator.of(context).push(
                CupertinoPageRoute(
                  builder: (_) => RouteDetailPage(
                    candidate: candidate,
                    meta: result.meta,
                    fare: fare,
                  ),
                ),
              ),
              child: RouteCard(
                candidate: candidate,
                rank: index + 1,
                meta: result.meta,
                fare: fare,
              ),
            );
          },
        ),
      ),
    );
  }
}
