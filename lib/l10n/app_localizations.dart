import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_ja.dart';
import 'app_localizations_ko.dart';
import 'app_localizations_zh.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('ja'),
    Locale('ko'),
    Locale('zh'),
    Locale.fromSubtags(
      languageCode: 'zh',
      countryCode: 'TW',
      scriptCode: 'Hant',
    ),
  ];

  /// No description provided for @routeGeometryApproximate.
  ///
  /// In ja, this message translates to:
  /// **'経路線は概略です。一部または全体を停留所などの位置で結んでいます。'**
  String get routeGeometryApproximate;

  /// No description provided for @appNameTokyo.
  ///
  /// In ja, this message translates to:
  /// **'都営でGO'**
  String get appNameTokyo;

  /// No description provided for @appNameSendai.
  ///
  /// In ja, this message translates to:
  /// **'仙台でGO'**
  String get appNameSendai;

  /// No description provided for @bootstrapFailed.
  ///
  /// In ja, this message translates to:
  /// **'起動に失敗しました'**
  String get bootstrapFailed;

  /// No description provided for @updateRequiredTitle.
  ///
  /// In ja, this message translates to:
  /// **'アップデートが必要です'**
  String get updateRequiredTitle;

  /// No description provided for @updateNow.
  ///
  /// In ja, this message translates to:
  /// **'最新版に更新'**
  String get updateNow;

  /// No description provided for @updateStoreUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'App Store または Google Play を開いて最新版へ更新してください。'**
  String get updateStoreUnavailable;

  /// No description provided for @currentVersionLabel.
  ///
  /// In ja, this message translates to:
  /// **'現在のバージョン: {version}'**
  String currentVersionLabel(String version);

  /// No description provided for @minimumVersionLabel.
  ///
  /// In ja, this message translates to:
  /// **'必要なバージョン: {version} 以降'**
  String minimumVersionLabel(String version);

  /// No description provided for @retry.
  ///
  /// In ja, this message translates to:
  /// **'再試行'**
  String get retry;

  /// No description provided for @tabSearch.
  ///
  /// In ja, this message translates to:
  /// **'検索'**
  String get tabSearch;

  /// No description provided for @tabDiscover.
  ///
  /// In ja, this message translates to:
  /// **'みつける'**
  String get tabDiscover;

  /// No description provided for @tabFavorites.
  ///
  /// In ja, this message translates to:
  /// **'お気に入り'**
  String get tabFavorites;

  /// No description provided for @myRouteTitle.
  ///
  /// In ja, this message translates to:
  /// **'お気に入り'**
  String get myRouteTitle;

  /// No description provided for @savedRouteAddMemo.
  ///
  /// In ja, this message translates to:
  /// **'メモを追加'**
  String get savedRouteAddMemo;

  /// No description provided for @savedRouteEditMemo.
  ///
  /// In ja, this message translates to:
  /// **'編集'**
  String get savedRouteEditMemo;

  /// No description provided for @savedRouteMemoTitle.
  ///
  /// In ja, this message translates to:
  /// **'お気に入りのメモ'**
  String get savedRouteMemoTitle;

  /// No description provided for @savedRouteMemoPlaceholder.
  ///
  /// In ja, this message translates to:
  /// **'この経路について覚えておきたいこと'**
  String get savedRouteMemoPlaceholder;

  /// No description provided for @savedRoutesEmpty.
  ///
  /// In ja, this message translates to:
  /// **'保存された経路はありません'**
  String get savedRoutesEmpty;

  /// No description provided for @planSavedRoute.
  ///
  /// In ja, this message translates to:
  /// **'この経路でおでかけ'**
  String get planSavedRoute;

  /// No description provided for @savedRouteMatchFound.
  ///
  /// In ja, this message translates to:
  /// **'保存した経路と同じ乗車経路を先頭に表示しています'**
  String get savedRouteMatchFound;

  /// No description provided for @savedRouteMatchNotFound.
  ///
  /// In ja, this message translates to:
  /// **'同じ乗車経路は今回の検索候補にありません。別の経路を選択してください。'**
  String get savedRouteMatchNotFound;

  /// No description provided for @addToMyRoute.
  ///
  /// In ja, this message translates to:
  /// **'お気に入りに追加'**
  String get addToMyRoute;

  /// No description provided for @removeFromMyRoute.
  ///
  /// In ja, this message translates to:
  /// **'お気に入りから削除'**
  String get removeFromMyRoute;

  /// No description provided for @tabHistory.
  ///
  /// In ja, this message translates to:
  /// **'履歴'**
  String get tabHistory;

  /// No description provided for @tabSettings.
  ///
  /// In ja, this message translates to:
  /// **'設定'**
  String get tabSettings;

  /// No description provided for @currentLocationFailed.
  ///
  /// In ja, this message translates to:
  /// **'現在地を取得できませんでした'**
  String get currentLocationFailed;

  /// No description provided for @ok.
  ///
  /// In ja, this message translates to:
  /// **'OK'**
  String get ok;

  /// No description provided for @mapPickerTitle.
  ///
  /// In ja, this message translates to:
  /// **'地図から選ぶ'**
  String get mapPickerTitle;

  /// No description provided for @mapSelectedPlace.
  ///
  /// In ja, this message translates to:
  /// **'地図で選択した場所'**
  String get mapSelectedPlace;

  /// No description provided for @done.
  ///
  /// In ja, this message translates to:
  /// **'完了'**
  String get done;

  /// No description provided for @departureDateTime.
  ///
  /// In ja, this message translates to:
  /// **'出発日時'**
  String get departureDateTime;

  /// No description provided for @departureSearch.
  ///
  /// In ja, this message translates to:
  /// **'出発(検索)'**
  String get departureSearch;

  /// No description provided for @arrivalSearch.
  ///
  /// In ja, this message translates to:
  /// **'到着(検索)'**
  String get arrivalSearch;

  /// No description provided for @search.
  ///
  /// In ja, this message translates to:
  /// **'検索'**
  String get search;

  /// No description provided for @errorWithMessage.
  ///
  /// In ja, this message translates to:
  /// **'エラー: {message}'**
  String errorWithMessage(String message);

  /// No description provided for @routeNotFound.
  ///
  /// In ja, this message translates to:
  /// **'経路が見つかりませんでした'**
  String get routeNotFound;

  /// No description provided for @selectDepartureAndArrival.
  ///
  /// In ja, this message translates to:
  /// **'出発と到着を選択'**
  String get selectDepartureAndArrival;

  /// No description provided for @transportSubwayAndBus.
  ///
  /// In ja, this message translates to:
  /// **'都営地下鉄・バス'**
  String get transportSubwayAndBus;

  /// No description provided for @transportBusOnly.
  ///
  /// In ja, this message translates to:
  /// **'都営バスのみ'**
  String get transportBusOnly;

  /// No description provided for @transportSelectionLabel.
  ///
  /// In ja, this message translates to:
  /// **'交通機関を選択'**
  String get transportSelectionLabel;

  /// No description provided for @tokyoTransportScopeDescription.
  ///
  /// In ja, this message translates to:
  /// **'検索画面で、ご自身が無料で利用できる交通機関を選択してください。適用資格をアプリが判定または保証するものではありません。'**
  String get tokyoTransportScopeDescription;

  /// No description provided for @transportToeiBus.
  ///
  /// In ja, this message translates to:
  /// **'都営バス'**
  String get transportToeiBus;

  /// No description provided for @transportToeiSubway.
  ///
  /// In ja, this message translates to:
  /// **'都営地下鉄'**
  String get transportToeiSubway;

  /// No description provided for @transportTokyoMetro.
  ///
  /// In ja, this message translates to:
  /// **'東京メトロ'**
  String get transportTokyoMetro;

  /// No description provided for @transportSelectionRequired.
  ///
  /// In ja, this message translates to:
  /// **'利用する交通機関を1つ以上選択してください。'**
  String get transportSelectionRequired;

  /// No description provided for @includeEstimatedTransferRoutes.
  ///
  /// In ja, this message translates to:
  /// **'推定乗換を含む経路も表示'**
  String get includeEstimatedTransferRoutes;

  /// No description provided for @estimatedTransferRouteLabel.
  ///
  /// In ja, this message translates to:
  /// **'推定乗換を含む経路'**
  String get estimatedTransferRouteLabel;

  /// No description provided for @estimatedTransferRouteDescription.
  ///
  /// In ja, this message translates to:
  /// **'この経路には未確認の乗換が含まれます。駅間の接続関係は公式データで確認されていますが、実際の通路・徒歩距離・乗換時間・利用可能時間は未確認です。乗換時間にはアプリによる15分の推定値を使用しています。利用前に駅の公式案内をご確認ください。'**
  String get estimatedTransferRouteDescription;

  /// No description provided for @tokyoMetroDataAttribution.
  ///
  /// In ja, this message translates to:
  /// **'東京メトロのデータは公共交通オープンデータセンターが提供しています。正確性・完全性は保証されません。'**
  String get tokyoMetroDataAttribution;

  /// No description provided for @tokyoMetroDataVersion.
  ///
  /// In ja, this message translates to:
  /// **'東京メトロGTFS {version}（有効期間 {start}～{end}、取得 {obtained}）／公共交通オープンデータセンター提供。正確性・完全性は保証されません。'**
  String tokyoMetroDataVersion(
    String version,
    String start,
    String end,
    String obtained,
  );

  /// No description provided for @preferFewTransfers.
  ///
  /// In ja, this message translates to:
  /// **'乗換少ない優先'**
  String get preferFewTransfers;

  /// No description provided for @preferShortTime.
  ///
  /// In ja, this message translates to:
  /// **'時間短い優先'**
  String get preferShortTime;

  /// No description provided for @nearestStop.
  ///
  /// In ja, this message translates to:
  /// **'最寄り停留所'**
  String get nearestStop;

  /// No description provided for @walkAboutMinutes.
  ///
  /// In ja, this message translates to:
  /// **'徒歩約{minutes}分'**
  String walkAboutMinutes(int minutes);

  /// No description provided for @walkAboutDistance.
  ///
  /// In ja, this message translates to:
  /// **'徒歩{distance}程度'**
  String walkAboutDistance(String distance);

  /// No description provided for @walkWithinRange.
  ///
  /// In ja, this message translates to:
  /// **'徒歩圏内'**
  String get walkWithinRange;

  /// No description provided for @walkLimitNotice.
  ///
  /// In ja, this message translates to:
  /// **'（徒歩上限{meters}m内で探索）'**
  String walkLimitNotice(int meters);

  /// No description provided for @fallbackTitle.
  ///
  /// In ja, this message translates to:
  /// **'目的地までの都営経路が見つかりません'**
  String get fallbackTitle;

  /// No description provided for @fallbackBody.
  ///
  /// In ja, this message translates to:
  /// **'都営だけでは{destination}の近くまで行けません。最寄りは「{stop}」で、ここから{walkText}。'**
  String fallbackBody(String destination, String stop, String walkText);

  /// No description provided for @fallbackQuestion.
  ///
  /// In ja, this message translates to:
  /// **'それでもこの経路を使いますか？{limitText}'**
  String fallbackQuestion(String limitText);

  /// No description provided for @activeSoloTrip.
  ///
  /// In ja, this message translates to:
  /// **'現在進行中の移動'**
  String get activeSoloTrip;

  /// No description provided for @activeGroupTrip.
  ///
  /// In ja, this message translates to:
  /// **'現在進行中のグループ'**
  String get activeGroupTrip;

  /// No description provided for @statusPlanning.
  ///
  /// In ja, this message translates to:
  /// **'計画中'**
  String get statusPlanning;

  /// No description provided for @statusTraveling.
  ///
  /// In ja, this message translates to:
  /// **'移動中'**
  String get statusTraveling;

  /// No description provided for @participantsActive.
  ///
  /// In ja, this message translates to:
  /// **'{count}人が参加中'**
  String participantsActive(int count);

  /// No description provided for @pleaseWait.
  ///
  /// In ja, this message translates to:
  /// **'しばらくお待ち下さい'**
  String get pleaseWait;

  /// No description provided for @placeSearchPlaceholder.
  ///
  /// In ja, this message translates to:
  /// **'場所名・住所で検索'**
  String get placeSearchPlaceholder;

  /// No description provided for @placeSuggestionsFailed.
  ///
  /// In ja, this message translates to:
  /// **'場所候補を取得できませんでした: {error}'**
  String placeSuggestionsFailed(String error);

  /// No description provided for @placeMissingId.
  ///
  /// In ja, this message translates to:
  /// **'場所候補に place_id がありません'**
  String get placeMissingId;

  /// No description provided for @placeCoordinatesFailed.
  ///
  /// In ja, this message translates to:
  /// **'場所の座標を取得できませんでした: {error}'**
  String placeCoordinatesFailed(String error);

  /// No description provided for @unnamedPlace.
  ///
  /// In ja, this message translates to:
  /// **'地点'**
  String get unnamedPlace;

  /// No description provided for @originFallback.
  ///
  /// In ja, this message translates to:
  /// **'出発地'**
  String get originFallback;

  /// No description provided for @destinationFallback.
  ///
  /// In ja, this message translates to:
  /// **'目的地'**
  String get destinationFallback;

  /// No description provided for @destinationWalkSuffix.
  ///
  /// In ja, this message translates to:
  /// **'（目的地まで徒歩約{minutes}分）'**
  String destinationWalkSuffix(int minutes);

  /// No description provided for @fareUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'運賃計算対象外'**
  String get fareUnavailable;

  /// No description provided for @fareUnknown.
  ///
  /// In ja, this message translates to:
  /// **'支払額不明'**
  String get fareUnknown;

  /// No description provided for @fareReimbursement.
  ///
  /// In ja, this message translates to:
  /// **'いったん {yen}円'**
  String fareReimbursement(int yen);

  /// No description provided for @fareFreePass.
  ///
  /// In ja, this message translates to:
  /// **'支払 0円（乗車証）'**
  String get fareFreePass;

  /// No description provided for @farePay.
  ///
  /// In ja, this message translates to:
  /// **'支払 {yen}円'**
  String farePay(int yen);

  /// No description provided for @totalTimeChip.
  ///
  /// In ja, this message translates to:
  /// **'所要 {minutes}分'**
  String totalTimeChip(int minutes);

  /// No description provided for @transfersChip.
  ///
  /// In ja, this message translates to:
  /// **'乗換 {count}'**
  String transfersChip(int count);

  /// No description provided for @ridesChip.
  ///
  /// In ja, this message translates to:
  /// **'乗車区間 {count}'**
  String ridesChip(int count);

  /// No description provided for @walkChip.
  ///
  /// In ja, this message translates to:
  /// **'徒歩 {meters}m'**
  String walkChip(int meters);

  /// No description provided for @approxMinutes.
  ///
  /// In ja, this message translates to:
  /// **'（約{minutes}分）'**
  String approxMinutes(int minutes);

  /// No description provided for @stopsCount.
  ///
  /// In ja, this message translates to:
  /// **' {count}停'**
  String stopsCount(int count);

  /// No description provided for @walkSegment.
  ///
  /// In ja, this message translates to:
  /// **'徒歩 {distance}{duration}'**
  String walkSegment(String distance, String duration);

  /// No description provided for @routeFutureSuggestion.
  ///
  /// In ja, this message translates to:
  /// **'ご指定の日時は運行終了または運休日のため、\\n{date} の経路を表示しています。'**
  String routeFutureSuggestion(String date);

  /// No description provided for @endpointDeparture.
  ///
  /// In ja, this message translates to:
  /// **'出発'**
  String get endpointDeparture;

  /// No description provided for @endpointDestination.
  ///
  /// In ja, this message translates to:
  /// **'目的地'**
  String get endpointDestination;

  /// No description provided for @fallbackPartialTitle.
  ///
  /// In ja, this message translates to:
  /// **'目的地付近までの経路のみ表示しています'**
  String get fallbackPartialTitle;

  /// No description provided for @fallbackPartialBody.
  ///
  /// In ja, this message translates to:
  /// **'{destination}に直接到達できません。最寄りは「{stop}」で、ここから{walkText}です。'**
  String fallbackPartialBody(String destination, String stop, String walkText);

  /// No description provided for @summaryDuration.
  ///
  /// In ja, this message translates to:
  /// **'所要時間'**
  String get summaryDuration;

  /// No description provided for @summaryTransfers.
  ///
  /// In ja, this message translates to:
  /// **'乗換'**
  String get summaryTransfers;

  /// No description provided for @summaryRideSegments.
  ///
  /// In ja, this message translates to:
  /// **'乗車区間'**
  String get summaryRideSegments;

  /// No description provided for @summaryWalk.
  ///
  /// In ja, this message translates to:
  /// **'徒歩'**
  String get summaryWalk;

  /// No description provided for @minutesValue.
  ///
  /// In ja, this message translates to:
  /// **'{minutes}分'**
  String minutesValue(int minutes);

  /// No description provided for @normalFareLine.
  ///
  /// In ja, this message translates to:
  /// **'通常運賃 {yen}円'**
  String normalFareLine(int yen);

  /// No description provided for @payNowFareLine.
  ///
  /// In ja, this message translates to:
  /// **'今回の支払 {yen}円'**
  String payNowFareLine(int yen);

  /// No description provided for @effectiveFareLine.
  ///
  /// In ja, this message translates to:
  /// **'支給後の実質 {yen}円'**
  String effectiveFareLine(int yen);

  /// No description provided for @approximateMinutes.
  ///
  /// In ja, this message translates to:
  /// **'約{minutes}分'**
  String approximateMinutes(int minutes);

  /// No description provided for @stopCount.
  ///
  /// In ja, this message translates to:
  /// **'{count}停'**
  String stopCount(int count);

  /// No description provided for @walkTitle.
  ///
  /// In ja, this message translates to:
  /// **'徒歩'**
  String get walkTitle;

  /// No description provided for @deleteBookmarkTitle.
  ///
  /// In ja, this message translates to:
  /// **'お気に入りから削除'**
  String get deleteBookmarkTitle;

  /// No description provided for @deleteBookmarkMessage.
  ///
  /// In ja, this message translates to:
  /// **'この経路をお気に入りから削除しますか?'**
  String get deleteBookmarkMessage;

  /// No description provided for @cancel.
  ///
  /// In ja, this message translates to:
  /// **'キャンセル'**
  String get cancel;

  /// No description provided for @delete.
  ///
  /// In ja, this message translates to:
  /// **'削除'**
  String get delete;

  /// No description provided for @savedTitle.
  ///
  /// In ja, this message translates to:
  /// **'保存しました'**
  String get savedTitle;

  /// No description provided for @savedToMyRoute.
  ///
  /// In ja, this message translates to:
  /// **'お気に入りに追加しました。'**
  String get savedToMyRoute;

  /// No description provided for @notSelected.
  ///
  /// In ja, this message translates to:
  /// **'未選択'**
  String get notSelected;

  /// No description provided for @chooseDifferentRoute.
  ///
  /// In ja, this message translates to:
  /// **'別の経路を選択してください'**
  String get chooseDifferentRoute;

  /// No description provided for @startRoute.
  ///
  /// In ja, this message translates to:
  /// **'この経路で行く'**
  String get startRoute;

  /// No description provided for @expiredRouteTitle.
  ///
  /// In ja, this message translates to:
  /// **'出発予定時刻を過ぎています'**
  String get expiredRouteTitle;

  /// No description provided for @expiredRouteMessage.
  ///
  /// In ja, this message translates to:
  /// **'この経路の出発予定時刻を過ぎました。現在時刻で経路を検索し直してください。'**
  String get expiredRouteMessage;

  /// No description provided for @expiredRouteResearch.
  ///
  /// In ja, this message translates to:
  /// **'現在時刻で再検索'**
  String get expiredRouteResearch;

  /// No description provided for @preparingTrip.
  ///
  /// In ja, this message translates to:
  /// **'移動を準備中…'**
  String get preparingTrip;

  /// No description provided for @close.
  ///
  /// In ja, this message translates to:
  /// **'閉じる'**
  String get close;

  /// No description provided for @tripStartFailed.
  ///
  /// In ja, this message translates to:
  /// **'移動を開始できませんでした'**
  String get tripStartFailed;

  /// No description provided for @activeTripExists.
  ///
  /// In ja, this message translates to:
  /// **'進行中の移動があります'**
  String get activeTripExists;

  /// No description provided for @activeTripMessage.
  ///
  /// In ja, this message translates to:
  /// **'{title}\\n完了または中止してから、新しい移動を開始してください。'**
  String activeTripMessage(String title);

  /// No description provided for @openActiveTrip.
  ///
  /// In ja, this message translates to:
  /// **'進行中の移動を開く'**
  String get openActiveTrip;

  /// No description provided for @researching.
  ///
  /// In ja, this message translates to:
  /// **'再検索中...'**
  String get researching;

  /// No description provided for @routeAtTimeNotFound.
  ///
  /// In ja, this message translates to:
  /// **'指定された日時の経路が見つかりませんでした。'**
  String get routeAtTimeNotFound;

  /// No description provided for @researchFailed.
  ///
  /// In ja, this message translates to:
  /// **'再検索に失敗しました: {error}'**
  String researchFailed(String error);

  /// No description provided for @runSearch.
  ///
  /// In ja, this message translates to:
  /// **'検索実行'**
  String get runSearch;

  /// No description provided for @confirm.
  ///
  /// In ja, this message translates to:
  /// **'決定'**
  String get confirm;

  /// No description provided for @activeGroupExists.
  ///
  /// In ja, this message translates to:
  /// **'現在進行中のお出かけグループがあります'**
  String get activeGroupExists;

  /// No description provided for @viewGroupDetails.
  ///
  /// In ja, this message translates to:
  /// **'お出かけグループ詳細を見る'**
  String get viewGroupDetails;

  /// No description provided for @overlappingTrip.
  ///
  /// In ja, this message translates to:
  /// **'期間がかぶるおでかけがあります\\n({title})'**
  String overlappingTrip(String title);

  /// No description provided for @cannotCreate.
  ///
  /// In ja, this message translates to:
  /// **'作成できません'**
  String get cannotCreate;

  /// No description provided for @createGroup.
  ///
  /// In ja, this message translates to:
  /// **'お出かけグループ作成'**
  String get createGroup;

  /// No description provided for @searchReturnTrip.
  ///
  /// In ja, this message translates to:
  /// **'帰りも検索する'**
  String get searchReturnTrip;

  /// No description provided for @returnDepartureTime.
  ///
  /// In ja, this message translates to:
  /// **'帰りの出発時刻'**
  String get returnDepartureTime;

  /// No description provided for @departureTime.
  ///
  /// In ja, this message translates to:
  /// **'出発時刻'**
  String get departureTime;

  /// No description provided for @searchWithConditions.
  ///
  /// In ja, this message translates to:
  /// **'この条件で検索'**
  String get searchWithConditions;

  /// No description provided for @outboundSummary.
  ///
  /// In ja, this message translates to:
  /// **'所要時間 {minutes}分・乗換 {transfers}回'**
  String outboundSummary(int minutes, int transfers);

  /// No description provided for @chooseReturnRouteTitle.
  ///
  /// In ja, this message translates to:
  /// **'帰りの経路を選択してください'**
  String get chooseReturnRouteTitle;

  /// No description provided for @chooseReturnRouteMessage.
  ///
  /// In ja, this message translates to:
  /// **'行きと帰りが揃ってからお出かけグループ作成ができます。'**
  String get chooseReturnRouteMessage;

  /// No description provided for @createRoundTripTitle.
  ///
  /// In ja, this message translates to:
  /// **'この往復でお出かけグループを作成'**
  String get createRoundTripTitle;

  /// No description provided for @roundTripSummary.
  ///
  /// In ja, this message translates to:
  /// **'行き: {outbound}\\n帰り: {inbound}'**
  String roundTripSummary(String outbound, String inbound);

  /// No description provided for @create.
  ///
  /// In ja, this message translates to:
  /// **'作成する'**
  String get create;

  /// No description provided for @createFailed.
  ///
  /// In ja, this message translates to:
  /// **'作成に失敗しました: {error}'**
  String createFailed(String error);

  /// No description provided for @errorTitle.
  ///
  /// In ja, this message translates to:
  /// **'エラー'**
  String get errorTitle;

  /// No description provided for @settlementDiscount.
  ///
  /// In ja, this message translates to:
  /// **'割引'**
  String get settlementDiscount;

  /// No description provided for @settlementFreePass.
  ///
  /// In ja, this message translates to:
  /// **'無料乗車証'**
  String get settlementFreePass;

  /// No description provided for @settlementReimbursement.
  ///
  /// In ja, this message translates to:
  /// **'後日支給'**
  String get settlementReimbursement;

  /// No description provided for @dayWeekday.
  ///
  /// In ja, this message translates to:
  /// **'平日'**
  String get dayWeekday;

  /// No description provided for @daySaturday.
  ///
  /// In ja, this message translates to:
  /// **'土曜'**
  String get daySaturday;

  /// No description provided for @dayHoliday.
  ///
  /// In ja, this message translates to:
  /// **'日・祝'**
  String get dayHoliday;

  /// No description provided for @timetableAtStop.
  ///
  /// In ja, this message translates to:
  /// **'{stop} 発の時刻表'**
  String timetableAtStop(String stop);

  /// No description provided for @nextThreeBuses.
  ///
  /// In ja, this message translates to:
  /// **'次の3本（{dayType}）'**
  String nextThreeBuses(String dayType);

  /// No description provided for @fullTimetable.
  ///
  /// In ja, this message translates to:
  /// **'全時刻表'**
  String get fullTimetable;

  /// No description provided for @timetableHour.
  ///
  /// In ja, this message translates to:
  /// **'{hour}時'**
  String timetableHour(int hour);

  /// No description provided for @timetableNoDepartures.
  ///
  /// In ja, this message translates to:
  /// **'このあと発車する便はありません'**
  String get timetableNoDepartures;

  /// No description provided for @nextBus.
  ///
  /// In ja, this message translates to:
  /// **'次のバス ({dayType})'**
  String nextBus(String dayType);

  /// No description provided for @boarding.
  ///
  /// In ja, this message translates to:
  /// **'乗車'**
  String get boarding;

  /// No description provided for @alighting.
  ///
  /// In ja, this message translates to:
  /// **'降車'**
  String get alighting;

  /// No description provided for @segmentGuideTitle.
  ///
  /// In ja, this message translates to:
  /// **'経路案内'**
  String get segmentGuideTitle;

  /// No description provided for @segmentRideSummary.
  ///
  /// In ja, this message translates to:
  /// **'乗車{minutes}分 / {count}停留所'**
  String segmentRideSummary(int minutes, int count);

  /// No description provided for @segmentDepartureAt.
  ///
  /// In ja, this message translates to:
  /// **'{time}発'**
  String segmentDepartureAt(String time);

  /// No description provided for @segmentArrivalAt.
  ///
  /// In ja, this message translates to:
  /// **'{time}着'**
  String segmentArrivalAt(String time);

  /// No description provided for @googleMapsOpenFailed.
  ///
  /// In ja, this message translates to:
  /// **'Google Mapsを開けませんでした'**
  String get googleMapsOpenFailed;

  /// No description provided for @openInGoogleMaps.
  ///
  /// In ja, this message translates to:
  /// **'Google Mapsで開く'**
  String get openInGoogleMaps;

  /// No description provided for @refreshVehiclePosition.
  ///
  /// In ja, this message translates to:
  /// **'現在位置を更新'**
  String get refreshVehiclePosition;

  /// No description provided for @endTrip.
  ///
  /// In ja, this message translates to:
  /// **'移動を終了'**
  String get endTrip;

  /// No description provided for @noTrackableBus.
  ///
  /// In ja, this message translates to:
  /// **'この経路には追跡できるバス便がありません'**
  String get noTrackableBus;

  /// No description provided for @vehiclePositionUnsupported.
  ///
  /// In ja, this message translates to:
  /// **'{appName}ではバス現在位置は未対応です'**
  String vehiclePositionUnsupported(String appName);

  /// No description provided for @realtimeNotLoaded.
  ///
  /// In ja, this message translates to:
  /// **'リアルタイム位置を取得していません'**
  String get realtimeNotLoaded;

  /// No description provided for @busCurrentPosition.
  ///
  /// In ja, this message translates to:
  /// **'バス現在位置'**
  String get busCurrentPosition;

  /// No description provided for @vehicleLabel.
  ///
  /// In ja, this message translates to:
  /// **'車両 {vehicleId}'**
  String vehicleLabel(String vehicleId);

  /// No description provided for @latLonLabel.
  ///
  /// In ja, this message translates to:
  /// **'緯度 {lat} / 経度 {lon}'**
  String latLonLabel(String lat, String lon);

  /// No description provided for @fetchedAt.
  ///
  /// In ja, this message translates to:
  /// **'取得時刻 {time}'**
  String fetchedAt(String time);

  /// No description provided for @refreshEvery30Seconds.
  ///
  /// In ja, this message translates to:
  /// **'30秒ごとに更新します'**
  String get refreshEvery30Seconds;

  /// No description provided for @realtimeNotAvailable.
  ///
  /// In ja, this message translates to:
  /// **'この便のリアルタイム位置はまだ見つかりません'**
  String get realtimeNotAvailable;

  /// No description provided for @realtimeFetchError.
  ///
  /// In ja, this message translates to:
  /// **'リアルタイム取得エラー: {error}'**
  String realtimeFetchError(String error);

  /// No description provided for @headingToFirstStop.
  ///
  /// In ja, this message translates to:
  /// **'始発停留所へ向かっています'**
  String get headingToFirstStop;

  /// No description provided for @headingToNamedFirstStop.
  ///
  /// In ja, this message translates to:
  /// **'{stopName}（始発停留所）へ向かっています'**
  String headingToNamedFirstStop(String stopName);

  /// No description provided for @stoppedAt.
  ///
  /// In ja, this message translates to:
  /// **'{stopName}に停車中'**
  String stoppedAt(String stopName);

  /// No description provided for @headingToStop.
  ///
  /// In ja, this message translates to:
  /// **'{stopName}へ向かっています'**
  String headingToStop(String stopName);

  /// No description provided for @tripTitle.
  ///
  /// In ja, this message translates to:
  /// **'移動'**
  String get tripTitle;

  /// No description provided for @tripLoadFailed.
  ///
  /// In ja, this message translates to:
  /// **'移動を読み込めませんでした: {error}'**
  String tripLoadFailed(String error);

  /// No description provided for @tripNotFound.
  ///
  /// In ja, this message translates to:
  /// **'移動が見つかりません'**
  String get tripNotFound;

  /// No description provided for @navigationLoadFailed.
  ///
  /// In ja, this message translates to:
  /// **'ナビを表示できませんでした: {error}'**
  String navigationLoadFailed(String error);

  /// No description provided for @currentRoute.
  ///
  /// In ja, this message translates to:
  /// **'今回の経路'**
  String get currentRoute;

  /// No description provided for @stepCounter.
  ///
  /// In ja, this message translates to:
  /// **'{completed} / {total} ステップ'**
  String stepCounter(int completed, int total);

  /// No description provided for @viewFullRoute.
  ///
  /// In ja, this message translates to:
  /// **'経路全体を見る'**
  String get viewFullRoute;

  /// No description provided for @historyTitle.
  ///
  /// In ja, this message translates to:
  /// **'履歴'**
  String get historyTitle;

  /// No description provided for @historyDeleteTitle.
  ///
  /// In ja, this message translates to:
  /// **'この履歴を削除しますか？'**
  String get historyDeleteTitle;

  /// No description provided for @historyDeleteMessage.
  ///
  /// In ja, this message translates to:
  /// **'あなたの履歴一覧から削除します。共有されたおでかけ自体は削除されません。'**
  String get historyDeleteMessage;

  /// No description provided for @historyDeleteFailed.
  ///
  /// In ja, this message translates to:
  /// **'履歴を削除できませんでした: {error}'**
  String historyDeleteFailed(String error);

  /// No description provided for @historyEmpty.
  ///
  /// In ja, this message translates to:
  /// **'履歴はありません'**
  String get historyEmpty;

  /// No description provided for @historyLoadFailed.
  ///
  /// In ja, this message translates to:
  /// **'履歴を読み込めませんでした: {error}'**
  String historyLoadFailed(String error);

  /// No description provided for @historyTransfers.
  ///
  /// In ja, this message translates to:
  /// **'乗換 {count}回'**
  String historyTransfers(int count);

  /// No description provided for @historyWalkMinutes.
  ///
  /// In ja, this message translates to:
  /// **'徒歩 {minutes}分'**
  String historyWalkMinutes(int minutes);

  /// No description provided for @historyParticipants.
  ///
  /// In ja, this message translates to:
  /// **'{count}人参加'**
  String historyParticipants(int count);

  /// No description provided for @soloTripDetailTitle.
  ///
  /// In ja, this message translates to:
  /// **'移動の詳細'**
  String get soloTripDetailTitle;

  /// No description provided for @soloTripRouteAndSchedule.
  ///
  /// In ja, this message translates to:
  /// **'経路と予定'**
  String get soloTripRouteAndSchedule;

  /// No description provided for @travelPhasePlanning.
  ///
  /// In ja, this message translates to:
  /// **'計画中'**
  String get travelPhasePlanning;

  /// No description provided for @travelPhaseActive.
  ///
  /// In ja, this message translates to:
  /// **'移動中'**
  String get travelPhaseActive;

  /// No description provided for @travelPhaseCompleted.
  ///
  /// In ja, this message translates to:
  /// **'完了'**
  String get travelPhaseCompleted;

  /// No description provided for @travelPhaseCancelled.
  ///
  /// In ja, this message translates to:
  /// **'中止'**
  String get travelPhaseCancelled;

  /// No description provided for @endingTrip.
  ///
  /// In ja, this message translates to:
  /// **'終了処理中…'**
  String get endingTrip;

  /// No description provided for @cancelTrip.
  ///
  /// In ja, this message translates to:
  /// **'移動を中止する'**
  String get cancelTrip;

  /// No description provided for @arrivalSaveFailed.
  ///
  /// In ja, this message translates to:
  /// **'到着の保存に失敗しました: {error}'**
  String arrivalSaveFailed(String error);

  /// No description provided for @cancelTripQuestion.
  ///
  /// In ja, this message translates to:
  /// **'移動を中止しますか？'**
  String get cancelTripQuestion;

  /// No description provided for @cancelTripHistoryNotice.
  ///
  /// In ja, this message translates to:
  /// **'この移動は中止として履歴に残ります。'**
  String get cancelTripHistoryNotice;

  /// No description provided for @back.
  ///
  /// In ja, this message translates to:
  /// **'戻る'**
  String get back;

  /// No description provided for @cancelAction.
  ///
  /// In ja, this message translates to:
  /// **'中止する'**
  String get cancelAction;

  /// No description provided for @cancelTripFailed.
  ///
  /// In ja, this message translates to:
  /// **'移動を中止できませんでした: {error}'**
  String cancelTripFailed(String error);

  /// No description provided for @arrived.
  ///
  /// In ja, this message translates to:
  /// **'到着しました'**
  String get arrived;

  /// No description provided for @nextStop.
  ///
  /// In ja, this message translates to:
  /// **'次: {stopName}'**
  String nextStop(String stopName);

  /// No description provided for @remainingBusStops.
  ///
  /// In ja, this message translates to:
  /// **'のこり {count} 回停車'**
  String remainingBusStops(int count);

  /// No description provided for @remainingRailStops.
  ///
  /// In ja, this message translates to:
  /// **'のこり {count} 駅'**
  String remainingRailStops(int count);

  /// No description provided for @categoryMeeting.
  ///
  /// In ja, this message translates to:
  /// **'集合'**
  String get categoryMeeting;

  /// No description provided for @categoryDeparture.
  ///
  /// In ja, this message translates to:
  /// **'出発'**
  String get categoryDeparture;

  /// No description provided for @categoryRide.
  ///
  /// In ja, this message translates to:
  /// **'移動'**
  String get categoryRide;

  /// No description provided for @categoryWalk.
  ///
  /// In ja, this message translates to:
  /// **'徒歩'**
  String get categoryWalk;

  /// No description provided for @categoryArrival.
  ///
  /// In ja, this message translates to:
  /// **'到着'**
  String get categoryArrival;

  /// No description provided for @categoryGoal.
  ///
  /// In ja, this message translates to:
  /// **'ゴール'**
  String get categoryGoal;

  /// No description provided for @categoryEvent.
  ///
  /// In ja, this message translates to:
  /// **'予定'**
  String get categoryEvent;

  /// No description provided for @realtimeScheduleFallback.
  ///
  /// In ja, this message translates to:
  /// **'次便のRealtime確認に失敗したため、予定時刻で判定しています: {error}'**
  String realtimeScheduleFallback(String error);

  /// No description provided for @replanHelper.
  ///
  /// In ja, this message translates to:
  /// **'予定はまだ変更していません。新しい経路を確認してから選べます。'**
  String get replanHelper;

  /// No description provided for @navIdleStatus.
  ///
  /// In ja, this message translates to:
  /// **'待機中'**
  String get navIdleStatus;

  /// No description provided for @navBusRideStatus.
  ///
  /// In ja, this message translates to:
  /// **'🚌乗車中'**
  String get navBusRideStatus;

  /// No description provided for @navRailRideStatus.
  ///
  /// In ja, this message translates to:
  /// **'🚇乗車中'**
  String get navRailRideStatus;

  /// No description provided for @navRideArrivalSummary.
  ///
  /// In ja, this message translates to:
  /// **'{arrivalTime} {rideTitle} {destination}到着予定'**
  String navRideArrivalSummary(
    String arrivalTime,
    String rideTitle,
    String destination,
  );

  /// No description provided for @navPreDepartureMain.
  ///
  /// In ja, this message translates to:
  /// **'出発前'**
  String get navPreDepartureMain;

  /// No description provided for @navPlannedDepartureSub.
  ///
  /// In ja, this message translates to:
  /// **'{time} 出発予定'**
  String navPlannedDepartureSub(String time);

  /// No description provided for @navPreStartStatus.
  ///
  /// In ja, this message translates to:
  /// **'開始前'**
  String get navPreStartStatus;

  /// No description provided for @navMeetingCountdownMain.
  ///
  /// In ja, this message translates to:
  /// **'あと{minutes}分'**
  String navMeetingCountdownMain(int minutes);

  /// No description provided for @navMeetingScheduledSub.
  ///
  /// In ja, this message translates to:
  /// **'{time} {label}'**
  String navMeetingScheduledSub(String time, String label);

  /// No description provided for @navMeetingActionMain.
  ///
  /// In ja, this message translates to:
  /// **'人数を確認しましょう'**
  String get navMeetingActionMain;

  /// No description provided for @navMeetingNextSub.
  ///
  /// In ja, this message translates to:
  /// **'次の予定\n{time} {label}'**
  String navMeetingNextSub(String time, String label);

  /// No description provided for @navStartsInSub.
  ///
  /// In ja, this message translates to:
  /// **'開始まで あと {hours}時間{minutes}分'**
  String navStartsInSub(int hours, int minutes);

  /// No description provided for @navMovingStatus.
  ///
  /// In ja, this message translates to:
  /// **'移動中'**
  String get navMovingStatus;

  /// No description provided for @navMeetingDefaultSub.
  ///
  /// In ja, this message translates to:
  /// **'集合場所へ向かいましょう'**
  String get navMeetingDefaultSub;

  /// No description provided for @navMeetingStatus.
  ///
  /// In ja, this message translates to:
  /// **'集合'**
  String get navMeetingStatus;

  /// No description provided for @navArrivedDefaultSub.
  ///
  /// In ja, this message translates to:
  /// **'到着しました'**
  String get navArrivedDefaultSub;

  /// No description provided for @navArrivedStatus.
  ///
  /// In ja, this message translates to:
  /// **'到着'**
  String get navArrivedStatus;

  /// No description provided for @navGoalArrivedMain.
  ///
  /// In ja, this message translates to:
  /// **'{destination}'**
  String navGoalArrivedMain(String destination);

  /// No description provided for @navWaitingDefaultSub.
  ///
  /// In ja, this message translates to:
  /// **'時間まで待機しましょう'**
  String get navWaitingDefaultSub;

  /// No description provided for @navWaitingStatus.
  ///
  /// In ja, this message translates to:
  /// **'待機'**
  String get navWaitingStatus;

  /// No description provided for @navWalkHeadingMain.
  ///
  /// In ja, this message translates to:
  /// **'{destination}にむかう'**
  String navWalkHeadingMain(String destination);

  /// No description provided for @navWalkDistanceSub.
  ///
  /// In ja, this message translates to:
  /// **'{meters}m 徒歩'**
  String navWalkDistanceSub(double meters);

  /// No description provided for @navPositionCheckingMain.
  ///
  /// In ja, this message translates to:
  /// **'{rideTitle} 📍'**
  String navPositionCheckingMain(String rideTitle);

  /// No description provided for @navBusWaitingMain.
  ///
  /// In ja, this message translates to:
  /// **'待機中'**
  String get navBusWaitingMain;

  /// No description provided for @navPositionCheckingSub.
  ///
  /// In ja, this message translates to:
  /// **'📍'**
  String get navPositionCheckingSub;

  /// No description provided for @navBusPositionCheckingAtStopSub.
  ///
  /// In ja, this message translates to:
  /// **'{stopName} 📍'**
  String navBusPositionCheckingAtStopSub(String stopName);

  /// No description provided for @navWaitingToBoardStatus.
  ///
  /// In ja, this message translates to:
  /// **'乗車待ち'**
  String get navWaitingToBoardStatus;

  /// No description provided for @navSearchingStatus.
  ///
  /// In ja, this message translates to:
  /// **'検索中…'**
  String get navSearchingStatus;

  /// No description provided for @navApproachingBusMain.
  ///
  /// In ja, this message translates to:
  /// **'{rideTitle} {count}停留所前'**
  String navApproachingBusMain(String rideTitle, int count);

  /// No description provided for @navApproachingBusDistance.
  ///
  /// In ja, this message translates to:
  /// **'{count}停留所前'**
  String navApproachingBusDistance(int count);

  /// No description provided for @navApproachingRailMain.
  ///
  /// In ja, this message translates to:
  /// **'{rideTitle} {count}駅前'**
  String navApproachingRailMain(String rideTitle, int count);

  /// No description provided for @navApproachingRailDistance.
  ///
  /// In ja, this message translates to:
  /// **'{count}駅前'**
  String navApproachingRailDistance(int count);

  /// No description provided for @navNowAtSub.
  ///
  /// In ja, this message translates to:
  /// **'乗る場所:{placeName}'**
  String navNowAtSub(String placeName);

  /// No description provided for @navArrivedMain.
  ///
  /// In ja, this message translates to:
  /// **'到着'**
  String get navArrivedMain;

  /// No description provided for @navGetOffNextMain.
  ///
  /// In ja, this message translates to:
  /// **'次で降ります'**
  String get navGetOffNextMain;

  /// No description provided for @navStaleBusNotice.
  ///
  /// In ja, this message translates to:
  /// **'バスがどこかさがしています\n{movementText}（約{ageMinutes}分前）'**
  String navStaleBusNotice(String movementText, int ageMinutes);

  /// No description provided for @navStopId.
  ///
  /// In ja, this message translates to:
  /// **'停留所ID {stopId}'**
  String navStopId(String stopId);

  /// No description provided for @navUnknownStop.
  ///
  /// In ja, this message translates to:
  /// **'不明'**
  String get navUnknownStop;

  /// No description provided for @navMovingToward.
  ///
  /// In ja, this message translates to:
  /// **'{place}へ走行中'**
  String navMovingToward(String place);

  /// No description provided for @navStaleRailNotice.
  ///
  /// In ja, this message translates to:
  /// **'列車の位置情報を確認しています\n{place}（約{ageMinutes}分前）'**
  String navStaleRailNotice(String place, int ageMinutes);

  /// No description provided for @navUnknownStation.
  ///
  /// In ja, this message translates to:
  /// **'駅不明'**
  String get navUnknownStation;

  /// No description provided for @navTripEndedMain.
  ///
  /// In ja, this message translates to:
  /// **'終了'**
  String get navTripEndedMain;

  /// No description provided for @navTripEndedSub.
  ///
  /// In ja, this message translates to:
  /// **'お疲れ様でした'**
  String get navTripEndedSub;

  /// No description provided for @navTripEndedStatus.
  ///
  /// In ja, this message translates to:
  /// **'お出かけ終了'**
  String get navTripEndedStatus;

  /// No description provided for @navTripCancelledMain.
  ///
  /// In ja, this message translates to:
  /// **'中止'**
  String get navTripCancelledMain;

  /// No description provided for @navTripCancelledSub.
  ///
  /// In ja, this message translates to:
  /// **'グループは解散されました'**
  String get navTripCancelledSub;

  /// No description provided for @navTripCancelledStatus.
  ///
  /// In ja, this message translates to:
  /// **'中止'**
  String get navTripCancelledStatus;

  /// No description provided for @navDepartureCountdownMain.
  ///
  /// In ja, this message translates to:
  /// **'{leaveTime} 出発　あと{minutes}分'**
  String navDepartureCountdownMain(String leaveTime, int minutes);

  /// No description provided for @navDepartureLabel.
  ///
  /// In ja, this message translates to:
  /// **'出発'**
  String get navDepartureLabel;

  /// No description provided for @navDepartureRemaining.
  ///
  /// In ja, this message translates to:
  /// **'あと{minutes}分'**
  String navDepartureRemaining(int minutes);

  /// No description provided for @navWalkBoardingCountdown.
  ///
  /// In ja, this message translates to:
  /// **'乗車まで{minutes}分'**
  String navWalkBoardingCountdown(int minutes);

  /// No description provided for @navBoardingSub.
  ///
  /// In ja, this message translates to:
  /// **'{rideTime} {routeTitle} 乗車'**
  String navBoardingSub(String rideTime, String routeTitle);

  /// No description provided for @navBoardingPlannedSub.
  ///
  /// In ja, this message translates to:
  /// **'{rideTime} {routeTitle} 乗車予定'**
  String navBoardingPlannedSub(String rideTime, String routeTitle);

  /// No description provided for @navWalkToRideCountdownMain.
  ///
  /// In ja, this message translates to:
  /// **'{rideTime} {destination}にむかう　あと{minutes}分'**
  String navWalkToRideCountdownMain(
    String rideTime,
    String destination,
    int minutes,
  );

  /// No description provided for @navRealtimeUnavailableNotice.
  ///
  /// In ja, this message translates to:
  /// **'📍'**
  String get navRealtimeUnavailableNotice;

  /// No description provided for @navRealtimeRefreshingSemantics.
  ///
  /// In ja, this message translates to:
  /// **'リアルタイム位置情報を更新中'**
  String get navRealtimeRefreshingSemantics;

  /// No description provided for @scheduleNow.
  ///
  /// In ja, this message translates to:
  /// **'いま'**
  String get scheduleNow;

  /// No description provided for @scheduleNext.
  ///
  /// In ja, this message translates to:
  /// **'つぎ'**
  String get scheduleNext;

  /// No description provided for @scheduleLater.
  ///
  /// In ja, this message translates to:
  /// **'そのうち'**
  String get scheduleLater;

  /// No description provided for @waitTitle.
  ///
  /// In ja, this message translates to:
  /// **'待ち時間'**
  String get waitTitle;

  /// No description provided for @waitAt.
  ///
  /// In ja, this message translates to:
  /// **'{place} で待機'**
  String waitAt(String place);

  /// No description provided for @navRideDirection.
  ///
  /// In ja, this message translates to:
  /// **'{destination}方面'**
  String navRideDirection(String destination);

  /// No description provided for @navArrivalPlannedDestination.
  ///
  /// In ja, this message translates to:
  /// **'{destination} 到着予定'**
  String navArrivalPlannedDestination(String destination);

  /// No description provided for @navCompactRideArrival.
  ///
  /// In ja, this message translates to:
  /// **'{arrivalTime} · {destination}到着予定'**
  String navCompactRideArrival(String arrivalTime, String destination);

  /// No description provided for @navRideCurrentPlaceMain.
  ///
  /// In ja, this message translates to:
  /// **'{rideTitle} {placeName}'**
  String navRideCurrentPlaceMain(String rideTitle, String placeName);

  /// No description provided for @replanTitle.
  ///
  /// In ja, this message translates to:
  /// **'{place}から経路を見直す'**
  String replanTitle(String place);

  /// No description provided for @replanCompareFrom.
  ///
  /// In ja, this message translates to:
  /// **'{time}から利用できる経路を比較します'**
  String replanCompareFrom(String time);

  /// No description provided for @replanRefreshing.
  ///
  /// In ja, this message translates to:
  /// **'移動状況が変わったため、新しい到着見込みで経路を再検索しています…'**
  String get replanRefreshing;

  /// No description provided for @replanBlocked.
  ///
  /// In ja, this message translates to:
  /// **'現在の再探索起点を取得できません。状況が確認できるまで経路変更は確定できません。'**
  String get replanBlocked;

  /// No description provided for @replanCurrentPlan.
  ///
  /// In ja, this message translates to:
  /// **'現在の予定'**
  String get replanCurrentPlan;

  /// No description provided for @replanArrivalPlanned.
  ///
  /// In ja, this message translates to:
  /// **'{time} 到着予定'**
  String replanArrivalPlanned(String time);

  /// No description provided for @replanNewRouteCandidates.
  ///
  /// In ja, this message translates to:
  /// **'新しい経路の候補'**
  String get replanNewRouteCandidates;

  /// No description provided for @replanCandidate.
  ///
  /// In ja, this message translates to:
  /// **'候補{index}  {time}着'**
  String replanCandidate(int index, String time);

  /// No description provided for @replanNewRoute.
  ///
  /// In ja, this message translates to:
  /// **'新しい経路'**
  String get replanNewRoute;

  /// No description provided for @replanCompareOnly.
  ///
  /// In ja, this message translates to:
  /// **'いまは比較だけです。この画面を閉じても予定は変更されません。'**
  String get replanCompareOnly;

  /// No description provided for @replanKeepOriginal.
  ///
  /// In ja, this message translates to:
  /// **'元の経路を続ける'**
  String get replanKeepOriginal;

  /// No description provided for @replanApply.
  ///
  /// In ja, this message translates to:
  /// **'この経路に変更'**
  String get replanApply;

  /// No description provided for @replanUpdatedNotice.
  ///
  /// In ja, this message translates to:
  /// **'移動状況が変わったため、経路を更新しました。内容を確認してください。'**
  String get replanUpdatedNotice;

  /// No description provided for @replanApplyFailed.
  ///
  /// In ja, this message translates to:
  /// **'経路を変更できませんでした: {error}'**
  String replanApplyFailed(String error);

  /// No description provided for @replanRefreshFailed.
  ///
  /// In ja, this message translates to:
  /// **'最新の移動状況で経路を更新できませんでした: {error}'**
  String replanRefreshFailed(String error);

  /// No description provided for @replanRefreshAgain.
  ///
  /// In ja, this message translates to:
  /// **'もう一度更新'**
  String get replanRefreshAgain;

  /// No description provided for @replanTransfers.
  ///
  /// In ja, this message translates to:
  /// **'乗換え {count}回'**
  String replanTransfers(int count);

  /// No description provided for @replanNoRoute.
  ///
  /// In ja, this message translates to:
  /// **'この時刻から利用できる新しい経路が見つかりませんでした。'**
  String get replanNoRoute;

  /// No description provided for @replanUnknownTime.
  ///
  /// In ja, this message translates to:
  /// **'時刻不明'**
  String get replanUnknownTime;

  /// No description provided for @replanWalkOnly.
  ///
  /// In ja, this message translates to:
  /// **'徒歩のみ'**
  String get replanWalkOnly;

  /// No description provided for @fareSettingsTitle.
  ///
  /// In ja, this message translates to:
  /// **'設定'**
  String get fareSettingsTitle;

  /// No description provided for @fareSettingsHeading.
  ///
  /// In ja, this message translates to:
  /// **'運賃・乗車証'**
  String get fareSettingsHeading;

  /// No description provided for @fareSettingsDescription.
  ///
  /// In ja, this message translates to:
  /// **'利用する制度や所持乗車証を自分で選択します。住所・障害区分・年齢などから資格を自動判定しません。'**
  String get fareSettingsDescription;

  /// No description provided for @fareSettingsError.
  ///
  /// In ja, this message translates to:
  /// **'設定エラー: {error}'**
  String fareSettingsError(String error);

  /// No description provided for @fareOpenOtherSettings.
  ///
  /// In ja, this message translates to:
  /// **'その他の設定を開く'**
  String get fareOpenOtherSettings;

  /// No description provided for @fareOfficialInfo.
  ///
  /// In ja, this message translates to:
  /// **'公式情報を確認'**
  String get fareOfficialInfo;

  /// No description provided for @settlementNormal.
  ///
  /// In ja, this message translates to:
  /// **'通常払い'**
  String get settlementNormal;

  /// No description provided for @settlementReimbursementLong.
  ///
  /// In ja, this message translates to:
  /// **'いったん支払い・後日支給'**
  String get settlementReimbursementLong;

  /// No description provided for @farePolicyNormal.
  ///
  /// In ja, this message translates to:
  /// **'通常運賃'**
  String get farePolicyNormal;

  /// No description provided for @farePolicyTokyoMentalDisabilityPass.
  ///
  /// In ja, this message translates to:
  /// **'精神障害者都営交通乗車証'**
  String get farePolicyTokyoMentalDisabilityPass;

  /// No description provided for @exploreTitle.
  ///
  /// In ja, this message translates to:
  /// **'一本で行ける場所を探す'**
  String get exploreTitle;

  /// No description provided for @exploreDescription.
  ///
  /// In ja, this message translates to:
  /// **'現在地から乗り換えなしで行ける\n都営交通の駅・バス停を探します。'**
  String get exploreDescription;

  /// No description provided for @exploreNearbyButton.
  ///
  /// In ja, this message translates to:
  /// **'周辺を探索する'**
  String get exploreNearbyButton;

  /// No description provided for @exploreStartPrompt.
  ///
  /// In ja, this message translates to:
  /// **'ボタンを押して検索を開始してください'**
  String get exploreStartPrompt;

  /// No description provided for @exploreNoNearbyStops.
  ///
  /// In ja, this message translates to:
  /// **'近くにバス停が見つかりませんでした'**
  String get exploreNoNearbyStops;

  /// No description provided for @exploreSearching.
  ///
  /// In ja, this message translates to:
  /// **'検索中...'**
  String get exploreSearching;

  /// No description provided for @exploreContentLoading.
  ///
  /// In ja, this message translates to:
  /// **'みつける情報を読み込み中...'**
  String get exploreContentLoading;

  /// No description provided for @exploreSearchFailed.
  ///
  /// In ja, this message translates to:
  /// **'検索に失敗しました: {error}'**
  String exploreSearchFailed(String error);

  /// No description provided for @exploreContentLoadFailed.
  ///
  /// In ja, this message translates to:
  /// **'みつける情報の読み込みに失敗しました: {error}'**
  String exploreContentLoadFailed(String error);

  /// No description provided for @exploreNearestStop.
  ///
  /// In ja, this message translates to:
  /// **'最寄り: {name}'**
  String exploreNearestStop(String name);

  /// No description provided for @exploreDistanceFromCurrent.
  ///
  /// In ja, this message translates to:
  /// **'現在地から約{meters}m'**
  String exploreDistanceFromCurrent(int meters);

  /// No description provided for @exploreReachableCount.
  ///
  /// In ja, this message translates to:
  /// **'{count}箇所の駅・バス停へ一本で行けます'**
  String exploreReachableCount(int count);

  /// No description provided for @exploreRouteLabel.
  ///
  /// In ja, this message translates to:
  /// **'系統: {route}'**
  String exploreRouteLabel(String route);

  /// No description provided for @languageSettingsTitle.
  ///
  /// In ja, this message translates to:
  /// **'言語'**
  String get languageSettingsTitle;

  /// No description provided for @languageSystem.
  ///
  /// In ja, this message translates to:
  /// **'端末の設定に合わせる'**
  String get languageSystem;

  /// No description provided for @languageSaveFailed.
  ///
  /// In ja, this message translates to:
  /// **'言語設定を保存できませんでした: {error}'**
  String languageSaveFailed(String error);

  /// No description provided for @scheduleWalkTo.
  ///
  /// In ja, this message translates to:
  /// **'{destination}まで歩く{duration}'**
  String scheduleWalkTo(String destination, String duration);

  /// No description provided for @scheduleBoardAt.
  ///
  /// In ja, this message translates to:
  /// **'{place}で乗車'**
  String scheduleBoardAt(String place);

  /// No description provided for @scheduleArriveAt.
  ///
  /// In ja, this message translates to:
  /// **'{place}に到着'**
  String scheduleArriveAt(String place);

  /// No description provided for @currentLocationLabel.
  ///
  /// In ja, this message translates to:
  /// **'現在地'**
  String get currentLocationLabel;

  /// No description provided for @currentLocationSetLabel.
  ///
  /// In ja, this message translates to:
  /// **'現在地(設定)'**
  String get currentLocationSetLabel;

  /// No description provided for @mapLongPress.
  ///
  /// In ja, this message translates to:
  /// **'長押しで地点を選択'**
  String get mapLongPress;

  /// No description provided for @mapConfirm.
  ///
  /// In ja, this message translates to:
  /// **'この地点を決定'**
  String get mapConfirm;

  /// No description provided for @experienceAround.
  ///
  /// In ja, this message translates to:
  /// **'{name}周辺'**
  String experienceAround(String name);

  /// No description provided for @experienceLoadFailed.
  ///
  /// In ja, this message translates to:
  /// **'周辺情報を取得できませんでした'**
  String get experienceLoadFailed;

  /// No description provided for @experienceEmpty.
  ///
  /// In ja, this message translates to:
  /// **'おすすめのスポットが見つかりませんでした'**
  String get experienceEmpty;

  /// No description provided for @experienceCentralStop.
  ///
  /// In ja, this message translates to:
  /// **'中心となるバス停: {name}'**
  String experienceCentralStop(String name);

  /// No description provided for @experienceSpotCount.
  ///
  /// In ja, this message translates to:
  /// **'{count}箇所のスポットが含まれます'**
  String experienceSpotCount(int count);

  /// No description provided for @experienceGoHere.
  ///
  /// In ja, this message translates to:
  /// **'ここに行く'**
  String get experienceGoHere;

  /// No description provided for @experienceFindNearbyReviews.
  ///
  /// In ja, this message translates to:
  /// **'Google マップで周辺の口コミを探す'**
  String get experienceFindNearbyReviews;

  /// No description provided for @experienceNearbyReviewsHint.
  ///
  /// In ja, this message translates to:
  /// **'地図上の施設を選ぶと、その施設の口コミを確認できます。'**
  String get experienceNearbyReviewsHint;

  /// No description provided for @experienceMemo.
  ///
  /// In ja, this message translates to:
  /// **'みつけるメモ'**
  String get experienceMemo;

  /// No description provided for @experienceSurroundings.
  ///
  /// In ja, this message translates to:
  /// **'周辺のようす'**
  String get experienceSurroundings;

  /// No description provided for @experienceTagWater.
  ///
  /// In ja, this message translates to:
  /// **'川沿い'**
  String get experienceTagWater;

  /// No description provided for @experienceTagPark.
  ///
  /// In ja, this message translates to:
  /// **'公園'**
  String get experienceTagPark;

  /// No description provided for @experienceTagShopping.
  ///
  /// In ja, this message translates to:
  /// **'商店街'**
  String get experienceTagShopping;

  /// No description provided for @experienceTagHistory.
  ///
  /// In ja, this message translates to:
  /// **'歴史'**
  String get experienceTagHistory;

  /// No description provided for @experienceWaterPark.
  ///
  /// In ja, this message translates to:
  /// **'川沿いをのんびり散歩できるエリア'**
  String get experienceWaterPark;

  /// No description provided for @experienceShopping.
  ///
  /// In ja, this message translates to:
  /// **'昔ながらの商店街をぶらぶら楽しめる'**
  String get experienceShopping;

  /// No description provided for @experienceHistory.
  ///
  /// In ja, this message translates to:
  /// **'寺社が点在する落ち着いた下町エリア'**
  String get experienceHistory;

  /// No description provided for @experiencePark.
  ///
  /// In ja, this message translates to:
  /// **'近所で気軽にひと休みできるエリア'**
  String get experiencePark;

  /// No description provided for @experienceResidential.
  ///
  /// In ja, this message translates to:
  /// **'静かな住宅エリアを感じられる'**
  String get experienceResidential;

  /// No description provided for @settingsUserInfo.
  ///
  /// In ja, this message translates to:
  /// **'ユーザー情報'**
  String get settingsUserInfo;

  /// No description provided for @settingsUserName.
  ///
  /// In ja, this message translates to:
  /// **'ユーザー名'**
  String get settingsUserName;

  /// No description provided for @settingsChangeUserName.
  ///
  /// In ja, this message translates to:
  /// **'ユーザー名の変更'**
  String get settingsChangeUserName;

  /// No description provided for @settingsNewName.
  ///
  /// In ja, this message translates to:
  /// **'新しい名前'**
  String get settingsNewName;

  /// No description provided for @settingsSave.
  ///
  /// In ja, this message translates to:
  /// **'保存'**
  String get settingsSave;

  /// No description provided for @settingsGuest.
  ///
  /// In ja, this message translates to:
  /// **'ゲスト'**
  String get settingsGuest;

  /// No description provided for @settingsJoinTrip.
  ///
  /// In ja, this message translates to:
  /// **'おでかけに参加'**
  String get settingsJoinTrip;

  /// No description provided for @settingsJoinTripDescription.
  ///
  /// In ja, this message translates to:
  /// **'参加コードを入力'**
  String get settingsJoinTripDescription;

  /// No description provided for @settingsJoinCodeTitle.
  ///
  /// In ja, this message translates to:
  /// **'参加コードを入力'**
  String get settingsJoinCodeTitle;

  /// No description provided for @settingsJoinCodeHint.
  ///
  /// In ja, this message translates to:
  /// **'6桁の参加コード'**
  String get settingsJoinCodeHint;

  /// No description provided for @settingsJoinCodeInvalid.
  ///
  /// In ja, this message translates to:
  /// **'6桁の数字を入力してください'**
  String get settingsJoinCodeInvalid;

  /// No description provided for @settingsJoin.
  ///
  /// In ja, this message translates to:
  /// **'参加'**
  String get settingsJoin;

  /// No description provided for @settingsUserId.
  ///
  /// In ja, this message translates to:
  /// **'ユーザーID'**
  String get settingsUserId;

  /// No description provided for @settingsLoading.
  ///
  /// In ja, this message translates to:
  /// **'読み込み中...'**
  String get settingsLoading;

  /// No description provided for @settingsIdCopied.
  ///
  /// In ja, this message translates to:
  /// **'IDをコピーしました'**
  String get settingsIdCopied;

  /// No description provided for @settingsEnableStaff.
  ///
  /// In ja, this message translates to:
  /// **'職員・管理者向け機能を有効にする'**
  String get settingsEnableStaff;

  /// No description provided for @settingsStaffDescription.
  ///
  /// In ja, this message translates to:
  /// **'報告書作成や詳細な管理機能を表示します'**
  String get settingsStaffDescription;

  /// No description provided for @settingsManualLocation.
  ///
  /// In ja, this message translates to:
  /// **'現在地を手動入力'**
  String get settingsManualLocation;

  /// No description provided for @settingsSearchLocation.
  ///
  /// In ja, this message translates to:
  /// **'位置を検索して設定'**
  String get settingsSearchLocation;

  /// No description provided for @settingsCurrentCoordinates.
  ///
  /// In ja, this message translates to:
  /// **'現在の設定: {latitude}, {longitude}'**
  String settingsCurrentCoordinates(String latitude, String longitude);

  /// No description provided for @settingsUsingGps.
  ///
  /// In ja, this message translates to:
  /// **'現在の設定: GPSの値を使用中'**
  String get settingsUsingGps;

  /// No description provided for @settingsResetGps.
  ///
  /// In ja, this message translates to:
  /// **'クリアしてGPSに戻す'**
  String get settingsResetGps;

  /// No description provided for @settingsAdminMenu.
  ///
  /// In ja, this message translates to:
  /// **'デバッグ・管理者メニュー'**
  String get settingsAdminMenu;

  /// No description provided for @settingsTimeOffset.
  ///
  /// In ja, this message translates to:
  /// **'時間オフセット設定'**
  String get settingsTimeOffset;

  /// No description provided for @settingsTimeOffsetDescription.
  ///
  /// In ja, this message translates to:
  /// **'現在時刻を指定した時間だけずらします（デバッグ用）'**
  String get settingsTimeOffsetDescription;

  /// No description provided for @settingsHours.
  ///
  /// In ja, this message translates to:
  /// **'時間'**
  String get settingsHours;

  /// No description provided for @settingsMinutes.
  ///
  /// In ja, this message translates to:
  /// **'分'**
  String get settingsMinutes;

  /// No description provided for @settingsReset.
  ///
  /// In ja, this message translates to:
  /// **'リセット'**
  String get settingsReset;

  /// No description provided for @settingsApply.
  ///
  /// In ja, this message translates to:
  /// **'設定'**
  String get settingsApply;

  /// No description provided for @settingsNoTimeOffset.
  ///
  /// In ja, this message translates to:
  /// **'設定なし（現在時刻: {time}）'**
  String settingsNoTimeOffset(String time);

  /// No description provided for @settingsTimeOffsetSummary.
  ///
  /// In ja, this message translates to:
  /// **'オフセット: {hours}時間 {minutes}分\n設定後の時刻: {time}'**
  String settingsTimeOffsetSummary(String hours, String minutes, String time);

  /// No description provided for @settingsCreateDebugTrip.
  ///
  /// In ja, this message translates to:
  /// **'デバッグ: 東墨田三丁目〜中居堀の経路を作成'**
  String get settingsCreateDebugTrip;

  /// No description provided for @settingsDebugTripDescription.
  ///
  /// In ja, this message translates to:
  /// **'行き: 15分後、帰り: 2時間後\n東墨田三丁目 ⇔ 中居堀'**
  String get settingsDebugTripDescription;

  /// No description provided for @settingsCreatingDebugTrip.
  ///
  /// In ja, this message translates to:
  /// **'デバッグ用のおでかけを作成中...'**
  String get settingsCreatingDebugTrip;

  /// No description provided for @settingsDebugOutboundNotFound.
  ///
  /// In ja, this message translates to:
  /// **'行きの経路が見つかりません'**
  String get settingsDebugOutboundNotFound;

  /// No description provided for @settingsDebugInboundNotFound.
  ///
  /// In ja, this message translates to:
  /// **'帰りの経路が見つかりません'**
  String get settingsDebugInboundNotFound;

  /// No description provided for @settingsDeleteAllTrips.
  ///
  /// In ja, this message translates to:
  /// **'【危険】全おでかけデータ削除'**
  String get settingsDeleteAllTrips;

  /// No description provided for @settingsDeleteAllTripsDescription.
  ///
  /// In ja, this message translates to:
  /// **'Firestoreのtripsコレクションを空にします'**
  String get settingsDeleteAllTripsDescription;

  /// No description provided for @settingsDeleteAllTitle.
  ///
  /// In ja, this message translates to:
  /// **'全データ削除'**
  String get settingsDeleteAllTitle;

  /// No description provided for @settingsDeleteAllConfirmation.
  ///
  /// In ja, this message translates to:
  /// **'全ての「おでかけ」データを削除します。\n本当によろしいですか？\nこの操作は取り消せません。'**
  String get settingsDeleteAllConfirmation;

  /// No description provided for @settingsDeleting.
  ///
  /// In ja, this message translates to:
  /// **'削除中...'**
  String get settingsDeleting;

  /// No description provided for @settingsAllTripsDeleted.
  ///
  /// In ja, this message translates to:
  /// **'全てのデータを削除しました'**
  String get settingsAllTripsDeleted;

  /// No description provided for @settingsOpenAsLeader.
  ///
  /// In ja, this message translates to:
  /// **'最新の旅を「リーダー」として開く'**
  String get settingsOpenAsLeader;

  /// No description provided for @settingsOpenAsLeaderDescription.
  ///
  /// In ja, this message translates to:
  /// **'最後に作成されたおでかけの管理画面を表示'**
  String get settingsOpenAsLeaderDescription;

  /// No description provided for @settingsTripReports.
  ///
  /// In ja, this message translates to:
  /// **'おでかけ一覧・実施報告書'**
  String get settingsTripReports;

  /// No description provided for @settingsTripReportsDescription.
  ///
  /// In ja, this message translates to:
  /// **'過去の旅の確認と報告書作成'**
  String get settingsTripReportsDescription;

  /// No description provided for @settingsOpenAsMember.
  ///
  /// In ja, this message translates to:
  /// **'最新の旅を「メンバー」として開く'**
  String get settingsOpenAsMember;

  /// No description provided for @settingsOpenAsMemberDescription.
  ///
  /// In ja, this message translates to:
  /// **'最後に作成されたおでかけの参加者画面を表示'**
  String get settingsOpenAsMemberDescription;

  /// No description provided for @settingsNoTrip.
  ///
  /// In ja, this message translates to:
  /// **'おでかけが見つかりません。まずは作成してください。'**
  String get settingsNoTrip;

  /// No description provided for @settingsMemberModeEnabled.
  ///
  /// In ja, this message translates to:
  /// **'メンバーモードに切り替わりました'**
  String get settingsMemberModeEnabled;

  /// No description provided for @settingsNoJoinableTrip.
  ///
  /// In ja, this message translates to:
  /// **'参加可能なおでかけが見つかりません'**
  String get settingsNoJoinableTrip;

  /// No description provided for @replanPrepareFailed.
  ///
  /// In ja, this message translates to:
  /// **'経路見直しの準備に失敗しました: {error}'**
  String replanPrepareFailed(String error);

  /// No description provided for @groupTripStartChecking.
  ///
  /// In ja, this message translates to:
  /// **'おでかけ開始状況を確認中…'**
  String get groupTripStartChecking;

  /// No description provided for @groupReplanLeaderNotice.
  ///
  /// In ja, this message translates to:
  /// **'グループの経路変更はリーダーだけが確定できます。'**
  String get groupReplanLeaderNotice;

  /// No description provided for @groupScheduleManualNotice.
  ///
  /// In ja, this message translates to:
  /// **'予定時刻の変更は経路を変更せず、以降の予定時刻だけをずらします。'**
  String get groupScheduleManualNotice;

  /// No description provided for @groupReplanTitle.
  ///
  /// In ja, this message translates to:
  /// **'グループの経路を見直す'**
  String get groupReplanTitle;

  /// No description provided for @groupReplanDescription.
  ///
  /// In ja, this message translates to:
  /// **'現在地と移動状況から新しい経路を比較できます。変更を確定できるのはリーダーだけです。'**
  String get groupReplanDescription;

  /// No description provided for @groupScheduleUpdating.
  ///
  /// In ja, this message translates to:
  /// **'予定を更新中…'**
  String get groupScheduleUpdating;

  /// No description provided for @groupScheduleShift.
  ///
  /// In ja, this message translates to:
  /// **'以降の予定を{minutes}分ずらす'**
  String groupScheduleShift(int minutes);

  /// No description provided for @groupSchedulePrepareFailed.
  ///
  /// In ja, this message translates to:
  /// **'予定変更の準備に失敗しました: {error}'**
  String groupSchedulePrepareFailed(String error);

  /// No description provided for @groupScheduleShiftQuestion.
  ///
  /// In ja, this message translates to:
  /// **'以降の予定を{minutes}分ずらしますか？'**
  String groupScheduleShiftQuestion(int minutes);

  /// No description provided for @groupScheduleShiftScope.
  ///
  /// In ja, this message translates to:
  /// **'現在より後の予定時刻をまとめて変更します。経路自体は変更しません。'**
  String get groupScheduleShiftScope;

  /// No description provided for @groupScheduleShiftAction.
  ///
  /// In ja, this message translates to:
  /// **'{minutes}分ずらす'**
  String groupScheduleShiftAction(int minutes);

  /// No description provided for @groupScheduleEstimateChanged.
  ///
  /// In ja, this message translates to:
  /// **'確認中に到着見込みが変わりました。もう一度確認してください。'**
  String get groupScheduleEstimateChanged;

  /// No description provided for @groupScheduleUserUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'予定変更を行うユーザーIDを取得できません'**
  String get groupScheduleUserUnavailable;

  /// No description provided for @groupScheduleShifted.
  ///
  /// In ja, this message translates to:
  /// **'以降の予定を{minutes}分ずらしました'**
  String groupScheduleShifted(int minutes);

  /// No description provided for @groupScheduleShiftFailed.
  ///
  /// In ja, this message translates to:
  /// **'予定を変更できませんでした: {error}'**
  String groupScheduleShiftFailed(String error);

  /// No description provided for @routeMapUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'経路を地図に表示できません'**
  String get routeMapUnavailable;

  /// No description provided for @routeMapStart.
  ///
  /// In ja, this message translates to:
  /// **'出発地'**
  String get routeMapStart;

  /// No description provided for @routeMapExpand.
  ///
  /// In ja, this message translates to:
  /// **'地図を拡大'**
  String get routeMapExpand;

  /// No description provided for @routeMapEnd.
  ///
  /// In ja, this message translates to:
  /// **'目的地'**
  String get routeMapEnd;

  /// No description provided for @replanMapAnchor.
  ///
  /// In ja, this message translates to:
  /// **'経路見直し地点'**
  String get replanMapAnchor;

  /// No description provided for @replanReviewAction.
  ///
  /// In ja, this message translates to:
  /// **'経路を見直す'**
  String get replanReviewAction;

  /// No description provided for @replanSearching.
  ///
  /// In ja, this message translates to:
  /// **'新しい経路を検索中…'**
  String get replanSearching;

  /// No description provided for @replanSearchStateChanged.
  ///
  /// In ja, this message translates to:
  /// **'検索中に移動状況が変わりました。もう一度「経路を見直す」を押してください。'**
  String get replanSearchStateChanged;

  /// No description provided for @replanTripUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'現在のTripを取得できません'**
  String get replanTripUnavailable;

  /// No description provided for @replanAppliedFrom.
  ///
  /// In ja, this message translates to:
  /// **'{place}からの新しい経路に変更しました'**
  String replanAppliedFrom(String place);

  /// No description provided for @replanSearchFailed.
  ///
  /// In ja, this message translates to:
  /// **'新しい経路を検索できませんでした: {error}'**
  String replanSearchFailed(String error);

  /// No description provided for @replanPreviewStateChanged.
  ///
  /// In ja, this message translates to:
  /// **'比較表示中に移動状況が変わりました。最新の経路へ更新してから選び直してください。'**
  String get replanPreviewStateChanged;

  /// No description provided for @replanUserUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'経路変更を行うユーザーIDを取得できません'**
  String get replanUserUnavailable;

  /// No description provided for @groupReplanUnavailableHere.
  ///
  /// In ja, this message translates to:
  /// **'この画面からグループ経路は変更できません'**
  String get groupReplanUnavailableHere;

  /// No description provided for @groupReplanLeaderOnly.
  ///
  /// In ja, this message translates to:
  /// **'グループの経路を変更できるのはリーダーだけです'**
  String get groupReplanLeaderOnly;

  /// No description provided for @groupGuideTitle.
  ///
  /// In ja, this message translates to:
  /// **'おでかけのしおり'**
  String get groupGuideTitle;

  /// No description provided for @groupGuideButton.
  ///
  /// In ja, this message translates to:
  /// **'しおり'**
  String get groupGuideButton;

  /// No description provided for @groupJoinCode.
  ///
  /// In ja, this message translates to:
  /// **'参加コード'**
  String get groupJoinCode;

  /// No description provided for @groupJoinCodeCopied.
  ///
  /// In ja, this message translates to:
  /// **'参加コードをコピーしました'**
  String get groupJoinCodeCopied;

  /// No description provided for @groupBasicInfo.
  ///
  /// In ja, this message translates to:
  /// **'基本情報'**
  String get groupBasicInfo;

  /// No description provided for @groupLeader.
  ///
  /// In ja, this message translates to:
  /// **'リーダー'**
  String get groupLeader;

  /// No description provided for @groupDate.
  ///
  /// In ja, this message translates to:
  /// **'実施日'**
  String get groupDate;

  /// No description provided for @groupParticipants.
  ///
  /// In ja, this message translates to:
  /// **'参加者'**
  String get groupParticipants;

  /// No description provided for @groupGuideSchedule.
  ///
  /// In ja, this message translates to:
  /// **'しおり (予定)'**
  String get groupGuideSchedule;

  /// No description provided for @groupEdit.
  ///
  /// In ja, this message translates to:
  /// **'おでかけ編集'**
  String get groupEdit;

  /// No description provided for @groupLoadFailed.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを読み込めませんでした: {error}'**
  String groupLoadFailed(String error);

  /// No description provided for @groupNotFound.
  ///
  /// In ja, this message translates to:
  /// **'おでかけが見つかりません'**
  String get groupNotFound;

  /// No description provided for @groupNotActive.
  ///
  /// In ja, this message translates to:
  /// **'移動中ではありません: {phase}'**
  String groupNotActive(String phase);

  /// No description provided for @groupLeaderTraveling.
  ///
  /// In ja, this message translates to:
  /// **'リーダー移動中'**
  String get groupLeaderTraveling;

  /// No description provided for @groupManagement.
  ///
  /// In ja, this message translates to:
  /// **'おでかけ管理'**
  String get groupManagement;

  /// No description provided for @groupTodaySchedule.
  ///
  /// In ja, this message translates to:
  /// **'今日の予定'**
  String get groupTodaySchedule;

  /// No description provided for @groupCompletedCount.
  ///
  /// In ja, this message translates to:
  /// **'完了 {count} 件'**
  String groupCompletedCount(int count);

  /// No description provided for @groupScheduleAllCompleted.
  ///
  /// In ja, this message translates to:
  /// **'すべての予定を完了しました。'**
  String get groupScheduleAllCompleted;

  /// No description provided for @groupOpenManagement.
  ///
  /// In ja, this message translates to:
  /// **'おでかけ管理を開く'**
  String get groupOpenManagement;

  /// No description provided for @groupArrivedTitle.
  ///
  /// In ja, this message translates to:
  /// **'目的地に到着'**
  String get groupArrivedTitle;

  /// No description provided for @groupArrivedQuestion.
  ///
  /// In ja, this message translates to:
  /// **'往路（行き）が完了しましたか？\n「はい」を押すと、帰りのナビゲーションが準備されます。'**
  String get groupArrivedQuestion;

  /// No description provided for @groupNo.
  ///
  /// In ja, this message translates to:
  /// **'いいえ'**
  String get groupNo;

  /// No description provided for @groupYes.
  ///
  /// In ja, this message translates to:
  /// **'はい'**
  String get groupYes;

  /// No description provided for @groupArrivalRecorded.
  ///
  /// In ja, this message translates to:
  /// **'到着を記録しました。帰りもお気をつけて！'**
  String get groupArrivalRecorded;

  /// No description provided for @groupUpdateFailed.
  ///
  /// In ja, this message translates to:
  /// **'更新に失敗しました: {error}'**
  String groupUpdateFailed(String error);

  /// No description provided for @groupEndTitle.
  ///
  /// In ja, this message translates to:
  /// **'おでかけ終了'**
  String get groupEndTitle;

  /// No description provided for @groupEndQuestion.
  ///
  /// In ja, this message translates to:
  /// **'本当に終了しますか？\nメンバーの画面も「終了」に切り替わります。'**
  String get groupEndQuestion;

  /// No description provided for @groupEndAction.
  ///
  /// In ja, this message translates to:
  /// **'終了する'**
  String get groupEndAction;

  /// No description provided for @groupEnded.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを終了しました'**
  String get groupEnded;

  /// No description provided for @groupEndFailed.
  ///
  /// In ja, this message translates to:
  /// **'終了処理に失敗しました: {error}'**
  String groupEndFailed(String error);

  /// No description provided for @groupUpdating.
  ///
  /// In ja, this message translates to:
  /// **'更新中…'**
  String get groupUpdating;

  /// No description provided for @groupArriveAndReturn.
  ///
  /// In ja, this message translates to:
  /// **'目的地に到着（帰り支度）'**
  String get groupArriveAndReturn;

  /// No description provided for @groupEndTrip.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを終了する'**
  String get groupEndTrip;

  /// No description provided for @groupReplanExplanation.
  ///
  /// In ja, this message translates to:
  /// **'乗車前は保存済みの経路出発地点、移動中は確認できた駅・停留所を基準に、目的地までの経路を現在の時刻で再検索します。'**
  String get groupReplanExplanation;

  /// No description provided for @groupMemberReplanNotice.
  ///
  /// In ja, this message translates to:
  /// **'経路変更はリーダーだけが確定できます。必要ならリーダーに確認してください。'**
  String get groupMemberReplanNotice;

  /// No description provided for @groupMemberScheduleNotice.
  ///
  /// In ja, this message translates to:
  /// **'予定の変更はリーダーが行います。必要ならリーダーに確認してください。'**
  String get groupMemberScheduleNotice;

  /// No description provided for @groupNotifyQuestion.
  ///
  /// In ja, this message translates to:
  /// **'引率者に通知を送りますか?'**
  String get groupNotifyQuestion;

  /// No description provided for @groupNotified.
  ///
  /// In ja, this message translates to:
  /// **'引率者に通知しました!'**
  String get groupNotified;

  /// No description provided for @groupNotify.
  ///
  /// In ja, this message translates to:
  /// **'通知する'**
  String get groupNotify;

  /// No description provided for @groupMemberMode.
  ///
  /// In ja, this message translates to:
  /// **'おでかけモード'**
  String get groupMemberMode;

  /// No description provided for @groupMemberView.
  ///
  /// In ja, this message translates to:
  /// **'参加者画面を見る'**
  String get groupMemberView;

  /// No description provided for @groupMemberViewHint.
  ///
  /// In ja, this message translates to:
  /// **'参加者に表示されている現在の案内を確認'**
  String get groupMemberViewHint;

  /// No description provided for @groupMemberPreview.
  ///
  /// In ja, this message translates to:
  /// **'参加者画面'**
  String get groupMemberPreview;

  /// No description provided for @groupBackToLeader.
  ///
  /// In ja, this message translates to:
  /// **'管理画面に戻る'**
  String get groupBackToLeader;

  /// No description provided for @groupExitMode.
  ///
  /// In ja, this message translates to:
  /// **'モード終了'**
  String get groupExitMode;

  /// No description provided for @groupExitQuestion.
  ///
  /// In ja, this message translates to:
  /// **'通常モードに戻りますか?'**
  String get groupExitQuestion;

  /// No description provided for @groupHelpNotice.
  ///
  /// In ja, this message translates to:
  /// **'困ったときは「ヘルプ／連絡する」を押してください。音声で読み上げます。'**
  String get groupHelpNotice;

  /// No description provided for @groupHelp.
  ///
  /// In ja, this message translates to:
  /// **'ヘルプ'**
  String get groupHelp;

  /// No description provided for @groupHelpContact.
  ///
  /// In ja, this message translates to:
  /// **'ヘルプ / 連絡'**
  String get groupHelpContact;

  /// No description provided for @groupReturnNormal.
  ///
  /// In ja, this message translates to:
  /// **'通常モードに戻る'**
  String get groupReturnNormal;

  /// No description provided for @groupScheduleEdit.
  ///
  /// In ja, this message translates to:
  /// **'予定を編集'**
  String get groupScheduleEdit;

  /// No description provided for @groupScheduleAdd.
  ///
  /// In ja, this message translates to:
  /// **'予定を追加'**
  String get groupScheduleAdd;

  /// No description provided for @groupScheduleOnsite.
  ///
  /// In ja, this message translates to:
  /// **'現地での予定'**
  String get groupScheduleOnsite;

  /// No description provided for @groupScheduleOnsiteEmpty.
  ///
  /// In ja, this message translates to:
  /// **'現地での予定はまだありません'**
  String get groupScheduleOnsiteEmpty;

  /// No description provided for @groupScheduleRouteManaged.
  ///
  /// In ja, this message translates to:
  /// **'交通部分は経路から自動作成されます'**
  String get groupScheduleRouteManaged;

  /// No description provided for @groupScheduleTitleRequired.
  ///
  /// In ja, this message translates to:
  /// **'タイトルを入力してください'**
  String get groupScheduleTitleRequired;

  /// No description provided for @groupScheduleOnsiteWindow.
  ///
  /// In ja, this message translates to:
  /// **'{start}〜{end} の間で予定を追加できます'**
  String groupScheduleOnsiteWindow(String start, String end);

  /// No description provided for @groupScheduleOnsiteWindowError.
  ///
  /// In ja, this message translates to:
  /// **'現地の予定は {start}〜{end} の間にしてください'**
  String groupScheduleOnsiteWindowError(String start, String end);

  /// No description provided for @groupScheduleRouteSummary.
  ///
  /// In ja, this message translates to:
  /// **'{start} → {end} ・ {count}件'**
  String groupScheduleRouteSummary(String start, String end, int count);

  /// No description provided for @groupScheduleAdditionalRoute.
  ///
  /// In ja, this message translates to:
  /// **'移動 {number}'**
  String groupScheduleAdditionalRoute(int number);

  /// No description provided for @groupTimeLabel.
  ///
  /// In ja, this message translates to:
  /// **'時刻: {time}'**
  String groupTimeLabel(String time);

  /// No description provided for @groupOutbound.
  ///
  /// In ja, this message translates to:
  /// **'行き'**
  String get groupOutbound;

  /// No description provided for @groupInbound.
  ///
  /// In ja, this message translates to:
  /// **'帰り'**
  String get groupInbound;

  /// No description provided for @groupScheduleTitleField.
  ///
  /// In ja, this message translates to:
  /// **'タイトル'**
  String get groupScheduleTitleField;

  /// No description provided for @groupScheduleDetailsField.
  ///
  /// In ja, this message translates to:
  /// **'詳細 (任意)'**
  String get groupScheduleDetailsField;

  /// No description provided for @groupScheduleLegField.
  ///
  /// In ja, this message translates to:
  /// **'区間'**
  String get groupScheduleLegField;

  /// No description provided for @groupAdd.
  ///
  /// In ja, this message translates to:
  /// **'追加'**
  String get groupAdd;

  /// No description provided for @groupSchedule.
  ///
  /// In ja, this message translates to:
  /// **'スケジュール'**
  String get groupSchedule;

  /// No description provided for @groupScheduleDeleteQuestion.
  ///
  /// In ja, this message translates to:
  /// **'削除しますか？'**
  String get groupScheduleDeleteQuestion;

  /// No description provided for @groupScheduleDeleteDescription.
  ///
  /// In ja, this message translates to:
  /// **'「{title}」をスケジュールから削除します。'**
  String groupScheduleDeleteDescription(String title);

  /// No description provided for @groupTripList.
  ///
  /// In ja, this message translates to:
  /// **'お出かけ一覧'**
  String get groupTripList;

  /// No description provided for @groupTripListEmpty.
  ///
  /// In ja, this message translates to:
  /// **'お出かけの記録がありません'**
  String get groupTripListEmpty;

  /// No description provided for @groupSoloSummary.
  ///
  /// In ja, this message translates to:
  /// **'{date} - 移動'**
  String groupSoloSummary(String date);

  /// No description provided for @groupTripSummary.
  ///
  /// In ja, this message translates to:
  /// **'{date} - おでかけ・{count}名参加'**
  String groupTripSummary(String date, int count);

  /// No description provided for @groupNoScheduleInfo.
  ///
  /// In ja, this message translates to:
  /// **'日程情報がありません'**
  String get groupNoScheduleInfo;

  /// No description provided for @groupStarted.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを開始しました'**
  String get groupStarted;

  /// No description provided for @groupStartFailed.
  ///
  /// In ja, this message translates to:
  /// **'開始に失敗しました: {error}'**
  String groupStartFailed(String error);

  /// No description provided for @groupReplanQuestion.
  ///
  /// In ja, this message translates to:
  /// **'経路を見直しますか？'**
  String get groupReplanQuestion;

  /// No description provided for @groupLateStartDescription.
  ///
  /// In ja, this message translates to:
  /// **'予定より{minutes}分遅れて開始しました。\n\n電車・バスの時刻を予定差ぶん横にずらすことはせず、必要なら現在時刻と経路上の出発地点を基準に経路を再検索します。'**
  String groupLateStartDescription(int minutes);

  /// No description provided for @groupContinue.
  ///
  /// In ja, this message translates to:
  /// **'そのまま続行'**
  String get groupContinue;

  /// No description provided for @groupCancelTooltip.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを中止'**
  String get groupCancelTooltip;

  /// No description provided for @groupTripTo.
  ///
  /// In ja, this message translates to:
  /// **'{destination}へのおでかけ'**
  String groupTripTo(String destination);

  /// No description provided for @groupCodeHint.
  ///
  /// In ja, this message translates to:
  /// **'いつでも確認・コピーできます'**
  String get groupCodeHint;

  /// No description provided for @groupCopy.
  ///
  /// In ja, this message translates to:
  /// **'コピー'**
  String get groupCopy;

  /// No description provided for @groupChangeReturnTime.
  ///
  /// In ja, this message translates to:
  /// **'帰りの時間を変更'**
  String get groupChangeReturnTime;

  /// No description provided for @groupReturnDelayedHint.
  ///
  /// In ja, this message translates to:
  /// **'予定より遅れている場合はこちら'**
  String get groupReturnDelayedHint;

  /// No description provided for @groupReturnUpdated.
  ///
  /// In ja, this message translates to:
  /// **'帰りのスケジュールを更新しました'**
  String get groupReturnUpdated;

  /// No description provided for @groupGuideHint.
  ///
  /// In ja, this message translates to:
  /// **'グループ詳細や参加コードを確認'**
  String get groupGuideHint;

  /// No description provided for @groupScheduleHint.
  ///
  /// In ja, this message translates to:
  /// **'同じ画面からスケジュールを確認・編集'**
  String get groupScheduleHint;

  /// No description provided for @groupMap.
  ///
  /// In ja, this message translates to:
  /// **'地図 (Map)'**
  String get groupMap;

  /// No description provided for @groupTransfersToDestination.
  ///
  /// In ja, this message translates to:
  /// **'目的地までの乗り換え'**
  String get groupTransfersToDestination;

  /// No description provided for @groupMembers.
  ///
  /// In ja, this message translates to:
  /// **'メンバー (Members)'**
  String get groupMembers;

  /// No description provided for @groupRollCall.
  ///
  /// In ja, this message translates to:
  /// **'点呼用'**
  String get groupRollCall;

  /// No description provided for @groupNoParticipants.
  ///
  /// In ja, this message translates to:
  /// **'参加者がまだいません'**
  String get groupNoParticipants;

  /// No description provided for @groupJoined.
  ///
  /// In ja, this message translates to:
  /// **'参加済み'**
  String get groupJoined;

  /// No description provided for @groupStartAtMeeting.
  ///
  /// In ja, this message translates to:
  /// **'集合時間になると開始できます'**
  String get groupStartAtMeeting;

  /// No description provided for @groupMeetingNotSet.
  ///
  /// In ja, this message translates to:
  /// **'集合の予定が未設定です'**
  String get groupMeetingNotSet;

  /// No description provided for @groupStartTrip.
  ///
  /// In ja, this message translates to:
  /// **'お出かけを開始する'**
  String get groupStartTrip;

  /// No description provided for @groupOutboundActive.
  ///
  /// In ja, this message translates to:
  /// **'往路 移動中'**
  String get groupOutboundActive;

  /// No description provided for @groupInboundActive.
  ///
  /// In ja, this message translates to:
  /// **'復路 移動中'**
  String get groupInboundActive;

  /// No description provided for @groupPhaseLabel.
  ///
  /// In ja, this message translates to:
  /// **'状態: {phase}'**
  String groupPhaseLabel(String phase);

  /// No description provided for @groupCancelQuestion.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを中止しますか？'**
  String get groupCancelQuestion;

  /// No description provided for @groupCancelDescription.
  ///
  /// In ja, this message translates to:
  /// **'この操作は取り消せません。\n中止すると、参加者全員の画面で「解散」と表示され、旅が終了します。'**
  String get groupCancelDescription;

  /// No description provided for @groupCancelled.
  ///
  /// In ja, this message translates to:
  /// **'おでかけを中止しました'**
  String get groupCancelled;

  /// No description provided for @groupReportMemoSaved.
  ///
  /// In ja, this message translates to:
  /// **'メモを保存しました'**
  String get groupReportMemoSaved;

  /// No description provided for @groupReportSaveFailed.
  ///
  /// In ja, this message translates to:
  /// **'保存に失敗しました: {error}'**
  String groupReportSaveFailed(String error);

  /// No description provided for @groupReportTitle.
  ///
  /// In ja, this message translates to:
  /// **'実施報告書'**
  String get groupReportTitle;

  /// No description provided for @groupReportSchedule.
  ///
  /// In ja, this message translates to:
  /// **'実施日程と時間'**
  String get groupReportSchedule;

  /// No description provided for @groupReportAttendance.
  ///
  /// In ja, this message translates to:
  /// **'出席者と出欠状況'**
  String get groupReportAttendance;

  /// No description provided for @groupReportSos.
  ///
  /// In ja, this message translates to:
  /// **'SOS発生状況'**
  String get groupReportSos;

  /// No description provided for @groupReportNotes.
  ///
  /// In ja, this message translates to:
  /// **'対応メモ'**
  String get groupReportNotes;

  /// No description provided for @groupReportDate.
  ///
  /// In ja, this message translates to:
  /// **'実施日: {date}'**
  String groupReportDate(String date);

  /// No description provided for @groupReportStatus.
  ///
  /// In ja, this message translates to:
  /// **'ステータス: '**
  String get groupReportStatus;

  /// No description provided for @groupReportActive.
  ///
  /// In ja, this message translates to:
  /// **'実施中'**
  String get groupReportActive;

  /// No description provided for @groupReportStart.
  ///
  /// In ja, this message translates to:
  /// **'開始'**
  String get groupReportStart;

  /// No description provided for @groupReportEnd.
  ///
  /// In ja, this message translates to:
  /// **'終了(予定)'**
  String get groupReportEnd;

  /// No description provided for @groupReportSosCount.
  ///
  /// In ja, this message translates to:
  /// **'SOS回数: {count}'**
  String groupReportSosCount(int count);

  /// No description provided for @groupReportDemoSos.
  ///
  /// In ja, this message translates to:
  /// **'SOS通知記録 (ダミーデータ)'**
  String get groupReportDemoSos;

  /// No description provided for @groupReportDemoFall.
  ///
  /// In ja, this message translates to:
  /// **'転倒により軽傷'**
  String get groupReportDemoFall;

  /// No description provided for @groupReportDemoLost.
  ///
  /// In ja, this message translates to:
  /// **'はぐれてしまった'**
  String get groupReportDemoLost;

  /// No description provided for @groupReportDemoReunited.
  ///
  /// In ja, this message translates to:
  /// **'合流完了'**
  String get groupReportDemoReunited;

  /// No description provided for @groupReportNotesHint.
  ///
  /// In ja, this message translates to:
  /// **'特記事項や対応内容を入力してください'**
  String get groupReportNotesHint;

  /// No description provided for @routeSearchErrorTitle.
  ///
  /// In ja, this message translates to:
  /// **'経路を検索できませんでした'**
  String get routeSearchErrorTitle;

  /// No description provided for @routeSearchLimitMessage.
  ///
  /// In ja, this message translates to:
  /// **'経路の候補が多いため、検索を完了できませんでした。出発地・到着地や出発日時を変更して、もう一度お試しください。'**
  String get routeSearchLimitMessage;

  /// No description provided for @routeSearchErrorMessage.
  ///
  /// In ja, this message translates to:
  /// **'検索中に問題が発生しました。通信環境を確認するか、少し時間をおいてから、もう一度お試しください。'**
  String get routeSearchErrorMessage;

  /// No description provided for @routeSearchByTime.
  ///
  /// In ja, this message translates to:
  /// **'時間優先で検索'**
  String get routeSearchByTime;

  /// No description provided for @adPrivacyOptions.
  ///
  /// In ja, this message translates to:
  /// **'広告のプライバシー設定'**
  String get adPrivacyOptions;

  /// No description provided for @rideVehiclePosition.
  ///
  /// In ja, this message translates to:
  /// **'車両の現在位置（乗車中の目安）'**
  String get rideVehiclePosition;

  /// No description provided for @rideVehicleStopped.
  ///
  /// In ja, this message translates to:
  /// **'この停留所に停車中'**
  String get rideVehicleStopped;

  /// No description provided for @rideVehicleMoving.
  ///
  /// In ja, this message translates to:
  /// **'次の停留所へ移動中'**
  String get rideVehicleMoving;

  /// No description provided for @rideNextStop.
  ///
  /// In ja, this message translates to:
  /// **'次の停留所'**
  String get rideNextStop;

  /// No description provided for @ridePositionNotConfirmed.
  ///
  /// In ja, this message translates to:
  /// **'現在位置を停留所一覧で確認できません。リアルタイム情報を確認してください。'**
  String get ridePositionNotConfirmed;

  /// No description provided for @toeiSubwayMapTitle.
  ///
  /// In ja, this message translates to:
  /// **'都営地下鉄路線図'**
  String get toeiSubwayMapTitle;

  /// No description provided for @toeiSubwayMapDescription.
  ///
  /// In ja, this message translates to:
  /// **'4路線の駅順をオフラインで確認'**
  String get toeiSubwayMapDescription;

  /// No description provided for @toeiSubwayMapAll.
  ///
  /// In ja, this message translates to:
  /// **'全路線'**
  String get toeiSubwayMapAll;

  /// No description provided for @toeiSubwayMapFit.
  ///
  /// In ja, this message translates to:
  /// **'全体を表示'**
  String get toeiSubwayMapFit;

  /// No description provided for @toeiSubwayMapSchematic.
  ///
  /// In ja, this message translates to:
  /// **'駅番号順の独自路線図です。実際の地理的位置や所要時間は表しません。ピンチ操作で拡大できます。'**
  String get toeiSubwayMapSchematic;

  /// No description provided for @toeiSubwayMapAttribution.
  ///
  /// In ja, this message translates to:
  /// **'駅データ：東京都交通局「都営地下鉄駅基本情報」（CC BY）。構成・作図：都営GO。'**
  String get toeiSubwayMapAttribution;

  /// No description provided for @walkGeometryLoading.
  ///
  /// In ja, this message translates to:
  /// **'徒歩経路を取得中…'**
  String get walkGeometryLoading;

  /// No description provided for @walkGeometryUnavailable.
  ///
  /// In ja, this message translates to:
  /// **'徒歩経路未取得：線は表示していません'**
  String get walkGeometryUnavailable;

  /// No description provided for @walkGeometrySchematic.
  ///
  /// In ja, this message translates to:
  /// **'経路概略（徒歩経路未取得）'**
  String get walkGeometrySchematic;

  /// No description provided for @walkGeometrySurfaceOnly.
  ///
  /// In ja, this message translates to:
  /// **'地上徒歩線の参考表示。駅構内・端点との接続は未確認。距離・時間は検索結果のままです。'**
  String get walkGeometrySurfaceOnly;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'ja', 'ko', 'zh'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when language+script+country codes are specified.
  switch (locale.toString()) {
    case 'zh_Hant_TW':
      return AppLocalizationsZhHantTw();
  }

  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'ja':
      return AppLocalizationsJa();
    case 'ko':
      return AppLocalizationsKo();
    case 'zh':
      return AppLocalizationsZh();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
