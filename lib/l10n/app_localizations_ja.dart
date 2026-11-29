// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Japanese (`ja`).
class AppLocalizationsJa extends AppLocalizations {
  AppLocalizationsJa([String locale = 'ja']) : super(locale);

  @override
  String get routeGeometryApproximate => '経路線は概略です。一部または全体を停留所などの位置で結んでいます。';

  @override
  String get appNameTokyo => '都営でGO';

  @override
  String get appNameSendai => '仙台でGO';

  @override
  String get bootstrapFailed => '起動に失敗しました';

  @override
  String get updateRequiredTitle => 'アップデートが必要です';

  @override
  String get updateNow => '最新版に更新';

  @override
  String get updateStoreUnavailable =>
      'App Store または Google Play を開いて最新版へ更新してください。';

  @override
  String currentVersionLabel(String version) {
    return '現在のバージョン: $version';
  }

  @override
  String minimumVersionLabel(String version) {
    return '必要なバージョン: $version 以降';
  }

  @override
  String get retry => '再試行';

  @override
  String get tabSearch => '検索';

  @override
  String get tabDiscover => 'みつける';

  @override
  String get tabFavorites => 'お気に入り';

  @override
  String get myRouteTitle => 'お気に入り';

  @override
  String get savedRouteAddMemo => 'メモを追加';

  @override
  String get savedRouteEditMemo => '編集';

  @override
  String get savedRouteMemoTitle => 'お気に入りのメモ';

  @override
  String get savedRouteMemoPlaceholder => 'この経路について覚えておきたいこと';

  @override
  String get savedRoutesEmpty => '保存された経路はありません';

  @override
  String get planSavedRoute => 'この経路でおでかけ';

  @override
  String get savedRouteMatchFound => '保存した経路と同じ乗車経路を先頭に表示しています';

  @override
  String get savedRouteMatchNotFound => '同じ乗車経路は今回の検索候補にありません。別の経路を選択してください。';

  @override
  String get addToMyRoute => 'お気に入りに追加';

  @override
  String get removeFromMyRoute => 'お気に入りから削除';

  @override
  String get tabHistory => '履歴';

  @override
  String get tabSettings => '設定';

  @override
  String get currentLocationFailed => '現在地を取得できませんでした';

  @override
  String get ok => 'OK';

  @override
  String get mapPickerTitle => '地図から選ぶ';

  @override
  String get mapSelectedPlace => '地図で選択した場所';

  @override
  String get done => '完了';

  @override
  String get departureDateTime => '出発日時';

  @override
  String get departureSearch => '出発(検索)';

  @override
  String get arrivalSearch => '到着(検索)';

  @override
  String get search => '検索';

  @override
  String errorWithMessage(String message) {
    return 'エラー: $message';
  }

  @override
  String get routeNotFound => '経路が見つかりませんでした';

  @override
  String get selectDepartureAndArrival => '出発と到着を選択';

  @override
  String get transportSubwayAndBus => '都営地下鉄・バス';

  @override
  String get transportBusOnly => '都営バスのみ';

  @override
  String get transportSelectionLabel => '交通機関を選択';

  @override
  String get tokyoTransportScopeDescription =>
      '検索画面で、ご自身が無料で利用できる交通機関を選択してください。適用資格をアプリが判定または保証するものではありません。';

  @override
  String get transportToeiBus => '都営バス';

  @override
  String get transportToeiSubway => '都営地下鉄';

  @override
  String get transportTokyoMetro => '東京メトロ';

  @override
  String get transportSelectionRequired => '利用する交通機関を1つ以上選択してください。';

  @override
  String get includeEstimatedTransferRoutes => '推定乗換を含む経路も表示';

  @override
  String get estimatedTransferRouteLabel => '推定乗換を含む経路';

  @override
  String get estimatedTransferRouteDescription =>
      'この経路には未確認の乗換が含まれます。駅間の接続関係は公式データで確認されていますが、実際の通路・徒歩距離・乗換時間・利用可能時間は未確認です。乗換時間にはアプリによる15分の推定値を使用しています。利用前に駅の公式案内をご確認ください。';

  @override
  String get tokyoMetroDataAttribution =>
      '東京メトロのデータは公共交通オープンデータセンターが提供しています。正確性・完全性は保証されません。';

  @override
  String tokyoMetroDataVersion(
    String version,
    String start,
    String end,
    String obtained,
  ) {
    return '東京メトロGTFS $version（有効期間 $start～$end、取得 $obtained）／公共交通オープンデータセンター提供。正確性・完全性は保証されません。';
  }

  @override
  String get preferFewTransfers => '乗換少ない優先';

  @override
  String get preferShortTime => '時間短い優先';

  @override
  String get nearestStop => '最寄り停留所';

  @override
  String walkAboutMinutes(int minutes) {
    return '徒歩約$minutes分';
  }

  @override
  String walkAboutDistance(String distance) {
    return '徒歩$distance程度';
  }

  @override
  String get walkWithinRange => '徒歩圏内';

  @override
  String walkLimitNotice(int meters) {
    return '（徒歩上限${meters}m内で探索）';
  }

  @override
  String get fallbackTitle => '目的地までの都営経路が見つかりません';

  @override
  String fallbackBody(String destination, String stop, String walkText) {
    return '都営だけでは$destinationの近くまで行けません。最寄りは「$stop」で、ここから$walkText。';
  }

  @override
  String fallbackQuestion(String limitText) {
    return 'それでもこの経路を使いますか？$limitText';
  }

  @override
  String get activeSoloTrip => '現在進行中の移動';

  @override
  String get activeGroupTrip => '現在進行中のグループ';

  @override
  String get statusPlanning => '計画中';

  @override
  String get statusTraveling => '移動中';

  @override
  String participantsActive(int count) {
    return '$count人が参加中';
  }

  @override
  String get pleaseWait => 'しばらくお待ち下さい';

  @override
  String get placeSearchPlaceholder => '場所名・住所で検索';

  @override
  String placeSuggestionsFailed(String error) {
    return '場所候補を取得できませんでした: $error';
  }

