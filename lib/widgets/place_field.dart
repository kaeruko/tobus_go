import 'dart:async';

import 'package:flutter/cupertino.dart';

import '../core/api_client.dart';
import '../l10n/app_localizations.dart';

class PlaceField extends StatefulWidget {
  final String label;
  final String value;
  final String displayValue;
  final void Function(String value, String desc) onChanged;
  final void Function(String value, String desc, String nameJa, String nameEn)?
  onResolved;
  final void Function(
    String value,
    String desc,
    String nameJa,
    String nameEn,
    String placeId,
  )?
  onPlaceResolved;
  final VoidCallback? onCurrentLocationPressed;

  const PlaceField({
    super.key,
    required this.label,
    required this.value,
    required this.displayValue,
    required this.onChanged,
    this.onResolved,
    this.onPlaceResolved,
    this.onCurrentLocationPressed,
  });

  @override
  State<PlaceField> createState() => _PlaceFieldState();
}

class _ResolvedPlaceDetail {
  final String name;
  final String? formattedAddress;
  final double lat;
  final double lon;

  const _ResolvedPlaceDetail({
    required this.name,
    required this.formattedAddress,
    required this.lat,
    required this.lon,
  });
}

bool _isGenericJapaneseAddressFragment(String value) {
  final normalized = value.trim();
  return RegExp(r'^[0-9０-９一二三四五六七八九十百]+丁目$').hasMatch(normalized) ||
      RegExp(r'^[0-9０-９一二三四五六七八九十百]+番(?:地)?$').hasMatch(normalized) ||
      RegExp(r'^[0-9０-９一二三四五六七八九十百]+号$').hasMatch(normalized) ||
      RegExp(r'^[0-9０-９]+(?:[-‐‑–—−][0-9０-９]+){1,2}$').hasMatch(normalized);
}

String _shortJapaneseAddress(String formattedAddress) {
  var normalized = formattedAddress.trim();
  normalized = normalized.replaceFirst(RegExp(r'^日本[、,]?\s*'), '');
  normalized = normalized.replaceFirst(
    RegExp(r'^〒?\s*[0-9０-９]{3}[-‐‑–—−]?[0-9０-９]{4}\s*'),
    '',
  );

  final cityWard = RegExp(
    r'^.*?市.*?区(.+?[0-9０-９一二三四五六七八九十百]+丁目)',
  ).firstMatch(normalized);
  if (cityWard != null) {
    return cityWard.group(1)!.trim();
  }

  final districtTown = RegExp(
    r'^.*?郡.*?[町村](.+?[0-9０-９一二三四五六七八九十百]+丁目)',
  ).firstMatch(normalized);
  if (districtTown != null) {
    return districtTown.group(1)!.trim();
  }

  final municipality = RegExp(
    r'^.*?[市区](.+?[0-9０-９一二三四五六七八九十百]+丁目)',
  ).firstMatch(normalized);
  if (municipality != null) {
    return municipality.group(1)!.trim();
  }

  throw StateError(
    'Generic Japanese address name could not be expanded from '
    'formatted_address: $formattedAddress',
  );
}

String _resolvedPlaceName(
  _ResolvedPlaceDetail detail, {
  required String language,
}) {
  if (language != 'ja' || !_isGenericJapaneseAddressFragment(detail.name)) {
    return detail.name;
  }

  final formattedAddress = detail.formattedAddress?.trim();
  if (formattedAddress == null || formattedAddress.isEmpty) {
    throw StateError(
      'Generic Japanese address name requires formatted_address: '
      'name=${detail.name}',
    );
  }
  return _shortJapaneseAddress(formattedAddress);
}

_ResolvedPlaceDetail _parsePlaceDetail(
  Map<String, dynamic> json, {
  required String language,
  required String predictionName,
}) {
  final result = json['result'];
  if (result is! Map) {
    throw StateError(
      'Place details response is missing result object: language=$language',
    );
  }
  final name = predictionName.trim();
  if (name.isEmpty) {
    throw StateError(
      'Autocomplete prediction is missing a main text: language=$language',
    );
  }
  final formattedAddress = result['formatted_address']?.toString().trim();
  final geometry = result['geometry'];
  if (geometry is! Map) {
    throw StateError(
      'Place details response is missing geometry object: language=$language',
    );
  }
  final location = geometry['location'];
  if (location is! Map) {
    throw StateError(
      'Place details response is missing location object: language=$language',
    );
  }
  final latValue = location['lat'];
  final lonValue = location['lng'];
  if (latValue is! num || lonValue is! num) {
    throw StateError(
      'Place details response has non-numeric coordinates: language=$language',
    );
  }
  final lat = latValue.toDouble();
  final lon = lonValue.toDouble();
  if (!lat.isFinite || !lon.isFinite) {
    throw StateError(
      'Place details response has non-finite coordinates: language=$language',
    );
  }
  if (lat < -90 || lat > 90 || lon < -180 || lon > 180) {
    throw RangeError(
      'Place details response has out-of-range coordinates: '
      'language=$language $lat,$lon',
    );
  }
  return _ResolvedPlaceDetail(
    name: name,
    formattedAddress: formattedAddress == null || formattedAddress.isEmpty
        ? null
        : formattedAddress,
    lat: lat,
    lon: lon,
  );
}

