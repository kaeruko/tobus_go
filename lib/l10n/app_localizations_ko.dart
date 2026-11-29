// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Korean (`ko`).
class AppLocalizationsKo extends AppLocalizations {
  AppLocalizationsKo([String locale = 'ko']) : super(locale);

  @override
  String get routeGeometryApproximate =>
      '이 경로선은 개략도입니다. 일부 또는 전체 구간은 정류장과 출발·도착 지점을 연결해 표시합니다.';

  @override
  String get appNameTokyo => '도에이 GO';

  @override
  String get appNameSendai => '센다이 GO';

  @override
  String get bootstrapFailed => '앱을 시작할 수 없습니다';

  @override
  String get updateRequiredTitle => '업데이트가 필요합니다';

  @override
  String get updateNow => '지금 업데이트';

  @override
  String get updateStoreUnavailable =>
      'App Store 또는 Google Play를 열어 최신 버전으로 업데이트해 주세요.';

  @override
  String currentVersionLabel(String version) {
    return '현재 버전: $version';
  }

  @override
  String minimumVersionLabel(String version) {
    return '필요 버전: $version 이상';
  }

  @override
  String get retry => '다시 시도';

  @override
  String get tabSearch => '검색';

  @override
  String get tabDiscover => '둘러보기';

  @override
  String get tabFavorites => '즐겨찾기';

  @override
  String get myRouteTitle => '즐겨찾기';

  @override
  String get savedRouteAddMemo => '메모 추가';

  @override
  String get savedRouteEditMemo => '편집';

  @override
  String get savedRouteMemoTitle => '즐겨찾기 메모';

  @override
  String get savedRouteMemoPlaceholder => '이 경로에 대해 기억해 둘 내용을 입력하세요';

  @override
  String get savedRoutesEmpty => '저장된 경로가 없습니다';

  @override
  String get planSavedRoute => '이 경로로 일정 만들기';

  @override
  String get savedRouteMatchFound => '저장한 경로와 동일한 탑승 경로를 먼저 표시합니다.';

  @override
  String get savedRouteMatchNotFound =>
      '이번 검색 결과에 동일한 탑승 경로가 없습니다. 다른 경로를 선택해 주세요.';

  @override
  String get addToMyRoute => '즐겨찾기에 추가';

  @override
  String get removeFromMyRoute => '즐겨찾기에서 삭제';

  @override
  String get tabHistory => '기록';

  @override
  String get tabSettings => '설정';

  @override
  String get currentLocationFailed => '현재 위치를 가져올 수 없습니다';

  @override
  String get ok => '확인';

  @override
  String get mapPickerTitle => '지도에서 선택';

  @override
  String get mapSelectedPlace => '지도에서 선택한 장소';

  @override
  String get done => '완료';

  @override
  String get departureDateTime => '출발 일시';

  @override
  String get departureSearch => '출발지';

  @override
  String get arrivalSearch => '도착지';

  @override
  String get search => '검색';

  @override
  String errorWithMessage(String message) {
    return '오류: $message';
  }

  @override
  String get routeNotFound => '경로를 찾을 수 없습니다';

  @override
  String get selectDepartureAndArrival => '출발지와 도착지를 선택하세요';

  @override
  String get transportSubwayAndBus => '도에이 지하철·버스';

  @override
  String get transportBusOnly => '도에이 버스만';

  @override
  String get transportSelectionLabel => '교통수단 선택';

  @override
  String get tokyoTransportScopeDescription =>
      '검색 화면에서 본인이 무료로 이용할 수 있는 교통수단을 선택해 주세요. 앱은 이용 자격을 판단하거나 보장하지 않습니다.';

  @override
  String get transportToeiBus => '도에이 버스';

  @override
  String get transportToeiSubway => '도에이 지하철';

  @override
  String get transportTokyoMetro => '도쿄 메트로';

  @override
  String get transportSelectionRequired => '교통수단을 하나 이상 선택해 주세요.';

  @override
  String get includeEstimatedTransferRoutes => '추정 환승이 포함된 경로도 표시';

  @override
  String get estimatedTransferRouteLabel => '추정 환승이 포함된 경로';

  @override
  String get estimatedTransferRouteDescription =>
      '이 경로에는 확인되지 않은 환승이 포함되어 있습니다. 역 간 연결 관계는 공식 데이터에서 확인되었지만 실제 통로, 도보 거리, 환승 시간 및 이용 가능 시간은 확인되지 않았습니다. 앱은 환승 시간으로 15분을 가정합니다. 이용 전에 역의 공식 안내를 확인해 주세요.';

  @override
  String get tokyoMetroDataAttribution =>
      '도쿄 메트로 데이터는 대중교통 오픈데이터 센터에서 제공합니다. 정확성과 완전성은 보장되지 않습니다.';

  @override
  String tokyoMetroDataVersion(
    String version,
    String start,
    String end,
    String obtained,
  ) {
    return '도쿄 메트로 GTFS $version (유효 기간 $start~$end, 취득 $obtained) / 대중교통 오픈데이터 센터 제공. 정확성과 완전성은 보장되지 않습니다.';
  }

  @override
  String get preferFewTransfers => '환승 적은 순';

  @override
  String get preferShortTime => '소요 시간 짧은 순';

  @override
  String get nearestStop => '가장 가까운 정류장';

  @override
  String walkAboutMinutes(int minutes) {
    return '도보 약 $minutes분';
  }

  @override
  String walkAboutDistance(String distance) {
    return '도보 약 $distance';
  }

  @override
  String get walkWithinRange => '도보 이동 가능';

  @override
  String walkLimitNotice(int meters) {
    return ' (도보 한도 ${meters}m 이내에서 검색)';
  }

  @override
  String get fallbackTitle => '도에이 교통만으로 도착지까지 가는 경로를 찾을 수 없습니다';

  @override
  String fallbackBody(String destination, String stop, String walkText) {
    return '도에이 교통만으로는 $destination 근처까지 갈 수 없습니다. 가장 가까운 정류장은 “$stop”이며, 이후 $walkText.';
  }

  @override
  String fallbackQuestion(String limitText) {
    return '그래도 이 경로를 사용하시겠습니까?$limitText';
  }

  @override
  String get activeSoloTrip => '진행 중인 일정';

  @override
  String get activeGroupTrip => '진행 중인 그룹 일정';

  @override
  String get statusPlanning => '계획 중';

  @override
  String get statusTraveling => '이동 중';

  @override
  String participantsActive(int count) {
    return '참가자: $count명';
  }

  @override
  String get pleaseWait => '잠시만 기다려 주세요';