  @override
  String get placeMissingId => '場所候補に place_id がありません';

  @override
  String placeCoordinatesFailed(String error) {
    return '場所の座標を取得できませんでした: $error';
  }

  @override
  String get unnamedPlace => '地点';

  @override
  String get originFallback => '出発地';

  @override
  String get destinationFallback => '目的地';

  @override
  String destinationWalkSuffix(int minutes) {
    return '（目的地まで徒歩約$minutes分）';
  }

  @override
  String get fareUnavailable => '運賃計算対象外';

  @override
  String get fareUnknown => '支払額不明';

  @override
  String fareReimbursement(int yen) {
    return 'いったん $yen円';
  }

  @override
  String get fareFreePass => '支払 0円（乗車証）';

  @override
  String farePay(int yen) {
    return '支払 $yen円';
  }

  @override
  String totalTimeChip(int minutes) {
    return '所要 $minutes分';
  }

  @override
  String transfersChip(int count) {
    return '乗換 $count';
  }

  @override
  String ridesChip(int count) {
    return '乗車区間 $count';
  }

  @override
  String walkChip(int meters) {
    return '徒歩 ${meters}m';
  }

  @override
  String approxMinutes(int minutes) {
    return '（約$minutes分）';
  }

  @override
  String stopsCount(int count) {
    return ' $count停';
  }

  @override
  String walkSegment(String distance, String duration) {
    return '徒歩 $distance$duration';
  }

  @override
  String routeFutureSuggestion(String date) {
    return 'ご指定の日時は運行終了または運休日のため、\\n$date の経路を表示しています。';
  }

  @override
  String get endpointDeparture => '出発';

  @override
  String get endpointDestination => '目的地';

  @override
  String get fallbackPartialTitle => '目的地付近までの経路のみ表示しています';

  @override
  String fallbackPartialBody(String destination, String stop, String walkText) {
    return '$destinationに直接到達できません。最寄りは「$stop」で、ここから$walkTextです。';
  }

  @override
  String get summaryDuration => '所要時間';

  @override
  String get summaryTransfers => '乗換';

  @override
  String get summaryRideSegments => '乗車区間';

  @override
  String get summaryWalk => '徒歩';

  @override
  String minutesValue(int minutes) {
    return '$minutes分';
  }

  @override
  String normalFareLine(int yen) {
    return '通常運賃 $yen円';
  }

  @override
  String payNowFareLine(int yen) {
    return '今回の支払 $yen円';
  }

  @override
  String effectiveFareLine(int yen) {
    return '支給後の実質 $yen円';
  }

  @override
  String approximateMinutes(int minutes) {
    return '約$minutes分';
  }

  @override
  String stopCount(int count) {
    return '$count停';
  }

  @override
  String get walkTitle => '徒歩';

  @override
  String get deleteBookmarkTitle => 'お気に入りから削除';

  @override
  String get deleteBookmarkMessage => 'この経路をお気に入りから削除しますか?';

  @override
  String get cancel => 'キャンセル';

  @override
  String get delete => '削除';

  @override
  String get savedTitle => '保存しました';

  @override
  String get savedToMyRoute => 'お気に入りに追加しました。';

  @override
  String get notSelected => '未選択';

  @override
  String get chooseDifferentRoute => '別の経路を選択してください';

  @override
  String get startRoute => 'この経路で行く';

  @override
  String get expiredRouteTitle => '出発予定時刻を過ぎています';

  @override
  String get expiredRouteMessage => 'この経路の出発予定時刻を過ぎました。現在時刻で経路を検索し直してください。';

  @override
  String get expiredRouteResearch => '現在時刻で再検索';

  @override
  String get preparingTrip => '移動を準備中…';

  @override
  String get close => '閉じる';

  @override
  String get tripStartFailed => '移動を開始できませんでした';

  @override
  String get activeTripExists => '進行中の移動があります';

  @override
  String activeTripMessage(String title) {
    return '$title\\n完了または中止してから、新しい移動を開始してください。';
  }

  @override
  String get openActiveTrip => '進行中の移動を開く';

  @override
  String get researching => '再検索中...';

  @override
  String get routeAtTimeNotFound => '指定された日時の経路が見つかりませんでした。';

  @override
  String researchFailed(String error) {
    return '再検索に失敗しました: $error';
  }

  @override
  String get runSearch => '検索実行';

  @override
  String get confirm => '決定';

  @override
  String get activeGroupExists => '現在進行中のお出かけグループがあります';

  @override
  String get viewGroupDetails => 'お出かけグループ詳細を見る';

  @override
  String overlappingTrip(String title) {
    return '期間がかぶるおでかけがあります\\n($title)';
  }

  @override
  String get cannotCreate => '作成できません';

  @override
  String get createGroup => 'お出かけグループ作成';

  @override
  String get searchReturnTrip => '帰りも検索する';

  @override
  String get returnDepartureTime => '帰りの出発時刻';

  @override
  String get departureTime => '出発時刻';

  @override
  String get searchWithConditions => 'この条件で検索';

  @override
  String outboundSummary(int minutes, int transfers) {
    return '所要時間 $minutes分・乗換 $transfers回';
  }

  @override
  String get chooseReturnRouteTitle => '帰りの経路を選択してください';

  @override
  String get chooseReturnRouteMessage => '行きと帰りが揃ってからお出かけグループ作成ができます。';

  @override
  String get createRoundTripTitle => 'この往復でお出かけグループを作成';

  @override
  String roundTripSummary(String outbound, String inbound) {
    return '行き: $outbound\\n帰り: $inbound';
  }

  @override
  String get create => '作成する';

  @override
  String createFailed(String error) {
    return '作成に失敗しました: $error';
  }

  @override
  String get errorTitle => 'エラー';

  @override
  String get settlementDiscount => '割引';

  @override
  String get settlementFreePass => '無料乗車証';

  @override
  String get settlementReimbursement => '後日支給';

  @override
  String get dayWeekday => '平日';

  @override
  String get daySaturday => '土曜';

  @override
  String get dayHoliday => '日・祝';

  @override
  String timetableAtStop(String stop) {
    return '$stop 発の時刻表';
  }