class _PlaceFieldState extends State<PlaceField> {
  static const _autocompleteDebounce = Duration(milliseconds: 500);

  late final TextEditingController _ctrl;
  late String _lastInputText;
  late bool _lastInputComposing;
  Timer? _autocompleteTimer;
  List<Map<String, dynamic>> _preds = [];
  bool _loading = false;
  bool _resolvingPlace = false;
  bool _isSyncing = false;
  String? _errorMessage;
  int _inputGeneration = 0;
  String? _lastLocaleCode;

  String _placeLanguageCode() {
    final languageCode = Localizations.localeOf(context).languageCode;
    switch (languageCode) {
      case 'ja':
      case 'en':
        return languageCode;
      case 'zh':
      case 'ko':
        // Reuse the same official English/Japanese place data in Chinese and
        // Korean UI so selected places stay consistent with transit names.
        return 'en';
      default:
        throw StateError('Unsupported place-search language: $languageCode');
    }
  }

  @override
  void initState() {
    super.initState();
    _ctrl = TextEditingController(text: widget.displayValue);
    _lastInputText = _ctrl.text;
    _lastInputComposing = !_ctrl.value.composing.isCollapsed;
    _ctrl.addListener(_onInputChanged);
    unawaited(_primeBackend());
  }

  Future<void> _primeBackend() async {
    try {
      await ApiClient.warmUp();
    } catch (error, stackTrace) {
      debugPrint('[PlaceField] backend warmup failed: $error');
      debugPrintStack(stackTrace: stackTrace);
    }
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final code = Localizations.localeOf(context).languageCode;
    if (_lastLocaleCode != null && _lastLocaleCode != code) {
      _autocompleteTimer?.cancel();
      // Preserve a pending selection with its original search-language name.
      // Changing the UI language must not trigger another Places request.
      if (!_resolvingPlace) ++_inputGeneration;
      _preds = [];
      _loading = _resolvingPlace;
      _errorMessage = null;
    }
    _lastLocaleCode = code;
  }

  @override
  void didUpdateWidget(PlaceField oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.displayValue == _ctrl.text) return;

