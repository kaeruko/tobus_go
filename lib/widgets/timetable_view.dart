import 'dart:async';

import 'package:flutter/material.dart';

import '../core/app_clock.dart';
import '../l10n/app_localizations.dart';
import '../l10n/transit_name_localizations.dart';
import '../services/timetable_service.dart';

class TimetableView extends StatefulWidget {
  final String routeId;
  final String stopId;
  final String? targetPoleId;
  final String? patternTripId;
  final String? preferredPatternTripId;
  final bool includeStopCluster;
  final int limit;
  final bool showEmptyState;
  final bool showFullDay;
  final DateTime? referenceTime;

  const TimetableView({
    super.key,
    required this.routeId,
    required this.stopId,
    this.targetPoleId,
    this.patternTripId,
    this.preferredPatternTripId,
    this.includeStopCluster = false,
    this.limit = 3,
    this.showEmptyState = false,
    this.showFullDay = false,
    this.referenceTime,
  });

  @override
  State<TimetableView> createState() => _TimetableViewState();
}

class _TimetableViewState extends State<TimetableView> {
  final TimetableService _service = TimetableService();
  final GlobalKey _currentHourKey = GlobalKey();

  List<Map<String, dynamic>> _busGroups = [];
  String _dayType = '';
  late DateTime _now;
  late DateTime _fullDayHighlightTime;
  Timer? _timer;
  bool _isLoading = true;
  bool _didAutoScroll = false;
  String? _selectedDestinationId;