  @override
  String nextThreeBuses(String dayType) {
    return '次の3本（$dayType）';
  }

  @override
  String get fullTimetable => '全時刻表';

  @override
  String timetableHour(int hour) {
    return '$hour時';
  }

  @override
  String get timetableNoDepartures => 'このあと発車する便はありません';

  @override
  String nextBus(String dayType) {
    return '次のバス ($dayType)';
  }

  @override
  String get boarding => '乗車';

  @override
  String get alighting => '降車';

  @override
  String get segmentGuideTitle => '経路案内';

  @override
  String segmentRideSummary(int minutes, int count) {
    return '乗車$minutes分 / $count停留所';
  }

  @override
  String segmentDepartureAt(String time) {
    return '$time発';
  }

  @override
  String segmentArrivalAt(String time) {
    return '$time着';
  }

  @override
  String get googleMapsOpenFailed => 'Google Mapsを開けませんでした';

  @override
  String get openInGoogleMaps => 'Google Mapsで開く';

  @override
  String get refreshVehiclePosition => '現在位置を更新';

  @override
  String get endTrip => '移動を終了';

  @override
  String get noTrackableBus => 'この経路には追跡できるバス便がありません';

  @override
  String vehiclePositionUnsupported(String appName) {
    return '$appNameではバス現在位置は未対応です';
  }

  @override
  String get realtimeNotLoaded => 'リアルタイム位置を取得していません';

  @override
  String get busCurrentPosition => 'バス現在位置';

  @override
  String vehicleLabel(String vehicleId) {
    return '車両 $vehicleId';
  }

  @override
  String latLonLabel(String lat, String lon) {
    return '緯度 $lat / 経度 $lon';
  }

  @override
  String fetchedAt(String time) {
    return '取得時刻 $time';
  }

  @override
  String get refreshEvery30Seconds => '30秒ごとに更新します';

  @override
  String get realtimeNotAvailable => 'この便のリアルタイム位置はまだ見つかりません';

  @override
  String realtimeFetchError(String error) {
    return 'リアルタイム取得エラー: $error';
  }

  @override
  String get headingToFirstStop => '始発停留所へ向かっています';

  @override
  String headingToNamedFirstStop(String stopName) {
    return '$stopName（始発停留所）へ向かっています';
  }

  @override
  String stoppedAt(String stopName) {
    return '$stopNameに停車中';
  }

  @override
  String headingToStop(String stopName) {
    return '$stopNameへ向かっています';
  }

  @override
  String get tripTitle => '移動';

  @override
  String tripLoadFailed(String error) {
    return '移動を読み込めませんでした: $error';
  }

  @override
  String get tripNotFound => '移動が見つかりません';

  @override
  String navigationLoadFailed(String error) {
    return 'ナビを表示できませんでした: $error';
  }

  @override
  String get currentRoute => '今回の経路';

  @override
  String stepCounter(int completed, int total) {
    return '$completed / $total ステップ';
  }

  @override
  String get viewFullRoute => '経路全体を見る';

  @override
  String get historyTitle => '履歴';

  @override
  String get historyDeleteTitle => 'この履歴を削除しますか？';

  @override
  String get historyDeleteMessage => 'あなたの履歴一覧から削除します。共有されたおでかけ自体は削除されません。';

  @override
  String historyDeleteFailed(String error) {
    return '履歴を削除できませんでした: $error';
  }

  @override
  String get historyEmpty => '履歴はありません';

  @override
  String historyLoadFailed(String error) {
    return '履歴を読み込めませんでした: $error';
  }

  @override
  String historyTransfers(int count) {
    return '乗換 $count回';
  }

  @override
  String historyWalkMinutes(int minutes) {
    return '徒歩 $minutes分';
  }

  @override
  String historyParticipants(int count) {
    return '$count人参加';
  }

  @override
  String get soloTripDetailTitle => '移動の詳細';

  @override
  String get soloTripRouteAndSchedule => '経路と予定';

  @override
  String get travelPhasePlanning => '計画中';

  @override
  String get travelPhaseActive => '移動中';

  @override
  String get travelPhaseCompleted => '完了';

  @override
  String get travelPhaseCancelled => '中止';

  @override
  String get endingTrip => '終了処理中…';

  @override
  String get cancelTrip => '移動を中止する';

  @override
  String arrivalSaveFailed(String error) {
    return '到着の保存に失敗しました: $error';
  }

  @override
  String get cancelTripQuestion => '移動を中止しますか？';

  @override
  String get cancelTripHistoryNotice => 'この移動は中止として履歴に残ります。';

  @override
  String get back => '戻る';

  @override
  String get cancelAction => '中止する';

  @override
  String cancelTripFailed(String error) {
    return '移動を中止できませんでした: $error';
  }

  @override
  String get arrived => '到着しました';

  @override
  String nextStop(String stopName) {
    return '次: $stopName';
  }

  @override
  String remainingBusStops(int count) {
    return 'のこり $count 回停車';
  }

  @override
  String remainingRailStops(int count) {
    return 'のこり $count 駅';
  }

  @override
  String get categoryMeeting => '集合';

  @override
  String get categoryDeparture => '出発';

  @override
  String get categoryRide => '移動';

  @override
  String get categoryWalk => '徒歩';

  @override
  String get categoryArrival => '到着';

  @override
  String get categoryGoal => 'ゴール';

  @override
  String get categoryEvent => '予定';

  @override
  String realtimeScheduleFallback(String error) {
    return '次便のRealtime確認に失敗したため、予定時刻で判定しています: $error';
  }

  @override
  String get replanHelper => '予定はまだ変更していません。新しい経路を確認してから選べます。';

  @override
  String get navIdleStatus => '待機中';

  @override
  String get navBusRideStatus => '🚌乗車中';

  @override
  String get navRailRideStatus => '🚇乗車中';

  @override
  String navRideArrivalSummary(
    String arrivalTime,
    String rideTitle,
    String destination,
  ) {
    return '$arrivalTime $rideTitle $destination到着予定';
  }

  @override
  String get navPreDepartureMain => '出発前';

