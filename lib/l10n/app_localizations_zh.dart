// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Chinese (`zh`).
class AppLocalizationsZh extends AppLocalizations {
  AppLocalizationsZh([String locale = 'zh']) : super(locale);

  @override
  String get routeGeometryApproximate => '此路线图仅为示意图，部分或全部线路由站点等位置连接而成。';

  @override
  String get appNameTokyo => '都营GO';

  @override
  String get appNameSendai => '仙台GO';

  @override
  String get bootstrapFailed => '应用启动失败';

  @override
  String get updateRequiredTitle => '需要更新';

  @override
  String get updateNow => '更新至最新版本';

  @override
  String get updateStoreUnavailable => '请打开 App Store 或 Google Play，更新至最新版本。';

  @override
  String currentVersionLabel(String version) {
    return '当前版本：$version';
  }

  @override
  String minimumVersionLabel(String version) {
    return '所需版本：$version 或更高版本';
  }

  @override
  String get retry => '重试';

  @override
  String get tabSearch => '搜索';

  @override
  String get tabDiscover => '探索';

  @override
  String get tabFavorites => '收藏';

  @override
  String get myRouteTitle => '收藏';

  @override
  String get savedRouteAddMemo => '添加备注';

  @override
  String get savedRouteEditMemo => '编辑';

  @override
  String get savedRouteMemoTitle => '收藏路线备注';

  @override
  String get savedRouteMemoPlaceholder => '记录这条路线需要记住的内容';

  @override
  String get savedRoutesEmpty => '暂无已保存的路线';

  @override
  String get planSavedRoute => '使用此路线规划行程';

  @override
  String get savedRouteMatchFound => '已将与保存路线相同的乘车路线显示在首位。';

  @override
  String get savedRouteMatchNotFound => '本次搜索结果中没有相同的乘车路线。请选择其他路线。';

  @override
  String get addToMyRoute => '添加到收藏';

  @override
  String get removeFromMyRoute => '从收藏中移除';

  @override
  String get tabHistory => '历史记录';

  @override
  String get tabSettings => '设置';

  @override
  String get currentLocationFailed => '无法获取当前位置';

  @override
  String get ok => '确定';

  @override
  String get mapPickerTitle => '在地图上选择';

  @override
  String get mapSelectedPlace => '在地图上选择的地点';

  @override
  String get done => '完成';

  @override
  String get departureDateTime => '出发日期和时间';

  @override
  String get departureSearch => '出发地';

  @override
  String get arrivalSearch => '目的地';

  @override
  String get search => '搜索';

  @override
  String errorWithMessage(String message) {
    return '错误：$message';
  }

  @override
  String get routeNotFound => '未找到路线';

  @override
  String get selectDepartureAndArrival => '请选择出发地和目的地';

  @override
  String get transportSubwayAndBus => '都营地铁及巴士';

  @override
  String get transportBusOnly => '仅都营巴士';

  @override
  String get transportSelectionLabel => '选择交通工具';

  @override
  String get tokyoTransportScopeDescription =>
      '请在搜索页面选择您本人可免费乘坐的交通工具。本应用不会判断或保证您的适用资格。';

  @override
  String get transportToeiBus => '都营巴士';

  @override
  String get transportToeiSubway => '都营地铁';

  @override
  String get transportTokyoMetro => '东京地铁';

  @override
  String get transportSelectionRequired => '请至少选择一种交通工具。';

  @override
  String get includeEstimatedTransferRoutes => '同时显示包含推测换乘的路线';

  @override
  String get estimatedTransferRouteLabel => '包含推测换乘的路线';

  @override
  String get estimatedTransferRouteDescription =>
      '此路线包含尚未核实的换乘。车站间的接续关系已由官方数据确认，但实际通道、步行距离、换乘时间和开放时间尚未核实。应用将换乘时间假定为15分钟。出行前请查看车站官方指引。';

  @override
  String get tokyoMetroDataAttribution => '东京地铁数据由公共交通开放数据中心提供，不保证其准确性和完整性。';

  @override
  String tokyoMetroDataVersion(
    String version,
    String start,
    String end,
    String obtained,
  ) {
    return '东京地铁 GTFS $version（有效期 $start～$end，获取于 $obtained），由公共交通开放数据中心提供，不保证其准确性和完整性。';
  }

  @override
  String get preferFewTransfers => '换乘较少优先';

  @override
  String get preferShortTime => '时间较短优先';

  @override
  String get nearestStop => '最近的站点';

  @override
  String walkAboutMinutes(int minutes) {
    return '步行约$minutes分钟';
  }

  @override
  String walkAboutDistance(String distance) {
    return '步行约$distance';
  }

  @override
  String get walkWithinRange => '步行可达';

  @override
  String walkLimitNotice(int meters) {
    return '（已在步行上限$meters米内搜索）';
  }

  @override
  String get fallbackTitle => '未找到仅乘坐都营交通即可到达目的地的路线';

  @override
  String fallbackBody(String destination, String stop, String walkText) {
    return '仅乘坐都营交通无法到达$destination附近。最近的站点为“$stop”，下车后需$walkText。';
  }

  @override
  String fallbackQuestion(String limitText) {
    return '仍要使用此路线吗？$limitText';
  }

  @override
  String get activeSoloTrip => '正在进行的行程';

  @override
  String get activeGroupTrip => '正在进行的团体行程';

  @override
  String get statusPlanning => '规划中';

  @override
  String get statusTraveling => '行程中';

  @override
  String participantsActive(int count) {
    return '$count人参与';
  }

  @override
  String get pleaseWait => '请稍候';

  @override
  String get placeSearchPlaceholder => '按地点名称或地址搜索';

  @override
  String placeSuggestionsFailed(String error) {
    return '无法获取地点建议：$error';
  }

  @override
  String get placeMissingId => '所选地点缺少 place_id';

  @override
  String placeCoordinatesFailed(String error) {
    return '无法获取地点坐标：$error';
  }

  @override
  String get unnamedPlace => '地点';

  @override
  String get originFallback => '出发地';

  @override
  String get destinationFallback => '目的地';

  @override
  String destinationWalkSuffix(int minutes) {
    return '（步行至目的地约$minutes分钟）';
  }

  @override
  String get fareUnavailable => '不支持票价计算';

  @override
  String get fareUnknown => '应付金额未知';

  @override
  String fareReimbursement(int yen) {
    return '先支付$yen日元';
  }

  @override
  String get fareFreePass => '支付0日元（乘车证）';

  @override
  String farePay(int yen) {
    return '支付$yen日元';
  }

  @override
  String totalTimeChip(int minutes) {
    return '用时$minutes分钟';
  }

  @override
  String transfersChip(int count) {
    return '换乘$count次';
  }

  @override
  String ridesChip(int count) {
    return '乘车区间$count段';
  }

  @override
  String walkChip(int meters) {
    return '步行$meters米';
  }

  @override
  String approxMinutes(int minutes) {
    return '（约$minutes分钟）';
  }

  @override
  String stopsCount(int count) {
    return ' $count站';
  }

  @override
  String walkSegment(String distance, String duration) {
    return '步行$distance$duration';
  }

  @override
  String routeFutureSuggestion(String date) {
    return '所选时间已结束运营或不运营。\\n现显示$date的路线。';
  }

  @override
  String get endpointDeparture => '出发地';

  @override
  String get endpointDestination => '目的地';

  @override
  String get fallbackPartialTitle => '仅显示可到达目的地附近的路线';

  @override
  String fallbackPartialBody(String destination, String stop, String walkText) {
    return '无法直接到达$destination。最近的站点为“$stop”，下车后需$walkText。';
  }

  @override
  String get summaryDuration => '所需时间';

  @override
  String get summaryTransfers => '换乘';

  @override
  String get summaryRideSegments => '乘车区间';

  @override
  String get summaryWalk => '步行';

  @override
  String minutesValue(int minutes) {
    return '$minutes分钟';
  }

  @override
  String normalFareLine(int yen) {
    return '普通票价$yen日元';
  }

  @override
  String payNowFareLine(int yen) {
    return '本次支付$yen日元';
  }

  @override
  String effectiveFareLine(int yen) {
    return '补贴后实际费用$yen日元';
  }

  @override
  String approximateMinutes(int minutes) {
    return '约$minutes分钟';
  }

  @override
  String stopCount(int count) {
    return '$count站';
  }

  @override
  String get walkTitle => '步行';

  @override
  String get deleteBookmarkTitle => '从收藏中移除';

  @override
  String get deleteBookmarkMessage => '要将此路线从收藏中移除吗？';

  @override
  String get cancel => '取消';

  @override
  String get delete => '移除';

  @override
  String get savedTitle => '已保存';

  @override
  String get savedToMyRoute => '已添加到收藏。';

  @override
  String get notSelected => '未选择';

  @override
  String get chooseDifferentRoute => '请选择其他路线';

  @override
  String get startRoute => '使用此路线出发';

  @override
  String get expiredRouteTitle => '已过计划出发时间';

  @override
  String get expiredRouteMessage => '此路线的计划出发时间已过。请按当前时间重新搜索路线。';

  @override
  String get expiredRouteResearch => '按当前时间重新搜索';

  @override
  String get preparingTrip => '正在准备行程…';

  @override
  String get close => '关闭';

  @override
  String get tripStartFailed => '无法开始行程';

  @override
  String get activeTripExists => '已有正在进行的行程';

  @override
  String activeTripMessage(String title) {
    return '$title\\n请先完成或取消该行程，再开始新行程。';
  }

  @override
  String get openActiveTrip => '打开当前行程';

  @override
  String get researching => '正在重新搜索…';

  @override
  String get routeAtTimeNotFound => '未找到所选时间的路线。';

  @override
  String researchFailed(String error) {
    return '重新搜索失败：$error';
  }

  @override
  String get runSearch => '开始搜索';

  @override
  String get confirm => '确定';

  @override
  String get activeGroupExists => '已有正在进行的团体行程';

  @override
  String get viewGroupDetails => '查看团体行程';

  @override
  String overlappingTrip(String title) {
    return '已有其他行程与此时间重叠\\n（$title）';
  }

  @override
  String get cannotCreate => '无法创建';

  @override
  String get createGroup => '创建团体行程';

  @override
  String get searchReturnTrip => '搜索返程';

  @override
  String get returnDepartureTime => '返程出发时间';

  @override
  String get departureTime => '出发时间';

  @override
  String get searchWithConditions => '按此条件搜索';

  @override
  String outboundSummary(int minutes, int transfers) {
    return '用时$minutes分钟 · 换乘$transfers次';
  }

  @override
  String get chooseReturnRouteTitle => '请选择返程路线';

  @override
  String get chooseReturnRouteMessage => '选择去程和返程路线后，即可创建团体行程。';

  @override
  String get createRoundTripTitle => '使用此往返路线创建团体行程';

  @override
  String roundTripSummary(String outbound, String inbound) {
    return '去程：$outbound\\n返程：$inbound';
  }

  @override
  String get create => '创建';

  @override
  String createFailed(String error) {
    return '创建失败：$error';
  }

  @override
  String get errorTitle => '错误';

  @override
  String get settlementDiscount => '优惠';

  @override
  String get settlementFreePass => '免费乘车证';

  @override
  String get settlementReimbursement => '日后发放补贴';

  @override
  String get dayWeekday => '工作日';

  @override
  String get daySaturday => '周六';

  @override
  String get dayHoliday => '周日及节假日';

  @override
  String timetableAtStop(String stop) {
    return '$stop出发时刻表';
  }