  @override
  void initState() {
    super.initState();
    final currentTime = appClock.now();
    _now = widget.referenceTime ?? currentTime;
    final useLiveFullDayClock =
        widget.showFullDay && DateUtils.isSameDay(_now, currentTime);
    _fullDayHighlightTime = useLiveFullDayClock ? currentTime : _now;
    _initData();
    if (widget.referenceTime == null || useLiveFullDayClock) {
      _timer = Timer.periodic(const Duration(minutes: 1), (_) {
        final nextNow = appClock.now();
        if (!mounted) return;
        setState(() {
          if (widget.referenceTime == null) _now = nextNow;
          if (useLiveFullDayClock) _fullDayHighlightTime = nextNow;
        });
      });
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  Future<void> _initData() async {
    // The first request is date-scoped. The API reports the effective
    // calendar including Japanese public holidays.
    try {
      await _updateBusInfo();
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  Future<void> _selectDayType(String dayType) async {
    const supportedDayTypes = {'Weekday', 'Saturday', 'Holiday'};
    if (!supportedDayTypes.contains(dayType)) {
      throw ArgumentError.value(
        dayType,
        'dayType',
        'must be Weekday, Saturday, or Holiday',
      );
    }
    if (_dayType == dayType || _isLoading) return;

    setState(() {
      _dayType = dayType;
      _isLoading = true;
      _didAutoScroll = false;
    });

    try {
      await _updateBusInfo();
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  Future<void> _updateBusInfo() async {
    final groups = await _service.getSavedFullDayBusesFromApi(
      widget.routeId,
      widget.stopId,
      targetPoleId: widget.targetPoleId,
      patternTripId: widget.patternTripId,
      preferredPatternTripId: widget.preferredPatternTripId,
      includeStopCluster: widget.includeStopCluster,
      dayType: widget.showFullDay && _dayType.isNotEmpty ? _dayType : null,
      referenceTime: _now,
      limit: widget.limit,
      onResolvedDayType: (resolvedDayType) {
        if (!mounted) return;
        _dayType = resolvedDayType;
      },
    );
    if (!mounted) return;

    var selectedDestinationId = _selectedDestinationId;
    if (widget.showFullDay) {
      final availableDestinationIds = groups
          .where((group) => (group['allTimes'] as List<String>).isNotEmpty)
          .map(_destinationGroupId)
          .toList();
      if (availableDestinationIds.isEmpty) {
        selectedDestinationId = null;
      } else if (selectedDestinationId == null ||
          !availableDestinationIds.contains(selectedDestinationId)) {
        selectedDestinationId = availableDestinationIds.first;
      }
    }

    setState(() {
      _busGroups = groups;
      _selectedDestinationId = selectedDestinationId;
    });

    if (widget.showFullDay && !_didAutoScroll) {
      _scheduleAutoScroll();
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    if (_isLoading) {
      return const Center(child: CircularProgressIndicator.adaptive());
    }

    final dayTypeLabel = _dayTypeLabel(l10n, _dayType);
    final locale = Localizations.localeOf(context);

    if (widget.showFullDay) {
      return _buildFullDay(l10n, locale);
    }

    if (_busGroups.isEmpty) {
      if (!widget.showEmptyState) return const SizedBox.shrink();
      return Text(
        l10n.timetableNoDepartures,
        style: const TextStyle(fontSize: 14, color: Colors.grey),
      );
    }

    return _buildUpcoming(l10n, locale, dayTypeLabel);
  }

  String _dayTypeLabel(AppLocalizations l10n, String dayType) {
    return switch (dayType) {
      'Weekday' => l10n.dayWeekday,
      'Saturday' => l10n.daySaturday,
      'Holiday' => l10n.dayHoliday,
      _ => throw StateError('Unsupported timetable day type: $dayType'),
    };
  }

  Widget _buildUpcoming(
    AppLocalizations l10n,
    Locale locale,
    String dayTypeLabel,
  ) {
    final upcomingGroups = <Map<String, dynamic>>[];
    for (final group in _busGroups) {
      final allTimes = group['allTimes'];
      if (allTimes is! List<String>) {
        throw StateError(
          'Invalid timetable group: allTimes must be List<String>',
        );
      }
      final times = _upcomingTimes(allTimes);
      if (times.isEmpty) continue;
      upcomingGroups.add({...group, 'times': times});
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _sectionHeader(l10n.nextBus(dayTypeLabel)),
        const SizedBox(height: 6),
        if (upcomingGroups.isEmpty)
          Text(
            l10n.timetableNoDepartures,
            style: const TextStyle(fontSize: 14, color: Colors.grey),
          )
        else
          ...upcomingGroups.map(
            (group) => _upcomingDestinationRow(locale, group),
          ),
      ],
    );
  }

  Widget _buildFullDay(
    AppLocalizations l10n,
    Locale locale,
  ) {
    final fullGroups = _busGroups
        .where((group) => (group['allTimes'] as List<String>).isNotEmpty)
        .toList();

    if (fullGroups.isEmpty) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _dayTypeTabs(l10n),
          const SizedBox(height: 4),
          Expanded(
            child: Center(
              child: Text(
                l10n.timetableNoDepartures,
                style: const TextStyle(fontSize: 14, color: Colors.grey),
              ),
            ),
          ),
        ],
      );
    }

    final selectedDestinationId = _selectedDestinationId;
    if (selectedDestinationId == null) {
      throw StateError(
        'Full-day timetable has destinations but no selected destination',
      );
    }
    final selectedGroups = fullGroups
        .where(
          (group) => _destinationGroupId(group) == selectedDestinationId,
        )
        .toList();
    if (selectedGroups.length != 1) {
      throw StateError(
        'Full-day timetable destination selection is not unique: '
        'destinationId=$selectedDestinationId matches=${selectedGroups.length}',
      );
    }

    final selectedGroup = selectedGroups.single;
    final allTimes = selectedGroup['allTimes'] as List<String>;
    final grouped = _groupTimesByHour(allTimes);
    final nextDeparture = _nextDepartureMinute(allTimes);
    final hours = grouped.keys.toList()..sort();
    final targetHour = nextDeparture == null ? hours.last : nextDeparture ~/ 60;
    final fullDayChildren = <Widget>[];

    for (final hour in hours) {
      final minutes = grouped[hour]!;
      final nextMinuteIndex = nextDeparture != null && hour == targetHour
          ? minutes.indexOf((nextDeparture % 60).toString().padLeft(2, '0'))
          : -1;

      fullDayChildren.add(
        _timetableHourRow(
          hour: hour,
          minutes: minutes,
          nextMinuteIndex: nextMinuteIndex,
          rowKey: hour == targetHour ? _currentHourKey : null,
        ),
      );
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _dayTypeTabs(l10n),
        const SizedBox(height: 8),
        _destinationTabs(locale, fullGroups),
        const SizedBox(height: 4),
        Expanded(
          child: ListView(
            padding: EdgeInsets.zero,
            children: fullDayChildren,
          ),
        ),
      ],
    );
  }

  Widget _destinationTabs(
    Locale locale,
    List<Map<String, dynamic>> groups,
  ) {
    return Container(
      height: 38,
      padding: const EdgeInsets.all(2),
      decoration: BoxDecoration(
        color: const Color(0xFFF0F0F4),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        children: [
          for (final group in groups)
            Expanded(
              child: GestureDetector(
                key: ValueKey(
                  'timetable-destination-${_destinationGroupId(group)}',
                ),
                behavior: HitTestBehavior.opaque,
                onTap: () => _selectDestination(
                  _destinationGroupId(group),
                ),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 150),
                  curve: Curves.easeOut,
                  alignment: Alignment.center,
                  padding: const EdgeInsets.symmetric(horizontal: 6),
                  decoration: BoxDecoration(
                    color:
                        _selectedDestinationId == _destinationGroupId(group)
                        ? const Color(0xFF0A84FF)
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    _destinationTabLabel(locale, group),
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color:
                          _selectedDestinationId == _destinationGroupId(group)
                          ? Colors.white
                          : const Color(0xFF2C2C2E),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  void _selectDestination(String destinationId) {
    if (_selectedDestinationId == destinationId) return;
    final matches = _busGroups.where(
      (group) => _destinationGroupId(group) == destinationId,
    );
    if (matches.length != 1) {
      throw StateError(
        'Cannot select timetable destination: '
        'destinationId=$destinationId matches=${matches.length}',
      );
    }

    setState(() {
      _selectedDestinationId = destinationId;
      _didAutoScroll = false;
    });
    _scheduleAutoScroll();
  }

  void _scheduleAutoScroll() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      final targetContext = _currentHourKey.currentContext;
      if (!mounted || targetContext == null) return;
      _didAutoScroll = true;
      Scrollable.ensureVisible(
        targetContext,
        alignment: 0.25,
        duration: const Duration(milliseconds: 250),
        curve: Curves.easeOut,
      );
    });
  }

  Widget _dayTypeTabs(AppLocalizations l10n) {
    final tabs = <(String, String)>[
      ('Weekday', l10n.dayWeekday),
      ('Saturday', l10n.daySaturday),
      ('Holiday', l10n.dayHoliday),
    ];

    return Container(
      height: 38,
      padding: const EdgeInsets.all(2),
      decoration: BoxDecoration(
        color: const Color(0xFFF0F0F4),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        children: [
          for (final tab in tabs)
            Expanded(
              child: GestureDetector(
                key: ValueKey('timetable-day-${tab.$1}'),
                behavior: HitTestBehavior.opaque,
                onTap: () => _selectDayType(tab.$1),
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 150),
                  curve: Curves.easeOut,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: _dayType == tab.$1
                        ? const Color(0xFF0A84FF)
                        : Colors.transparent,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text(
                    tab.$2,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: _dayType == tab.$1
                          ? Colors.white
                          : const Color(0xFF2C2C2E),
                    ),
                  ),
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _timetableHourRow({
    required int hour,
    required List<String> minutes,
    required int nextMinuteIndex,
    Key? rowKey,
  }) {
    return Container(
      key: rowKey ?? ValueKey('timetable-hour-$hour'),
      decoration: const BoxDecoration(
        border: Border(
          bottom: BorderSide(color: Color(0xFFE5E5EA), width: 0.5),
        ),
      ),
      child: IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Container(
              width: 50,
              constraints: const BoxConstraints(minHeight: 43),
              alignment: Alignment.center,
              decoration: const BoxDecoration(
                color: Color(0xFFF7F7F9),
                border: Border(
                  right: BorderSide(color: Color(0xFFE5E5EA), width: 0.5),
                ),
              ),
              child: Text(
                hour.toString().padLeft(2, '0'),
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF1C1C1E),
                ),
              ),
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 7,
                  vertical: 7,
                ),
                child: Wrap(
                  spacing: 8,
                  runSpacing: 2,
                  children: [
                    for (var index = 0; index < minutes.length; index++)
                      DecoratedBox(
                        decoration: BoxDecoration(
                          color: index == nextMinuteIndex
                              ? const Color(0xFF0A84FF)
                              : Colors.transparent,
                          borderRadius: BorderRadius.circular(5),
                        ),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 5,
                            vertical: 3,
                          ),
                          child: Text(
                            minutes[index],
                            key: index == nextMinuteIndex
                                ? const ValueKey('timetable-next-departure')
                                : null,
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: index == nextMinuteIndex
                                  ? FontWeight.w700
                                  : FontWeight.w600,
                              color: index == nextMinuteIndex
                                  ? Colors.white
                                  : const Color(0xFF1C1C1E),
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _sectionHeader(String label) {
    return Row(
      children: [
        const Icon(Icons.access_time, size: 14, color: Colors.grey),
        const SizedBox(width: 4),
        Text(
          label,
          style: const TextStyle(fontSize: 12, color: Colors.grey),
        ),
      ],
    );
  }

  Widget _upcomingDestinationRow(
    Locale locale,
    Map<String, dynamic> group,
  ) {
    final destination = _localizedDestination(locale, group);
    final times = group['times'] as List<String>;

    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.center,
        children: [
          Container(
            constraints: const BoxConstraints(maxWidth: 130),
            padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
            decoration: BoxDecoration(
              color: Colors.blue[50],
              borderRadius: BorderRadius.circular(4),
              border: Border.all(color: Colors.blue[100]!),
            ),
            child: Text(
              destination,
              style: TextStyle(
                fontSize: 11,
                color: Colors.blue[900],
                fontWeight: FontWeight.bold,
              ),
              overflow: TextOverflow.ellipsis,
            ),
          ),
          const SizedBox(width: 8),
          Expanded(
            child: SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: Row(
                children: [
                  for (var index = 0; index < times.length; index++)
                    Padding(
                      padding: const EdgeInsets.only(right: 10),
                      child: Text(
                        times[index],
                        style: TextStyle(
                          fontSize: index == 0 ? 16 : 14,
                          fontWeight: FontWeight.bold,
                          color: index == 0 ? Colors.black87 : Colors.grey[600],
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  List<String> _upcomingTimes(List<String> allTimes) {
    final currentMinute = _serviceDayMinute(_now);
    return allTimes
        .where((value) => _timeToServiceMinute(value) >= currentMinute)
        .take(widget.limit)
        .toList();
  }

  int _serviceDayMinute(DateTime value) {
    var hour = value.hour;
    if (hour < 3) hour += 24;
    return hour * 60 + value.minute;
  }

  int _timeToServiceMinute(String value) {
    final match = RegExp(r'^(\d{1,2}):([0-5]\d)$').firstMatch(value);
    if (match == null) {
      throw StateError('Invalid timetable time: $value');
    }
    return int.parse(match.group(1)!) * 60 + int.parse(match.group(2)!);
  }

  String _destinationGroupId(Map<String, dynamic> group) {
    final destinationPoleId = group['destinationPoleId'];
    if (destinationPoleId is! String || destinationPoleId.trim().isEmpty) {
      throw StateError(
        'Invalid timetable group: destinationPoleId is required for tabs',
      );
    }
    return destinationPoleId.trim();
  }

  String _destinationTabLabel(
    Locale locale,
    Map<String, dynamic> group,
  ) {
    final destination = _localizedDestination(locale, group);
    if (locale.languageCode == 'ja' && !destination.endsWith('行')) {
      return '${destination}行';
    }
    return destination;
  }

  String _localizedDestination(
    Locale locale,
    Map<String, dynamic> group,
  ) {
    final japanese = group['destinationName'] as String;
    final english = group['destinationNameEn'] as String?;
    final destinationPoleId = group['destinationPoleId'] as String?;
    return localizedTransitName(
      locale,
      japanese: japanese,
      english: english,
      field: 'destination_name_en',
      identity: 'destinationPoleId=${destinationPoleId ?? '<unknown>'}',
    );
  }

  Map<int, List<String>> _groupTimesByHour(List<String> times) {
    final grouped = <int, List<String>>{};
    for (final value in times) {
      final match = RegExp(r'^(\d{1,2}):([0-5]\d)$').firstMatch(value);
      if (match == null) {
        throw StateError('Invalid timetable time: $value');
      }
      final hour = int.parse(match.group(1)!);
      final minute = match.group(2)!;
      grouped.putIfAbsent(hour, () => <String>[]).add(minute);
    }
    return grouped;
  }

  int? _nextDepartureMinute(List<String> allTimes) {
    final currentMinute = _serviceDayMinute(_fullDayHighlightTime);
    int? nextDeparture;
    for (final time in allTimes) {
      final departure = _timeToServiceMinute(time);
      if (departure >= currentMinute &&
          (nextDeparture == null || departure < nextDeparture)) {
        nextDeparture = departure;
      }
    }
    return nextDeparture;
  }
}
