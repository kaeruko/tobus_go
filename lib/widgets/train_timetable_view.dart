import 'package:flutter/cupertino.dart';

import '../core/api_client.dart';
import '../core/app_clock.dart';
import '../l10n/app_localizations.dart';

/// Exact scheduled departures that reach the selected alighting station
/// without changing trains. Unlike bus timetables this is date-specific:
/// Metro GTFS exceptions must not be replaced by a generic weekday sample.
class TrainTimetableView extends StatefulWidget {
  final String stationId;
  final String destinationId;
  final String routeId;
  final String operatorId;
  final DateTime? referenceTime;

  const TrainTimetableView({
    super.key,
    required this.stationId,
    required this.destinationId,
    required this.routeId,
    required this.operatorId,
    this.referenceTime,
  });

  @override
  State<TrainTimetableView> createState() => _TrainTimetableViewState();
}

class _TrainTimetableViewState extends State<TrainTimetableView> {
  late DateTime _selectedDate;
  late Future<_TrainDepartures> _departures;

  @override
  void initState() {
    super.initState();
    final reference = widget.referenceTime ?? appClock.now();
    _selectedDate = DateTime(reference.year, reference.month, reference.day);
    _departures = _load();
  }

  String get _dateKey =>
      '${_selectedDate.year.toString().padLeft(4, '0')}-'
      '${_selectedDate.month.toString().padLeft(2, '0')}-'
      '${_selectedDate.day.toString().padLeft(2, '0')}';

  Future<_TrainDepartures> _load() async {
    final requestedDate = _dateKey;
    final response = await ApiClient.get('/train/timetable', params: {
      'station_id': widget.stationId,
      'destination_id': widget.destinationId,
      'route_id': widget.routeId,
      'operator_id': widget.operatorId,
      'date': requestedDate,
    });
    for (final entry in <String, String>{
      'station_id': widget.stationId,
      'destination_id': widget.destinationId,
      'route_id': widget.routeId,
      'operator_id': widget.operatorId,
      'date': requestedDate,
    }.entries) {
      if (response[entry.key] != entry.value) {
        throw FormatException(
          'Train timetable response identity mismatch: ${entry.key}',
        );
      }
    }
    final dayType = response['day_type'];
    if (dayType is! String ||
        !const {'weekday', 'saturday', 'holiday'}.contains(dayType)) {
      throw const FormatException('Train timetable has invalid day_type');
    }
    final source = response['times'];
    if (source is! List) {
      throw const FormatException('Train timetable times must be a list');
    }
    final times = <String>[];
    var previous = -1;
    for (final value in source) {
      if (value is! String) {
        throw const FormatException('Train timetable clock must be a string');
      }
      final match = RegExp(r'^(\d{2}):([0-5]\d)$').firstMatch(value);
      if (match == null) {
        throw FormatException('Train timetable has invalid clock: $value');
      }
      final hour = int.parse(match.group(1)!);
      final minute = int.parse(match.group(2)!);
      if (hour > 47 || hour * 60 + minute < previous) {
        throw FormatException('Train timetable is unsorted or out of range: $value');
      }
      previous = hour * 60 + minute;
      times.add(value);
    }
    return _TrainDepartures(dayType, times);
  }

  void _changeDate(int offset) {
    setState(() {
      _selectedDate = _selectedDate.add(Duration(days: offset));
      _departures = _load();
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Column(
      children: [
        Row(
          children: [
            CupertinoButton(
              key: const ValueKey('train-timetable-previous-date'),
              padding: const EdgeInsets.symmetric(horizontal: 12),
              onPressed: () => _changeDate(-1),
              child: const Icon(CupertinoIcons.chevron_left),
            ),
            Expanded(
              child: Text(
                _dateKey,
                textAlign: TextAlign.center,
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
              ),
            ),
            CupertinoButton(
              key: const ValueKey('train-timetable-next-date'),
              padding: const EdgeInsets.symmetric(horizontal: 12),
              onPressed: () => _changeDate(1),
              child: const Icon(CupertinoIcons.chevron_right),
            ),
          ],
        ),
        Expanded(
          child: FutureBuilder<_TrainDepartures>(
            future: _departures,
            builder: (context, snapshot) {
              if (snapshot.hasError) {
                return Center(
                  child: SelectableText(snapshot.error.toString()),
                );
              }
              if (!snapshot.hasData) {
                return const Center(child: CupertinoActivityIndicator());
              }
              final result = snapshot.requireData;
              final dayLabel = switch (result.dayType) {
                'weekday' => l10n.dayWeekday,
                'saturday' => l10n.daySaturday,
                'holiday' => l10n.dayHoliday,
                _ => throw StateError('Unexpected service day: ${result.dayType}'),
              };
              if (result.times.isEmpty) {
                return Column(
                  children: [
                    Text(dayLabel),
                    const SizedBox(height: 18),
                    Text(l10n.timetableNoDepartures),
                  ],
                );
              }
              final hours = <int, List<String>>{};
              for (final clock in result.times) {
                final parts = clock.split(':');
                final hour = int.parse(parts[0]);
                hours.putIfAbsent(hour, () => []).add(parts[1]);
              }
              return ListView(
                children: [
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    child: Text(dayLabel, textAlign: TextAlign.center),
                  ),
                  for (final entry in hours.entries)
                    Container(
                      decoration: const BoxDecoration(
                        border: Border(
                          bottom: BorderSide(
                            color: CupertinoColors.separator,
                            width: 0.5,
                          ),
                        ),
                      ),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Container(
                            width: 50,
                            padding: const EdgeInsets.symmetric(vertical: 12),
                            alignment: Alignment.center,
                            color: CupertinoColors.systemGrey6,
                            child: Text(
                              entry.key.toString().padLeft(2, '0'),
                              style: const TextStyle(
                                fontSize: 16,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                          Expanded(
                            child: Padding(
                              padding: const EdgeInsets.all(12),
                              child: Wrap(
                                spacing: 16,
                                runSpacing: 10,
                                children: [
                                  for (final minute in entry.value)
                                    Text(
                                      minute,
                                      style: const TextStyle(
                                        fontSize: 16,
                                        fontWeight: FontWeight.w600,
                                      ),
                                    ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                ],
              );
            },
          ),
        ),
      ],
    );
  }
}

class _TrainDepartures {
  final String dayType;
  final List<String> times;

  const _TrainDepartures(this.dayType, this.times);
}