  @override
  String nextThreeBuses(String dayType) {
    return '接下来3班（$dayType）';
  }

  @override
  String get fullTimetable => '完整时刻表';

  @override
  String timetableHour(int hour) {
    return '$hour时';
  }

  @override
  String get timetableNoDepartures => '之后暂无发车班次';

  @override
  String nextBus(String dayType) {
    return '下一班巴士（$dayType）';
  }

  @override
  String get boarding => '上车';

  @override
  String get alighting => '下车';

  @override
  String get segmentGuideTitle => '路线指引';

  @override
  String segmentRideSummary(int minutes, int count) {
    return '乘车$minutes分钟 / $count站';
  }

  @override
  String segmentDepartureAt(String time) {
    return '$time出发';
  }

  @override
  String segmentArrivalAt(String time) {
    return '$time到达';
  }

  @override
  String get googleMapsOpenFailed => '无法打开 Google 地图';

  @override
  String get openInGoogleMaps => '在 Google 地图中打开';

  @override
  String get refreshVehiclePosition => '刷新巴士位置';

  @override
  String get endTrip => '结束行程';

  @override
  String get noTrackableBus => '此路线没有可追踪的巴士班次';

  @override
  String vehiclePositionUnsupported(String appName) {
    return '$appName暂不支持巴士实时位置';
  }

  @override
  String get realtimeNotLoaded => '尚未获取实时位置';

  @override
  String get busCurrentPosition => '巴士实时位置';

  @override
  String vehicleLabel(String vehicleId) {
    return '车辆$vehicleId';
  }

  @override
  String latLonLabel(String lat, String lon) {
    return '纬度$lat / 经度$lon';
  }

  @override
  String fetchedAt(String time) {
    return '更新时间$time';
  }

  @override
  String get refreshEvery30Seconds => '每30秒更新一次';

  @override
  String get realtimeNotAvailable => '尚未找到此班次的实时位置';

  @override
  String realtimeFetchError(String error) {
    return '获取实时位置失败：$error';
  }

  @override
  String get headingToFirstStop => '正在前往始发站';

  @override
  String headingToNamedFirstStop(String stopName) {
    return '正在前往$stopName（始发站）';
  }

  @override
  String stoppedAt(String stopName) {
    return '正在$stopName停靠';
  }

  @override
  String headingToStop(String stopName) {
    return '正在前往$stopName';
  }

  @override
  String get tripTitle => '行程';

  @override
  String tripLoadFailed(String error) {
    return '无法加载行程：$error';
  }

  @override
  String get tripNotFound => '未找到行程';

  @override
  String navigationLoadFailed(String error) {
    return '无法显示导航：$error';
  }

  @override
  String get currentRoute => '当前路线';

  @override
  String stepCounter(int completed, int total) {
    return '$completed / $total步';
  }

  @override
  String get viewFullRoute => '查看完整路线';

  @override
  String get historyTitle => '历史记录';

  @override
  String get historyDeleteTitle => '要删除这条历史记录吗？';

  @override
  String get historyDeleteMessage => '这只会从你的历史记录列表中移除，不会删除共享的行程本身。';

  @override
  String historyDeleteFailed(String error) {
    return '无法删除历史记录：$error';
  }

  @override
  String get historyEmpty => '暂无行程记录';

  @override
  String historyLoadFailed(String error) {
    return '无法加载历史记录：$error';
  }

  @override
  String historyTransfers(int count) {
    return '换乘$count次';
  }

  @override
  String historyWalkMinutes(int minutes) {
    return '步行$minutes分钟';
  }

  @override
  String historyParticipants(int count) {
    return '$count人参与';
  }

  @override
  String get soloTripDetailTitle => '行程详情';

  @override
  String get soloTripRouteAndSchedule => '路线与行程安排';

  @override
  String get travelPhasePlanning => '规划中';

  @override
  String get travelPhaseActive => '进行中';

  @override
  String get travelPhaseCompleted => '已完成';

  @override
  String get travelPhaseCancelled => '已取消';

  @override
  String get endingTrip => '正在结束行程…';

  @override
  String get cancelTrip => '取消行程';

  @override
  String arrivalSaveFailed(String error) {
    return '无法保存到达记录：$error';
  }

  @override
  String get cancelTripQuestion => '要取消此行程吗？';

  @override
  String get cancelTripHistoryNotice => '此行程将以已取消状态保留在历史记录中。';

  @override
  String get back => '返回';

  @override
  String get cancelAction => '取消行程';

  @override
  String cancelTripFailed(String error) {
    return '无法取消行程：$error';
  }

  @override
  String get arrived => '已到达';

  @override
  String nextStop(String stopName) {
    return '下一站：$stopName';
  }

  @override
  String remainingBusStops(int count) {
    return '还剩$count站';
  }

  @override
  String remainingRailStops(int count) {
    return '还剩$count站';
  }

  @override
  String get categoryMeeting => '集合';

  @override
  String get categoryDeparture => '出发';

  @override
  String get categoryRide => '乘车';

  @override
  String get categoryWalk => '步行';

  @override
  String get categoryArrival => '到达';

  @override
  String get categoryGoal => '终点';

  @override
  String get categoryEvent => '安排';

  @override
  String realtimeScheduleFallback(String error) {
    return '无法获取下一班车的实时信息，现使用计划时间：$error';
  }

  @override
  String get replanHelper => '行程尚未更改。请先确认新路线，再决定是否使用。';

  @override
  String get navIdleStatus => '等候中';

  @override
  String get navBusRideStatus => '🚌 乘车中';

  @override
  String get navRailRideStatus => '🚇 乘车中';

  @override
  String navRideArrivalSummary(
    String arrivalTime,
    String rideTitle,
    String destination,
  ) {
    return '$rideTitle · 预计$arrivalTime到达$destination';
  }

  @override
  String get navPreDepartureMain => '出发前';

  @override
  String navPlannedDepartureSub(String time) {
    return '预计$time出发';
  }

  @override
  String get navPreStartStatus => '尚未开始';

  @override
  String navMeetingCountdownMain(int minutes) {
    return '还有$minutes分钟';
  }

  @override
  String navMeetingScheduledSub(String time, String label) {
    return '$time $label';
  }

  @override
  String get navMeetingActionMain => '请确认人员是否到齐';

  @override
  String navMeetingNextSub(String time, String label) {
    return '下一项\n$time $label';
  }

  @override
  String navStartsInSub(int hours, int minutes) {
    return '距离开始还有$hours小时$minutes分钟';
  }

  @override
  String get navMovingStatus => '行程中';

  @override
  String get navMeetingDefaultSub => '请前往集合地点';

  @override
  String get navMeetingStatus => '集合';

  @override
  String get navArrivedDefaultSub => '已到达';

  @override
  String get navArrivedStatus => '已到达';

  @override
  String navGoalArrivedMain(String destination) {
    return '$destination';
  }

  @override
  String get navWaitingDefaultSub => '请等候至预定时间';

  @override
  String get navWaitingStatus => '等候中';

  @override
  String navWalkHeadingMain(String destination) {
    return '前往$destination';
  }

  @override
  String navWalkDistanceSub(double meters) {
    return '步行$meters米';
  }

  @override
  String navPositionCheckingMain(String rideTitle) {
    return '$rideTitle 📍';
  }

  @override
  String get navBusWaitingMain => '等候中';

  @override
  String get navPositionCheckingSub => '📍';

  @override
  String navBusPositionCheckingAtStopSub(String stopName) {
    return '$stopName 📍';
  }

  @override
  String get navWaitingToBoardStatus => '候车中';

  @override
  String get navSearchingStatus => '搜索中…';

  @override
  String navApproachingBusMain(String rideTitle, int count) {
    return '$rideTitle · 还有$count站';
  }

  @override
  String navApproachingBusDistance(int count) {
    return '还有$count站';
  }

  @override
  String navApproachingRailMain(String rideTitle, int count) {
    return '$rideTitle · 还有$count站';
  }

  @override
  String navApproachingRailDistance(int count) {
    return '还有$count站';
  }

  @override
  String navNowAtSub(String placeName) {
    return '乘车地点：$placeName';
  }

  @override
  String get navArrivedMain => '已到达';

  @override
  String get navGetOffNextMain => '请在下一站下车';

  @override
  String navStaleBusNotice(String movementText, int ageMinutes) {
    return '正在查找巴士位置\n$movementText（约$ageMinutes分钟前）';
  }

  @override
  String navStopId(String stopId) {
    return '站点ID $stopId';
  }

  @override
  String get navUnknownStop => '未知站点';

  @override
  String navMovingToward(String place) {
    return '正在驶向$place';
  }

  @override
  String navStaleRailNotice(String place, int ageMinutes) {
    return '正在确认列车位置\n$place（约$ageMinutes分钟前）';
  }

  @override
  String get navUnknownStation => '未知车站';

  @override
  String get navTripEndedMain => '已结束';

  @override
  String get navTripEndedSub => '感谢您的使用';

  @override
  String get navTripEndedStatus => '行程已结束';

  @override
  String get navTripCancelledMain => '已取消';

  @override
  String get navTripCancelledSub => '团体行程已结束';

  @override
  String get navTripCancelledStatus => '已取消';

  @override
  String navDepartureCountdownMain(String leaveTime, int minutes) {
    return '$leaveTime出发 · 还有$minutes分钟';
  }

  @override
  String get navDepartureLabel => '出发';

  @override
  String navDepartureRemaining(int minutes) {
    return '还有$minutes分钟';
  }

  @override
  String navWalkBoardingCountdown(int minutes) {
    return '距乘车还有$minutes分钟';
  }

  @override
  String navBoardingSub(String rideTime, String routeTitle) {
    return '$rideTime乘坐$routeTitle';
  }

  @override
  String navBoardingPlannedSub(String rideTime, String routeTitle) {
    return '预计$rideTime乘坐$routeTitle';
  }

  @override
  String navWalkToRideCountdownMain(
    String rideTime,
    String destination,
    int minutes,
  ) {
    return '前往$destination，搭乘$rideTime的班次 · 还有$minutes分钟';
  }

  @override
  String get navRealtimeUnavailableNotice => '📍';

  @override
  String get navRealtimeRefreshingSemantics => '正在刷新实时位置';

  @override
  String get scheduleNow => '当前';

  @override
  String get scheduleNext => '接下来';

  @override
  String get scheduleLater => '稍后';

  @override
  String get waitTitle => '等候';

  @override
  String waitAt(String place) {
    return '在$place等候';
  }

  @override
  String navRideDirection(String destination) {
    return '开往$destination';
  }

  @override
  String navArrivalPlannedDestination(String destination) {
    return '预计到达$destination';
  }

  @override
  String navCompactRideArrival(String arrivalTime, String destination) {
    return '预计$arrivalTime到达$destination';
  }

  @override
  String navRideCurrentPlaceMain(String rideTitle, String placeName) {
    return '$rideTitle · $placeName';
  }

  @override
  String replanTitle(String place) {
    return '重新规划从$place出发的路线';
  }

  @override
  String replanCompareFrom(String time) {
    return '比较$time起可用的路线';
  }

  @override
  String get replanRefreshing => '行程状态已变化，正在根据最新预计到达时间重新搜索路线…';

  @override
  String get replanBlocked => '暂时无法获取重新规划路线的起点。确认当前位置后，才能更改路线。';

  @override
  String get replanCurrentPlan => '当前计划';

  @override
  String replanArrivalPlanned(String time) {
    return '预计$time到达';
  }

  @override
  String get replanNewRouteCandidates => '新路线选项';