  @override
  String navPlannedDepartureSub(String time) {
    return '$time 出発予定';
  }

  @override
  String get navPreStartStatus => '開始前';

  @override
  String navMeetingCountdownMain(int minutes) {
    return 'あと$minutes分';
  }

  @override
  String navMeetingScheduledSub(String time, String label) {
    return '$time $label';
  }

  @override
  String get navMeetingActionMain => '人数を確認しましょう';

  @override
  String navMeetingNextSub(String time, String label) {
    return '次の予定\n$time $label';
  }

  @override
  String navStartsInSub(int hours, int minutes) {
    return '開始まで あと $hours時間$minutes分';
  }

  @override
  String get navMovingStatus => '移動中';

  @override
  String get navMeetingDefaultSub => '集合場所へ向かいましょう';

  @override
  String get navMeetingStatus => '集合';

  @override
  String get navArrivedDefaultSub => '到着しました';

  @override
  String get navArrivedStatus => '到着';

  @override
  String navGoalArrivedMain(String destination) {
    return '$destination';
  }

  @override
  String get navWaitingDefaultSub => '時間まで待機しましょう';

  @override
  String get navWaitingStatus => '待機';

  @override
  String navWalkHeadingMain(String destination) {
    return '$destinationにむかう';
  }

  @override
  String navWalkDistanceSub(double meters) {
    return '${meters}m 徒歩';
  }

  @override
  String navPositionCheckingMain(String rideTitle) {
    return '$rideTitle 📍';
  }

  @override
  String get navBusWaitingMain => '待機中';

  @override
  String get navPositionCheckingSub => '📍';

  @override
  String navBusPositionCheckingAtStopSub(String stopName) {
    return '$stopName 📍';
  }

  @override
  String get navWaitingToBoardStatus => '乗車待ち';

  @override
  String get navSearchingStatus => '検索中…';

  @override
  String navApproachingBusMain(String rideTitle, int count) {
    return '$rideTitle $count停留所前';
  }

  @override
  String navApproachingBusDistance(int count) {
    return '$count停留所前';
  }

  @override
  String navApproachingRailMain(String rideTitle, int count) {
    return '$rideTitle $count駅前';
  }

  @override
  String navApproachingRailDistance(int count) {
    return '$count駅前';
  }

  @override
  String navNowAtSub(String placeName) {
    return '乗る場所:$placeName';
  }

  @override
  String get navArrivedMain => '到着';

  @override
  String get navGetOffNextMain => '次で降ります';

  @override
  String navStaleBusNotice(String movementText, int ageMinutes) {
    return 'バスがどこかさがしています\n$movementText（約$ageMinutes分前）';
  }

  @override
  String navStopId(String stopId) {
    return '停留所ID $stopId';
  }

  @override
  String get navUnknownStop => '不明';

  @override
  String navMovingToward(String place) {
    return '$placeへ走行中';
  }

  @override
  String navStaleRailNotice(String place, int ageMinutes) {
    return '列車の位置情報を確認しています\n$place（約$ageMinutes分前）';
  }

  @override
  String get navUnknownStation => '駅不明';

  @override
  String get navTripEndedMain => '終了';

  @override
  String get navTripEndedSub => 'お疲れ様でした';

  @override
  String get navTripEndedStatus => 'お出かけ終了';

  @override
  String get navTripCancelledMain => '中止';

  @override
  String get navTripCancelledSub => 'グループは解散されました';

  @override
  String get navTripCancelledStatus => '中止';

  @override
  String navDepartureCountdownMain(String leaveTime, int minutes) {
    return '$leaveTime 出発　あと$minutes分';
  }

  @override
  String get navDepartureLabel => '出発';

  @override
  String navDepartureRemaining(int minutes) {
    return 'あと$minutes分';
  }

  @override
  String navWalkBoardingCountdown(int minutes) {
    return '乗車まで$minutes分';
  }

  @override
  String navBoardingSub(String rideTime, String routeTitle) {
    return '$rideTime $routeTitle 乗車';
  }

  @override
  String navBoardingPlannedSub(String rideTime, String routeTitle) {
    return '$rideTime $routeTitle 乗車予定';
  }

  @override
  String navWalkToRideCountdownMain(
    String rideTime,
    String destination,
    int minutes,
  ) {
    return '$rideTime $destinationにむかう　あと$minutes分';
  }

  @override
  String get navRealtimeUnavailableNotice => '📍';

  @override
  String get navRealtimeRefreshingSemantics => 'リアルタイム位置情報を更新中';

  @override
  String get scheduleNow => 'いま';

  @override
  String get scheduleNext => 'つぎ';

  @override
  String get scheduleLater => 'そのうち';

  @override
  String get waitTitle => '待ち時間';

  @override
  String waitAt(String place) {
    return '$place で待機';
  }

  @override
  String navRideDirection(String destination) {
    return '$destination方面';
  }

  @override
  String navArrivalPlannedDestination(String destination) {
    return '$destination 到着予定';
  }

  @override
  String navCompactRideArrival(String arrivalTime, String destination) {
    return '$arrivalTime · $destination到着予定';
  }

  @override
  String navRideCurrentPlaceMain(String rideTitle, String placeName) {
    return '$rideTitle $placeName';
  }

  @override
  String replanTitle(String place) {
    return '$placeから経路を見直す';
  }

  @override
  String replanCompareFrom(String time) {
    return '$timeから利用できる経路を比較します';
  }

  @override
  String get replanRefreshing => '移動状況が変わったため、新しい到着見込みで経路を再検索しています…';

  @override
  String get replanBlocked => '現在の再探索起点を取得できません。状況が確認できるまで経路変更は確定できません。';

  @override
  String get replanCurrentPlan => '現在の予定';

  @override
  String replanArrivalPlanned(String time) {
    return '$time 到着予定';
  }

  @override
  String get replanNewRouteCandidates => '新しい経路の候補';

  @override
  String replanCandidate(int index, String time) {
    return '候補$index  $time着';
  }

  @override
  String get replanNewRoute => '新しい経路';