  @override
  String get placeSearchPlaceholder => '장소명 또는 주소로 검색';

  @override
  String placeSuggestionsFailed(String error) {
    return '장소 검색 결과를 불러올 수 없습니다: $error';
  }

  @override
  String get placeMissingId => '선택한 장소에 place_id가 없습니다';

  @override
  String placeCoordinatesFailed(String error) {
    return '이 장소의 좌표를 가져올 수 없습니다: $error';
  }

  @override
  String get unnamedPlace => '장소';

  @override
  String get originFallback => '출발지';

  @override
  String get destinationFallback => '도착지';

  @override
  String destinationWalkSuffix(int minutes) {
    return ' (도착지까지 도보 약 $minutes분)';
  }

  @override
  String get fareUnavailable => '운임 계산 불가';

  @override
  String get fareUnknown => '운임 미확인';

  @override
  String fareReimbursement(int yen) {
    return '먼저 ¥$yen 지불';
  }

  @override
  String get fareFreePass => '¥0 지불(승차증)';

  @override
  String farePay(int yen) {
    return '¥$yen 지불';
  }

  @override
  String totalTimeChip(int minutes) {
    return '$minutes분';
  }

  @override
  String transfersChip(int count) {
    return '환승: $count회';
  }

  @override
  String ridesChip(int count) {
    return '승차 구간: $count개';
  }

  @override
  String walkChip(int meters) {
    return '도보: ${meters}m';
  }

  @override
  String approxMinutes(int minutes) {
    return ' (약 $minutes분)';
  }

  @override
  String stopsCount(int count) {
    return ' $count개 정류장';
  }

  @override
  String walkSegment(String distance, String duration) {
    return '도보 $distance$duration';
  }

  @override
  String routeFutureSuggestion(String date) {
    return '선택한 시간에는 운행이 종료되었거나 운행하지 않습니다.\\n$date의 경로를 표시합니다.';
  }

  @override
  String get endpointDeparture => '출발';

  @override
  String get endpointDestination => '도착';

  @override
  String get fallbackPartialTitle => '가장 가까운 이용 가능 경로를 표시합니다';

  @override
  String fallbackPartialBody(String destination, String stop, String walkText) {
    return '이 경로로는 $destination까지 바로 갈 수 없습니다. 가장 가까운 정류장은 “$stop”이며, 이후 $walkText.';
  }

  @override
  String get summaryDuration => '소요 시간';

  @override
  String get summaryTransfers => '환승';

  @override
  String get summaryRideSegments => '승차 구간';

  @override
  String get summaryWalk => '도보';

  @override
  String minutesValue(int minutes) {
    return '$minutes분';
  }

  @override
  String normalFareLine(int yen) {
    return '일반 운임 ¥$yen';
  }

  @override
  String payNowFareLine(int yen) {
    return '지금 지불 ¥$yen';
  }

  @override
  String effectiveFareLine(int yen) {
    return '환급 후 실질 운임 ¥$yen';
  }

  @override
  String approximateMinutes(int minutes) {
    return '약 $minutes분';
  }

  @override
  String stopCount(int count) {
    return '$count개 정류장';
  }

  @override
  String get walkTitle => '도보';

  @override
  String get deleteBookmarkTitle => '즐겨찾기에서 삭제';

  @override
  String get deleteBookmarkMessage => '이 경로를 즐겨찾기에서 삭제하시겠습니까?';

  @override
  String get cancel => '취소';

  @override
  String get delete => '삭제';

  @override
  String get savedTitle => '저장됨';

  @override
  String get savedToMyRoute => '즐겨찾기에 추가했습니다.';

  @override
  String get notSelected => '선택 안 함';

  @override
  String get chooseDifferentRoute => '다른 경로 선택';

  @override
  String get startRoute => '이 경로로 출발';

  @override
  String get expiredRouteTitle => '출발 예정 시간이 지났습니다';

  @override
  String get expiredRouteMessage =>
      '이 경로의 출발 예정 시간이 지났습니다. 현재 시간으로 다시 검색해 주세요.';

  @override
  String get expiredRouteResearch => '현재 시간으로 다시 검색';

  @override
  String get preparingTrip => '일정을 준비하는 중…';

  @override
  String get close => '닫기';

  @override
  String get tripStartFailed => '일정을 시작할 수 없습니다';

  @override
  String get activeTripExists => '이미 진행 중인 일정이 있습니다';

  @override
  String activeTripMessage(String title) {
    return '$title\\n새 일정을 시작하기 전에 현재 일정을 완료하거나 취소하세요.';
  }

  @override
  String get openActiveTrip => '현재 일정 열기';

  @override
  String get researching => '다시 검색 중...';

  @override
  String get routeAtTimeNotFound => '선택한 시간의 경로를 찾을 수 없습니다.';

  @override
  String researchFailed(String error) {
    return '다시 검색할 수 없습니다: $error';
  }

  @override
  String get runSearch => '검색';

  @override
  String get confirm => '완료';

  @override
  String get activeGroupExists => '이미 진행 중인 그룹 일정이 있습니다';

  @override
  String get viewGroupDetails => '그룹 일정 보기';

  @override
  String overlappingTrip(String title) {
    return '이 시간과 겹치는 다른 일정이 있습니다\\n($title)';
  }

  @override
  String get cannotCreate => '만들 수 없습니다';

  @override
  String get createGroup => '그룹 일정 만들기';

  @override
  String get searchReturnTrip => '돌아오는 경로 검색';

  @override
  String get returnDepartureTime => '돌아오는 출발 시간';

  @override
  String get departureTime => '출발 시간';

  @override
  String get searchWithConditions => '이 조건으로 검색';

  @override
  String outboundSummary(int minutes, int transfers) {
    return '소요 $minutes분 · 환승 $transfers회';
  }

  @override
  String get chooseReturnRouteTitle => '돌아오는 경로 선택';

  @override
  String get chooseReturnRouteMessage =>
      '그룹 일정을 만들기 전에 가는 길과 돌아오는 길을 모두 선택하세요.';

  @override
  String get createRoundTripTitle => '이 왕복 경로로 그룹 일정 만들기';

  @override
  String roundTripSummary(String outbound, String inbound) {
    return '가는 길: $outbound\\n돌아오는 길: $inbound';
  }

  @override
  String get create => '만들기';

  @override
  String createFailed(String error) {
    return '일정을 만들 수 없습니다: $error';
  }

  @override
  String get errorTitle => '오류';

  @override
  String get settlementDiscount => '할인';

  @override
  String get settlementFreePass => '무료 승차증';

  @override
  String get settlementReimbursement => '나중에 환급';