  @override
  String replanCandidate(int index, String time) {
    return '方案$index · $time到达';
  }

  @override
  String get replanNewRoute => '新路线';

  @override
  String get replanCompareOnly => '当前仅供比较。关闭此页面不会更改行程。';

  @override
  String get replanKeepOriginal => '继续使用当前路线';

  @override
  String get replanApply => '改用此路线';

  @override
  String get replanUpdatedNotice => '行程状态已变化，路线选项已更新。请确认。';

  @override
  String replanApplyFailed(String error) {
    return '无法更改路线：$error';
  }

  @override
  String replanRefreshFailed(String error) {
    return '无法根据最新行程状态更新路线：$error';
  }

  @override
  String get replanRefreshAgain => '重试';

  @override
  String replanTransfers(int count) {
    return '换乘$count次';
  }

  @override
  String get replanNoRoute => '未找到此时间起可用的新路线。';

  @override
  String get replanUnknownTime => '时间未知';

  @override
  String get replanWalkOnly => '仅步行';

  @override
  String get fareSettingsTitle => '设置';

  @override
  String get fareSettingsHeading => '票价与乘车证';

  @override
  String get fareSettingsDescription =>
      '请自行选择适用的优惠制度或持有的乘车证。应用不会根据地址、残障类别、年龄等个人信息自动判断资格。';

  @override
  String fareSettingsError(String error) {
    return '设置错误：$error';
  }

  @override
  String get fareOpenOtherSettings => '打开其他设置';

  @override
  String get fareOfficialInfo => '查看官方信息';

  @override
  String get settlementNormal => '普通票价';

  @override
  String get settlementReimbursementLong => '先支付，日后发放补贴';

  @override
  String get farePolicyNormal => '普通票价';

  @override
  String get farePolicyTokyoMentalDisabilityPass => '精神障碍者都营交通乘车证';

  @override
  String get exploreTitle => '探索无需换乘即可到达的地点';

  @override
  String get exploreDescription => '查找从当前位置出发，无需换乘即可到达的都营地铁站和巴士站。';

  @override
  String get exploreNearbyButton => '探索附近';

  @override
  String get exploreStartPrompt => '点击按钮开始搜索';

  @override
  String get exploreNoNearbyStops => '附近未找到巴士站';

  @override
  String get exploreSearching => '搜索中…';

  @override
  String get exploreContentLoading => '正在加载探索信息…';

  @override
  String exploreSearchFailed(String error) {
    return '搜索失败：$error';
  }

  @override
  String exploreContentLoadFailed(String error) {
    return '无法加载探索信息：$error';
  }

  @override
  String exploreNearestStop(String name) {
    return '最近站点：$name';
  }

  @override
  String exploreDistanceFromCurrent(int meters) {
    return '距当前位置约$meters米';
  }

  @override
  String exploreReachableCount(int count) {
    return '无需换乘即可到达$count个地铁站和巴士站';
  }

  @override
  String exploreRouteLabel(String route) {
    return '线路：$route';
  }

  @override
  String get languageSettingsTitle => '语言';

  @override
  String get languageSystem => '跟随系统';

  @override
  String languageSaveFailed(String error) {
    return '无法保存语言设置：$error';
  }

  @override
  String scheduleWalkTo(String destination, String duration) {
    return '步行至 $destination$duration';
  }

  @override
  String scheduleBoardAt(String place) {
    return '在 $place 上车';
  }

  @override
  String scheduleArriveAt(String place) {
    return '到达 $place';
  }

  @override
  String get currentLocationLabel => '当前位置';

  @override
  String get currentLocationSetLabel => '当前位置（已设置）';

  @override
  String get mapLongPress => '长按选择地点';

  @override
  String get mapConfirm => '使用此地点';

  @override
  String experienceAround(String name) {
    return '$name 周边';
  }

  @override
  String get experienceLoadFailed => '无法加载周边信息';

  @override
  String get experienceEmpty => '未找到推荐地点';

  @override
  String experienceCentralStop(String name) {
    return '中心站点：$name';
  }

  @override
  String experienceSpotCount(int count) {
    return '包含 $count 个地点';
  }

  @override
  String get experienceGoHere => '前往这里';

  @override
  String get experienceFindNearbyReviews => '在 Google 地图中查找附近地点的评价';

  @override
  String get experienceNearbyReviewsHint => '在地图上选择地点即可查看该地点的评价。';

  @override
  String get experienceMemo => '探索笔记';

  @override
  String get experienceSurroundings => '周边景观';

  @override
  String get experienceTagWater => '河畔';

  @override
  String get experienceTagPark => '公园';

  @override
  String get experienceTagShopping => '商店街';

  @override
  String get experienceTagHistory => '历史';

  @override
  String get experienceWaterPark => '适合沿河悠闲散步的区域';

  @override
  String get experienceShopping => '漫步传统商店街，感受当地风情';

  @override
  String get experienceHistory => '寺庙与神社散布其间的宁静老城区';

  @override
  String get experiencePark => '适合在附近轻松休憩的区域';

  @override
  String get experienceResidential => '感受宁静住宅区的氛围';

  @override
  String get settingsUserInfo => '用户信息';

  @override
  String get settingsUserName => '用户名';

  @override
  String get settingsChangeUserName => '更改用户名';

  @override
  String get settingsNewName => '新用户名';

  @override
  String get settingsSave => '保存';

  @override
  String get settingsGuest => '访客';

  @override
  String get settingsJoinTrip => '加入出行';

  @override
  String get settingsJoinTripDescription => '输入加入码';

  @override
  String get settingsJoinCodeTitle => '输入加入码';

  @override
  String get settingsJoinCodeHint => '6位加入码';

  @override
  String get settingsJoinCodeInvalid => '请输入6位数字';

  @override
  String get settingsJoin => '加入';

  @override
  String get settingsUserId => '用户 ID';

  @override
  String get settingsLoading => '正在加载…';

  @override
  String get settingsIdCopied => '已复制 ID';

  @override
  String get settingsEnableStaff => '启用工作人员和管理员功能';

  @override
  String get settingsStaffDescription => '显示报告和高级管理功能';

  @override
  String get settingsManualLocation => '手动设置当前位置';

  @override
  String get settingsSearchLocation => '搜索并设置位置';

  @override
  String settingsCurrentCoordinates(String latitude, String longitude) {
    return '当前设置：$latitude, $longitude';
  }

  @override
  String get settingsUsingGps => '当前设置：使用 GPS 位置';

  @override
  String get settingsResetGps => '清除并使用 GPS';

  @override
  String get settingsAdminMenu => '调试和管理员菜单';

  @override
  String get settingsTimeOffset => '设置时间偏移';

  @override
  String get settingsTimeOffsetDescription => '将当前时间按指定时长偏移，用于调试。';

  @override
  String get settingsHours => '小时';

  @override
  String get settingsMinutes => '分钟';

  @override
  String get settingsReset => '重置';

  @override
  String get settingsApply => '应用';

  @override
  String settingsNoTimeOffset(String time) {
    return '无偏移（当前时间：$time）';
  }

  @override
  String settingsTimeOffsetSummary(String hours, String minutes, String time) {
    return '偏移：$hours小时 $minutes分钟\n模拟时间：$time';
  }

  @override
  String get settingsCreateDebugTrip =>
      '调试：创建 Higashi-Sumida 3 (東墨田三丁目)–Nakaibori (中居堀) 路线';

  @override
  String get settingsDebugTripDescription =>
      '去程：15分钟后；返程：2小时后\nHigashi-Sumida 3 (東墨田三丁目) ⇔ Nakaibori (中居堀)';

  @override
  String get settingsCreatingDebugTrip => '正在创建调试行程…';

  @override
  String get settingsDebugOutboundNotFound => '未找到去程路线';

  @override
  String get settingsDebugInboundNotFound => '未找到返程路线';

  @override
  String get settingsDeleteAllTrips => '危险：删除所有行程数据';

  @override
  String get settingsDeleteAllTripsDescription => '清空 Firestore 中的 trips 集合';

  @override
  String get settingsDeleteAllTitle => '删除所有数据';

  @override
  String get settingsDeleteAllConfirmation => '确定删除所有行程数据吗？\n此操作无法撤销。';

  @override
  String get settingsDeleting => '正在删除…';

  @override
  String get settingsAllTripsDeleted => '已删除所有数据';

  @override
  String get settingsOpenAsLeader => '以领队身份打开最新行程';

  @override
  String get settingsOpenAsLeaderDescription => '显示最近创建行程的管理页面';

  @override
  String get settingsTripReports => '行程列表和活动报告';

  @override
  String get settingsTripReportsDescription => '查看过往行程并创建报告';

  @override
  String get settingsOpenAsMember => '以成员身份打开最新行程';

  @override
  String get settingsOpenAsMemberDescription => '显示最近创建行程的参与者页面';

  @override
  String get settingsNoTrip => '未找到行程。请先创建行程。';

  @override
  String get settingsMemberModeEnabled => '已切换到成员模式';

  @override
  String get settingsNoJoinableTrip => '没有可加入的行程';

  @override
  String replanPrepareFailed(String error) {
    return '准备重新规划路线失败：$error';
  }

  @override
  String get groupTripStartChecking => '正在确认行程开始状态…';

  @override
  String get groupReplanLeaderNotice => '只有群组领队可以确认群组路线变更。';

  @override
  String get groupScheduleManualNotice => '调整时间只会移动后续计划时间，不会更改路线。';

  @override
  String get groupReplanTitle => '重新规划群组路线';

  @override
  String get groupReplanDescription => '可根据当前位置和行程状态比较新路线。只有群组领队可以确认变更。';

  @override
  String get groupScheduleUpdating => '正在更新计划…';

  @override
  String groupScheduleShift(int minutes) {
    return '将后续计划顺延 $minutes 分钟';
  }

  @override
  String groupSchedulePrepareFailed(String error) {
    return '准备调整计划失败：$error';
  }

  @override
  String groupScheduleShiftQuestion(int minutes) {
    return '要将后续计划顺延 $minutes 分钟吗？';
  }

  @override
  String get groupScheduleShiftScope => '将统一调整当前时间之后的计划时间，不会更改路线本身。';

  @override
  String groupScheduleShiftAction(int minutes) {
    return '顺延 $minutes 分钟';
  }

  @override
  String get groupScheduleEstimateChanged => '确认期间预计到达时间发生了变化。请再次确认。';

  @override
  String get groupScheduleUserUnavailable => '无法获取执行计划变更的用户 ID';

  @override
  String groupScheduleShifted(int minutes) {
    return '已将后续计划顺延 $minutes 分钟';
  }

  @override
  String groupScheduleShiftFailed(String error) {
    return '无法调整计划：$error';
  }

  @override
  String get routeMapUnavailable => '无法在地图上显示路线';

  @override
  String get routeMapStart => '出发地';

  @override
  String get routeMapExpand => '放大地图';

  @override
  String get routeMapEnd => '目的地';

  @override
  String get replanMapAnchor => '路线重新规划地点';

  @override
  String get replanReviewAction => '重新规划路线';

  @override
  String get replanSearching => '正在搜索新路线…';

  @override
  String get replanSearchStateChanged => '搜索期间行程状态发生了变化。请再次点击“重新规划路线”。';

  @override
  String get replanTripUnavailable => '无法获取当前行程';

  @override
  String replanAppliedFrom(String place) {
    return '已切换为从 $place 出发的新路线';
  }

  @override
  String replanSearchFailed(String error) {
    return '无法搜索新路线：$error';
  }