  @override
  String get replanCompareOnly => 'いまは比較だけです。この画面を閉じても予定は変更されません。';

  @override
  String get replanKeepOriginal => '元の経路を続ける';

  @override
  String get replanApply => 'この経路に変更';

  @override
  String get replanUpdatedNotice => '移動状況が変わったため、経路を更新しました。内容を確認してください。';

  @override
  String replanApplyFailed(String error) {
    return '経路を変更できませんでした: $error';
  }

  @override
  String replanRefreshFailed(String error) {
    return '最新の移動状況で経路を更新できませんでした: $error';
  }

  @override
  String get replanRefreshAgain => 'もう一度更新';

  @override
  String replanTransfers(int count) {
    return '乗換え $count回';
  }

  @override
  String get replanNoRoute => 'この時刻から利用できる新しい経路が見つかりませんでした。';

  @override
  String get replanUnknownTime => '時刻不明';

  @override
  String get replanWalkOnly => '徒歩のみ';

  @override
  String get fareSettingsTitle => '設定';

  @override
  String get fareSettingsHeading => '運賃・乗車証';

  @override
  String get fareSettingsDescription =>
      '利用する制度や所持乗車証を自分で選択します。住所・障害区分・年齢などから資格を自動判定しません。';

  @override
  String fareSettingsError(String error) {
    return '設定エラー: $error';
  }

  @override
  String get fareOpenOtherSettings => 'その他の設定を開く';

  @override
  String get fareOfficialInfo => '公式情報を確認';

  @override
  String get settlementNormal => '通常払い';

  @override
  String get settlementReimbursementLong => 'いったん支払い・後日支給';

  @override
  String get farePolicyNormal => '通常運賃';

  @override
  String get farePolicyTokyoMentalDisabilityPass => '精神障害者都営交通乗車証';

  @override
  String get exploreTitle => '一本で行ける場所を探す';

  @override
  String get exploreDescription => '現在地から乗り換えなしで行ける\n都営交通の駅・バス停を探します。';

  @override
  String get exploreNearbyButton => '周辺を探索する';

  @override
  String get exploreStartPrompt => 'ボタンを押して検索を開始してください';

  @override
  String get exploreNoNearbyStops => '近くにバス停が見つかりませんでした';

  @override
  String get exploreSearching => '検索中...';

  @override
  String get exploreContentLoading => 'みつける情報を読み込み中...';

  @override
  String exploreSearchFailed(String error) {
    return '検索に失敗しました: $error';
  }

  @override
  String exploreContentLoadFailed(String error) {
    return 'みつける情報の読み込みに失敗しました: $error';
  }

  @override
  String exploreNearestStop(String name) {
    return '最寄り: $name';
  }

  @override
  String exploreDistanceFromCurrent(int meters) {
    return '現在地から約${meters}m';
  }

  @override
  String exploreReachableCount(int count) {
    return '$count箇所の駅・バス停へ一本で行けます';
  }

  @override
  String exploreRouteLabel(String route) {
    return '系統: $route';
  }

  @override
  String get languageSettingsTitle => '言語';

  @override
  String get languageSystem => '端末の設定に合わせる';

  @override
  String languageSaveFailed(String error) {
    return '言語設定を保存できませんでした: $error';
  }

  @override
  String scheduleWalkTo(String destination, String duration) {
    return '$destinationまで歩く$duration';
  }

  @override
  String scheduleBoardAt(String place) {
    return '$placeで乗車';
  }

  @override
  String scheduleArriveAt(String place) {
    return '$placeに到着';
  }

  @override
  String get currentLocationLabel => '現在地';

  @override
  String get currentLocationSetLabel => '現在地(設定)';

  @override
  String get mapLongPress => '長押しで地点を選択';

  @override
  String get mapConfirm => 'この地点を決定';

  @override
  String experienceAround(String name) {
    return '$name周辺';
  }

  @override
  String get experienceLoadFailed => '周辺情報を取得できませんでした';

  @override
  String get experienceEmpty => 'おすすめのスポットが見つかりませんでした';

  @override
  String experienceCentralStop(String name) {
    return '中心となるバス停: $name';
  }

  @override
  String experienceSpotCount(int count) {
    return '$count箇所のスポットが含まれます';
  }

  @override
  String get experienceGoHere => 'ここに行く';

  @override
  String get experienceFindNearbyReviews => 'Google マップで周辺の口コミを探す';

  @override
  String get experienceNearbyReviewsHint => '地図上の施設を選ぶと、その施設の口コミを確認できます。';

  @override
  String get experienceMemo => 'みつけるメモ';

  @override
  String get experienceSurroundings => '周辺のようす';

  @override
  String get experienceTagWater => '川沿い';

  @override
  String get experienceTagPark => '公園';

  @override
  String get experienceTagShopping => '商店街';

  @override
  String get experienceTagHistory => '歴史';

  @override
  String get experienceWaterPark => '川沿いをのんびり散歩できるエリア';

  @override
  String get experienceShopping => '昔ながらの商店街をぶらぶら楽しめる';

  @override
  String get experienceHistory => '寺社が点在する落ち着いた下町エリア';

  @override
  String get experiencePark => '近所で気軽にひと休みできるエリア';

  @override
  String get experienceResidential => '静かな住宅エリアを感じられる';

  @override
  String get settingsUserInfo => 'ユーザー情報';

  @override
  String get settingsUserName => 'ユーザー名';

  @override
  String get settingsChangeUserName => 'ユーザー名の変更';

  @override
  String get settingsNewName => '新しい名前';

  @override
  String get settingsSave => '保存';

  @override
  String get settingsGuest => 'ゲスト';

  @override
  String get settingsJoinTrip => 'おでかけに参加';

  @override
  String get settingsJoinTripDescription => '参加コードを入力';

  @override
  String get settingsJoinCodeTitle => '参加コードを入力';

  @override
  String get settingsJoinCodeHint => '6桁の参加コード';

  @override
  String get settingsJoinCodeInvalid => '6桁の数字を入力してください';

  @override
  String get settingsJoin => '参加';

  @override
  String get settingsUserId => 'ユーザーID';