  @override
  String get dayWeekday => '평일';

  @override
  String get daySaturday => '토요일';

  @override
  String get dayHoliday => '휴일';

  @override
  String timetableAtStop(String stop) {
    return '$stop 출발 시간표';
  }

  @override
  String nextThreeBuses(String dayType) {
    return '다음 버스 3대 ($dayType)';
  }

  @override
  String get fullTimetable => '전체 시간표';

  @override
  String timetableHour(int hour) {
    return '$hour:00';
  }

  @override
  String get timetableNoDepartures => '예정된 출발이 없습니다.';

  @override
  String nextBus(String dayType) {
    return '다음 버스 ($dayType)';
  }

  @override
  String get boarding => '승차';

  @override
  String get alighting => '하차';

  @override
  String get segmentGuideTitle => '경로 안내';

  @override
  String segmentRideSummary(int minutes, int count) {
    return '승차 $minutes분 / $count개 정류장';
  }

  @override
  String segmentDepartureAt(String time) {
    return '$time 출발';
  }

  @override
  String segmentArrivalAt(String time) {
    return '$time 도착';
  }

  @override
  String get googleMapsOpenFailed => 'Google 지도를 열 수 없습니다';

  @override
  String get openInGoogleMaps => 'Google 지도에서 열기';

  @override
  String get refreshVehiclePosition => '버스 위치 새로고침';

  @override
  String get endTrip => '일정 종료';

  @override
  String get noTrackableBus => '이 경로에는 위치를 추적할 수 있는 버스 운행이 없습니다';

  @override
  String vehiclePositionUnsupported(String appName) {
    return '$appName에서는 실시간 버스 위치를 지원하지 않습니다';
  }

  @override
  String get realtimeNotLoaded => '실시간 위치가 아직 불러와지지 않았습니다';

  @override
  String get busCurrentPosition => '실시간 버스 위치';

  @override
  String vehicleLabel(String vehicleId) {
    return '차량 $vehicleId';
  }

  @override
  String latLonLabel(String lat, String lon) {
    return '위도 $lat / 경도 $lon';
  }

  @override
  String fetchedAt(String time) {
    return '업데이트 $time';
  }

  @override
  String get refreshEvery30Seconds => '30초마다 업데이트';

  @override
  String get realtimeNotAvailable => '이 버스의 실시간 위치는 아직 이용할 수 없습니다';

  @override
  String realtimeFetchError(String error) {
    return '실시간 위치를 가져올 수 없습니다: $error';
  }

  @override
  String get headingToFirstStop => '첫 번째 정류장으로 이동 중';

  @override
  String headingToNamedFirstStop(String stopName) {
    return '$stopName(첫 정류장)으로 이동 중';
  }

  @override
  String stoppedAt(String stopName) {
    return '$stopName에 정차 중';
  }

  @override
  String headingToStop(String stopName) {
    return '$stopName으로 이동 중';
  }

  @override
  String get tripTitle => '일정';

  @override
  String tripLoadFailed(String error) {
    return '일정을 불러올 수 없습니다: $error';
  }

  @override
  String get tripNotFound => '일정을 찾을 수 없습니다';

  @override
  String navigationLoadFailed(String error) {
    return '내비게이션을 표시할 수 없습니다: $error';
  }

  @override
  String get currentRoute => '현재 경로';

  @override
  String stepCounter(int completed, int total) {
    return '$completed / $total 단계';
  }

  @override
  String get viewFullRoute => '전체 경로 보기';

  @override
  String get historyTitle => '기록';

  @override
  String get historyDeleteTitle => '이 일정을 기록에서 삭제하시겠습니까?';

  @override
  String get historyDeleteMessage => '기록 목록에서만 삭제됩니다. 공유된 일정 자체는 삭제되지 않습니다.';

  @override
  String historyDeleteFailed(String error) {
    return '이 기록을 삭제할 수 없습니다: $error';
  }

  @override
  String get historyEmpty => '아직 일정이 없습니다';

  @override
  String historyLoadFailed(String error) {
    return '기록을 불러올 수 없습니다: $error';
  }

  @override
  String historyTransfers(int count) {
    return '환승: $count회';
  }

  @override
  String historyWalkMinutes(int minutes) {
    return '도보 $minutes분';
  }

  @override
  String historyParticipants(int count) {
    return '참가자 $count명';
  }

  @override
  String get soloTripDetailTitle => '일정 상세';

  @override
  String get soloTripRouteAndSchedule => '경로 및 일정';

  @override
  String get travelPhasePlanning => '계획 중';

  @override
  String get travelPhaseActive => '진행 중';

  @override
  String get travelPhaseCompleted => '완료';

  @override
  String get travelPhaseCancelled => '취소됨';

  @override
  String get endingTrip => '일정을 종료하는 중…';

  @override
  String get cancelTrip => '일정 취소';

  @override
  String arrivalSaveFailed(String error) {
    return '도착 기록을 저장할 수 없습니다: $error';
  }

  @override
  String get cancelTripQuestion => '이 일정을 취소하시겠습니까?';

  @override
  String get cancelTripHistoryNotice => '이 일정은 취소된 상태로 기록에 남습니다.';

  @override
  String get back => '뒤로';

  @override
  String get cancelAction => '일정 취소';

  @override
  String cancelTripFailed(String error) {
    return '일정을 취소할 수 없습니다: $error';
  }

  @override
  String get arrived => '도착했습니다';

  @override
  String nextStop(String stopName) {
    return '다음: $stopName';
  }

  @override
  String remainingBusStops(int count) {
    return '남은 정류장 $count개';
  }

  @override
  String remainingRailStops(int count) {
    return '남은 역 $count개';
  }

  @override
  String get categoryMeeting => '집합';

  @override
  String get categoryDeparture => '출발';

  @override
  String get categoryRide => '승차';

  @override
  String get categoryWalk => '도보';

  @override
  String get categoryArrival => '도착';

  @override
  String get categoryGoal => '목적지';

  @override
  String get categoryEvent => '일정';

  @override
  String realtimeScheduleFallback(String error) {
    return '다음 승차편의 실시간 확인에 실패해 예정 시간을 사용합니다: $error';
  }

  @override
  String get replanHelper => '아직 일정은 변경되지 않았습니다. 새 경로를 확인한 뒤 선택하세요.';

  @override
  String get navIdleStatus => '대기 중';

  @override
  String get navBusRideStatus => '🚌 승차 중';

  @override
  String get navRailRideStatus => '🚇 승차 중';