  @override
  String get replanPreviewStateChanged => '比较路线期间行程状态发生了变化。请更新到最新路线后重新选择。';

  @override
  String get replanUserUnavailable => '无法获取执行路线变更的用户 ID';

  @override
  String get groupReplanUnavailableHere => '无法从此页面更改群组路线';

  @override
  String get groupReplanLeaderOnly => '只有群组领队可以更改群组路线';

  @override
  String get groupGuideTitle => '出行指南';

  @override
  String get groupGuideButton => '指南';

  @override
  String get groupJoinCode => '加入码';

  @override
  String get groupJoinCodeCopied => '已复制加入码';

  @override
  String get groupBasicInfo => '基本信息';

  @override
  String get groupLeader => '领队';

  @override
  String get groupDate => '日期';

  @override
  String get groupParticipants => '参加者';

  @override
  String get groupGuideSchedule => '指南（行程）';

  @override
  String get groupEdit => '编辑出行';

  @override
  String groupLoadFailed(String error) {
    return '无法加载出行：$error';
  }

  @override
  String get groupNotFound => '未找到出行';

  @override
  String groupNotActive(String phase) {
    return '当前未在出行中：$phase';
  }

  @override
  String get groupLeaderTraveling => '领队 · 出行中';

  @override
  String get groupManagement => '管理出行';

  @override
  String get groupTodaySchedule => '今日行程';

  @override
  String groupCompletedCount(int count) {
    return '已完成 $count 项';
  }

  @override
  String get groupScheduleAllCompleted => '已完成所有行程。';

  @override
  String get groupOpenManagement => '打开出行管理';

  @override
  String get groupArrivedTitle => '已到达目的地';

  @override
  String get groupArrivedQuestion => '去程已完成吗？\n选择“是”将准备返程导航。';

  @override
  String get groupNo => '否';

  @override
  String get groupYes => '是';

  @override
  String get groupArrivalRecorded => '已记录到达。祝您返程平安！';

  @override
  String groupUpdateFailed(String error) {
    return '更新失败：$error';
  }

  @override
  String get groupEndTitle => '结束出行';

  @override
  String get groupEndQuestion => '确定结束此次出行吗？\n成员的画面也将显示“已结束”。';

  @override
  String get groupEndAction => '结束';

  @override
  String get groupEnded => '出行已结束';

  @override
  String groupEndFailed(String error) {
    return '无法结束出行：$error';
  }

  @override
  String get groupUpdating => '正在更新…';

  @override
  String get groupArriveAndReturn => '已到达目的地（准备返程）';

  @override
  String get groupEndTrip => '结束出行';

  @override
  String get groupReplanExplanation =>
      '按当前时间重新搜索前往目的地的路线。上车前以已保存路线的起点为基准，途中则以已确认的车站或公交站为基准。';

  @override
  String get groupMemberReplanNotice => '只有领队可以确认路线变更。如有需要，请联系领队。';

  @override
  String get groupMemberScheduleNotice => '行程由领队修改。如有需要，请联系领队。';

  @override
  String get groupNotifyQuestion => '要向领队发送通知吗？';

  @override
  String get groupNotified => '已通知领队！';

  @override
  String get groupNotify => '发送通知';

  @override
  String get groupMemberMode => '出行模式';

  @override
  String get groupMemberView => '查看成员界面';

  @override
  String get groupMemberViewHint => '查看当前向参与者显示的出行指引';

  @override
  String get groupMemberPreview => '成员界面';

  @override
  String get groupBackToLeader => '返回领队管理';

  @override
  String get groupExitMode => '退出出行模式';

  @override
  String get groupExitQuestion => '要返回普通模式吗？';

  @override
  String get groupHelpNotice => '遇到困难时，请点击“帮助／联系”。消息将通过语音朗读。';

  @override
  String get groupHelp => '帮助';

  @override
  String get groupHelpContact => '帮助／联系';

  @override
  String get groupReturnNormal => '返回普通模式';

  @override
  String get groupScheduleEdit => '编辑行程';

  @override
  String get groupScheduleAdd => '添加行程';

  @override
  String get groupScheduleOnsite => '目的地安排';

  @override
  String get groupScheduleOnsiteEmpty => '还没有目的地安排';

  @override
  String get groupScheduleRouteManaged => '交通部分会根据路线自动生成';

  @override
  String get groupScheduleTitleRequired => '请输入标题';

  @override
  String groupScheduleOnsiteWindow(String start, String end) {
    return '可在 $start～$end 之间添加安排';
  }

  @override
  String groupScheduleOnsiteWindowError(String start, String end) {
    return '目的地安排必须在 $start～$end 之间';
  }

  @override
  String groupScheduleRouteSummary(String start, String end, int count) {
    return '$start → $end · $count 项';
  }

  @override
  String groupScheduleAdditionalRoute(int number) {
    return '移动 $number';
  }

  @override
  String groupTimeLabel(String time) {
    return '时间：$time';
  }

  @override
  String get groupOutbound => '去程';

  @override
  String get groupInbound => '返程';

  @override
  String get groupScheduleTitleField => '标题';

  @override
  String get groupScheduleDetailsField => '详情（可选）';

  @override
  String get groupScheduleLegField => '行程方向';

  @override
  String get groupAdd => '添加';

  @override
  String get groupSchedule => '行程表';

  @override
  String get groupScheduleDeleteQuestion => '要删除此行程吗？';

  @override
  String groupScheduleDeleteDescription(String title) {
    return '将从行程表中删除“$title”。';
  }

  @override
  String get groupTripList => '出行列表';

  @override
  String get groupTripListEmpty => '暂无出行记录';

  @override
  String groupSoloSummary(String date) {
    return '$date - 个人出行';
  }

  @override
  String groupTripSummary(String date, int count) {
    return '$date - 团体出行 · $count 人参加';
  }

  @override
  String get groupNoScheduleInfo => '暂无行程信息';

  @override
  String get groupStarted => '出行已开始';

  @override
  String groupStartFailed(String error) {
    return '无法开始出行：$error';
  }

  @override
  String get groupReplanQuestion => '要重新规划路线吗？';

  @override
  String groupLateStartDescription(int minutes) {
    return '出行比计划晚了 $minutes 分钟。\n\n电车和公交的时刻不会随此延误顺延。如有需要，可按当前时间和路线起点重新搜索路线。';
  }

  @override
  String get groupContinue => '按原计划继续';

  @override
  String get groupCancelTooltip => '取消出行';

  @override
  String groupTripTo(String destination) {
    return '前往$destination的出行';
  }

  @override
  String get groupCodeHint => '可随时查看和复制';

  @override
  String get groupCopy => '复制';

  @override
  String get groupChangeReturnTime => '修改返程时间';

  @override
  String get groupReturnDelayedHint => '行程延误时请使用此功能';

  @override
  String get groupReturnUpdated => '已更新返程行程';

  @override
  String get groupGuideHint => '查看团体详情和加入码';

  @override
  String get groupScheduleHint => '在同一画面查看和编辑行程';

  @override
  String get groupMap => '地图';

  @override
  String get groupTransfersToDestination => '前往目的地的换乘';

  @override
  String get groupMembers => '成员';

  @override
  String get groupRollCall => '点名用';

  @override
  String get groupNoParticipants => '暂无参加者';

  @override
  String get groupJoined => '已加入';

  @override
  String get groupStartAtMeeting => '到集合时间后即可开始';

  @override
  String get groupMeetingNotSet => '尚未设置集合安排';

  @override
  String get groupStartTrip => '开始出行';

  @override
  String get groupOutboundActive => '去程 · 出行中';

  @override
  String get groupInboundActive => '返程 · 出行中';

  @override
  String groupPhaseLabel(String phase) {
    return '状态：$phase';
  }

  @override
  String get groupCancelQuestion => '要取消此次出行吗？';

  @override
  String get groupCancelDescription => '此操作无法撤销。\n取消后将结束出行，所有参加者的画面都将显示“已解散”。';

  @override
  String get groupCancelled => '出行已取消';

  @override
  String get groupReportMemoSaved => '备注已保存';

  @override
  String groupReportSaveFailed(String error) {
    return '保存失败：$error';
  }

  @override
  String get groupReportTitle => '出行报告';

  @override
  String get groupReportSchedule => '日期和时间';

  @override
  String get groupReportAttendance => '参加者和出席情况';

  @override
  String get groupReportSos => 'SOS 情况';

  @override
  String get groupReportNotes => '处理备注';

  @override
  String groupReportDate(String date) {
    return '日期：$date';
  }

  @override
  String get groupReportStatus => '状态：';

  @override
  String get groupReportActive => '进行中';

  @override
  String get groupReportStart => '开始';

  @override
  String get groupReportEnd => '结束（计划）';

  @override
  String groupReportSosCount(int count) {
    return 'SOS 次数：$count';
  }

  @override
  String get groupReportDemoSos => 'SOS 通知记录（示例数据）';

  @override
  String get groupReportDemoFall => '跌倒后轻微受伤';

  @override
  String get groupReportDemoLost => '与队伍走散';

  @override
  String get groupReportDemoReunited => '已归队';

  @override
  String get groupReportNotesHint => '请输入注意事项或处理内容';

  @override
  String get routeSearchErrorTitle => '暂时无法搜索路线';

  @override
  String get routeSearchLimitMessage =>
      '符合条件的路线太多，未能完成搜索。请调整出发地、目的地或出发日期和时间后重试。';

  @override
  String get routeSearchErrorMessage => '搜索时出现问题。请检查网络连接，或稍后重试。';

  @override
  String get routeSearchByTime => '按最短时间搜索';

  @override
  String get adPrivacyOptions => '广告隐私设置';

  @override
  String get rideVehiclePosition => '车辆当前位置（乘车时仅供参考）';

  @override
  String get rideVehicleStopped => '正在此站停靠';

  @override
  String get rideVehicleMoving => '前往下一站';

  @override
  String get rideNextStop => '下一站';

  @override
  String get ridePositionNotConfirmed => '无法在站点列表中确认当前位置。请检查实时信息。';

  @override
  String get toeiSubwayMapTitle => '都营地铁线路图';

  @override
  String get toeiSubwayMapDescription => '离线查看四条线路的车站顺序';

  @override
  String get toeiSubwayMapAll => '全部线路';

  @override
  String get toeiSubwayMapFit => '适合屏幕';

  @override
  String get toeiSubwayMapSchematic => '按车站编号顺序绘制的原创示意图，不代表实际地理位置或乘车时间。可双指缩放。';

  @override
  String get toeiSubwayMapAttribution => '车站数据：东京都交通局（CC BY）。线路图制作：都营GO。';

  @override
  String get walkGeometryLoading => '正在获取步行路径…';

  @override
  String get walkGeometryUnavailable => '步行路径未获取：不显示连线';

  @override
  String get walkGeometrySchematic => '路线示意（步行路径未获取）';

  @override
  String get walkGeometrySurfaceOnly => '仅供参考的地面步行线。站内与端点连接尚未确认。搜索距离和时间保持不变。';
}

/// The translations for Chinese, as used in Taiwan, using the Han script (`zh_Hant_TW`).
class AppLocalizationsZhHantTw extends AppLocalizationsZh {
  AppLocalizationsZhHantTw() : super('zh_Hant_TW');

  @override
  String get routeGeometryApproximate => '此路線圖僅為示意圖，部分或全部線路由站點等位置連線而成。';

  @override
  String get appNameTokyo => '都營GO';

  @override
  String get appNameSendai => '仙台GO';

