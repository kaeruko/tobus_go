import 'app_localizations.dart';

extension DisplayWalkLocalizations on AppLocalizations {
  String get partialWalkGeometry => _walkText(
    '一部の徒歩経路を取得できません。取得できた地上区間だけ表示しています。',
    'Some walking sections are unavailable. Only retrieved surface sections are shown.',
    '일부 도보 경로를 가져올 수 없습니다. 확인된 지상 구간만 표시합니다.',
    '部分步行路线无法获取，仅显示已获取的地面路段。',
  );
  String _walkText(String ja, String en, String ko, String zh) =>
      switch (localeName.split('_').first) {
        'ja' => ja,
        'ko' => ko,
        'zh' => zh,
        _ => en,
      };

  String get stationGroundEntrances =>
      _walkText('駅の地上出入口', 'Station entrances', '역 지상 출입구', '车站地面出入口');
  String get noReviewedStation => _walkText(
    'この地点で指定できる駅はありません',
    'No reviewed station is available here',
    '이 지점에서 지정할 수 있는 역이 없습니다',
    '此地点没有可指定的车站',
  );
  String get clearStationSelection =>
      _walkText('駅の指定を解除', 'Clear station selection', '역 지정 해제', '清除车站选择');
  String walkFacilityEndpoint(int number, bool start) => _walkText(
    '徒歩$number：${start ? '出発側' : '到着側'}',
    'Walk $number: ${start ? 'start' : 'end'}',
    '도보 $number: ${start ? '출발' : '도착'}',
    '步行$number：${start ? '出发端' : '到达端'}',
  );
}
