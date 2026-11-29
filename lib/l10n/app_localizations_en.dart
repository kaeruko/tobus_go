// ignore: unused_import
import 'package:intl/intl.dart' as intl;

import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get routeGeometryApproximate =>
      'This route line is schematic. Part or all of it connects stop and endpoint locations.';

  @override
  String get appNameTokyo => 'Toei GO';

  @override
  String get appNameSendai => 'Sendai GO';

  @override
  String get bootstrapFailed => 'Couldn’t start the app';

  @override
  String get updateRequiredTitle => 'Update required';

  @override
  String get updateNow => 'Update now';

  @override
  String get updateStoreUnavailable =>
      'Open the App Store or Google Play and update to the latest version.';

  @override
  String currentVersionLabel(String version) {
    return 'Current version: $version';
  }

  @override
  String minimumVersionLabel(String version) {
    return 'Required version: $version or later';
  }

  @override
  String get retry => 'Try again';

  @override
  String get tabSearch => 'Search';

  @override
  String get tabDiscover => 'Explore';

  @override
  String get tabFavorites => 'Favorites';

  @override
  String get myRouteTitle => 'Favorites';

  @override
  String get savedRouteAddMemo => 'Add note';

  @override
  String get savedRouteEditMemo => 'Edit';

  @override
  String get savedRouteMemoTitle => 'Favorite note';

  @override
  String get savedRouteMemoPlaceholder =>
      'Something you want to remember about this route';

  @override
  String get savedRoutesEmpty => 'No saved routes';

  @override
  String get planSavedRoute => 'Plan a trip with this route';

  @override
  String get savedRouteMatchFound =>
      'The same saved transit itinerary is shown first.';

  @override
  String get savedRouteMatchNotFound =>
      'The same transit itinerary is not in these search results. Choose a different route.';

  @override
  String get addToMyRoute => 'Add to Favorites';

  @override
  String get removeFromMyRoute => 'Remove from Favorites';

  @override
  String get tabHistory => 'History';

  @override
  String get tabSettings => 'Settings';

  @override
  String get currentLocationFailed => 'Couldn’t get your current location';

  @override
  String get ok => 'OK';

  @override
  String get mapPickerTitle => 'Choose on map';

  @override
  String get mapSelectedPlace => 'Selected on map';

  @override
  String get done => 'Done';

  @override
  String get departureDateTime => 'Departure';

  @override
  String get departureSearch => 'From';

  @override
  String get arrivalSearch => 'To';

  @override
  String get search => 'Search';

  @override
  String errorWithMessage(String message) {
    return 'Error: $message';
  }

  @override
  String get routeNotFound => 'No route found';

  @override
  String get selectDepartureAndArrival => 'Select departure and destination';

  @override
  String get transportSubwayAndBus => 'Toei subway & bus';

  @override
  String get transportBusOnly => 'Toei bus only';

  @override
  String get transportSelectionLabel => 'Select transport services';

  @override
  String get tokyoTransportScopeDescription =>
      'On the search screen, select the transport services you can use free of charge. The app does not determine or guarantee your eligibility.';

  @override
  String get transportToeiBus => 'Toei Bus';

  @override
  String get transportToeiSubway => 'Toei Subway';

  @override
  String get transportTokyoMetro => 'Tokyo Metro';

  @override
  String get transportSelectionRequired =>
      'Select at least one transport service.';

  @override
  String get includeEstimatedTransferRoutes =>
      'Also show routes with estimated transfers';

  @override
  String get estimatedTransferRouteLabel => 'Route with estimated transfers';

  @override
  String get estimatedTransferRouteDescription =>
      'This route includes an unverified transfer. The station connection is officially listed, but the walking route, distance, transfer time and opening hours have not been verified. The app assumes 15 minutes for the transfer. Please check official station guidance before travelling.';

  @override
  String get tokyoMetroDataAttribution =>
      'Tokyo Metro data is provided by the Association for Open Data of Public Transportation. Accuracy and completeness are not guaranteed.';

  @override
  String tokyoMetroDataVersion(
    String version,
    String start,
    String end,
    String obtained,
  ) {
    return 'Tokyo Metro GTFS $version (valid $start–$end; obtained $obtained), provided by the Association for Open Data of Public Transportation. Accuracy and completeness are not guaranteed.';
  }

  @override
  String get preferFewTransfers => 'Fewer transfers';

  @override
  String get preferShortTime => 'Shortest time';

  @override
  String get nearestStop => 'nearest stop';

  @override
  String walkAboutMinutes(int minutes) {
    return 'about $minutes min walk';
  }

  @override
  String walkAboutDistance(String distance) {
    return 'about $distance walk';
  }

  @override
  String get walkWithinRange => 'within walking distance';

  @override
  String walkLimitNotice(int meters) {
    return ' (searched within a $meters m walking limit)';
  }

  @override
  String get fallbackTitle => 'No Toei-only route reaches the destination';

  @override
  String fallbackBody(String destination, String stop, String walkText) {
    return 'Toei services alone can’t get close to $destination. The nearest stop is “$stop”, then $walkText.';
  }

  @override
  String fallbackQuestion(String limitText) {
    return 'Use this route anyway?$limitText';
  }

  @override
  String get activeSoloTrip => 'Trip in progress';

  @override
  String get activeGroupTrip => 'Group trip in progress';

  @override
  String get statusPlanning => 'Planning';

  @override
  String get statusTraveling => 'Traveling';

  @override
  String participantsActive(int count) {
    return 'Participants: $count';
  }

  @override
  String get pleaseWait => 'Please wait';

  @override
  String get placeSearchPlaceholder => 'Search by place name or address';

  @override
  String placeSuggestionsFailed(String error) {
    return 'Couldn’t load place suggestions: $error';
  }

  @override
  String get placeMissingId => 'The selected place is missing a place_id';

  @override
  String placeCoordinatesFailed(String error) {
    return 'Couldn’t get coordinates for this place: $error';
  }

  @override
  String get unnamedPlace => 'Place';

  @override
  String get originFallback => 'Origin';

  @override
  String get destinationFallback => 'Destination';

  @override
  String destinationWalkSuffix(int minutes) {
    return ' (about $minutes min walk to destination)';
  }

  @override
  String get fareUnavailable => 'Fare unavailable';

  @override
  String get fareUnknown => 'Fare unknown';

  @override
  String fareReimbursement(int yen) {
    return 'Pay ¥$yen first';
  }

  @override
  String get fareFreePass => 'Pay ¥0 (pass)';

  @override
  String farePay(int yen) {
    return 'Pay ¥$yen';
  }

  @override
  String totalTimeChip(int minutes) {
    return '$minutes min';
  }

  @override
  String transfersChip(int count) {
    return 'Transfers: $count';
  }

  @override
  String ridesChip(int count) {
    return 'Ride segments: $count';
  }

  @override
  String walkChip(int meters) {
    return 'Walk: $meters m';
  }

  @override
  String approxMinutes(int minutes) {
    return ' (about $minutes min)';
  }

  @override
  String stopsCount(int count) {
    return ' $count stops';
  }

  @override
  String walkSegment(String distance, String duration) {
    return 'Walk $distance$duration';
  }

  @override
  String routeFutureSuggestion(String date) {
    return 'Service has ended or is not running at the selected time.\\nShowing a route for $date.';
  }

  @override
  String get endpointDeparture => 'From';

  @override
  String get endpointDestination => 'To';

  @override
  String get fallbackPartialTitle => 'Showing the closest available route';

  @override
  String fallbackPartialBody(String destination, String stop, String walkText) {
    return 'This route cannot reach $destination directly. The nearest stop is “$stop”, then $walkText.';
  }

  @override
  String get summaryDuration => 'Duration';

  @override
  String get summaryTransfers => 'Transfers';

  @override
  String get summaryRideSegments => 'Ride segments';

  @override
  String get summaryWalk => 'Walk';

  @override
  String minutesValue(int minutes) {
    return '$minutes min';
  }

  @override
  String normalFareLine(int yen) {
    return 'Regular fare ¥$yen';
  }

  @override
  String payNowFareLine(int yen) {
    return 'Pay now ¥$yen';
  }

  @override
  String effectiveFareLine(int yen) {
    return 'Effective fare after reimbursement ¥$yen';
  }

  @override
  String approximateMinutes(int minutes) {
    return 'About $minutes min';
  }

  @override
  String stopCount(int count) {
    return '$count stops';
  }

  @override
  String get walkTitle => 'Walk';

  @override
  String get deleteBookmarkTitle => 'Remove from Favorites';

  @override
  String get deleteBookmarkMessage => 'Remove this route from Favorites?';

  @override
  String get cancel => 'Cancel';

  @override
  String get delete => 'Remove';

  @override
  String get savedTitle => 'Saved';

  @override
  String get savedToMyRoute => 'Added to Favorites.';

  @override
  String get notSelected => 'Not selected';

  @override
  String get chooseDifferentRoute => 'Choose a different route';

  @override
  String get startRoute => 'Start this route';

  @override
  String get expiredRouteTitle => 'Departure time has passed';

  @override
  String get expiredRouteMessage =>
      'The planned departure time for this route has passed. Search again using the current time.';

  @override
  String get expiredRouteResearch => 'Search again now';

  @override
  String get preparingTrip => 'Preparing trip…';

  @override
  String get close => 'Close';

  @override
  String get tripStartFailed => 'Couldn’t start the trip';

  @override
  String get activeTripExists => 'A trip is already in progress';

  @override
  String activeTripMessage(String title) {
    return '$title\\nFinish or cancel it before starting a new trip.';
  }

  @override
  String get openActiveTrip => 'Open current trip';

  @override
  String get researching => 'Searching again...';

  @override
  String get routeAtTimeNotFound => 'No route was found for the selected time.';

  @override
  String researchFailed(String error) {
    return 'Couldn’t search again: $error';
  }

  @override
  String get runSearch => 'Search';

  @override
  String get confirm => 'Done';

  @override
  String get activeGroupExists => 'A group trip is already in progress';

  @override
  String get viewGroupDetails => 'View group trip';

  @override
  String overlappingTrip(String title) {
    return 'Another trip overlaps this time\\n($title)';
  }

  @override
  String get cannotCreate => 'Cannot create';

  @override
  String get createGroup => 'Create group trip';

  @override
  String get searchReturnTrip => 'Search return trip';

  @override
  String get returnDepartureTime => 'Return departure time';

  @override
  String get departureTime => 'Departure time';

  @override
  String get searchWithConditions => 'Search with these conditions';

  @override
  String outboundSummary(int minutes, int transfers) {
    return 'Duration $minutes min · $transfers transfers';
  }

  @override
  String get chooseReturnRouteTitle => 'Choose a return route';

  @override
  String get chooseReturnRouteMessage =>
      'Choose both outbound and return routes before creating a group trip.';

  @override
  String get createRoundTripTitle => 'Create a group trip with this round trip';

  @override
  String roundTripSummary(String outbound, String inbound) {
    return 'Outbound: $outbound\\nReturn: $inbound';
  }

  @override
  String get create => 'Create';

  @override
  String createFailed(String error) {
    return 'Couldn’t create the trip: $error';
  }

  @override
  String get errorTitle => 'Error';

  @override
  String get settlementDiscount => 'Discount';

  @override
  String get settlementFreePass => 'Free pass';

  @override
  String get settlementReimbursement => 'Reimbursed later';

  @override
  String get dayWeekday => 'Weekday';

  @override
  String get daySaturday => 'Saturday';

  @override
  String get dayHoliday => 'Holiday';

  @override
  String timetableAtStop(String stop) {
    return 'Timetable from $stop';
  }

  @override
  String nextThreeBuses(String dayType) {
    return 'Next 3 buses ($dayType)';
  }

  @override
  String get fullTimetable => 'Full timetable';

  @override
  String timetableHour(int hour) {
    return '$hour:00';
  }

  @override
  String get timetableNoDepartures => 'No upcoming departures.';

  @override
  String nextBus(String dayType) {
    return 'Next bus ($dayType)';
  }

  @override
  String get boarding => 'Board';

  @override
  String get alighting => 'Get off';

  @override
  String get segmentGuideTitle => 'Route guide';

  @override
  String segmentRideSummary(int minutes, int count) {
    return 'Ride $minutes min / $count stops';
  }

  @override
  String segmentDepartureAt(String time) {
    return 'Depart $time';
  }

  @override
  String segmentArrivalAt(String time) {
    return 'Arrive $time';
  }

  @override
  String get googleMapsOpenFailed => 'Couldn’t open Google Maps';

  @override
  String get openInGoogleMaps => 'Open in Google Maps';

  @override
  String get refreshVehiclePosition => 'Refresh bus position';

  @override
  String get endTrip => 'End trip';

  @override
  String get noTrackableBus => 'This route has no bus trip that can be tracked';

  @override
  String vehiclePositionUnsupported(String appName) {
    return 'Live bus position isn’t supported in $appName';
  }

  @override
  String get realtimeNotLoaded => 'Live position hasn’t been loaded yet';

  @override
  String get busCurrentPosition => 'Live bus position';

  @override
  String vehicleLabel(String vehicleId) {
    return 'Vehicle $vehicleId';
  }

  @override
  String latLonLabel(String lat, String lon) {
    return 'Lat $lat / Lon $lon';
  }

  @override
  String fetchedAt(String time) {
    return 'Updated $time';
  }

  @override
  String get refreshEvery30Seconds => 'Updates every 30 seconds';

  @override
  String get realtimeNotAvailable =>
      'Live position for this bus isn’t available yet';

  @override
  String realtimeFetchError(String error) {
    return 'Couldn’t get live position: $error';
  }

  @override
  String get headingToFirstStop => 'Heading to the first stop';

  @override
  String headingToNamedFirstStop(String stopName) {
    return 'Heading to $stopName (first stop)';
  }

  @override
  String stoppedAt(String stopName) {
    return 'Stopped at $stopName';
  }

  @override
  String headingToStop(String stopName) {
    return 'Heading to $stopName';
  }

  @override
  String get tripTitle => 'Trip';

  @override
  String tripLoadFailed(String error) {
    return 'Couldn’t load the trip: $error';
  }

  @override
  String get tripNotFound => 'Trip not found';

  @override
  String navigationLoadFailed(String error) {
    return 'Couldn’t show navigation: $error';
  }

  @override
  String get currentRoute => 'Current route';

  @override
  String stepCounter(int completed, int total) {
    return '$completed / $total steps';
  }

  @override
  String get viewFullRoute => 'View full route';

  @override
  String get historyTitle => 'History';

  @override
  String get historyDeleteTitle => 'Remove this trip from history?';

  @override
  String get historyDeleteMessage =>
      'This removes it from your history list. The shared trip itself will not be deleted.';

  @override
  String historyDeleteFailed(String error) {
    return 'Couldn’t remove this history item: $error';
  }

  @override
  String get historyEmpty => 'No trips yet';

  @override
  String historyLoadFailed(String error) {
    return 'Couldn’t load history: $error';
  }

  @override
  String historyTransfers(int count) {
    return 'Transfers: $count';
  }

  @override
  String historyWalkMinutes(int minutes) {
    return 'Walk $minutes min';
  }

  @override
  String historyParticipants(int count) {
    return '$count participants';
  }

  @override
  String get soloTripDetailTitle => 'Trip details';

  @override
  String get soloTripRouteAndSchedule => 'Route & schedule';

  @override
  String get travelPhasePlanning => 'Planning';

  @override
  String get travelPhaseActive => 'In progress';

  @override
  String get travelPhaseCompleted => 'Completed';

  @override
  String get travelPhaseCancelled => 'Cancelled';

  @override
  String get endingTrip => 'Ending trip…';

  @override
  String get cancelTrip => 'Cancel trip';

  @override
  String arrivalSaveFailed(String error) {
    return 'Couldn’t save arrival: $error';
  }

  @override
  String get cancelTripQuestion => 'Cancel this trip?';

  @override
  String get cancelTripHistoryNotice =>
      'This trip will remain in your history as cancelled.';

  @override
  String get back => 'Back';

  @override
  String get cancelAction => 'Cancel trip';

  @override
  String cancelTripFailed(String error) {
    return 'Couldn’t cancel the trip: $error';
  }

  @override
  String get arrived => 'You’ve arrived';

  @override
  String nextStop(String stopName) {
    return 'Next: $stopName';
  }

  @override
  String remainingBusStops(int count) {
    return '$count stops remaining';
  }

  @override
  String remainingRailStops(int count) {
    return '$count stations remaining';
  }

  @override
  String get categoryMeeting => 'Meet';

  @override
  String get categoryDeparture => 'Departure';

  @override
  String get categoryRide => 'Ride';

  @override
  String get categoryWalk => 'Walk';

  @override
  String get categoryArrival => 'Arrival';

  @override
  String get categoryGoal => 'Goal';

  @override
  String get categoryEvent => 'Plan';

  @override
  String realtimeScheduleFallback(String error) {
    return 'Realtime check for the next ride failed, so the scheduled time is being used: $error';
  }

  @override
  String get replanHelper =>
      'Your plan hasn’t changed yet. Review the new route before choosing it.';

  @override
  String get navIdleStatus => 'Waiting';

  @override
  String get navBusRideStatus => '🚌 Riding';

  @override
  String get navRailRideStatus => '🚇 Riding';

  @override
  String navRideArrivalSummary(
    String arrivalTime,
    String rideTitle,
    String destination,
  ) {
    return '$arrivalTime $rideTitle · Arrive at $destination';
  }

  @override
  String get navPreDepartureMain => 'Before departure';

  @override
  String navPlannedDepartureSub(String time) {
    return 'Departs at $time';
  }

  @override
  String get navPreStartStatus => 'Not started';

  @override
  String navMeetingCountdownMain(int minutes) {
    return '$minutes min to go';
  }

  @override
  String navMeetingScheduledSub(String time, String label) {
    return '$time $label';
  }

  @override
  String get navMeetingActionMain => 'Check that everyone is here';

  @override
  String navMeetingNextSub(String time, String label) {
    return 'Next\n$time $label';
  }

  @override
  String navStartsInSub(int hours, int minutes) {
    return 'Starts in ${hours}h ${minutes}m';
  }

  @override
  String get navMovingStatus => 'Moving';

  @override
  String get navMeetingDefaultSub => 'Head to the meeting point';

  @override
  String get navMeetingStatus => 'Meeting';

  @override
  String get navArrivedDefaultSub => 'You’ve arrived';

  @override
  String get navArrivedStatus => 'Arrived';

  @override
  String navGoalArrivedMain(String destination) {
    return '$destination';
  }

  @override
  String get navWaitingDefaultSub => 'Wait until the scheduled time';

  @override
  String get navWaitingStatus => 'Waiting';

  @override
  String navWalkHeadingMain(String destination) {
    return 'Head to $destination';
  }

  @override
  String navWalkDistanceSub(double meters) {
    return 'Walk $meters m';
  }

  @override
  String navPositionCheckingMain(String rideTitle) {
    return '$rideTitle 📍';
  }

  @override
  String get navBusWaitingMain => 'Waiting';

  @override
  String get navPositionCheckingSub => '📍';

  @override
  String navBusPositionCheckingAtStopSub(String stopName) {
    return '$stopName 📍';
  }

  @override
  String get navWaitingToBoardStatus => 'Waiting to board';

  @override
  String get navSearchingStatus => 'Searching…';

  @override
  String navApproachingBusMain(String rideTitle, int count) {
    return '$rideTitle · $count stops away';
  }

  @override
  String navApproachingBusDistance(int count) {
    return '$count stops away';
  }

  @override
  String navApproachingRailMain(String rideTitle, int count) {
    return '$rideTitle · $count stations away';
  }

  @override
  String navApproachingRailDistance(int count) {
    return '$count stations away';
  }

  @override
  String navNowAtSub(String placeName) {
    return 'Board at: $placeName';
  }

  @override
  String get navArrivedMain => 'Arrived';

  @override
  String get navGetOffNextMain => 'Get off at the next stop';

  @override
  String navStaleBusNotice(String movementText, int ageMinutes) {
    return 'Looking for the bus\n$movementText ($ageMinutes min ago)';
  }

  @override
  String navStopId(String stopId) {
    return 'Stop ID $stopId';
  }

  @override
  String get navUnknownStop => 'Unknown stop';

  @override
  String navMovingToward(String place) {
    return 'Heading toward $place';
  }

  @override
  String navStaleRailNotice(String place, int ageMinutes) {
    return 'Checking train position\n$place ($ageMinutes min ago)';
  }

  @override
  String get navUnknownStation => 'Unknown station';

  @override
  String get navTripEndedMain => 'Finished';

  @override
  String get navTripEndedSub => 'Thanks for traveling with us';

  @override
  String get navTripEndedStatus => 'Trip finished';

  @override
  String get navTripCancelledMain => 'Cancelled';

  @override
  String get navTripCancelledSub => 'The group trip has ended';

  @override
  String get navTripCancelledStatus => 'Cancelled';

  @override
  String navDepartureCountdownMain(String leaveTime, int minutes) {
    return 'Depart $leaveTime · $minutes min to go';
  }

  @override
  String get navDepartureLabel => 'Depart';

  @override
  String navDepartureRemaining(int minutes) {
    return '$minutes min to go';
  }

  @override
  String navWalkBoardingCountdown(int minutes) {
    return '$minutes min until boarding';
  }

  @override
  String navBoardingSub(String rideTime, String routeTitle) {
    return '$rideTime $routeTitle · Board';
  }

  @override
  String navBoardingPlannedSub(String rideTime, String routeTitle) {
    return '$rideTime $routeTitle · Planned boarding';
  }

  @override
  String navWalkToRideCountdownMain(
    String rideTime,
    String destination,
    int minutes,
  ) {
    return 'Head to $destination for $rideTime · $minutes min to go';
  }

  @override
  String get navRealtimeUnavailableNotice => '📍';

  @override
  String get navRealtimeRefreshingSemantics => 'Refreshing real-time location';

  @override
  String get scheduleNow => 'Now';

  @override
  String get scheduleNext => 'Next';

  @override
  String get scheduleLater => 'Later';

  @override
  String get waitTitle => 'Wait';

  @override
  String waitAt(String place) {
    return 'Wait at $place';
  }

  @override
  String navRideDirection(String destination) {
    return 'for $destination';
  }

  @override
  String navArrivalPlannedDestination(String destination) {
    return 'Arrive at $destination';
  }

  @override
  String navCompactRideArrival(String arrivalTime, String destination) {
    return '$arrivalTime · Arrive at $destination';
  }

  @override
  String navRideCurrentPlaceMain(String rideTitle, String placeName) {
    return '$rideTitle · $placeName';
  }

  @override
  String replanTitle(String place) {
    return 'Review route from $place';
  }

  @override
  String replanCompareFrom(String time) {
    return 'Compare routes available from $time';
  }

  @override
  String get replanRefreshing =>
      'Your trip status changed. Searching again with the latest estimated arrival…';

  @override
  String get replanBlocked =>
      'The current replanning point isn’t available yet. You can’t confirm a route change until the current position is known.';

  @override
  String get replanCurrentPlan => 'Current plan';

  @override
  String replanArrivalPlanned(String time) {
    return 'Arrive around $time';
  }

  @override
  String get replanNewRouteCandidates => 'New route options';

  @override
  String replanCandidate(int index, String time) {
    return 'Option $index · arrive $time';
  }

  @override
  String get replanNewRoute => 'New route';

  @override
  String get replanCompareOnly =>
      'This is only a comparison. Closing this screen won’t change your plan.';

  @override
  String get replanKeepOriginal => 'Keep current route';

  @override
  String get replanApply => 'Use this route';

  @override
  String get replanUpdatedNotice =>
      'Your trip status changed, so the route options were updated. Please review them.';

  @override
  String replanApplyFailed(String error) {
    return 'Couldn’t change the route: $error';
  }

  @override
  String replanRefreshFailed(String error) {
    return 'Couldn’t update routes for the latest trip status: $error';
  }

  @override
  String get replanRefreshAgain => 'Try again';

  @override
  String replanTransfers(int count) {
    return 'Transfers: $count';
  }

  @override
  String get replanNoRoute => 'No new route is available from this time.';

  @override
  String get replanUnknownTime => 'Time unavailable';

  @override
  String get replanWalkOnly => 'Walk only';

  @override
  String get fareSettingsTitle => 'Settings';

  @override
  String get fareSettingsHeading => 'Fares & passes';

  @override
  String get fareSettingsDescription =>
      'Choose the fare program or pass you use. The app does not determine eligibility from your address, disability status, age, or other personal information.';

  @override
  String fareSettingsError(String error) {
    return 'Settings error: $error';
  }

  @override
  String get fareOpenOtherSettings => 'Open other settings';

  @override
  String get fareOfficialInfo => 'View official information';

  @override
  String get settlementNormal => 'Regular fare';

  @override
  String get settlementReimbursementLong => 'Pay first, reimbursed later';

  @override
  String get farePolicyNormal => 'Regular fare';

  @override
  String get farePolicyTokyoMentalDisabilityPass =>
      'Toei Transportation Pass for People with Mental Disabilities';

  @override
  String get exploreTitle => 'Find places with no transfers';

  @override
  String get exploreDescription =>
      'Find Toei subway stations and bus stops you can reach from your current location without transfers.';

  @override
  String get exploreNearbyButton => 'Explore nearby';

  @override
  String get exploreStartPrompt => 'Tap the button to start searching.';

  @override
  String get exploreNoNearbyStops => 'No nearby bus stops were found.';

  @override
  String get exploreSearching => 'Searching...';

  @override
  String get exploreContentLoading => 'Loading Explore information...';

  @override
  String exploreSearchFailed(String error) {
    return 'Search failed: $error';
  }

  @override
  String exploreContentLoadFailed(String error) {
    return 'Couldn’t load Explore information: $error';
  }

  @override
  String exploreNearestStop(String name) {
    return 'Nearest: $name';
  }

  @override
  String exploreDistanceFromCurrent(int meters) {
    return 'About $meters m from your current location';
  }

  @override
  String exploreReachableCount(int count) {
    return 'You can reach $count stations and bus stops with no transfers';
  }

  @override
  String exploreRouteLabel(String route) {
    return 'Route: $route';
  }

  @override
  String get languageSettingsTitle => 'Language';

  @override
  String get languageSystem => 'System default';

  @override
  String languageSaveFailed(String error) {
    return 'Could not save language: $error';
  }

  @override
  String scheduleWalkTo(String destination, String duration) {
    return 'Walk to $destination$duration';
  }

  @override
  String scheduleBoardAt(String place) {
    return 'Board at $place';
  }

  @override
  String scheduleArriveAt(String place) {
    return 'Arrive at $place';
  }

  @override
  String get currentLocationLabel => 'Current location';

  @override
  String get currentLocationSetLabel => 'Current location (set)';

  @override
  String get mapLongPress => 'Touch and hold to choose a location';

  @override
  String get mapConfirm => 'Use this location';

  @override
  String experienceAround(String name) {
    return 'Around $name';
  }

  @override
  String get experienceLoadFailed => 'Could not load nearby information';

  @override
  String get experienceEmpty => 'No recommended places were found';

  @override
  String experienceCentralStop(String name) {
    return 'Central stop: $name';
  }

  @override
  String experienceSpotCount(int count) {
    return 'Includes $count places';
  }

  @override
  String get experienceGoHere => 'Go here';

  @override
  String get experienceFindNearbyReviews =>
      'Find nearby reviews on Google Maps';

  @override
  String get experienceNearbyReviewsHint =>
      'Select a place on the map to read its reviews.';

  @override
  String get experienceMemo => 'Explore notes';

  @override
  String get experienceSurroundings => 'Around the area';

  @override
  String get experienceTagWater => 'Riverside';

  @override
  String get experienceTagPark => 'Park';

  @override
  String get experienceTagShopping => 'Shopping street';

  @override
  String get experienceTagHistory => 'History';

  @override
  String get experienceWaterPark => 'An area for a leisurely riverside walk';

  @override
  String get experienceShopping =>
      'Enjoy a stroll through a traditional shopping street';

  @override
  String get experienceHistory =>
      'A quiet old-town area dotted with temples and shrines';

  @override
  String get experiencePark => 'A nearby area for a relaxing break';

  @override
  String get experienceResidential =>
      'Experience a quiet residential neighborhood';

  @override
  String get settingsUserInfo => 'User information';

  @override
  String get settingsUserName => 'User name';

  @override
  String get settingsChangeUserName => 'Change user name';

  @override
  String get settingsNewName => 'New name';

  @override
  String get settingsSave => 'Save';

  @override
  String get settingsGuest => 'Guest';

  @override
  String get settingsJoinTrip => 'Join a trip';

  @override
  String get settingsJoinTripDescription => 'Enter a join code';

  @override
  String get settingsJoinCodeTitle => 'Enter join code';

  @override
  String get settingsJoinCodeHint => '6-digit join code';

  @override
  String get settingsJoinCodeInvalid => 'Enter a 6-digit number';

  @override
  String get settingsJoin => 'Join';

  @override
  String get settingsUserId => 'User ID';

  @override
  String get settingsLoading => 'Loading…';

  @override
  String get settingsIdCopied => 'ID copied';

  @override
  String get settingsEnableStaff => 'Enable staff and administrator features';

  @override
  String get settingsStaffDescription =>
      'Show reports and advanced management features';

  @override
  String get settingsManualLocation => 'Set location manually';

  @override
  String get settingsSearchLocation => 'Search for a location';

  @override
  String settingsCurrentCoordinates(String latitude, String longitude) {
    return 'Current setting: $latitude, $longitude';
  }

  @override
  String get settingsUsingGps => 'Current setting: using GPS';

  @override
  String get settingsResetGps => 'Clear and use GPS';

  @override
  String get settingsAdminMenu => 'Debug and administrator menu';

  @override
  String get settingsTimeOffset => 'Set time offset';

  @override
  String get settingsTimeOffsetDescription =>
      'Shift the current time by the specified amount for debugging.';

  @override
  String get settingsHours => 'Hours';

  @override
  String get settingsMinutes => 'Minutes';

  @override
  String get settingsReset => 'Reset';

  @override
  String get settingsApply => 'Apply';

  @override
  String settingsNoTimeOffset(String time) {
    return 'No offset (current time: $time)';
  }

  @override
  String settingsTimeOffsetSummary(String hours, String minutes, String time) {
    return 'Offset: ${hours}h ${minutes}m\nSimulated time: $time';
  }

  @override
  String get settingsCreateDebugTrip =>
      'Debug: create Higashi-Sumida 3 (東墨田三丁目)–Nakaibori (中居堀) route';

  @override
  String get settingsDebugTripDescription =>
      'Outbound: in 15 min; return: in 2 hours\nHigashi-Sumida 3 (東墨田三丁目) ⇔ Nakaibori (中居堀)';

  @override
  String get settingsCreatingDebugTrip => 'Creating a debug trip…';

  @override
  String get settingsDebugOutboundNotFound => 'No outbound route found';

  @override
  String get settingsDebugInboundNotFound => 'No return route found';

  @override
  String get settingsDeleteAllTrips => 'Danger: delete all trip data';

  @override
  String get settingsDeleteAllTripsDescription =>
      'Empty the trips collection in Firestore';

  @override
  String get settingsDeleteAllTitle => 'Delete all data';

  @override
  String get settingsDeleteAllConfirmation =>
      'Delete all trip data?\nThis cannot be undone.';

  @override
  String get settingsDeleting => 'Deleting…';

  @override
  String get settingsAllTripsDeleted => 'All data deleted';

  @override
  String get settingsOpenAsLeader => 'Open latest trip as leader';

  @override
  String get settingsOpenAsLeaderDescription =>
      'Show management for the most recently created trip';

  @override
  String get settingsTripReports => 'Trips and reports';

  @override
  String get settingsTripReportsDescription =>
      'Review past trips and create reports';

  @override
  String get settingsOpenAsMember => 'Open latest trip as member';

  @override
  String get settingsOpenAsMemberDescription =>
      'Show the participant view for the most recently created trip';

  @override
  String get settingsNoTrip => 'No trip found. Create a trip first.';

  @override
  String get settingsMemberModeEnabled => 'Switched to member mode';

  @override
  String get settingsNoJoinableTrip => 'No trip available to join';

  @override
  String replanPrepareFailed(String error) {
    return 'Couldn’t prepare route review: $error';
  }

  @override
  String get groupTripStartChecking => 'Checking trip start status…';

  @override
  String get groupReplanLeaderNotice =>
      'Only the group leader can confirm a group route change.';

  @override
  String get groupScheduleManualNotice =>
      'Changing the schedule shifts later planned times without changing the route.';

  @override
  String get groupReplanTitle => 'Review the group route';

  @override
  String get groupReplanDescription =>
      'Compare new routes from the current location and trip status. Only the group leader can confirm a change.';

  @override
  String get groupScheduleUpdating => 'Updating schedule…';

  @override
  String groupScheduleShift(int minutes) {
    return 'Shift later plans by $minutes min';
  }

  @override
  String groupSchedulePrepareFailed(String error) {
    return 'Couldn’t prepare the schedule change: $error';
  }

  @override
  String groupScheduleShiftQuestion(int minutes) {
    return 'Shift later plans by $minutes min?';
  }

  @override
  String get groupScheduleShiftScope =>
      'This shifts planned times after now together. It does not change the route.';

  @override
  String groupScheduleShiftAction(int minutes) {
    return 'Shift by $minutes min';
  }

  @override
  String get groupScheduleEstimateChanged =>
      'The estimated arrival changed while you were confirming. Please review again.';

  @override
  String get groupScheduleUserUnavailable =>
      'Couldn’t identify the user making the schedule change.';

  @override
  String groupScheduleShifted(int minutes) {
    return 'Shifted later plans by $minutes min.';
  }

  @override
  String groupScheduleShiftFailed(String error) {
    return 'Couldn’t change the schedule: $error';
  }

  @override
  String get routeMapUnavailable => 'Route map unavailable';

  @override
  String get routeMapStart => 'Start';

  @override
  String get routeMapExpand => 'Expand map';

  @override
  String get routeMapEnd => 'Destination';

  @override
  String get replanMapAnchor => 'Route review point';

  @override
  String get replanReviewAction => 'Review route';

  @override
  String get replanSearching => 'Searching for a new route…';

  @override
  String get replanSearchStateChanged =>
      'Your trip status changed while searching. Tap “Review route” again.';

  @override
  String get replanTripUnavailable => 'Couldn’t get the current trip.';

  @override
  String replanAppliedFrom(String place) {
    return 'Changed to the new route from $place.';
  }

  @override
  String replanSearchFailed(String error) {
    return 'Couldn’t search for a new route: $error';
  }

  @override
  String get replanPreviewStateChanged =>
      'Your trip status changed while comparing routes. Update to the latest route options and choose again.';

  @override
  String get replanUserUnavailable =>
      'Couldn’t identify the user making the route change.';

  @override
  String get groupReplanUnavailableHere =>
      'Group routes can’t be changed from this screen.';

  @override
  String get groupReplanLeaderOnly =>
      'Only the group leader can change the group route.';

  @override
  String get groupGuideTitle => 'Trip guide';

  @override
  String get groupGuideButton => 'Guide';

  @override
  String get groupJoinCode => 'Join code';

  @override
  String get groupJoinCodeCopied => 'Join code copied';

  @override
  String get groupBasicInfo => 'Basic information';

  @override
  String get groupLeader => 'Leader';

  @override
  String get groupDate => 'Date';

  @override
  String get groupParticipants => 'Participants';

  @override
  String get groupGuideSchedule => 'Guide (schedule)';

  @override
  String get groupEdit => 'Edit trip';

  @override
  String groupLoadFailed(String error) {
    return 'Could not load the trip: $error';
  }

  @override
  String get groupNotFound => 'Trip not found';

  @override
  String groupNotActive(String phase) {
    return 'The trip is not active: $phase';
  }

  @override
  String get groupLeaderTraveling => 'Leader · on the move';

  @override
  String get groupManagement => 'Manage trip';

  @override
  String get groupTodaySchedule => 'Today\'s schedule';

  @override
  String groupCompletedCount(int count) {
    return '$count completed';
  }

  @override
  String get groupScheduleAllCompleted => 'All scheduled items are complete.';

  @override
  String get groupOpenManagement => 'Open trip management';

  @override
  String get groupArrivedTitle => 'Arrived at destination';

  @override
  String get groupArrivedQuestion =>
      'Have you completed the outbound journey?\nSelect Yes to prepare navigation for the return journey.';

  @override
  String get groupNo => 'No';

  @override
  String get groupYes => 'Yes';

  @override
  String get groupArrivalRecorded =>
      'Arrival recorded. Have a safe journey back!';

  @override
  String groupUpdateFailed(String error) {
    return 'Could not update: $error';
  }

  @override
  String get groupEndTitle => 'End trip';

  @override
  String get groupEndQuestion =>
      'End this trip?\nMembers will also see that the trip has ended.';

  @override
  String get groupEndAction => 'End';

  @override
  String get groupEnded => 'Trip ended';

  @override
  String groupEndFailed(String error) {
    return 'Could not end the trip: $error';
  }

  @override
  String get groupUpdating => 'Updating…';

  @override
  String get groupArriveAndReturn => 'Arrived (prepare to return)';

  @override
  String get groupEndTrip => 'End trip';

  @override
  String get groupReplanExplanation =>
      'Search again for a route to the destination using the current time. Before boarding, the search starts from the saved route origin; while traveling, it starts from a confirmed station or stop.';

  @override
  String get groupMemberReplanNotice =>
      'Only the leader can confirm route changes. Ask your leader if needed.';

  @override
  String get groupMemberScheduleNotice =>
      'The leader manages schedule changes. Ask your leader if needed.';

  @override
  String get groupNotifyQuestion => 'Send a notification to the leader?';

  @override
  String get groupNotified => 'The leader has been notified!';

  @override
  String get groupNotify => 'Notify';

  @override
  String get groupMemberMode => 'Trip mode';

  @override
  String get groupMemberView => 'View member screen';

  @override
  String get groupMemberViewHint =>
      'Check the guidance currently shown to participants';

  @override
  String get groupMemberPreview => 'Member screen';

  @override
  String get groupBackToLeader => 'Back to leader controls';

  @override
  String get groupExitMode => 'Exit trip mode';

  @override
  String get groupExitQuestion => 'Return to normal mode?';

  @override
  String get groupHelpNotice =>
      'If you need help, tap Help / Contact. The message will be read aloud.';

  @override
  String get groupHelp => 'Help';

  @override
  String get groupHelpContact => 'Help / Contact';

  @override
  String get groupReturnNormal => 'Return to normal mode';

  @override
  String get groupScheduleEdit => 'Edit item';

  @override
  String get groupScheduleAdd => 'Add item';

  @override
  String get groupScheduleOnsite => 'Plans at the destination';

  @override
  String get groupScheduleOnsiteEmpty => 'No destination plans yet';

  @override
  String get groupScheduleRouteManaged =>
      'Transit items are generated automatically from the route';

  @override
  String get groupScheduleTitleRequired => 'Enter a title';

  @override
  String groupScheduleOnsiteWindow(String start, String end) {
    return 'Add plans between $start and $end';
  }

  @override
  String groupScheduleOnsiteWindowError(String start, String end) {
    return 'Destination plans must be between $start and $end';
  }

  @override
  String groupScheduleRouteSummary(String start, String end, int count) {
    return '$start → $end · $count items';
  }

  @override
  String groupScheduleAdditionalRoute(int number) {
    return 'Journey $number';
  }

  @override
  String groupTimeLabel(String time) {
    return 'Time: $time';
  }

  @override
  String get groupOutbound => 'Outbound';

  @override
  String get groupInbound => 'Return';

  @override
  String get groupScheduleTitleField => 'Title';

  @override
  String get groupScheduleDetailsField => 'Details (optional)';

  @override
  String get groupScheduleLegField => 'Journey';

  @override
  String get groupAdd => 'Add';

  @override
  String get groupSchedule => 'Schedule';

  @override
  String get groupScheduleDeleteQuestion => 'Delete this item?';

  @override
  String groupScheduleDeleteDescription(String title) {
    return 'Remove “$title” from the schedule.';
  }

  @override
  String get groupTripList => 'Trips';

  @override
  String get groupTripListEmpty => 'No trip records';

  @override
  String groupSoloSummary(String date) {
    return '$date - Solo trip';
  }

  @override
  String groupTripSummary(String date, int count) {
    return '$date - Group trip · $count participants';
  }

  @override
  String get groupNoScheduleInfo => 'No schedule information';

  @override
  String get groupStarted => 'Trip started';

  @override
  String groupStartFailed(String error) {
    return 'Could not start the trip: $error';
  }

  @override
  String get groupReplanQuestion => 'Review the route?';

  @override
  String groupLateStartDescription(int minutes) {
    return 'The trip started $minutes minutes late.\n\nTrain and bus times will not be shifted by that delay. If needed, search again using the current time and the departure point on the route.';
  }

  @override
  String get groupContinue => 'Continue as planned';

  @override
  String get groupCancelTooltip => 'Cancel trip';

  @override
  String groupTripTo(String destination) {
    return 'Trip to $destination';
  }

  @override
  String get groupCodeHint => 'View and copy at any time';

  @override
  String get groupCopy => 'Copy';

  @override
  String get groupChangeReturnTime => 'Change return time';

  @override
  String get groupReturnDelayedHint => 'Use this if you are behind schedule';

  @override
  String get groupReturnUpdated => 'Return schedule updated';

  @override
  String get groupGuideHint => 'View group details and the join code';

  @override
  String get groupScheduleHint => 'View and edit the schedule in one place';

  @override
  String get groupMap => 'Map';

  @override
  String get groupTransfersToDestination => 'Transfers to destination';

  @override
  String get groupMembers => 'Members';

  @override
  String get groupRollCall => 'For roll call';

  @override
  String get groupNoParticipants => 'No participants yet';

  @override
  String get groupJoined => 'Joined';

  @override
  String get groupStartAtMeeting => 'You can start at the meeting time';

  @override
  String get groupMeetingNotSet => 'No meeting is scheduled';

  @override
  String get groupStartTrip => 'Start trip';

  @override
  String get groupOutboundActive => 'Outbound · traveling';

  @override
  String get groupInboundActive => 'Return · traveling';

  @override
  String groupPhaseLabel(String phase) {
    return 'Status: $phase';
  }

  @override
  String get groupCancelQuestion => 'Cancel this trip?';

  @override
  String get groupCancelDescription =>
      'This cannot be undone.\nCancelling ends the trip and shows all participants that the group has disbanded.';

  @override
  String get groupCancelled => 'Trip cancelled';

  @override
  String get groupReportMemoSaved => 'Notes saved';

  @override
  String groupReportSaveFailed(String error) {
    return 'Could not save: $error';
  }

  @override
  String get groupReportTitle => 'Trip report';

  @override
  String get groupReportSchedule => 'Date and time';

  @override
  String get groupReportAttendance => 'Participants and attendance';

  @override
  String get groupReportSos => 'SOS activity';

  @override
  String get groupReportNotes => 'Response notes';

  @override
  String groupReportDate(String date) {
    return 'Date: $date';
  }

  @override
  String get groupReportStatus => 'Status: ';

  @override
  String get groupReportActive => 'In progress';

  @override
  String get groupReportStart => 'Start';

  @override
  String get groupReportEnd => 'End (planned)';

  @override
  String groupReportSosCount(int count) {
    return 'SOS count: $count';
  }

  @override
  String get groupReportDemoSos => 'SOS notification log (sample data)';

  @override
  String get groupReportDemoFall => 'Minor injury after a fall';

  @override
  String get groupReportDemoLost => 'Separated from the group';

  @override
  String get groupReportDemoReunited => 'Rejoined the group';

  @override
  String get groupReportNotesHint => 'Enter any special notes or actions taken';

  @override
  String get routeSearchErrorTitle => 'Couldn\'t search for a route';

  @override
  String get routeSearchLimitMessage =>
      'There were too many route options to finish this search. Try changing your departure point, destination or departure date and time.';

  @override
  String get routeSearchErrorMessage =>
      'Something went wrong while searching. Check your connection or wait a moment, then try again.';

  @override
  String get routeSearchByTime => 'Search by shortest time';

  @override
  String get adPrivacyOptions => 'Ad privacy settings';

  @override
  String get rideVehiclePosition =>
      'Vehicle position (while riding, approximate)';

  @override
  String get rideVehicleStopped => 'Stopped at this stop';

  @override
  String get rideVehicleMoving => 'Moving toward the next stop';

  @override
  String get rideNextStop => 'Next stop';

  @override
  String get ridePositionNotConfirmed =>
      'Unable to confirm a position on this stop list. Check realtime updates.';

  @override
  String get toeiSubwayMapTitle => 'Toei Subway Map';

  @override
  String get toeiSubwayMapDescription =>
      'Offline schematic of all four subway lines';

  @override
  String get toeiSubwayMapAll => 'All lines';

  @override
  String get toeiSubwayMapFit => 'Fit to screen';

  @override
  String get toeiSubwayMapSchematic =>
      'Original schematic in station-number order, not a geographic map or travel-time guide. Pinch to zoom.';

  @override
  String get toeiSubwayMapAttribution =>
      'Station data: Tokyo Metropolitan Bureau of Transportation (CC BY). Diagram: Toei GO.';

  @override
  String get walkGeometryLoading => 'Loading walking geometry…';

  @override
  String get walkGeometryUnavailable =>
      'Walking geometry unavailable; line not shown';

  @override
  String get walkGeometrySchematic =>
      'Schematic route (walking geometry unavailable)';

  @override
  String get walkGeometrySurfaceOnly =>
      'Surface path illustration. Station interiors and endpoint connections are unverified. Search distance and time are unchanged.';
}