  @override
  String navRideArrivalSummary(
    String arrivalTime,
    String rideTitle,
    String destination,
  ) {
    return '$arrivalTime $rideTitle · $destination 도착 예정';
  }

  @override
  String get navPreDepartureMain => '출발 전';

  @override
  String navPlannedDepartureSub(String time) {
    return '$time 출발 예정';
  }

  @override
  String get navPreStartStatus => '시작 전';

  @override
  String navMeetingCountdownMain(int minutes) {
    return '$minutes분 남음';
  }

  @override
  String navMeetingScheduledSub(String time, String label) {
    return '$time $label';
  }

  @override
  String get navMeetingActionMain => '모두 모였는지 확인하세요';

  @override
  String navMeetingNextSub(String time, String label) {
    return '다음\\n$time $label';
  }

  @override
  String navStartsInSub(int hours, int minutes) {
    return '시작까지 $hours시간 $minutes분';
  }

  @override
  String get navMovingStatus => '이동 중';

  @override
  String get navMeetingDefaultSub => '집합 장소로 이동하세요';

  @override
  String get navMeetingStatus => '집합';

  @override
  String get navArrivedDefaultSub => '도착했습니다';

  @override
  String get navArrivedStatus => '도착';

  @override
  String navGoalArrivedMain(String destination) {
    return '$destination';
  }

  @override
  String get navWaitingDefaultSub => '예정 시간까지 기다리세요';

  @override
  String get navWaitingStatus => '대기 중';

  @override
  String navWalkHeadingMain(String destination) {
    return '$destination으로 이동';
  }

  @override
  String navWalkDistanceSub(double meters) {
    return '도보 ${meters}m';
  }

  @override
  String navPositionCheckingMain(String rideTitle) {
    return '$rideTitle 📍';
  }

  @override
  String get navBusWaitingMain => '대기 중';

  @override
  String get navPositionCheckingSub => '📍';

  @override
  String navBusPositionCheckingAtStopSub(String stopName) {
    return '$stopName 📍';
  }

  @override
  String get navWaitingToBoardStatus => '승차 대기 중';

  @override
  String get navSearchingStatus => '검색 중…';

  @override
  String navApproachingBusMain(String rideTitle, int count) {
    return '$rideTitle · $count개 정류장 전';
  }

  @override
  String navApproachingBusDistance(int count) {
    return '$count개 정류장 전';
  }

  @override
  String navApproachingRailMain(String rideTitle, int count) {
    return '$rideTitle · $count개 역 전';
  }

  @override
  String navApproachingRailDistance(int count) {
    return '$count개 역 전';
  }

  @override
  String navNowAtSub(String placeName) {
    return '승차 위치: $placeName';
  }

  @override
  String get navArrivedMain => '도착';

  @override
  String get navGetOffNextMain => '다음 정류장에서 내리세요';

  @override
  String navStaleBusNotice(String movementText, int ageMinutes) {
    return '버스 위치 확인 중\\n$movementText ($ageMinutes분 전)';
  }

  @override
  String navStopId(String stopId) {
    return '정류장 ID $stopId';
  }

  @override
  String get navUnknownStop => '알 수 없는 정류장';

  @override
  String navMovingToward(String place) {
    return '$place 방면으로 이동 중';
  }

  @override
  String navStaleRailNotice(String place, int ageMinutes) {
    return '열차 위치 확인 중\\n$place ($ageMinutes분 전)';
  }

  @override
  String get navUnknownStation => '알 수 없는 역';

  @override
  String get navTripEndedMain => '종료됨';

  @override
  String get navTripEndedSub => '이용해 주셔서 감사합니다';

  @override
  String get navTripEndedStatus => '일정 종료';

  @override
  String get navTripCancelledMain => '취소됨';

  @override
  String get navTripCancelledSub => '그룹 일정이 종료되었습니다';

  @override
  String get navTripCancelledStatus => '취소됨';

  @override
  String navDepartureCountdownMain(String leaveTime, int minutes) {
    return '$leaveTime 출발 · $minutes분 남음';
  }

  @override
  String get navDepartureLabel => '출발';

  @override
  String navDepartureRemaining(int minutes) {
    return '$minutes분 남음';
  }

  @override
  String navWalkBoardingCountdown(int minutes) {
    return '승차까지 $minutes분';
  }

  @override
  String navBoardingSub(String rideTime, String routeTitle) {
    return '$rideTime $routeTitle · 승차';
  }

  @override
  String navBoardingPlannedSub(String rideTime, String routeTitle) {
    return '$rideTime $routeTitle · 승차 예정';
  }

  @override
  String navWalkToRideCountdownMain(
    String rideTime,
    String destination,
    int minutes,
  ) {
    return '$rideTime편 탑승을 위해 $destination으로 이동 · $minutes분 남음';
  }

  @override
  String get navRealtimeUnavailableNotice => '📍';

  @override
  String get navRealtimeRefreshingSemantics => '실시간 위치 새로고침 중';

  @override
  String get scheduleNow => '현재';

  @override
  String get scheduleNext => '다음';

  @override
  String get scheduleLater => '나중';

  @override
  String get waitTitle => '대기';

  @override
  String waitAt(String place) {
    return '$place에서 대기';
  }

  @override
  String navRideDirection(String destination) {
    return '$destination 방면';
  }

  @override
  String navArrivalPlannedDestination(String destination) {
    return '$destination 도착 예정';
  }

  @override
  String navCompactRideArrival(String arrivalTime, String destination) {
    return '$arrivalTime · $destination 도착 예정';
  }

  @override
  String navRideCurrentPlaceMain(String rideTitle, String placeName) {
    return '$rideTitle · $placeName';
  }

  @override
  String replanTitle(String place) {
    return '$place에서 경로 다시 확인';
  }

  @override
  String replanCompareFrom(String time) {
    return '$time부터 이용 가능한 경로 비교';
  }

  @override
  String get replanRefreshing => '이동 상태가 변경되었습니다. 최신 예상 도착 시간으로 다시 검색합니다…';

  @override
  String get replanBlocked => '현재 위치가 확인될 때까지 이 지점에서는 경로 변경을 확정할 수 없습니다.';

  @override
  String get replanCurrentPlan => '현재 계획';

  @override
  String replanArrivalPlanned(String time) {
    return '$time경 도착';
  }

  @override
  String get replanNewRouteCandidates => '새 경로 후보';

  @override
  String replanCandidate(int index, String time) {
    return '후보 $index · $time 도착';
  }

  @override
  String get replanNewRoute => '새 경로';

  @override
  String get replanCompareOnly => '비교 화면입니다. 이 화면을 닫아도 현재 계획은 변경되지 않습니다.';