    _isSyncing = true;
    try {
      _ctrl.text = widget.displayValue;
    } finally {
      _isSyncing = false;
    }
  }

  @override
  void dispose() {
    _autocompleteTimer?.cancel();
    _ctrl.removeListener(_onInputChanged);
    _ctrl.dispose();
    super.dispose();
  }

  void _onInputChanged() {
    final text = _ctrl.text;
    final composing = !_ctrl.value.composing.isCollapsed;
    final changed =
        text != _lastInputText || composing != _lastInputComposing;
    // Track programmatic changes too, but ignore selection/cursor-only events.
    // A transition out of IME composition still counts as an input change.
    _lastInputText = text;
    _lastInputComposing = composing;
    if (_isSyncing || !changed) return;

    final query = text.trim();
    final generation = ++_inputGeneration;
    _autocompleteTimer?.cancel();
    _resolvingPlace = false;

    // Raw text is only a display/query value. It is not a route coordinate until
    // the user selects one autocomplete result and /details resolves it.
    widget.onChanged('', text);

    if (mounted) {
      setState(() {
        _loading = false;
        _preds = [];
        _errorMessage = null;
      });
    }

    // Wait for IME confirmation; pinyin/kana composition is not a search yet.
    if (query.isEmpty || composing) return;

    _autocompleteTimer = Timer(
      _autocompleteDebounce,
      () => _loadPredictions(query, generation),
    );
  }

  Future<void> _loadPredictions(String query, int generation) async {
    if (!mounted || generation != _inputGeneration) return;

    setState(() {
      _loading = true;
      _errorMessage = null;
    });

    try {
      // If the user starts typing before startup warmup finishes, wait for the
      // same request instead of racing autocomplete against another cold start.
      await ApiClient.warmUp();
      if (!mounted || generation != _inputGeneration) return;
      final json = await ApiClient.autocompletePlace(
        query: query,
        language: _placeLanguageCode(),
      );
      final raw = json['predictions'];
      if (raw is! List) {
        throw StateError('Autocomplete response is missing predictions list');
      }

      final predictions = raw
          .map<Map<String, dynamic>>((entry) {
            if (entry is! Map) {
              throw StateError(
                'Autocomplete prediction is not an object: $entry',
              );
            }
            return Map<String, dynamic>.from(entry);
          })
          .toList(growable: false);

      if (!mounted || generation != _inputGeneration) return;
      setState(() {
        _loading = false;
        _preds = predictions;
      });
    } catch (error) {
      if (!mounted || generation != _inputGeneration) return;
      setState(() {
        _loading = false;
        _preds = [];
        _errorMessage = AppLocalizations.of(
          context,
        ).placeSuggestionsFailed(error.toString());
      });
    }
  }

  Future<void> _pick(Map<String, dynamic> prediction) async {
    _autocompleteTimer?.cancel();
    final generation = ++_inputGeneration;

    final placeId = prediction['place_id'];
    if (placeId is! String || placeId.trim().isEmpty) {
      setState(() {
        _preds = [];
        _errorMessage = AppLocalizations.of(context).placeMissingId;
      });
      return;
    }

    final language = _placeLanguageCode();
    setState(() {
      _resolvingPlace = true;
      _loading = true;
      _preds = [];
      _errorMessage = null;
    });

    try {
      final mainText = prediction['main_text'];
      if (mainText is! String || mainText.trim().isEmpty) {
        throw StateError('Autocomplete prediction is missing main_text');
      }
      final response = await ApiClient.get(
        '/details',
        params: {'place_id': placeId, 'lang': language, 'essentials': 'true'},
      );
      final detail = _parsePlaceDetail(
        response,
        language: language,
        predictionName: mainText,
      );
      final displayName = _resolvedPlaceName(detail, language: language);
      final resolvedNameJa = language == 'ja' ? displayName : '';
      final resolvedNameEn = language == 'en' ? displayName : '';

      if (!mounted || generation != _inputGeneration) return;

      _isSyncing = true;
      try {
        _ctrl.text = displayName;
      } finally {
        _isSyncing = false;
      }

      setState(() {
        _resolvingPlace = false;
        _loading = false;
        _preds = [];
        _errorMessage = null;
      });
      final value = '${detail.lat},${detail.lon}';
      final resolved = widget.onResolved;
      if (widget.onPlaceResolved != null) {
        widget.onPlaceResolved!(
          value,
          displayName,
          resolvedNameJa,
          resolvedNameEn,
          placeId,
        );
      } else if (resolved != null) {
        resolved(value, displayName, resolvedNameJa, resolvedNameEn);
      } else {
        widget.onChanged(value, displayName);
      }
    } catch (error) {
      if (!mounted || generation != _inputGeneration) return;
      setState(() {
        _resolvingPlace = false;
        _loading = false;
        _preds = [];
        _errorMessage = AppLocalizations.of(
          context,
        ).placeCoordinatesFailed(error.toString());
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Padding(
          padding: const EdgeInsets.only(left: 4, bottom: 6),
          child: Text(
            widget.label,
            style: TextStyle(
              color: CupertinoDynamicColor.resolve(
                CupertinoColors.secondaryLabel,
                context,
              ),
              fontSize: 12,
            ),
          ),
        ),
        CupertinoTextField(
          controller: _ctrl,
          placeholder: AppLocalizations.of(context).placeSearchPlaceholder,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
          suffix: widget.onCurrentLocationPressed != null
              ? CupertinoButton(
                  padding: EdgeInsets.zero,
                  onPressed: widget.onCurrentLocationPressed,
                  child: const Icon(CupertinoIcons.location_fill),
                )
              : null,
          suffixMode: OverlayVisibilityMode.always,
        ),
        if (_loading)
          const Padding(
            padding: EdgeInsets.only(top: 6),
            child: CupertinoActivityIndicator(),
          ),
        if (_errorMessage != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(
              _errorMessage!,
              style: const TextStyle(
                color: CupertinoColors.systemRed,
                fontSize: 12,
              ),
            ),
          ),
        if (_preds.isNotEmpty)
          ConstrainedBox(
            constraints: const BoxConstraints(maxHeight: 220),
            child: Container(
              margin: const EdgeInsets.only(top: 6),
              decoration: BoxDecoration(
                color: CupertinoDynamicColor.resolve(
                  CupertinoColors.systemGrey6,
                  context,
                ),
                borderRadius: BorderRadius.circular(8),
              ),
              child: ListView.builder(
                padding: EdgeInsets.zero,
                itemCount: _preds.length > 6 ? 6 : _preds.length,
                itemBuilder: (context, index) {
                  final prediction = _preds[index];
                  final text =
                      prediction['description']?.toString() ??
                      AppLocalizations.of(context).unnamedPlace;
                  return CupertinoButton(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 10,
                    ),
                    alignment: Alignment.centerLeft,
                    onPressed: () => _pick(prediction),
                    child: Text(
                      text,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                    ),
                  );
                },
              ),
            ),
          ),
      ],
    );
  }
}
