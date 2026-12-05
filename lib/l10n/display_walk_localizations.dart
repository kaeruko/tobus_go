import 'app_localizations.dart';

extension DisplayWalkLocalizations on AppLocalizations {
  String get walkOutdoorArrival => _walkText(
    '建物付近の屋外到達点まで。入口までの接続は未確認。到達点：Google Maps',
    'To the outdoor arrival point near the building. Connection to the entrance is unverified. Arrival point: Google Maps',
    '건물 근처 야외 도착점까지 표시합니다. 입구 연결은 미확인입니다. 도착점: Google Maps',
    '显示至建筑附近的室外到达点。入口连接尚未确认。到达点：Google Maps',
  );
  String get partialWalkGeometry => _walkText(
    '一部の徒歩経路を取得できません。取得できた区間だけ表示しています。',
    'Some walking sections are unavailable. Only retrieved sections are shown.',
    '일부 도보 경로를 가져올 수 없습니다. 가져온 구간만 표시합니다.',
    '部分步行路线无法获取，仅显示已获取的路段。',
  );
  String get walkGeometryReference => _walkText(
    '徒歩経路の参考表示。駅構内・端点との接続は未確認。距離・時間は検索結果のままです。',
    'Walking path illustration. Station interiors and endpoint connections are unverified. Search distance and time are unchanged.',
    '보행 경로 참고 표시입니다. 역 내부와 끝점 연결은 미확인입니다. 검색 거리와 시간은 유지됩니다.',
    '仅供参考的步行路线。站内与端点连接尚未确认。搜索距离和时间保持不变。',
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