  @override
  String get replanKeepOriginal => '현재 경로 유지';

  @override
  String get replanApply => '이 경로 사용';

  @override
  String get replanUpdatedNotice => '이동 상태가 변경되어 경로 후보를 업데이트했습니다. 다시 확인해 주세요.';

  @override
  String replanApplyFailed(String error) {
    return '경로를 변경할 수 없습니다: $error';
  }

  @override
  String replanRefreshFailed(String error) {
    return '최신 이동 상태에 맞춰 경로를 업데이트할 수 없습니다: $error';
  }

  @override
  String get replanRefreshAgain => '다시 시도';

  @override
  String replanTransfers(int count) {
    return '환승: $count회';
  }

  @override
  String get replanNoRoute => '현재 시간부터 이용 가능한 새 경로가 없습니다.';

  @override
  String get replanUnknownTime => '시간 확인 불가';

  @override
  String get replanWalkOnly => '도보만';

  @override
  String get fareSettingsTitle => '설정';

  @override
  String get fareSettingsHeading => '운임 및 승차증';

  @override
  String get fareSettingsDescription =>
      '이용하는 운임 제도나 승차증을 직접 선택하세요. 앱은 주소, 장애 여부, 연령 등의 개인정보를 바탕으로 이용 자격을 자동 판단하지 않습니다.';

  @override
  String fareSettingsError(String error) {
    return '설정 오류: $error';
  }

  @override
  String get fareOpenOtherSettings => '다른 설정 열기';

  @override
  String get fareOfficialInfo => '공식 정보 보기';

  @override
  String get settlementNormal => '일반 운임';

  @override
  String get settlementReimbursementLong => '먼저 지불 후 나중에 환급';

  @override
  String get farePolicyNormal => '일반 운임';

  @override
  String get farePolicyTokyoMentalDisabilityPass => '정신장애인용 도에이 교통 승차증';

  @override
  String get exploreTitle => '환승 없이 갈 수 있는 곳 찾기';

  @override
  String get exploreDescription =>
      '현재 위치에서 환승 없이 갈 수 있는 도에이 지하철역과 버스 정류장을 찾습니다.';

  @override
  String get exploreNearbyButton => '주변 둘러보기';

  @override
  String get exploreStartPrompt => '버튼을 눌러 검색을 시작하세요.';

  @override
  String get exploreNoNearbyStops => '주변에서 버스 정류장을 찾을 수 없습니다.';

  @override
  String get exploreSearching => '검색 중...';

  @override
  String get exploreContentLoading => '둘러보기 정보를 불러오는 중...';

  @override
  String exploreSearchFailed(String error) {
    return '검색 실패: $error';
  }

  @override
  String exploreContentLoadFailed(String error) {
    return '둘러보기 정보를 불러올 수 없습니다: $error';
  }

  @override
  String exploreNearestStop(String name) {
    return '가장 가까운 곳: $name';
  }

  @override
  String exploreDistanceFromCurrent(int meters) {
    return '현재 위치에서 약 ${meters}m';
  }

  @override
  String exploreReachableCount(int count) {
    return '환승 없이 $count개 역·정류장에 갈 수 있습니다';
  }

  @override
  String exploreRouteLabel(String route) {
    return '노선: $route';
  }

  @override
  String get languageSettingsTitle => '언어';

  @override
  String get languageSystem => '시스템 설정';

  @override
  String languageSaveFailed(String error) {
    return '언어 설정을 저장할 수 없습니다: $error';
  }

  @override
  String scheduleWalkTo(String destination, String duration) {
    return '$destination까지 도보$duration';
  }

  @override
  String scheduleBoardAt(String place) {
    return '$place에서 승차';
  }

  @override
  String scheduleArriveAt(String place) {
    return '$place에 도착';
  }

  @override
  String get currentLocationLabel => '현재 위치';

  @override
  String get currentLocationSetLabel => '현재 위치(설정됨)';

  @override
  String get mapLongPress => '길게 눌러 위치 선택';

  @override
  String get mapConfirm => '이 위치 사용';

  @override
  String experienceAround(String name) {
    return '$name 주변';
  }

  @override
  String get experienceLoadFailed => '주변 정보를 불러올 수 없습니다';

  @override
  String get experienceEmpty => '추천 장소를 찾을 수 없습니다';

  @override
  String experienceCentralStop(String name) {
    return '중심 정류장: $name';
  }

  @override
  String experienceSpotCount(int count) {
    return '$count개 장소 포함';
  }

  @override
  String get experienceGoHere => '여기로 가기';

  @override
  String get experienceFindNearbyReviews => 'Google 지도에서 주변 장소 리뷰 찾기';

  @override
  String get experienceNearbyReviewsHint =>
      '지도에서 장소를 선택하면 해당 장소의 리뷰를 볼 수 있습니다.';

  @override
  String get experienceMemo => '둘러보기 메모';

  @override
  String get experienceSurroundings => '주변';

  @override
  String get experienceTagWater => '강변';

  @override
  String get experienceTagPark => '공원';

  @override
  String get experienceTagShopping => '상점가';

  @override
  String get experienceTagHistory => '역사';

  @override
  String get experienceWaterPark => '강변을 여유롭게 산책하기 좋은 지역';

  @override
  String get experienceShopping => '옛 분위기의 상점가를 걸으며 즐겨보세요';

  @override
  String get experienceHistory => '사찰과 신사가 곳곳에 있는 조용한 옛 동네';

  @override
  String get experiencePark => '편하게 쉬기 좋은 가까운 지역';

  @override
  String get experienceResidential => '조용한 주택가의 분위기를 느껴보세요';

  @override
  String get settingsUserInfo => '사용자 정보';

  @override
  String get settingsUserName => '사용자 이름';

  @override
  String get settingsChangeUserName => '사용자 이름 변경';

  @override
  String get settingsNewName => '새 이름';

  @override
  String get settingsSave => '저장';

  @override
  String get settingsGuest => '게스트';

  @override
  String get settingsJoinTrip => '일정 참가';

  @override
  String get settingsJoinTripDescription => '참가 코드 입력';

  @override
  String get settingsJoinCodeTitle => '참가 코드 입력';

  @override
  String get settingsJoinCodeHint => '6자리 참가 코드';

  @override
  String get settingsJoinCodeInvalid => '6자리 숫자를 입력하세요';

  @override
  String get settingsJoin => '참가';

  @override
  String get settingsUserId => '사용자 ID';

  @override
  String get settingsLoading => '불러오는 중…';

  @override
  String get settingsIdCopied => 'ID를 복사했습니다';

