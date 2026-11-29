import 'dart:convert';

/// Curated station order for the four Toei subway lines, from the Tokyo
/// Metropolitan Bureau of Transportation's published station-number listing.
/// A schema error is fatal: never synthesize a partial diagram.
class ToeiSubwayMapData {
  final List<ToeiSubwayLineData> lines;

  const ToeiSubwayMapData._(this.lines);

  static const expectedCounts = {'A': 20, 'I': 27, 'S': 21, 'E': 38};
  static const expectedNames = {
    'A': '浅草線',
    'I': '三田線',
    'S': '新宿線',
    'E': '大江戸線',
  };

  factory ToeiSubwayMapData.parse(String source) {
    final decoded = jsonDecode(source);
    if (decoded is! Map<String, dynamic> ||
        decoded['schema'] != 'toei_subway_station_order/v1' ||
        decoded['lines'] is! List) {
      throw const FormatException('都営地下鉄路線図のデータ形式が不正です');
    }
    final rawLines = decoded['lines'] as List;
    if (rawLines.length != expectedCounts.length) {
      throw FormatException('都営地下鉄4路線が揃っていません: ${rawLines.length}');
    }
    final lines = <ToeiSubwayLineData>[];
    for (var lineIndex = 0; lineIndex < rawLines.length; lineIndex++) {
      final raw = rawLines[lineIndex];
      if (raw is! Map<String, dynamic>) {
        throw FormatException('路線データが不正です: lineIndex=$lineIndex');
      }
      final code = raw['code'];
      final name = raw['name'];
      final color = raw['color'];
      final stops = raw['stations'];
      if (code is! String ||
          name != expectedNames[code] ||
          code != expectedCounts.keys.elementAt(lineIndex) ||
          color is! String ||
          !RegExp(r'^#[0-9a-fA-F]{6}$').hasMatch(color) ||
          stops is! List ||
          stops.length != expectedCounts[code]) {
        throw FormatException('路線・駅数・色が不正です: line=$code');
      }
      final stations = <ToeiSubwayStationData>[];
      final seen = <String>{};
      for (var i = 0; i < stops.length; i++) {
        final item = stops[i];
        if (item is! Map<String, dynamic>) {
          throw FormatException('駅データが不正です: line=$code index=$i');
        }
        final id = item['id'];
        final stationName = item['name'];
        final expectedId = '$code${(i + 1).toString().padLeft(2, '0')}';
        if (id != expectedId ||
            stationName is! String ||
            stationName.trim().isEmpty ||
            !seen.add(stationName)) {
          throw FormatException('駅の番号・名称が不正です: id=$id expected=$expectedId');
        }
        stations.add(ToeiSubwayStationData(id: id as String, name: stationName));
      }
      lines.add(ToeiSubwayLineData(
        code: code,
        name: name as String,
        hexColor: color,
        stations: List.unmodifiable(stations),
      ));
    }
    final result = ToeiSubwayMapData._(List.unmodifiable(lines));
    for (final station in ['三田', '大門', '蔵前', '神保町', '春日', '森下', '新宿']) {
      if (result.stationCodes(station).length != 2) {
        throw FormatException('都営線乗換駅が不完全です: $station');
      }
    }
    return result;
  }

  List<String> stationCodes(String name) => [
    for (final line in lines)
      for (final station in line.stations)
        if (station.name == name) station.id,
  ];

  /// Only exact same-name, same-station transfers are marked automatically.
  /// Distinct station-name interchange pairs require separately audited links.
  List<String> otherLineCodes(String name, String ownCode) =>
      stationCodes(name).where((id) => !id.startsWith(ownCode)).toList();
}

class ToeiSubwayLineData {
  final String code;
  final String name;
  final String hexColor;
  final List<ToeiSubwayStationData> stations;

  const ToeiSubwayLineData({
    required this.code,
    required this.name,
    required this.hexColor,
    required this.stations,
  });
}

class ToeiSubwayStationData {
  final String id;
  final String name;

  const ToeiSubwayStationData({required this.id, required this.name});
}