  @override
  String get settingsLoading => '読み込み中...';

  @override
  String get settingsIdCopied => 'IDをコピーしました';

  @override
  String get settingsEnableStaff => '職員・管理者向け機能を有効にする';

  @override
  String get settingsStaffDescription => '報告書作成や詳細な管理機能を表示します';

  @override
  String get settingsManualLocation => '現在地を手動入力';

  @override
  String get settingsSearchLocation => '位置を検索して設定';

  @override
  String settingsCurrentCoordinates(String latitude, String longitude) {
    return '現在の設定: $latitude, $longitude';
  }

  @override
  String get settingsUsingGps => '現在の設定: GPSの値を使用中';

  @override
  String get settingsResetGps => 'クリアしてGPSに戻す';

  @override
  String get settingsAdminMenu => 'デバッグ・管理者メニュー';

  @override
  String get settingsTimeOffset => '時間オフセット設定';

  @override
  String get settingsTimeOffsetDescription => '現在時刻を指定した時間だけずらします（デバッグ用）';

  @override
  String get settingsHours => '時間';

  @override
  String get settingsMinutes => '分';

  @override
  String get settingsReset => 'リセット';

  @override
  String get settingsApply => '設定';

  @override
  String settingsNoTimeOffset(String time) {
    return '設定なし（現在時刻: $time）';
  }

  @override
  String settingsTimeOffsetSummary(String hours, String minutes, String time) {
    return 'オフセット: $hours時間 $minutes分\n設定後の時刻: $time';
  }

  @override
  String get settingsCreateDebugTrip => 'デバッグ: 東墨田三丁目〜中居堀の経路を作成';

  @override
  String get settingsDebugTripDescription => '行き: 15分後、帰り: 2時間後\n東墨田三丁目 ⇔ 中居堀';

  @override
  String get settingsCreatingDebugTrip => 'デバッグ用のおでかけを作成中...';

  @override
  String get settingsDebugOutboundNotFound => '行きの経路が見つかりません';

  @override
  String get settingsDebugInboundNotFound => '帰りの経路が見つかりません';

  @override
  String get settingsDeleteAllTrips => '【危険】全おでかけデータ削除';

  @override
  String get settingsDeleteAllTripsDescription => 'Firestoreのtripsコレクションを空にします';

  @override
  String get settingsDeleteAllTitle => '全データ削除';

  @override
  String get settingsDeleteAllConfirmation =>
      '全ての「おでかけ」データを削除します。\n本当によろしいですか？\nこの操作は取り消せません。';

  @override
  String get settingsDeleting => '削除中...';

  @override
  String get settingsAllTripsDeleted => '全てのデータを削除しました';

  @override
  String get settingsOpenAsLeader => '最新の旅を「リーダー」として開く';

  @override
  String get settingsOpenAsLeaderDescription => '最後に作成されたおでかけの管理画面を表示';

  @override
  String get settingsTripReports => 'おでかけ一覧・実施報告書';

  @override
  String get settingsTripReportsDescription => '過去の旅の確認と報告書作成';

  @override
  String get settingsOpenAsMember => '最新の旅を「メンバー」として開く';

  @override
  String get settingsOpenAsMemberDescription => '最後に作成されたおでかけの参加者画面を表示';

  @override
  String get settingsNoTrip => 'おでかけが見つかりません。まずは作成してください。';

  @override
  String get settingsMemberModeEnabled => 'メンバーモードに切り替わりました';

  @override
  String get settingsNoJoinableTrip => '参加可能なおでかけが見つかりません';

  @override
  String replanPrepareFailed(String error) {
    return '経路見直しの準備に失敗しました: $error';
  }

  @override
  String get groupTripStartChecking => 'おでかけ開始状況を確認中…';

  @override
  String get groupReplanLeaderNotice => 'グループの経路変更はリーダーだけが確定できます。';

  @override
  String get groupScheduleManualNotice => '予定時刻の変更は経路を変更せず、以降の予定時刻だけをずらします。';

  @override
  String get groupReplanTitle => 'グループの経路を見直す';

  @override
  String get groupReplanDescription =>
      '現在地と移動状況から新しい経路を比較できます。変更を確定できるのはリーダーだけです。';

  @override
  String get groupScheduleUpdating => '予定を更新中…';

  @override
  String groupScheduleShift(int minutes) {
    return '以降の予定を$minutes分ずらす';
  }

  @override
  String groupSchedulePrepareFailed(String error) {
    return '予定変更の準備に失敗しました: $error';
  }

  @override
  String groupScheduleShiftQuestion(int minutes) {
    return '以降の予定を$minutes分ずらしますか？';
  }

  @override
  String get groupScheduleShiftScope => '現在より後の予定時刻をまとめて変更します。経路自体は変更しません。';

  @override
  String groupScheduleShiftAction(int minutes) {
    return '$minutes分ずらす';
  }

  @override
  String get groupScheduleEstimateChanged => '確認中に到着見込みが変わりました。もう一度確認してください。';

  @override
  String get groupScheduleUserUnavailable => '予定変更を行うユーザーIDを取得できません';

  @override
  String groupScheduleShifted(int minutes) {
    return '以降の予定を$minutes分ずらしました';
  }

  @override
  String groupScheduleShiftFailed(String error) {
    return '予定を変更できませんでした: $error';
  }

  @override
  String get routeMapUnavailable => '経路を地図に表示できません';

  @override
  String get routeMapStart => '出発地';

  @override
  String get routeMapExpand => '地図を拡大';

  @override
  String get routeMapEnd => '目的地';

  @override
  String get replanMapAnchor => '経路見直し地点';

  @override
  String get replanReviewAction => '経路を見直す';

  @override
  String get replanSearching => '新しい経路を検索中…';

  @override
  String get replanSearchStateChanged =>
      '検索中に移動状況が変わりました。もう一度「経路を見直す」を押してください。';

  @override
  String get replanTripUnavailable => '現在のTripを取得できません';

  @override
  String replanAppliedFrom(String place) {
    return '$placeからの新しい経路に変更しました';
  }

  @override
  String replanSearchFailed(String error) {
    return '新しい経路を検索できませんでした: $error';
  }