  @override
  String get settingsEnableStaff => '직원 및 관리자 기능 사용';

  @override
  String get settingsStaffDescription => '보고서와 고급 관리 기능 표시';

  @override
  String get settingsManualLocation => '현재 위치 수동 설정';

  @override
  String get settingsSearchLocation => '위치 검색';

  @override
  String settingsCurrentCoordinates(String latitude, String longitude) {
    return '현재 설정: $latitude, $longitude';
  }

  @override
  String get settingsUsingGps => '현재 설정: GPS 사용';

  @override
  String get settingsResetGps => '초기화하고 GPS 사용';

  @override
  String get settingsAdminMenu => '디버그 및 관리자 메뉴';

  @override
  String get settingsTimeOffset => '시간 오프셋 설정';

  @override
  String get settingsTimeOffsetDescription => '디버깅을 위해 현재 시간을 지정한 만큼 이동합니다.';

  @override
  String get settingsHours => '시간';

  @override
  String get settingsMinutes => '분';

  @override
  String get settingsReset => '초기화';

  @override
  String get settingsApply => '적용';

  @override
  String settingsNoTimeOffset(String time) {
    return '오프셋 없음(현재 시간: $time)';
  }

  @override
  String settingsTimeOffsetSummary(String hours, String minutes, String time) {
    return '오프셋: $hours시간 $minutes분\\n가상 시간: $time';
  }

  @override
  String get settingsCreateDebugTrip =>
      '디버그: Higashi-Sumida 3 (東墨田三丁目)–Nakaibori (中居堀) 경로 만들기';

  @override
  String get settingsDebugTripDescription =>
      '가는 길: 15분 후, 돌아오는 길: 2시간 후\\nHigashi-Sumida 3 (東墨田三丁目) ⇔ Nakaibori (中居堀)';

  @override
  String get settingsCreatingDebugTrip => '디버그 일정 만드는 중…';

  @override
  String get settingsDebugOutboundNotFound => '가는 경로를 찾을 수 없습니다';

  @override
  String get settingsDebugInboundNotFound => '돌아오는 경로를 찾을 수 없습니다';

  @override
  String get settingsDeleteAllTrips => '위험: 모든 일정 데이터 삭제';

  @override
  String get settingsDeleteAllTripsDescription => 'Firestore의 trips 컬렉션을 비웁니다';

  @override
  String get settingsDeleteAllTitle => '모든 데이터 삭제';

  @override
  String get settingsDeleteAllConfirmation =>
      '모든 일정 데이터를 삭제하시겠습니까?\\n되돌릴 수 없습니다.';

  @override
  String get settingsDeleting => '삭제 중…';

  @override
  String get settingsAllTripsDeleted => '모든 데이터를 삭제했습니다';

  @override
  String get settingsOpenAsLeader => '최신 일정을 리더로 열기';

  @override
  String get settingsOpenAsLeaderDescription => '가장 최근에 만든 일정의 관리 화면 표시';

  @override
  String get settingsTripReports => '일정 및 보고서';

  @override
  String get settingsTripReportsDescription => '지난 일정을 확인하고 보고서를 만듭니다';

  @override
  String get settingsOpenAsMember => '최신 일정을 참가자로 열기';

  @override
  String get settingsOpenAsMemberDescription => '가장 최근에 만든 일정의 참가자 화면 표시';

  @override
  String get settingsNoTrip => '일정을 찾을 수 없습니다. 먼저 일정을 만드세요.';

  @override
  String get settingsMemberModeEnabled => '참가자 모드로 전환했습니다';

  @override
  String get settingsNoJoinableTrip => '참가할 수 있는 일정이 없습니다';

  @override
  String replanPrepareFailed(String error) {
    return '경로 재검토를 준비할 수 없습니다: $error';
  }

  @override
  String get groupTripStartChecking => '일정 시작 상태 확인 중…';

  @override
  String get groupReplanLeaderNotice => '그룹 경로 변경은 그룹 리더만 확정할 수 있습니다.';

  @override
  String get groupScheduleManualNotice =>
      '일정을 변경하면 경로는 그대로 두고 이후 예정 시간만 함께 이동합니다.';

  @override
  String get groupReplanTitle => '그룹 경로 다시 확인';

  @override
  String get groupReplanDescription =>
      '현재 위치와 이동 상태를 기준으로 새 경로를 비교합니다. 변경 확정은 그룹 리더만 할 수 있습니다.';

  @override
  String get groupScheduleUpdating => '일정 업데이트 중…';

  @override
  String groupScheduleShift(int minutes) {
    return '이후 일정을 $minutes분 늦추기';
  }

  @override
  String groupSchedulePrepareFailed(String error) {
    return '일정 변경을 준비할 수 없습니다: $error';
  }

  @override
  String groupScheduleShiftQuestion(int minutes) {
    return '이후 일정을 $minutes분 늦추시겠습니까?';
  }

  @override
  String get groupScheduleShiftScope => '현재 이후의 예정 시간을 함께 늦춥니다. 경로는 변경되지 않습니다.';

  @override
  String groupScheduleShiftAction(int minutes) {
    return '$minutes분 늦추기';
  }

  @override
  String get groupScheduleEstimateChanged =>
      '확인 중 예상 도착 시간이 변경되었습니다. 다시 확인해 주세요.';

  @override
  String get groupScheduleUserUnavailable => '일정을 변경하는 사용자를 확인할 수 없습니다.';

  @override
  String groupScheduleShifted(int minutes) {
    return '이후 일정을 $minutes분 늦췄습니다.';
  }

  @override
  String groupScheduleShiftFailed(String error) {
    return '일정을 변경할 수 없습니다: $error';
  }

  @override
  String get routeMapUnavailable => '경로 지도를 사용할 수 없습니다';

  @override
  String get routeMapStart => '출발';

  @override
  String get routeMapExpand => '지도 확대';

  @override
  String get routeMapEnd => '도착지';

  @override
  String get replanMapAnchor => '경로 재검토 지점';

  @override
  String get replanReviewAction => '경로 다시 확인';

  @override
  String get replanSearching => '새 경로 검색 중…';

  @override
  String get replanSearchStateChanged =>
      '검색 중 이동 상태가 변경되었습니다. “경로 다시 확인”을 다시 눌러 주세요.';

  @override
  String get replanTripUnavailable => '현재 일정을 가져올 수 없습니다.';

  @override
  String replanAppliedFrom(String place) {
    return '$place부터 새 경로로 변경했습니다.';
  }

  @override
  String replanSearchFailed(String error) {
    return '새 경로를 검색할 수 없습니다: $error';
  }

