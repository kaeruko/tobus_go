import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../constants.dart';
import 'city_profile.dart';
import 'usage_analytics.dart';

class ApiException implements Exception {
  final int statusCode;
  final String? code;
  final String message;
  final Object? diagnostic;

  const ApiException({
    required this.statusCode,
    required this.message,
    this.code,
    this.diagnostic,
  });

  @override
  String toString() {
    final codeText = code == null ? '' : ' ($code)';
    final diagnosticText =
        diagnostic == null ? '' : ' diagnostic=$diagnostic';
    return 'HTTP $statusCode$codeText: $message$diagnosticText';
  }
}

class ApiClient {
  static const Duration _realtimeRequestTimeout = Duration(seconds: 20);

  static http.Client _httpClient = http.Client();
  static Future<void>? _warmUpFuture;
  static final _autocompleteInFlight = <String, Future<Map<String, dynamic>>>{};

  static http.Client get httpClient => _httpClient;

  @visibleForTesting
  static set httpClient(http.Client client) {
    _httpClient = client;
  }

  @visibleForTesting
  static void resetWarmUpForTesting() {
    _warmUpFuture = null;
  }

  static Future<void> warmUp() {
    return _warmUpFuture ??= _performWarmUpAndForgetFailure();
  }

  static Future<void> _performWarmUpAndForgetFailure() async {
    try {
      await _performWarmUp();
    } catch (_) {
      // Share concurrent requests, but do not poison later retries when
      // the backend temporarily fails during startup or a cold start.
      _warmUpFuture = null;
      rethrow;
    }
  }

  static Future<void> _performWarmUp() async {
    final json = await get('/warmup');
    if (json['status'] != 'ready') {
      throw StateError('Backend warmup did not report ready: $json');
    }
    final city = json['city'];
    if (city != configuredCityKey) {
      throw StateError(
        'Backend warmup city mismatch: client=$configuredCityKey, backend=$city',
      );
    }
  }

  static Map<String, String> _baseHeaders() {
    return {'X-App-City': configuredCityKey};
  }

  static Map<String, dynamic> _jsonUtf8(http.Response r) {
    final body = utf8.decode(r.bodyBytes);
    return json.decode(body) as Map<String, dynamic>;
  }

  static void _log(String message) {
    if (kDebugMode) {
      print('[API] $message');
    }
  }

  static ApiException _errorFromResponse(http.Response response) {
    String? code;
    String? message;
    Object? diagnostic;
    try {
      final decoded = json.decode(utf8.decode(response.bodyBytes));
      if (decoded is Map<String, dynamic>) {
        final detail = decoded['detail'];
        if (detail is Map<String, dynamic>) {
          code = detail['code']?.toString();
          message = detail['message']?.toString();
          diagnostic = detail['diagnostic'];
        } else if (detail != null) {
          message = detail.toString();
        }
      }
    } catch (_) {
      // Non-JSON error responses still retain their HTTP status below.
    }
    return ApiException(
      statusCode: response.statusCode,
      code: code,
      message: message ?? 'API request failed',
      diagnostic: diagnostic,
    );
  }

  /// Share only identical unfinished autocomplete requests. No response cache:
  /// a later explicit search is fresh, and failures never poison new searches.
  static Future<Map<String, dynamic>> autocompletePlace({
    required String query,
    required String language,
  }) {
    final key = jsonEncode([kApiBase, configuredCityKey, query, language]);
    return _autocompleteInFlight.putIfAbsent(
      key,
      () => get(
        '/autocomplete',
        params: {
          'q': query,
          'lang': language,
          'include_main_text': 'true',
        },
      ).whenComplete(() {
        _autocompleteInFlight.remove(key);
      }),
    );
  }

  static Future<Map<String, dynamic>> get(
    String path, {
    Map<String, String>? params,
    Set<int> expectedErrorStatuses = const {},
    Duration? timeout,
  }) async {
    final uri = Uri.parse('$kApiBase$path').replace(queryParameters: params);
    _log('GET $uri');

    try {
      UsageAnalytics.trackApiRequest('GET', path);
      final headers = _baseHeaders();
      if (configuredCityKey == 'tokyo' &&
          (path == '/display/walk-geometry' ||
              path == '/display/walk-facilities')) {
        headers['X-ToeiGo-Walk-Display'] = 'nonblocking-v1';
      }
      final request = _httpClient.get(uri, headers: headers);
      final r = timeout == null ? await request : await request.timeout(timeout);
      _log('GET $uri -> ${r.statusCode}');

      if (r.statusCode != 200) {
        throw _errorFromResponse(r);
      }

      final json = _jsonUtf8(r);
      return json;
    } on ApiException catch (e) {
      if (expectedErrorStatuses.contains(e.statusCode)) {
        _log('GET $uri -> EXPECTED ERROR: $e');
      } else {
        _log('GET $uri -> ERROR: $e');
      }
      rethrow;
    } catch (e) {
      _log('GET $uri -> ERROR: $e');
      rethrow;
    }
  }