  @override
  String get replanPreviewStateChanged =>
      '比較表示中に移動状況が変わりました。最新の経路へ更新してから選び直してください。';

  @override
  String get replanUserUnavailable => '経路変更を行うユーザーIDを取得できません';

  @override
  String get groupReplanUnavailableHere => 'この画面からグループ経路は変更できません';

  @override
  String get groupReplanLeaderOnly => 'グループの経路を変更できるのはリーダーだけです';

  @override
  String get groupGuideTitle => 'おでかけのしおり';

  @override
  String get groupGuideButton => 'しおり';

  @override
  String get groupJoinCode => '参加コード';

  @override
  String get groupJoinCodeCopied => '参加コードをコピーしました';

  @override
  String get groupBasicInfo => '基本情報';

  @override
  String get groupLeader => 'リーダー';

  @override
  String get groupDate => '実施日';

  @override
  String get groupParticipants => '参加者';

  @override
  String get groupGuideSchedule => 'しおり (予定)';

  @override
  String get groupEdit => 'おでかけ編集';

  @override
  String groupLoadFailed(String error) {
    return 'おでかけを読み込めませんでした: $error';
  }

  @override
  String get groupNotFound => 'おでかけが見つかりません';

  @override
  String groupNotActive(String phase) {
    return '移動中ではありません: $phase';
  }

  @override
  String get groupLeaderTraveling => 'リーダー移動中';

  @override
  String get groupManagement => 'おでかけ管理';

  @override
  String get groupTodaySchedule => '今日の予定';

  @override
  String groupCompletedCount(int count) {
    return '完了 $count 件';
  }

  @override
  String get groupScheduleAllCompleted => 'すべての予定を完了しました。';

  @override
  String get groupOpenManagement => 'おでかけ管理を開く';

  @override
  String get groupArrivedTitle => '目的地に到着';

  @override
  String get groupArrivedQuestion =>
      '往路（行き）が完了しましたか？\n「はい」を押すと、帰りのナビゲーションが準備されます。';

  @override
  String get groupNo => 'いいえ';

  @override
  String get groupYes => 'はい';

  @override
  String get groupArrivalRecorded => '到着を記録しました。帰りもお気をつけて！';

  @override
  String groupUpdateFailed(String error) {
    return '更新に失敗しました: $error';
  }

  @override
  String get groupEndTitle => 'おでかけ終了';

  @override
  String get groupEndQuestion => '本当に終了しますか？\nメンバーの画面も「終了」に切り替わります。';

  @override
  String get groupEndAction => '終了する';

  @override
  String get groupEnded => 'おでかけを終了しました';

  @override
  String groupEndFailed(String error) {
    return '終了処理に失敗しました: $error';
  }

  @override
  String get groupUpdating => '更新中…';

  @override
  String get groupArriveAndReturn => '目的地に到着（帰り支度）';

  @override
  String get groupEndTrip => 'おでかけを終了する';

  @override
  String get groupReplanExplanation =>
      '乗車前は保存済みの経路出発地点、移動中は確認できた駅・停留所を基準に、目的地までの経路を現在の時刻で再検索します。';

  @override
  String get groupMemberReplanNotice => '経路変更はリーダーだけが確定できます。必要ならリーダーに確認してください。';

  @override
  String get groupMemberScheduleNotice => '予定の変更はリーダーが行います。必要ならリーダーに確認してください。';

  @override
  String get groupNotifyQuestion => '引率者に通知を送りますか?';

  @override
  String get groupNotified => '引率者に通知しました!';

  @override
  String get groupNotify => '通知する';

  @override
  String get groupMemberMode => 'おでかけモード';

  @override
  String get groupMemberView => '参加者画面を見る';

  @override
  String get groupMemberViewHint => '参加者に表示されている現在の案内を確認';

  @override
  String get groupMemberPreview => '参加者画面';

  @override
  String get groupBackToLeader => '管理画面に戻る';

  @override
  String get groupExitMode => 'モード終了';

  @override
  String get groupExitQuestion => '通常モードに戻りますか?';

  @override
  String get groupHelpNotice => '困ったときは「ヘルプ／連絡する」を押してください。音声で読み上げます。';

  @override
  String get groupHelp => 'ヘルプ';

  @override
  String get groupHelpContact => 'ヘルプ / 連絡';

  @override
  String get groupReturnNormal => '通常モードに戻る';

  @override
  String get groupScheduleEdit => '予定を編集';

  @override
  String get groupScheduleAdd => '予定を追加';

  @override
  String get groupScheduleOnsite => '現地での予定';

  @override
  String get groupScheduleOnsiteEmpty => '現地での予定はまだありません';

  @override
  String get groupScheduleRouteManaged => '交通部分は経路から自動作成されます';

  @override
  String get groupScheduleTitleRequired => 'タイトルを入力してください';

  @override
  String groupScheduleOnsiteWindow(String start, String end) {
    return '$start〜$end の間で予定を追加できます';
  }

  @override
  String groupScheduleOnsiteWindowError(String start, String end) {
    return '現地の予定は $start〜$end の間にしてください';
  }

  @override
  String groupScheduleRouteSummary(String start, String end, int count) {
    return '$start → $end ・ $count件';
  }

  @override
  String groupScheduleAdditionalRoute(int number) {
    return '移動 $number';
  }

  @override
  String groupTimeLabel(String time) {
    return '時刻: $time';
  }

  @override
  String get groupOutbound => '行き';

  @override
  String get groupInbound => '帰り';

  @override
  String get groupScheduleTitleField => 'タイトル';

  @override
  String get groupScheduleDetailsField => '詳細 (任意)';

  @override
  String get groupScheduleLegField => '区間';

  @override
  String get groupAdd => '追加';

  @override
  String get groupSchedule => 'スケジュール';

  @override
  String get groupScheduleDeleteQuestion => '削除しますか？';

  @override
  String groupScheduleDeleteDescription(String title) {
    return '「$title」をスケジュールから削除します。';
  }

  @override
  String get groupTripList => 'お出かけ一覧';