  @override
  String get replanPreviewStateChanged =>
      '경로 비교 중 이동 상태가 변경되었습니다. 최신 경로 후보로 업데이트한 뒤 다시 선택하세요.';

  @override
  String get replanUserUnavailable => '경로를 변경하는 사용자를 확인할 수 없습니다.';

  @override
  String get groupReplanUnavailableHere => '이 화면에서는 그룹 경로를 변경할 수 없습니다.';

  @override
  String get groupReplanLeaderOnly => '그룹 경로는 그룹 리더만 변경할 수 있습니다.';

  @override
  String get groupGuideTitle => '일정 안내';

  @override
  String get groupGuideButton => '안내';

  @override
  String get groupJoinCode => '참가 코드';

  @override
  String get groupJoinCodeCopied => '참가 코드를 복사했습니다';

  @override
  String get groupBasicInfo => '기본 정보';

  @override
  String get groupLeader => '리더';

  @override
  String get groupDate => '날짜';

  @override
  String get groupParticipants => '참가자';

  @override
  String get groupGuideSchedule => '안내(일정)';

  @override
  String get groupEdit => '일정 편집';

  @override
  String groupLoadFailed(String error) {
    return '일정을 불러올 수 없습니다: $error';
  }

  @override
  String get groupNotFound => '일정을 찾을 수 없습니다';

  @override
  String groupNotActive(String phase) {
    return '진행 중인 일정이 아닙니다: $phase';
  }

  @override
  String get groupLeaderTraveling => '리더 · 이동 중';

  @override
  String get groupManagement => '일정 관리';

  @override
  String get groupTodaySchedule => '오늘 일정';

  @override
  String groupCompletedCount(int count) {
    return '$count개 완료';
  }

  @override
  String get groupScheduleAllCompleted => '예정된 항목을 모두 완료했습니다.';

  @override
  String get groupOpenManagement => '일정 관리 열기';

  @override
  String get groupArrivedTitle => '목적지 도착';

  @override
  String get groupArrivedQuestion =>
      '가는 일정을 완료했습니까?\\n예를 선택하면 돌아오는 길 안내를 준비합니다.';

  @override
  String get groupNo => '아니요';

  @override
  String get groupYes => '예';

  @override
  String get groupArrivalRecorded => '도착을 기록했습니다. 돌아오는 길도 안전하게 이동하세요!';

  @override
  String groupUpdateFailed(String error) {
    return '업데이트할 수 없습니다: $error';
  }

  @override
  String get groupEndTitle => '일정 종료';

  @override
  String get groupEndQuestion => '이 일정을 종료하시겠습니까?\\n참가자에게도 일정이 종료되었다고 표시됩니다.';

  @override
  String get groupEndAction => '종료';

  @override
  String get groupEnded => '일정이 종료되었습니다';

  @override
  String groupEndFailed(String error) {
    return '일정을 종료할 수 없습니다: $error';
  }

  @override
  String get groupUpdating => '업데이트 중…';

  @override
  String get groupArriveAndReturn => '도착(돌아갈 준비)';

  @override
  String get groupEndTrip => '일정 종료';

  @override
  String get groupReplanExplanation =>
      '현재 시간을 기준으로 목적지까지의 경로를 다시 검색합니다. 승차 전에는 저장된 출발지에서, 이동 중에는 확인된 역 또는 정류장에서 검색을 시작합니다.';

  @override
  String get groupMemberReplanNotice =>
      '경로 변경은 리더만 확정할 수 있습니다. 필요한 경우 리더에게 요청하세요.';

  @override
  String get groupMemberScheduleNotice =>
      '일정 변경은 리더가 관리합니다. 필요한 경우 리더에게 요청하세요.';

  @override
  String get groupNotifyQuestion => '리더에게 알림을 보내시겠습니까?';

  @override
  String get groupNotified => '리더에게 알렸습니다!';

  @override
  String get groupNotify => '알림 보내기';

  @override
  String get groupMemberMode => '일정 모드';

  @override
  String get groupMemberView => '참가자 화면 보기';

  @override
  String get groupMemberViewHint => '현재 참가자에게 표시되는 안내 확인';

  @override
  String get groupMemberPreview => '참가자 화면';

  @override
  String get groupBackToLeader => '리더 관리 화면으로 돌아가기';

  @override
  String get groupExitMode => '일정 모드 종료';

  @override
  String get groupExitQuestion => '일반 모드로 돌아가시겠습니까?';

  @override
  String get groupHelpNotice => '도움이 필요하면 도움말 / 연락을 누르세요. 메시지를 소리 내어 읽어 줍니다.';

  @override
  String get groupHelp => '도움말';

  @override
  String get groupHelpContact => '도움말 / 연락';

  @override
  String get groupReturnNormal => '일반 모드로 돌아가기';

  @override
  String get groupScheduleEdit => '항목 편집';

  @override
  String get groupScheduleAdd => '항목 추가';

  @override
  String get groupScheduleOnsite => '목적지 일정';

  @override
  String get groupScheduleOnsiteEmpty => '목적지 일정이 아직 없습니다';

  @override
  String get groupScheduleRouteManaged => '교통 항목은 경로에서 자동으로 생성됩니다';

  @override
  String get groupScheduleTitleRequired => '제목을 입력하세요';

  @override
  String groupScheduleOnsiteWindow(String start, String end) {
    return '$start부터 $end 사이에 일정을 추가하세요';
  }

  @override
  String groupScheduleOnsiteWindowError(String start, String end) {
    return '목적지 일정은 $start부터 $end 사이여야 합니다';
  }

  @override
  String groupScheduleRouteSummary(String start, String end, int count) {
    return '$start → $end · $count개 항목';
  }

  @override
  String groupScheduleAdditionalRoute(int number) {
    return '이동 $number';
  }

  @override
  String groupTimeLabel(String time) {
    return '시간: $time';
  }

  @override
  String get groupOutbound => '가는 길';

  @override
  String get groupInbound => '돌아오는 길';

  @override
  String get groupScheduleTitleField => '제목';

  @override
  String get groupScheduleDetailsField => '상세(선택 사항)';

  @override
  String get groupScheduleLegField => '이동';

  @override
  String get groupAdd => '추가';

  @override
  String get groupSchedule => '일정';

  @override
  String get groupScheduleDeleteQuestion => '이 항목을 삭제하시겠습니까?';

  @override
  String groupScheduleDeleteDescription(String title) {
    return '일정에서 “$title” 항목을 삭제합니다.';
  }

  @override
  String get groupTripList => '일정';

  @override
  String get groupTripListEmpty => '일정 기록이 없습니다';