  @override
  String get bootstrapFailed => '應用程式啟動失敗';

  @override
  String get updateRequiredTitle => '需要更新';

  @override
  String get updateNow => '更新至最新版本';

  @override
  String get updateStoreUnavailable => '請開啟 App Store 或 Google Play，更新至最新版本。';

  @override
  String currentVersionLabel(String version) {
    return '目前版本：$version';
  }

  @override
  String minimumVersionLabel(String version) {
    return '需要 $version 以上版本';
  }

  @override
  String get retry => '重試';

  @override
  String get tabSearch => '搜尋';

  @override
  String get tabDiscover => '探索';

  @override
  String get tabFavorites => '收藏';

  @override
  String get myRouteTitle => '收藏';

  @override
  String get savedRouteAddMemo => '新增備註';

  @override
  String get savedRouteEditMemo => '編輯';

  @override
  String get savedRouteMemoTitle => '收藏路線備註';

  @override
  String get savedRouteMemoPlaceholder => '記錄這條路線需要記住的內容';

  @override
  String get savedRoutesEmpty => '尚未儲存任何路線';

  @override
  String get planSavedRoute => '使用這條路線規劃行程';

  @override
  String get savedRouteMatchFound => '已將與儲存路線相同的乘車路線顯示在首位。';

  @override
  String get savedRouteMatchNotFound => '本次搜尋結果中沒有相同的乘車路線。請選擇其他路線。';

  @override
  String get addToMyRoute => '加入收藏';

  @override
  String get removeFromMyRoute => '從收藏中移除';

  @override
  String get tabHistory => '紀錄';

  @override
  String get tabSettings => '設定';

  @override
  String get currentLocationFailed => '無法取得目前位置';

  @override
  String get ok => '確定';

  @override
  String get mapPickerTitle => '從地圖上選擇';

  @override
  String get mapSelectedPlace => '在地圖上選擇的地點';

  @override
  String get done => '完成';

  @override
  String get departureDateTime => '出發日期與時間';

  @override
  String get departureSearch => '出發地';

  @override
  String get arrivalSearch => '目的地';

  @override
  String get search => '搜尋';

  @override
  String errorWithMessage(String message) {
    return '錯誤：$message';
  }

  @override
  String get routeNotFound => '找不到路線';

  @override
  String get selectDepartureAndArrival => '請選擇出發地與目的地';

  @override
  String get transportSubwayAndBus => '都營地下鐵與巴士';

  @override
  String get transportBusOnly => '僅限都營巴士';

  @override
  String get transportSelectionLabel => '選擇交通工具';

  @override
  String get tokyoTransportScopeDescription =>
      '請在搜尋頁面選擇您本人可免費搭乘的交通工具。本應用程式不會判斷或保證您的適用資格。';

  @override
  String get transportToeiBus => '都營巴士';

  @override
  String get transportToeiSubway => '都營地下鐵';

  @override
  String get transportTokyoMetro => '東京地鐵';

  @override
  String get transportSelectionRequired => '請至少選擇一種交通工具。';

  @override
  String get includeEstimatedTransferRoutes => '同時顯示包含推估轉乘的路線';

  @override
  String get estimatedTransferRouteLabel => '包含推估轉乘的路線';

  @override
  String get estimatedTransferRouteDescription =>
      '此路線包含尚未確認的轉乘。車站間的接續關係已由官方資料確認，但實際通道、步行距離、轉乘時間和開放時間尚未確認。應用程式將轉乘時間假定為15分鐘。出發前請查看車站官方指引。';

  @override
  String get tokyoMetroDataAttribution => '東京地鐵資料由公共交通開放資料中心提供，不保證其準確性與完整性。';

  @override
  String tokyoMetroDataVersion(
    String version,
    String start,
    String end,
    String obtained,
  ) {
    return '東京地鐵 GTFS $version（有效期間 $start～$end，取得於 $obtained），由公共交通開放資料中心提供，不保證其準確性與完整性。';
  }

  @override
  String get preferFewTransfers => '優先選擇轉乘次數較少的路線';

  @override
  String get preferShortTime => '優先選擇時間較短的路線';

  @override
  String get nearestStop => '最近的車站／站牌';

  @override
  String walkAboutMinutes(int minutes) {
    return '步行約 $minutes 分鐘';
  }

  @override
  String walkAboutDistance(String distance) {
    return '步行約$distance';
  }

  @override
  String get walkWithinRange => '步行可達';

  @override
  String walkLimitNotice(int meters) {
    return '（已在步行上限$meters米內搜尋）';
  }

  @override
  String get fallbackTitle => '未找到僅搭乘都營交通即可到達目的地的路線';

  @override
  String fallbackBody(String destination, String stop, String walkText) {
    return '僅搭乘都營交通無法到達$destination附近。最近的站點為“$stop”，下車後需$walkText。';
  }

  @override
  String fallbackQuestion(String limitText) {
    return '仍要使用此路線嗎？$limitText';
  }

  @override
  String get activeSoloTrip => '正在進行的行程';

  @override
  String get activeGroupTrip => '正在進行的團體行程';

  @override
  String get statusPlanning => '規劃中';

  @override
  String get statusTraveling => '行程中';

  @override
  String participantsActive(int count) {
    return '$count人參與';
  }

  @override
  String get pleaseWait => '請稍候';

  @override
  String get placeSearchPlaceholder => '按地點名稱或地址搜尋';

  @override
  String placeSuggestionsFailed(String error) {
    return '無法取得地點建議：$error';
  }

  @override
  String get placeMissingId => '所選地點缺少 place_id';

  @override
  String placeCoordinatesFailed(String error) {
    return '無法取得地點座標：$error';
  }

  @override
  String get unnamedPlace => '地點';

  @override
  String get originFallback => '出發地';

  @override
  String get destinationFallback => '目的地';

  @override
  String destinationWalkSuffix(int minutes) {
    return '（步行至目的地約$minutes分鐘）';
  }

  @override
  String get fareUnavailable => '不支援票價計算';

  @override
  String get fareUnknown => '應付金額未知';

  @override
  String fareReimbursement(int yen) {
    return '先支付 $yen 日圓';
  }

  @override
  String get fareFreePass => '支付 0 日圓（乘車證）';

  @override
  String farePay(int yen) {
    return '支付 $yen 日圓';
  }

  @override
  String totalTimeChip(int minutes) {
    return '用時$minutes分鐘';
  }

  @override
  String transfersChip(int count) {
    return '轉乘$count次';
  }

  @override
  String ridesChip(int count) {
    return '乘車區間$count段';
  }

  @override
  String walkChip(int meters) {
    return '步行$meters米';
  }

  @override
  String approxMinutes(int minutes) {
    return '（約$minutes分鐘）';
  }

  @override
  String stopsCount(int count) {
    return ' $count站';
  }

  @override
  String walkSegment(String distance, String duration) {
    return '步行$distance$duration';
  }

  @override
  String routeFutureSuggestion(String date) {
    return '所選時間已結束營運或不營運。\\n現顯示$date的路線。';
  }

  @override
  String get endpointDeparture => '出發地';

  @override
  String get endpointDestination => '目的地';

  @override
  String get fallbackPartialTitle => '僅顯示可到達目的地附近的路線';

  @override
  String fallbackPartialBody(String destination, String stop, String walkText) {
    return '無法直接到達$destination。最近的站點為“$stop”，下車後需$walkText。';
  }

  @override
  String get summaryDuration => '所需時間';

  @override
  String get summaryTransfers => '轉乘';

  @override
  String get summaryRideSegments => '乘車區間';

  @override
  String get summaryWalk => '步行';

  @override
  String minutesValue(int minutes) {
    return '$minutes分鐘';
  }

  @override
  String normalFareLine(int yen) {
    return '普通票價$yen日圓';
  }

  @override
  String payNowFareLine(int yen) {
    return '本次支付$yen日圓';
  }

  @override
  String effectiveFareLine(int yen) {
    return '補貼後實際費用$yen日圓';
  }

  @override
  String approximateMinutes(int minutes) {
    return '約$minutes分鐘';
  }

  @override
  String stopCount(int count) {
    return '$count站';
  }

  @override
  String get walkTitle => '步行';

  @override
  String get deleteBookmarkTitle => '從收藏中移除';

  @override
  String get deleteBookmarkMessage => '要將此路線從收藏中移除嗎？';

  @override
  String get cancel => '取消';

  @override
  String get delete => '移除';

  @override
  String get savedTitle => '已儲存';

  @override
  String get savedToMyRoute => '已加入收藏。';

  @override
  String get notSelected => '未選擇';

  @override
  String get chooseDifferentRoute => '請選擇其他路線';

  @override
  String get startRoute => '使用此路線出發';

  @override
  String get expiredRouteTitle => '已過預定出發時間';

  @override
  String get expiredRouteMessage => '此路線的預定出發時間已過。請以目前時間重新搜尋路線。';

  @override
  String get expiredRouteResearch => '以目前時間重新搜尋';

  @override
  String get preparingTrip => '正在準備行程…';

  @override
  String get close => '關閉';

  @override
  String get tripStartFailed => '無法開始行程';

  @override
  String get activeTripExists => '已有正在進行的行程';

  @override
  String activeTripMessage(String title) {
    return '$title\\n請先完成或取消該行程，再開始新行程。';
  }

  @override
  String get openActiveTrip => '開啟目前行程';

  @override
  String get researching => '正在重新搜尋…';

  @override
  String get routeAtTimeNotFound => '找不到所選時間的路線。';

  @override
  String researchFailed(String error) {
    return '重新搜尋失敗：$error';
  }

  @override
  String get runSearch => '開始搜尋';

  @override
  String get confirm => '確定';

  @override
  String get activeGroupExists => '已有正在進行的團體行程';

  @override
  String get viewGroupDetails => '檢視團體行程';

  @override
  String overlappingTrip(String title) {
    return '已有其他行程與此時間重疊\\n（$title）';
  }

  @override
  String get cannotCreate => '無法建立';

  @override
  String get createGroup => '建立團體行程';

  @override
  String get searchReturnTrip => '搜尋返程';

  @override
  String get returnDepartureTime => '返程出發時間';

  @override
  String get departureTime => '出發時間';

  @override
  String get searchWithConditions => '按此條件搜尋';

  @override
  String outboundSummary(int minutes, int transfers) {
    return '用時$minutes分鐘 · 轉乘$transfers次';
  }

  @override
  String get chooseReturnRouteTitle => '請選擇返程路線';

  @override
  String get chooseReturnRouteMessage => '選擇去程和返程路線後，即可建立團體行程。';

  @override
  String get createRoundTripTitle => '使用此往返路線建立團體行程';

  @override
  String roundTripSummary(String outbound, String inbound) {
    return '去程：$outbound\\n返程：$inbound';
  }

  @override
  String get create => '建立';

  @override
  String createFailed(String error) {
    return '建立失敗：$error';
  }

  @override
  String get errorTitle => '錯誤';

  @override
  String get settlementDiscount => '優惠';

  @override
  String get settlementFreePass => '免費乘車證';

  @override
  String get settlementReimbursement => '日後發放補貼';

  @override
  String get dayWeekday => '工作日';

  @override
  String get daySaturday => '週六';

  @override
  String get dayHoliday => '週日及節假日';

  @override
  String timetableAtStop(String stop) {
    return '$stop出發時刻表';
  }

  @override
  String nextThreeBuses(String dayType) {
    return '接下來3班（$dayType）';
  }

  @override
  String get fullTimetable => '完整時刻表';

  @override
  String timetableHour(int hour) {
    return '$hour時';
  }