  @override
  String get groupTripListEmpty => 'お出かけの記録がありません';

  @override
  String groupSoloSummary(String date) {
    return '$date - 移動';
  }

  @override
  String groupTripSummary(String date, int count) {
    return '$date - おでかけ・$count名参加';
  }

  @override
  String get groupNoScheduleInfo => '日程情報がありません';

  @override
  String get groupStarted => 'おでかけを開始しました';

  @override
  String groupStartFailed(String error) {
    return '開始に失敗しました: $error';
  }

  @override
  String get groupReplanQuestion => '経路を見直しますか？';

  @override
  String groupLateStartDescription(int minutes) {
    return '予定より$minutes分遅れて開始しました。\n\n電車・バスの時刻を予定差ぶん横にずらすことはせず、必要なら現在時刻と経路上の出発地点を基準に経路を再検索します。';
  }

  @override
  String get groupContinue => 'そのまま続行';

  @override
  String get groupCancelTooltip => 'おでかけを中止';

  @override
  String groupTripTo(String destination) {
    return '$destinationへのおでかけ';
  }

  @override
  String get groupCodeHint => 'いつでも確認・コピーできます';

  @override
  String get groupCopy => 'コピー';

  @override
  String get groupChangeReturnTime => '帰りの時間を変更';

  @override
  String get groupReturnDelayedHint => '予定より遅れている場合はこちら';

  @override
  String get groupReturnUpdated => '帰りのスケジュールを更新しました';

  @override
  String get groupGuideHint => 'グループ詳細や参加コードを確認';

  @override
  String get groupScheduleHint => '同じ画面からスケジュールを確認・編集';

  @override
  String get groupMap => '地図 (Map)';

  @override
  String get groupTransfersToDestination => '目的地までの乗り換え';

  @override
  String get groupMembers => 'メンバー (Members)';

  @override
  String get groupRollCall => '点呼用';

  @override
  String get groupNoParticipants => '参加者がまだいません';

  @override
  String get groupJoined => '参加済み';

  @override
  String get groupStartAtMeeting => '集合時間になると開始できます';

  @override
  String get groupMeetingNotSet => '集合の予定が未設定です';

  @override
  String get groupStartTrip => 'お出かけを開始する';

  @override
  String get groupOutboundActive => '往路 移動中';

  @override
  String get groupInboundActive => '復路 移動中';

  @override
  String groupPhaseLabel(String phase) {
    return '状態: $phase';
  }

  @override
  String get groupCancelQuestion => 'おでかけを中止しますか？';

  @override
  String get groupCancelDescription =>
      'この操作は取り消せません。\n中止すると、参加者全員の画面で「解散」と表示され、旅が終了します。';

  @override
  String get groupCancelled => 'おでかけを中止しました';

  @override
  String get groupReportMemoSaved => 'メモを保存しました';

  @override
  String groupReportSaveFailed(String error) {
    return '保存に失敗しました: $error';
  }

  @override
  String get groupReportTitle => '実施報告書';

  @override
  String get groupReportSchedule => '実施日程と時間';

  @override
  String get groupReportAttendance => '出席者と出欠状況';

  @override
  String get groupReportSos => 'SOS発生状況';

  @override
  String get groupReportNotes => '対応メモ';

  @override
  String groupReportDate(String date) {
    return '実施日: $date';
  }

  @override
  String get groupReportStatus => 'ステータス: ';

  @override
  String get groupReportActive => '実施中';

  @override
  String get groupReportStart => '開始';

  @override
  String get groupReportEnd => '終了(予定)';

  @override
  String groupReportSosCount(int count) {
    return 'SOS回数: $count';
  }

  @override
  String get groupReportDemoSos => 'SOS通知記録 (ダミーデータ)';

  @override
  String get groupReportDemoFall => '転倒により軽傷';

  @override
  String get groupReportDemoLost => 'はぐれてしまった';

  @override
  String get groupReportDemoReunited => '合流完了';

  @override
  String get groupReportNotesHint => '特記事項や対応内容を入力してください';

  @override
  String get routeSearchErrorTitle => '経路を検索できませんでした';

  @override
  String get routeSearchLimitMessage =>
      '経路の候補が多いため、検索を完了できませんでした。出発地・到着地や出発日時を変更して、もう一度お試しください。';

  @override
  String get routeSearchErrorMessage =>
      '検索中に問題が発生しました。通信環境を確認するか、少し時間をおいてから、もう一度お試しください。';

  @override
  String get routeSearchByTime => '時間優先で検索';

  @override
  String get adPrivacyOptions => '広告のプライバシー設定';

  @override
  String get rideVehiclePosition => '車両の現在位置（乗車中の目安）';

  @override
  String get rideVehicleStopped => 'この停留所に停車中';

  @override
  String get rideVehicleMoving => '次の停留所へ移動中';

  @override
  String get rideNextStop => '次の停留所';

  @override
  String get ridePositionNotConfirmed =>
      '現在位置を停留所一覧で確認できません。リアルタイム情報を確認してください。';

  @override
  String get toeiSubwayMapTitle => '都営地下鉄路線図';

  @override
  String get toeiSubwayMapDescription => '4路線の駅順をオフラインで確認';

  @override
  String get toeiSubwayMapAll => '全路線';

  @override
  String get toeiSubwayMapFit => '全体を表示';

  @override
  String get toeiSubwayMapSchematic =>
      '駅番号順の独自路線図です。実際の地理的位置や所要時間は表しません。ピンチ操作で拡大できます。';

  @override
  String get toeiSubwayMapAttribution =>
      '駅データ：東京都交通局「都営地下鉄駅基本情報」（CC BY）。構成・作図：都営GO。';

  @override
  String get walkGeometryLoading => '徒歩経路を取得中…';

  @override
  String get walkGeometryUnavailable => '徒歩経路未取得：線は表示していません';

  @override
  String get walkGeometrySchematic => '経路概略（徒歩経路未取得）';

  @override
  String get walkGeometrySurfaceOnly =>
      '地上徒歩線の参考表示。駅構内・端点との接続は未確認。距離・時間は検索結果のままです。';
}