  @override
  String groupSoloSummary(String date) {
    return '$date - 개인 일정';
  }

  @override
  String groupTripSummary(String date, int count) {
    return '$date - 그룹 일정 · 참가자 $count명';
  }

  @override
  String get groupNoScheduleInfo => '일정 정보 없음';

  @override
  String get groupStarted => '일정을 시작했습니다';

  @override
  String groupStartFailed(String error) {
    return '일정을 시작할 수 없습니다: $error';
  }

  @override
  String get groupReplanQuestion => '경로를 다시 확인하시겠습니까?';

  @override
  String groupLateStartDescription(int minutes) {
    return '일정이 $minutes분 늦게 시작되었습니다.\\n\\n열차와 버스 시간은 지연된 만큼 자동으로 이동하지 않습니다. 필요한 경우 현재 시간과 경로상의 출발 지점을 사용해 다시 검색하세요.';
  }

  @override
  String get groupContinue => '계획대로 계속';

  @override
  String get groupCancelTooltip => '일정 취소';

  @override
  String groupTripTo(String destination) {
    return '$destination 일정';
  }

  @override
  String get groupCodeHint => '언제든 확인하고 복사할 수 있습니다';

  @override
  String get groupCopy => '복사';

  @override
  String get groupChangeReturnTime => '돌아오는 시간 변경';

  @override
  String get groupReturnDelayedHint => '일정보다 늦어졌을 때 사용하세요';

  @override
  String get groupReturnUpdated => '돌아오는 일정을 업데이트했습니다';

  @override
  String get groupGuideHint => '그룹 상세와 참가 코드 보기';

  @override
  String get groupScheduleHint => '일정을 한곳에서 확인하고 편집';

  @override
  String get groupMap => '지도';

  @override
  String get groupTransfersToDestination => '목적지까지 환승';

  @override
  String get groupMembers => '참가자';

  @override
  String get groupRollCall => '인원 확인용';

  @override
  String get groupNoParticipants => '아직 참가자가 없습니다';

  @override
  String get groupJoined => '참가함';

  @override
  String get groupStartAtMeeting => '집합 시간이 되면 시작할 수 있습니다';

  @override
  String get groupMeetingNotSet => '집합 일정이 없습니다';

  @override
  String get groupStartTrip => '일정 시작';

  @override
  String get groupOutboundActive => '가는 길 · 이동 중';

  @override
  String get groupInboundActive => '돌아오는 길 · 이동 중';

  @override
  String groupPhaseLabel(String phase) {
    return '상태: $phase';
  }

  @override
  String get groupCancelQuestion => '이 일정을 취소하시겠습니까?';

  @override
  String get groupCancelDescription =>
      '되돌릴 수 없습니다.\\n취소하면 일정이 종료되고 모든 참가자에게 그룹이 해산되었다고 표시됩니다.';

  @override
  String get groupCancelled => '일정이 취소되었습니다';

  @override
  String get groupReportMemoSaved => '메모를 저장했습니다';

  @override
  String groupReportSaveFailed(String error) {
    return '저장할 수 없습니다: $error';
  }

  @override
  String get groupReportTitle => '일정 보고서';

  @override
  String get groupReportSchedule => '날짜 및 시간';

  @override
  String get groupReportAttendance => '참가자 및 출석';

  @override
  String get groupReportSos => 'SOS 기록';

  @override
  String get groupReportNotes => '대응 메모';

  @override
  String groupReportDate(String date) {
    return '날짜: $date';
  }

  @override
  String get groupReportStatus => '상태: ';

  @override
  String get groupReportActive => '진행 중';

  @override
  String get groupReportStart => '시작';

  @override
  String get groupReportEnd => '종료(예정)';

  @override
  String groupReportSosCount(int count) {
    return 'SOS 횟수: $count';
  }

  @override
  String get groupReportDemoSos => 'SOS 알림 기록(샘플 데이터)';

  @override
  String get groupReportDemoFall => '넘어져 가벼운 부상';

  @override
  String get groupReportDemoLost => '그룹에서 이탈';

  @override
  String get groupReportDemoReunited => '그룹에 다시 합류';

  @override
  String get groupReportNotesHint => '특이 사항이나 대응 내용을 입력하세요';

  @override
  String get routeSearchErrorTitle => '경로를 검색할 수 없어요';

  @override
  String get routeSearchLimitMessage =>
      '검색할 경로가 너무 많아 완료하지 못했어요. 출발지, 도착지 또는 출발 날짜와 시간을 변경한 후 다시 시도해 주세요.';

  @override
  String get routeSearchErrorMessage =>
      '검색 중 문제가 발생했어요. 네트워크 연결을 확인하거나 잠시 후 다시 시도해 주세요.';

  @override
  String get routeSearchByTime => '최단 시간으로 검색';

  @override
  String get adPrivacyOptions => '광고 개인정보 보호 설정';

  @override
  String get rideVehiclePosition => '차량 현재 위치(승차 중 참고용)';

  @override
  String get rideVehicleStopped => '이 정류장에 정차 중';

  @override
  String get rideVehicleMoving => '다음 정류장으로 이동 중';

  @override
  String get rideNextStop => '다음 정류장';

  @override
  String get ridePositionNotConfirmed =>
      '정류장 목록에서 현재 위치를 확인할 수 없습니다. 실시간 정보를 확인해 주세요.';

  @override
  String get toeiSubwayMapTitle => '도에이 지하철 노선도';

  @override
  String get toeiSubwayMapDescription => '4개 노선의 역 순서를 오프라인으로 확인';

  @override
  String get toeiSubwayMapAll => '전체 노선';

  @override
  String get toeiSubwayMapFit => '전체 보기';

  @override
  String get toeiSubwayMapSchematic =>
      '역 번호 순서로 만든 독자적인 노선도입니다. 실제 지리적 위치나 소요 시간은 나타내지 않습니다. 확대하려면 핀치하세요.';

  @override
  String get toeiSubwayMapAttribution =>
      '역 데이터: 도쿄도 교통국(CC BY). 노선도 제작: 도에이 GO.';

  @override
  String get walkGeometryLoading => '도보 경로를 가져오는 중…';

  @override
  String get walkGeometryUnavailable => '도보 경로 미확인: 선을 표시하지 않습니다';

  @override
  String get walkGeometrySchematic => '경로 개요 (도보 경로 미확인)';

  @override
  String get walkGeometrySurfaceOnly =>
      '지상 보행 경로 참고 표시입니다. 역 내부와 끝점 연결은 미확인입니다. 검색 거리와 시간은 유지됩니다.';
}