  @override
  String get timetableNoDepartures => '之後暫無發車班次';

  @override
  String nextBus(String dayType) {
    return '下一班巴士（$dayType）';
  }

  @override
  String get boarding => '上車';

  @override
  String get alighting => '下車';

  @override
  String get segmentGuideTitle => '路線指引';

  @override
  String segmentRideSummary(int minutes, int count) {
    return '乘車$minutes分鐘 / $count站';
  }

  @override
  String segmentDepartureAt(String time) {
    return '$time出發';
  }

  @override
  String segmentArrivalAt(String time) {
    return '$time到達';
  }

  @override
  String get googleMapsOpenFailed => '無法開啟 Google 地圖';

  @override
  String get openInGoogleMaps => '在 Google 地圖中開啟';

  @override
  String get refreshVehiclePosition => '重新整理巴士位置';

  @override
  String get endTrip => '結束行程';

  @override
  String get noTrackableBus => '此路線沒有可追蹤的巴士班次';

  @override
  String vehiclePositionUnsupported(String appName) {
    return '$appName暫不支援巴士即時位置';
  }

  @override
  String get realtimeNotLoaded => '尚未取得即時位置';

  @override
  String get busCurrentPosition => '巴士即時位置';

  @override
  String vehicleLabel(String vehicleId) {
    return '車輛$vehicleId';
  }

  @override
  String latLonLabel(String lat, String lon) {
    return '緯度$lat / 經度$lon';
  }

  @override
  String fetchedAt(String time) {
    return '更新時間$time';
  }

  @override
  String get refreshEvery30Seconds => '每30秒更新一次';

  @override
  String get realtimeNotAvailable => '尚未找到此班次的即時位置';

  @override
  String realtimeFetchError(String error) {
    return '取得即時位置失敗：$error';
  }

  @override
  String get headingToFirstStop => '正在前往始發站';

  @override
  String headingToNamedFirstStop(String stopName) {
    return '正在前往$stopName（始發站）';
  }

  @override
  String stoppedAt(String stopName) {
    return '正在$stopName停靠';
  }

  @override
  String headingToStop(String stopName) {
    return '正在前往$stopName';
  }

  @override
  String get tripTitle => '行程';

  @override
  String tripLoadFailed(String error) {
    return '無法載入行程：$error';
  }

  @override
  String get tripNotFound => '找不到行程';

  @override
  String navigationLoadFailed(String error) {
    return '無法顯示導航：$error';
  }

  @override
  String get currentRoute => '目前路線';

  @override
  String stepCounter(int completed, int total) {
    return '$completed / $total步';
  }

  @override
  String get viewFullRoute => '檢視完整路線';

  @override
  String get historyTitle => '歷史記錄';

  @override
  String get historyDeleteTitle => '要刪除這條歷史記錄嗎？';

  @override
  String get historyDeleteMessage => '這隻會從你的歷史記錄列表中移除，不會刪除共享的行程本身。';

  @override
  String historyDeleteFailed(String error) {
    return '無法刪除歷史記錄：$error';
  }

  @override
  String get historyEmpty => '暫無行程記錄';

  @override
  String historyLoadFailed(String error) {
    return '無法載入歷史記錄：$error';
  }

  @override
  String historyTransfers(int count) {
    return '轉乘$count次';
  }

  @override
  String historyWalkMinutes(int minutes) {
    return '步行$minutes分鐘';
  }

  @override
  String historyParticipants(int count) {
    return '$count人參與';
  }

  @override
  String get soloTripDetailTitle => '行程詳情';

  @override
  String get soloTripRouteAndSchedule => '路線與行程安排';

  @override
  String get travelPhasePlanning => '規劃中';

  @override
  String get travelPhaseActive => '進行中';

  @override
  String get travelPhaseCompleted => '已完成';

  @override
  String get travelPhaseCancelled => '已取消';

  @override
  String get endingTrip => '正在結束行程…';

  @override
  String get cancelTrip => '取消行程';

  @override
  String arrivalSaveFailed(String error) {
    return '無法儲存到達記錄：$error';
  }

  @override
  String get cancelTripQuestion => '要取消此行程嗎？';

  @override
  String get cancelTripHistoryNotice => '此行程將以已取消狀態保留在歷史記錄中。';

  @override
  String get back => '返回';

  @override
  String get cancelAction => '取消行程';

  @override
  String cancelTripFailed(String error) {
    return '無法取消行程：$error';
  }

  @override
  String get arrived => '已到達';

  @override
  String nextStop(String stopName) {
    return '下一站：$stopName';
  }

  @override
  String remainingBusStops(int count) {
    return '還剩$count站';
  }

  @override
  String remainingRailStops(int count) {
    return '還剩$count站';
  }

  @override
  String get categoryMeeting => '集合';

  @override
  String get categoryDeparture => '出發';

  @override
  String get categoryRide => '乘車';

  @override
  String get categoryWalk => '步行';

  @override
  String get categoryArrival => '到達';

  @override
  String get categoryGoal => '終點';

  @override
  String get categoryEvent => '安排';

  @override
  String realtimeScheduleFallback(String error) {
    return '無法取得下一班車的即時資訊，現使用計劃時間：$error';
  }

  @override
  String get replanHelper => '行程尚未更改。請先確認新路線，再決定是否使用。';

  @override
  String get navIdleStatus => '等候中';

  @override
  String get navBusRideStatus => '🚌 乘車中';

  @override
  String get navRailRideStatus => '🚇 乘車中';

  @override
  String navRideArrivalSummary(
    String arrivalTime,
    String rideTitle,
    String destination,
  ) {
    return '$rideTitle · 預計$arrivalTime到達$destination';
  }

  @override
  String get navPreDepartureMain => '出發前';

  @override
  String navPlannedDepartureSub(String time) {
    return '預計$time出發';
  }

  @override
  String get navPreStartStatus => '尚未開始';

  @override
  String navMeetingCountdownMain(int minutes) {
    return '還有$minutes分鐘';
  }

  @override
  String navMeetingScheduledSub(String time, String label) {
    return '$time $label';
  }

  @override
  String get navMeetingActionMain => '請確認人員是否到齊';

  @override
  String navMeetingNextSub(String time, String label) {
    return '下一項\n$time $label';
  }

  @override
  String navStartsInSub(int hours, int minutes) {
    return '距離開始還有$hours小時$minutes分鐘';
  }

  @override
  String get navMovingStatus => '行程中';

  @override
  String get navMeetingDefaultSub => '請前往集合地點';

  @override
  String get navMeetingStatus => '集合';

  @override
  String get navArrivedDefaultSub => '已到達';

  @override
  String get navArrivedStatus => '已到達';

  @override
  String navGoalArrivedMain(String destination) {
    return '$destination';
  }

  @override
  String get navWaitingDefaultSub => '請等候至預定時間';

  @override
  String get navWaitingStatus => '等候中';

  @override
  String navWalkHeadingMain(String destination) {
    return '前往$destination';
  }

  @override
  String navWalkDistanceSub(double meters) {
    return '步行$meters米';
  }

  @override
  String navPositionCheckingMain(String rideTitle) {
    return '$rideTitle 📍';
  }

  @override
  String get navBusWaitingMain => '等候中';

  @override
  String get navPositionCheckingSub => '📍';

  @override
  String navBusPositionCheckingAtStopSub(String stopName) {
    return '$stopName 📍';
  }

  @override
  String get navWaitingToBoardStatus => '候車中';

  @override
  String get navSearchingStatus => '搜尋中…';

  @override
  String navApproachingBusMain(String rideTitle, int count) {
    return '$rideTitle · 還有$count站';
  }

  @override
  String navApproachingBusDistance(int count) {
    return '還有$count站';
  }

  @override
  String navApproachingRailMain(String rideTitle, int count) {
    return '$rideTitle · 還有$count站';
  }

  @override
  String navApproachingRailDistance(int count) {
    return '還有$count站';
  }

  @override
  String navNowAtSub(String placeName) {
    return '乘車地點：$placeName';
  }

  @override
  String get navArrivedMain => '已到達';

  @override
  String get navGetOffNextMain => '請在下一站下車';

  @override
  String navStaleBusNotice(String movementText, int ageMinutes) {
    return '正在查詢巴士位置\n$movementText（約$ageMinutes分鐘前）';
  }

  @override
  String navStopId(String stopId) {
    return '站點ID $stopId';
  }

  @override
  String get navUnknownStop => '未知站點';

  @override
  String navMovingToward(String place) {
    return '正在駛向$place';
  }

  @override
  String navStaleRailNotice(String place, int ageMinutes) {
    return '正在確認列車位置\n$place（約$ageMinutes分鐘前）';
  }

  @override
  String get navUnknownStation => '未知車站';

  @override
  String get navTripEndedMain => '已結束';

  @override
  String get navTripEndedSub => '感謝您的使用';

  @override
  String get navTripEndedStatus => '行程已結束';

  @override
  String get navTripCancelledMain => '已取消';

  @override
  String get navTripCancelledSub => '團體行程已結束';

  @override
  String get navTripCancelledStatus => '已取消';

  @override
  String navDepartureCountdownMain(String leaveTime, int minutes) {
    return '$leaveTime出發 · 還有$minutes分鐘';
  }

  @override
  String get navDepartureLabel => '出發';

  @override
  String navDepartureRemaining(int minutes) {
    return '還有$minutes分鐘';
  }

  @override
  String navWalkBoardingCountdown(int minutes) {
    return '距乘車還有$minutes分鐘';
  }

  @override
  String navBoardingSub(String rideTime, String routeTitle) {
    return '$rideTime搭乘$routeTitle';
  }

  @override
  String navBoardingPlannedSub(String rideTime, String routeTitle) {
    return '預計$rideTime搭乘$routeTitle';
  }

  @override
  String navWalkToRideCountdownMain(
    String rideTime,
    String destination,
    int minutes,
  ) {
    return '前往$destination，搭乘$rideTime的班次 · 還有$minutes分鐘';
  }

  @override
  String get navRealtimeUnavailableNotice => '📍';

  @override
  String get navRealtimeRefreshingSemantics => '正在重新整理即時位置';

  @override
  String get scheduleNow => '目前';

  @override
  String get scheduleNext => '接下來';

  @override
  String get scheduleLater => '稍後';

  @override
  String get waitTitle => '等候';

  @override
  String waitAt(String place) {
    return '在$place等候';
  }

  @override
  String navRideDirection(String destination) {
    return '開往$destination';
  }

  @override
  String navArrivalPlannedDestination(String destination) {
    return '預計到達$destination';
  }

  @override
  String navCompactRideArrival(String arrivalTime, String destination) {
    return '預計$arrivalTime到達$destination';
  }

  @override
  String navRideCurrentPlaceMain(String rideTitle, String placeName) {
    return '$rideTitle · $placeName';
  }

  @override
  String replanTitle(String place) {
    return '重新規劃從$place出發的路線';
  }

  @override
  String replanCompareFrom(String time) {
    return '比較$time起可用的路線';
  }

  @override
  String get replanRefreshing => '行程狀態已變化，正在根據最新預計到達時間重新搜尋路線…';

  @override
  String get replanBlocked => '暫時無法取得重新規劃路線的起點。確認目前位置後，才能更改路線。';

  @override
  String get replanCurrentPlan => '目前計劃';

  @override
  String replanArrivalPlanned(String time) {
    return '預計$time到達';
  }

  @override
  String get replanNewRouteCandidates => '新路線選項';

  @override
  String replanCandidate(int index, String time) {
    return '方案$index · $time到達';
  }