  static Future<Map<String, dynamic>> post(String path, {dynamic body}) async {
    final uri = Uri.parse('$kApiBase$path');

    String? bodyString;
    final headers = _baseHeaders();
    // This renderer omits failed walking lines without blocking the map.
    // Older app builds do not send this capability.
    if (path == '/route' && configuredCityKey == 'tokyo') {
      headers['X-ToeiGo-Walk-Display'] = 'nonblocking-v1';
    }

    if (body != null) {
      headers['Content-Type'] = 'application/json';
      bodyString = json.encode(body);
    }

    _log('POST $uri body=$bodyString');

    try {
      UsageAnalytics.trackApiRequest('POST', path);
      final r = await _httpClient
          .post(uri, body: bodyString, headers: headers)
          .timeout(const Duration(seconds: 60));
      _log(
        'POST $uri -> status: ${r.statusCode}, size: ${r.bodyBytes.length} bytes',
      );

      if (kDebugMode && r.bodyBytes.isNotEmpty) {
        final body = utf8.decode(r.bodyBytes, allowMalformed: true);
        final preview = String.fromCharCodes(body.runes.take(100));
        _log('Body (first 100): $preview');
      }

      if (r.statusCode != 200) {
        throw _errorFromResponse(r);
      }

      final json = _jsonUtf8(r);
      return json;
    } catch (e) {
      _log('POST $uri -> ERROR: $e');
      rethrow;
    }
  }

  /// バスの現在位置情報を取得する
  /// [routeId] 系統ID (例: odpt.Busroute:Toei.To02)
  /// [tripId] 便ID (必須。バックエンドは一致する便がない場合エラーを返す)
  /// 失敗時は例外を投げる
  static Future<Map<String, dynamic>> fetchBusLocation({
    required String routeId,
    required String tripId,
    String? boardingStopId,
    DateTime? scheduledDepartureAt,
    String? vehicleId,
    bool forceRefresh = false,
  }) async {
    if ((boardingStopId == null) != (scheduledDepartureAt == null)) {
      throw ArgumentError(
        'boardingStopId and scheduledDepartureAt must be specified together',
      );
    }
    if (boardingStopId != null && boardingStopId.isEmpty) {
      throw ArgumentError.value(
        boardingStopId,
        'boardingStopId',
        'must not be empty',
      );
    }
    if (scheduledDepartureAt != null &&
        (scheduledDepartureAt.second != 0 ||
            scheduledDepartureAt.millisecond != 0 ||
            scheduledDepartureAt.microsecond != 0)) {
      throw ArgumentError.value(
        scheduledDepartureAt,
        'scheduledDepartureAt',
        'must use minute precision',
      );
    }
    final params = <String, String>{
      'route_id': routeId,
      'trip_id': tripId,
      // Replanning needs the exact GTFS stop timetable in every build mode.
      // The backend currently exposes that payload behind its debug query.
      'debug': 'true',
    };
    if (boardingStopId != null && scheduledDepartureAt != null) {
      params['boarding_stop_id'] = boardingStopId;
      params['scheduled_departure_at'] =
          scheduledDepartureAt.toUtc().toIso8601String();
    }
    if (vehicleId != null) {
      params['vehicle_id'] = vehicleId;
    }
    if (forceRefresh) {
      params['force_refresh'] = 'true';
    }

    return await get(
      '/bus/location',
      params: params,
      expectedErrorStatuses: const {404, 425},
      timeout: _realtimeRequestTimeout,
    );
  }

  /// 都営地下鉄の正確な便位置を取得する。
  ///
  /// 便と乗降駅の同一性は GTFS の trip_id / stop_id だけで照合する。
  /// 駅名は表示用であり、Realtime照合には使用しない。
  static Future<Map<String, dynamic>> fetchTrainLocation({
    required String tripId,
    required String fromStopId,
    required String toStopId,
    bool forceRefresh = false,
  }) async {
    final params = <String, String>{
      'trip_id': tripId,
      'from_stop_id': fromStopId,
      'to_stop_id': toStopId,
    };
    if (forceRefresh) {
      params['force_refresh'] = 'true';
    }

    return await get(
      '/train/location',
      params: params,
      expectedErrorStatuses: const {404},
      timeout: _realtimeRequestTimeout,
    );
  }
}