  @override
  String get replanNewRoute => '新路線';

  @override
  String get replanCompareOnly => '目前僅供比較。關閉此頁面不會更改行程。';

  @override
  String get replanKeepOriginal => '繼續使用目前路線';

  @override
  String get replanApply => '改用此路線';

  @override
  String get replanUpdatedNotice => '行程狀態已變化，路線選項已更新。請確認。';

  @override
  String replanApplyFailed(String error) {
    return '無法更改路線：$error';
  }

  @override
  String replanRefreshFailed(String error) {
    return '無法根據最新行程狀態更新路線：$error';
  }

  @override
  String get replanRefreshAgain => '重試';

  @override
  String replanTransfers(int count) {
    return '轉乘$count次';
  }

  @override
  String get replanNoRoute => '未找到此時間起可用的新路線。';

  @override
  String get replanUnknownTime => '時間未知';

  @override
  String get replanWalkOnly => '僅步行';

  @override
  String get fareSettingsTitle => '設定';

  @override
  String get fareSettingsHeading => '票價與乘車證';

  @override
  String get fareSettingsDescription =>
      '請自行選擇適用的優惠制度或持有的乘車證。應用程式不會根據地址、身心障礙類別、年齡等個人資訊自動判斷資格。';

  @override
  String fareSettingsError(String error) {
    return '設定錯誤：$error';
  }

  @override
  String get fareOpenOtherSettings => '開啟其他設定';

  @override
  String get fareOfficialInfo => '檢視官方資訊';

  @override
  String get settlementNormal => '普通票價';

  @override
  String get settlementReimbursementLong => '先支付，日後發放補貼';

  @override
  String get farePolicyNormal => '普通票價';

  @override
  String get farePolicyTokyoMentalDisabilityPass => '精神障礙者都營交通乘車證';

  @override
  String get exploreTitle => '探索無需轉乘即可到達的地點';

  @override
  String get exploreDescription => '查詢從目前位置出發，無需轉乘即可到達的都營地鐵站和巴士站。';

  @override
  String get exploreNearbyButton => '探索附近';

  @override
  String get exploreStartPrompt => '點選按鈕開始搜尋';

  @override
  String get exploreNoNearbyStops => '附近未找到巴士站';

  @override
  String get exploreSearching => '搜尋中…';

  @override
  String get exploreContentLoading => '正在載入探索資訊…';

  @override
  String exploreSearchFailed(String error) {
    return '搜尋失敗：$error';
  }

  @override
  String exploreContentLoadFailed(String error) {
    return '無法載入探索資訊：$error';
  }

  @override
  String exploreNearestStop(String name) {
    return '最近站點：$name';
  }

  @override
  String exploreDistanceFromCurrent(int meters) {
    return '距目前位置約$meters米';
  }

  @override
  String exploreReachableCount(int count) {
    return '無需轉乘即可到達$count個地鐵站和巴士站';
  }

  @override
  String exploreRouteLabel(String route) {
    return '線路：$route';
  }

  @override
  String get languageSettingsTitle => '語言';

  @override
  String get languageSystem => '跟隨系統設定';

  @override
  String languageSaveFailed(String error) {
    return '無法儲存語言設定：$error';
  }

  @override
  String scheduleWalkTo(String destination, String duration) {
    return '步行至 $destination$duration';
  }

  @override
  String scheduleBoardAt(String place) {
    return '在 $place 上車';
  }

  @override
  String scheduleArriveAt(String place) {
    return '到達 $place';
  }

  @override
  String get currentLocationLabel => '目前位置';

  @override
  String get currentLocationSetLabel => '目前位置（已設定）';

  @override
  String get mapLongPress => '長按選擇地點';

  @override
  String get mapConfirm => '使用此地點';

  @override
  String experienceAround(String name) {
    return '$name 周邊';
  }

  @override
  String get experienceLoadFailed => '無法載入周邊資訊';

  @override
  String get experienceEmpty => '未找到推薦地點';

  @override
  String experienceCentralStop(String name) {
    return '中心站點：$name';
  }

  @override
  String experienceSpotCount(int count) {
    return '包含 $count 個地點';
  }

  @override
  String get experienceGoHere => '前往這裡';

  @override
  String get experienceFindNearbyReviews => '在 Google 地圖中查看附近地點的評論';

  @override
  String get experienceNearbyReviewsHint => '在地圖上選擇地點即可查看該地點的評論。';

  @override
  String get experienceMemo => '探索筆記';

  @override
  String get experienceSurroundings => '周邊景觀';

  @override
  String get experienceTagWater => '河畔';

  @override
  String get experienceTagPark => '公園';

  @override
  String get experienceTagShopping => '商店街';

  @override
  String get experienceTagHistory => '歷史';

  @override
  String get experienceWaterPark => '適合沿河悠閒散步的區域';

  @override
  String get experienceShopping => '漫步傳統商店街，感受當地風情';

  @override
  String get experienceHistory => '寺廟與神社散佈其間的寧靜老城區';

  @override
  String get experiencePark => '適合在附近輕鬆休憩的區域';

  @override
  String get experienceResidential => '感受寧靜住宅區的氛圍';

  @override
  String get settingsUserInfo => '使用者資訊';

  @override
  String get settingsUserName => '使用者名稱';

  @override
  String get settingsChangeUserName => '更改使用者名稱';

  @override
  String get settingsNewName => '新使用者名稱';

  @override
  String get settingsSave => '儲存';

  @override
  String get settingsGuest => '訪客';

  @override
  String get settingsJoinTrip => '加入行程';

  @override
  String get settingsJoinTripDescription => '輸入加入碼';

  @override
  String get settingsJoinCodeTitle => '輸入加入碼';

  @override
  String get settingsJoinCodeHint => '6位加入碼';

  @override
  String get settingsJoinCodeInvalid => '請輸入6位數字';

  @override
  String get settingsJoin => '加入';

  @override
  String get settingsUserId => '使用者 ID';

  @override
  String get settingsLoading => '正在載入…';

  @override
  String get settingsIdCopied => '已複製 ID';

  @override
  String get settingsEnableStaff => '啟用工作人員和管理員功能';

  @override
  String get settingsStaffDescription => '顯示報告和高階管理功能';

  @override
  String get settingsManualLocation => '手動設定目前位置';

  @override
  String get settingsSearchLocation => '搜尋並設定位置';

  @override
  String settingsCurrentCoordinates(String latitude, String longitude) {
    return '目前設定：$latitude, $longitude';
  }

  @override
  String get settingsUsingGps => '目前設定：使用 GPS 位置';

  @override
  String get settingsResetGps => '清除並使用 GPS';

  @override
  String get settingsAdminMenu => '除錯和管理員選單';

  @override
  String get settingsTimeOffset => '設定時間偏移';

  @override
  String get settingsTimeOffsetDescription => '將目前時間按指定時長偏移，用於除錯。';

  @override
  String get settingsHours => '小時';

  @override
  String get settingsMinutes => '分鐘';

  @override
  String get settingsReset => '重置';

  @override
  String get settingsApply => '應用';

  @override
  String settingsNoTimeOffset(String time) {
    return '無偏移（目前時間：$time）';
  }

  @override
  String settingsTimeOffsetSummary(String hours, String minutes, String time) {
    return '偏移：$hours小時 $minutes分鐘\n模擬時間：$time';
  }

  @override
  String get settingsCreateDebugTrip =>
      '除錯：建立 Higashi-Sumida 3 (東墨田三丁目)–Nakaibori (中居堀) 路線';

  @override
  String get settingsDebugTripDescription =>
      '去程：15分鐘後；返程：2小時後\nHigashi-Sumida 3 (東墨田三丁目) ⇔ Nakaibori (中居堀)';

  @override
  String get settingsCreatingDebugTrip => '正在建立除錯行程…';

  @override
  String get settingsDebugOutboundNotFound => '未找到去程路線';

  @override
  String get settingsDebugInboundNotFound => '未找到返程路線';

  @override
  String get settingsDeleteAllTrips => '危險：刪除所有行程資料';

  @override
  String get settingsDeleteAllTripsDescription => '清空 Firestore 中的 trips 集合';

  @override
  String get settingsDeleteAllTitle => '刪除所有資料';

  @override
  String get settingsDeleteAllConfirmation => '確定刪除所有行程資料嗎？\n此操作無法撤銷。';

  @override
  String get settingsDeleting => '正在刪除…';

  @override
  String get settingsAllTripsDeleted => '已刪除所有資料';

  @override
  String get settingsOpenAsLeader => '以領隊身份開啟最新行程';

  @override
  String get settingsOpenAsLeaderDescription => '顯示最近建立行程的管理頁面';

  @override
  String get settingsTripReports => '行程列表和活動報告';

  @override
  String get settingsTripReportsDescription => '檢視過往行程並建立報告';

  @override
  String get settingsOpenAsMember => '以成員身份開啟最新行程';

  @override
  String get settingsOpenAsMemberDescription => '顯示最近建立行程的參與者頁面';

  @override
  String get settingsNoTrip => '未找到行程。請先建立行程。';

  @override
  String get settingsMemberModeEnabled => '已切換到成員模式';

  @override
  String get settingsNoJoinableTrip => '沒有可加入的行程';

  @override
  String replanPrepareFailed(String error) {
    return '準備重新規劃路線失敗：$error';
  }

  @override
  String get groupTripStartChecking => '正在確認行程開始狀態…';

  @override
  String get groupReplanLeaderNotice => '只有群組領隊可以確認群組路線變更。';

  @override
  String get groupScheduleManualNotice => '調整時間只會移動後續計劃時間，不會更改路線。';

  @override
  String get groupReplanTitle => '重新規劃群組路線';

  @override
  String get groupReplanDescription => '可根據目前位置和行程狀態比較新路線。只有群組領隊可以確認變更。';

  @override
  String get groupScheduleUpdating => '正在更新計劃…';

  @override
  String groupScheduleShift(int minutes) {
    return '將後續計劃順延 $minutes 分鐘';
  }

  @override
  String groupSchedulePrepareFailed(String error) {
    return '準備調整計劃失敗：$error';
  }

  @override
  String groupScheduleShiftQuestion(int minutes) {
    return '要將後續計劃順延 $minutes 分鐘嗎？';
  }

  @override
  String get groupScheduleShiftScope => '將統一調整目前時間之後的計劃時間，不會更改路線本身。';

  @override
  String groupScheduleShiftAction(int minutes) {
    return '順延 $minutes 分鐘';
  }

  @override
  String get groupScheduleEstimateChanged => '確認期間預計到達時間發生了變化。請再次確認。';

  @override
  String get groupScheduleUserUnavailable => '無法取得執行計劃變更的使用者 ID';

  @override
  String groupScheduleShifted(int minutes) {
    return '已將後續計劃順延 $minutes 分鐘';
  }

  @override
  String groupScheduleShiftFailed(String error) {
    return '無法調整計劃：$error';
  }

  @override
  String get routeMapUnavailable => '無法在地圖上顯示路線';

  @override
  String get routeMapStart => '出發地';

  @override
  String get routeMapExpand => '放大地圖';

  @override
  String get routeMapEnd => '目的地';

  @override
  String get replanMapAnchor => '路線重新規劃地點';

  @override
  String get replanReviewAction => '重新規劃路線';

  @override
  String get replanSearching => '正在搜尋新路線…';

  @override
  String get replanSearchStateChanged => '搜尋期間行程狀態發生了變化。請再次點選“重新規劃路線”。';

  @override
  String get replanTripUnavailable => '無法取得目前行程';

  @override
  String replanAppliedFrom(String place) {
    return '已切換為從 $place 出發的新路線';
  }

  @override
  String replanSearchFailed(String error) {
    return '無法搜尋新路線：$error';
  }

  @override
  String get replanPreviewStateChanged => '比較路線期間行程狀態發生了變化。請更新到最新路線後重新選擇。';

  @override
  String get replanUserUnavailable => '無法取得執行路線變更的使用者 ID';

  @override
  String get groupReplanUnavailableHere => '無法從此頁面更改群組路線';

  @override
  String get groupReplanLeaderOnly => '只有群組領隊可以更改群組路線';

  @override
  String get groupGuideTitle => '行程指南';

  @override
  String get groupGuideButton => '指南';

  @override
  String get groupJoinCode => '加入碼';

  @override
  String get groupJoinCodeCopied => '已複製加入碼';

  @override
  String get groupBasicInfo => '基本資訊';

  @override
  String get groupLeader => '領隊';

  @override
  String get groupDate => '日期';

  @override
  String get groupParticipants => '參加者';

  @override
  String get groupGuideSchedule => '指南（行程）';

  @override
  String get groupEdit => '編輯行程';

  @override
  String groupLoadFailed(String error) {
    return '無法載入行程：$error';
  }

  @override
  String get groupNotFound => '未找到行程';

  @override
  String groupNotActive(String phase) {
    return '目前未在行程中：$phase';
  }

  @override
  String get groupLeaderTraveling => '領隊 · 行程中';

  @override
  String get groupManagement => '管理行程';

  @override
  String get groupTodaySchedule => '今日行程';

  @override
  String groupCompletedCount(int count) {
    return '已完成 $count 項';
  }

  @override
  String get groupScheduleAllCompleted => '已完成所有行程。';

  @override
  String get groupOpenManagement => '開啟行程管理';

  @override
  String get groupArrivedTitle => '已到達目的地';

  @override
  String get groupArrivedQuestion => '去程已完成嗎？\n選擇“是”將準備返程導航。';

  @override
  String get groupNo => '否';

  @override
  String get groupYes => '是';

  @override
  String get groupArrivalRecorded => '已記錄到達。祝您返程平安！';

  @override
  String groupUpdateFailed(String error) {
    return '更新失敗：$error';
  }

  @override
  String get groupEndTitle => '結束行程';

  @override
  String get groupEndQuestion => '確定結束此次行程嗎？\n成員的畫面也將顯示“已結束”。';

  @override
  String get groupEndAction => '結束';

  @override
  String get groupEnded => '行程已結束';

  @override
  String groupEndFailed(String error) {
    return '無法結束行程：$error';
  }

  @override
  String get groupUpdating => '正在更新…';

  @override
  String get groupArriveAndReturn => '已到達目的地（準備返程）';

  @override
  String get groupEndTrip => '結束行程';

  @override
  String get groupReplanExplanation =>
      '按目前時間重新搜尋前往目的地的路線。上車前以已儲存路線的起點為基準，途中則以已確認的車站或公車站為基準。';

  @override
  String get groupMemberReplanNotice => '只有領隊可以確認路線變更。如有需要，請聯絡領隊。';

  @override
  String get groupMemberScheduleNotice => '行程由領隊修改。如有需要，請聯絡領隊。';

  @override
  String get groupNotifyQuestion => '要向領隊傳送通知嗎？';

  @override
  String get groupNotified => '已通知領隊！';

  @override
  String get groupNotify => '傳送通知';

  @override
  String get groupMemberMode => '行程模式';

  @override
  String get groupMemberView => '檢視成員介面';

  @override
  String get groupMemberViewHint => '檢視目前向參與者顯示的行程指引';

  @override
  String get groupMemberPreview => '成員介面';

  @override
  String get groupBackToLeader => '返回領隊管理';

  @override
  String get groupExitMode => '退出行程模式';

  @override
  String get groupExitQuestion => '要返回普通模式嗎？';

  @override
  String get groupHelpNotice => '遇到困難時，請點選“幫助／聯絡”。訊息將通過語音朗讀。';

  @override
  String get groupHelp => '幫助';

  @override
  String get groupHelpContact => '幫助／聯絡';

  @override
  String get groupReturnNormal => '返回普通模式';

  @override
  String get groupScheduleEdit => '編輯行程';

  @override
  String get groupScheduleAdd => '新增行程';

  @override
  String get groupScheduleOnsite => '目的地安排';

  @override
  String get groupScheduleOnsiteEmpty => '還沒有目的地安排';

  @override
  String get groupScheduleRouteManaged => '交通部分會根據路線自動生成';

  @override
  String get groupScheduleTitleRequired => '請輸入標題';

  @override
  String groupScheduleOnsiteWindow(String start, String end) {
    return '可在 $start～$end 之間新增安排';
  }

  @override
  String groupScheduleOnsiteWindowError(String start, String end) {
    return '目的地安排必須在 $start～$end 之間';
  }

  @override
  String groupScheduleRouteSummary(String start, String end, int count) {
    return '$start → $end · $count 項';
  }

  @override
  String groupScheduleAdditionalRoute(int number) {
    return '移動 $number';
  }

  @override
  String groupTimeLabel(String time) {
    return '時間：$time';
  }

  @override
  String get groupOutbound => '去程';

  @override
  String get groupInbound => '返程';

  @override
  String get groupScheduleTitleField => '標題';

  @override
  String get groupScheduleDetailsField => '詳情（可選）';

  @override
  String get groupScheduleLegField => '行程方向';

  @override
  String get groupAdd => '新增';

  @override
  String get groupSchedule => '行程表';

  @override
  String get groupScheduleDeleteQuestion => '要刪除此行程嗎？';

  @override
  String groupScheduleDeleteDescription(String title) {
    return '將從行程表中刪除“$title”。';
  }

  @override
  String get groupTripList => '行程列表';

  @override
  String get groupTripListEmpty => '暫無行程記錄';

  @override
  String groupSoloSummary(String date) {
    return '$date - 個人行程';
  }

  @override
  String groupTripSummary(String date, int count) {
    return '$date - 團體行程 · $count 人參加';
  }

  @override
  String get groupNoScheduleInfo => '暫無行程資訊';

  @override
  String get groupStarted => '行程已開始';

  @override
  String groupStartFailed(String error) {
    return '無法開始行程：$error';
  }

  @override
  String get groupReplanQuestion => '要重新規劃路線嗎？';

  @override
  String groupLateStartDescription(int minutes) {
    return '行程比計劃晚了 $minutes 分鐘。\n\n電車和公車的時刻不會隨此延誤順延。如有需要，可按目前時間和路線起點重新搜尋路線。';
  }

  @override
  String get groupContinue => '按原計劃繼續';

  @override
  String get groupCancelTooltip => '取消行程';

  @override
  String groupTripTo(String destination) {
    return '前往$destination的行程';
  }

  @override
  String get groupCodeHint => '可隨時檢視和複製';

  @override
  String get groupCopy => '複製';

  @override
  String get groupChangeReturnTime => '修改返程時間';

  @override
  String get groupReturnDelayedHint => '行程延誤時請使用此功能';

  @override
  String get groupReturnUpdated => '已更新返程行程';

  @override
  String get groupGuideHint => '檢視團體詳情和加入碼';

  @override
  String get groupScheduleHint => '在同一畫面檢視和編輯行程';

  @override
  String get groupMap => '地圖';

  @override
  String get groupTransfersToDestination => '前往目的地的轉乘';

  @override
  String get groupMembers => '成員';

  @override
  String get groupRollCall => '點名用';

  @override
  String get groupNoParticipants => '暫無參加者';

  @override
  String get groupJoined => '已加入';

  @override
  String get groupStartAtMeeting => '到集合時間後即可開始';

  @override
  String get groupMeetingNotSet => '尚未設定集合安排';

  @override
  String get groupStartTrip => '開始行程';

  @override
  String get groupOutboundActive => '去程 · 行程中';

  @override
  String get groupInboundActive => '返程 · 行程中';

  @override
  String groupPhaseLabel(String phase) {
    return '狀態：$phase';
  }

  @override
  String get groupCancelQuestion => '要取消此次行程嗎？';

  @override
  String get groupCancelDescription => '此操作無法撤銷。\n取消後將結束行程，所有參加者的畫面都將顯示“已解散”。';

  @override
  String get groupCancelled => '行程已取消';

  @override
  String get groupReportMemoSaved => '備註已儲存';

  @override
  String groupReportSaveFailed(String error) {
    return '儲存失敗：$error';
  }

  @override
  String get groupReportTitle => '行程報告';

  @override
  String get groupReportSchedule => '日期和時間';

  @override
  String get groupReportAttendance => '參加者和出席情況';

  @override
  String get groupReportSos => 'SOS 情況';

  @override
  String get groupReportNotes => '處理備註';

  @override
  String groupReportDate(String date) {
    return '日期：$date';
  }

  @override
  String get groupReportStatus => '狀態：';

  @override
  String get groupReportActive => '進行中';

  @override
  String get groupReportStart => '開始';

  @override
  String get groupReportEnd => '結束（計劃）';

  @override
  String groupReportSosCount(int count) {
    return 'SOS 次數：$count';
  }

  @override
  String get groupReportDemoSos => 'SOS 通知記錄（示例資料）';

  @override
  String get groupReportDemoFall => '跌倒後輕微受傷';

  @override
  String get groupReportDemoLost => '與隊伍走散';

  @override
  String get groupReportDemoReunited => '已歸隊';

  @override
  String get groupReportNotesHint => '請輸入注意事項或處理內容';

  @override
  String get routeSearchErrorTitle => '暫時無法搜尋路線';

  @override
  String get routeSearchLimitMessage =>
      '符合條件的路線太多，未能完成搜尋。請調整出發地、目的地或出發日期與時間後重試。';

  @override
  String get routeSearchErrorMessage => '搜尋時發生問題。請檢查網路連線，或稍後再試。';

  @override
  String get routeSearchByTime => '以最短時間搜尋';

  @override
  String get adPrivacyOptions => '廣告隱私設定';

  @override
  String get rideVehiclePosition => '車輛目前位置（搭乘時僅供參考）';

  @override
  String get rideVehicleStopped => '目前停靠此站';

  @override
  String get rideVehicleMoving => '前往下一站';

  @override
  String get rideNextStop => '下一站';

  @override
  String get ridePositionNotConfirmed => '無法在站點清單中確認目前位置。請查看即時資訊。';

  @override
  String get toeiSubwayMapTitle => '都營地鐵路線圖';

  @override
  String get toeiSubwayMapDescription => '離線查看四條路線的車站順序';

  @override
  String get toeiSubwayMapAll => '全部路線';

  @override
  String get toeiSubwayMapFit => '符合螢幕大小';

  @override
  String get toeiSubwayMapSchematic => '依車站編號順序繪製的原創示意圖，不代表實際地理位置或搭乘時間。可雙指縮放。';

  @override
  String get toeiSubwayMapAttribution => '車站資料：東京都交通局（CC BY）。路線圖製作：都營GO。';

  @override
  String get walkGeometryLoading => '正在取得步行路徑…';

  @override
  String get walkGeometryUnavailable => '步行路徑未取得：不顯示連線';

  @override
  String get walkGeometrySchematic => '路線示意（步行路徑未取得）';

  @override
  String get walkGeometrySurfaceOnly => '僅供參考的地面步行線。站內與端點連接尚未確認。搜尋距離和時間維持不變。';
}
