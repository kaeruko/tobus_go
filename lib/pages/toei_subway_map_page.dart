import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../l10n/app_localizations.dart';
import '../models/toei_subway_map_data.dart';

/// Original, offline schematic based only on the ordered station-number data.
/// No Tokyo Metropolitan Government route-map artwork is embedded or copied.
class ToeiSubwayMapPage extends StatefulWidget {
  /// Allows a verified model to be supplied by deterministic widget tests.
  /// Production loads the bundled source without network access.
  final ToeiSubwayMapData? initialData;

  const ToeiSubwayMapPage({super.key, this.initialData});

  @override
  State<ToeiSubwayMapPage> createState() => _ToeiSubwayMapPageState();
}

class _ToeiSubwayMapPageState extends State<ToeiSubwayMapPage> {
  late final Future<ToeiSubwayMapData> _data;
  final TransformationController _transformation = TransformationController();
  String? _selectedCode;
  double? _lastFitWidth;
  String? _lastFitCode;

  @override
  void initState() {
    super.initState();
    _data = widget.initialData != null
        ? Future<ToeiSubwayMapData>.value(widget.initialData!)
        : rootBundle
            .loadString('assets/data/toei_subway_stations.json')
            .then(ToeiSubwayMapData.parse);
  }

  @override
  void dispose() {
    _transformation.dispose();
    super.dispose();
  }

  void _fit(double availableWidth, double diagramWidth) {
    final scale = (availableWidth / diagramWidth).clamp(0.25, 1.0).toDouble();
    _transformation.value = Matrix4.diagonal3Values(scale, scale, 1);
  }

  void _select(String? code) {
    if (code == _selectedCode) return;
    setState(() {
      _selectedCode = code;
      _lastFitWidth = null;
      _lastFitCode = null;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(l10n.toeiSubwayMapTitle)),
      body: FutureBuilder<ToeiSubwayMapData>(
        future: _data,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            Error.throwWithStackTrace(
              snapshot.error!,
              snapshot.stackTrace ?? StackTrace.current,
            );
          }
          if (!snapshot.hasData) {
            return const Center(child: CircularProgressIndicator());
          }
          final data = snapshot.data!;
          final selectedLines = _selectedCode == null
              ? data.lines
              : data.lines.where((line) => line.code == _selectedCode).toList();
          if (selectedLines.isEmpty) {
            throw StateError('選択された路線が見つかりません: $_selectedCode');
          }
          final width = _ToeiDiagramPainter.widthFor(selectedLines.length);
          final height = _ToeiDiagramPainter.heightFor(selectedLines);
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              SizedBox(
                height: 58,
                child: ListView(
                  scrollDirection: Axis.horizontal,
                  padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                  children: [
                    Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: ChoiceChip(
                        key: const ValueKey('toei-map-all'),
                        label: Text(l10n.toeiSubwayMapAll),
                        selected: _selectedCode == null,
                        onSelected: (_) => _select(null),
                      ),
                    ),
                    for (final line in data.lines)
                      Padding(
                        padding: const EdgeInsets.only(right: 8),
                        child: ChoiceChip(
                          key: ValueKey('toei-map-${line.code}'),
                          label: Text('${line.code} ${line.name}'),
                          selected: _selectedCode == line.code,
                          onSelected: (_) => _select(line.code),
                          avatar: CircleAvatar(
                            radius: 7,
                            backgroundColor: _ToeiDiagramPainter.colorOf(line),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
              Expanded(
                child: LayoutBuilder(
                  builder: (context, constraints) {
                    final viewportWidth = constraints.maxWidth;
                    if (!viewportWidth.isFinite || viewportWidth <= 0) {
                      throw StateError('路線図の表示領域幅が不正です: $viewportWidth');
                    }
                    if (_lastFitWidth != viewportWidth ||
                        _lastFitCode != _selectedCode) {
                      _lastFitWidth = viewportWidth;
                      _lastFitCode = _selectedCode;
                      WidgetsBinding.instance.addPostFrameCallback((_) {
                        if (mounted &&
                            _lastFitWidth == viewportWidth &&
                            _lastFitCode == _selectedCode) {
                          _fit(viewportWidth, width);
                        }
                      });
                    }
                    return Stack(
                      children: [
                        Positioned.fill(
                          child: InteractiveViewer(
                            key: ValueKey('toei-map-viewer-${_selectedCode ?? 'all'}'),
                            transformationController: _transformation,
                            constrained: false,
                            minScale: 0.25,
                            maxScale: 4,
                            boundaryMargin: const EdgeInsets.all(80),
                            child: SizedBox(
                              width: width,
                              height: height,
                              child: CustomPaint(
                                key: const ValueKey('toei-map-paint'),
                                painter: _ToeiDiagramPainter(
                                  data: data,
                                  lines: selectedLines,
                                ),
                              ),
                            ),
                          ),
                        ),
                        Positioned(
                          right: 12,
                          bottom: 12,
                          child: FloatingActionButton.small(
                            heroTag: 'toei-map-fit',
                            tooltip: l10n.toeiSubwayMapFit,
                            onPressed: () => _fit(viewportWidth, width),
                            child: const Icon(Icons.zoom_out_map),
                          ),
                        ),
                      ],
                    );
                  },
                ),
              ),
              Padding(
                padding: const EdgeInsets.fromLTRB(14, 10, 14, 12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      l10n.toeiSubwayMapSchematic,
                      style: Theme.of(context).textTheme.bodySmall,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      l10n.toeiSubwayMapAttribution,
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _ToeiDiagramPainter extends CustomPainter {
  final ToeiSubwayMapData data;
  final List<ToeiSubwayLineData> lines;

  const _ToeiDiagramPainter({required this.data, required this.lines});

  static const double columnWidth = 392;
  static const double rowHeight = 44;
  static const double top = 118;
  static const double left = 88;

  static double widthFor(int columnCount) =>
      columnCount * columnWidth + 28;

  static double heightFor(List<ToeiSubwayLineData> lines) {
    final maxLength = lines.map((line) => line.stations.length)
        .reduce((a, b) => a > b ? a : b);
    return top + (maxLength - 1) * rowHeight + 110;
  }

  static Color colorOf(ToeiSubwayLineData line) =>
      Color(0xFF000000 | int.parse(line.hexColor.substring(1), radix: 16));

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(
      Offset.zero & size,
      Paint()..color = const Color(0xFFF8FAFD),
    );

    for (var column = 0; column < lines.length; column++) {
      final line = lines[column];
      final primary = colorOf(line);
      final x = left + column * columnWidth;
      final lastY = top + (line.stations.length - 1) * rowHeight;

      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromLTWH(x - 58, 16, 338, 76),
          const Radius.circular(16),
        ),
        Paint()..color = primary.withValues(alpha: 0.10),
      );
      _text(
        canvas,
        line.code,
        Offset(x - 42, 34),
        color: primary,
        size: 27,
        weight: FontWeight.w800,
      );
      _text(
        canvas,
        line.name,
        Offset(x + 12, 39),
        color: const Color(0xFF1F2937),
        size: 19,
        weight: FontWeight.w700,
      );

      canvas.drawLine(
        Offset(x, top),
        Offset(x, lastY),
        Paint()
          ..color = primary
          ..strokeWidth = 7
          ..strokeCap = StrokeCap.round,
      );

      for (var i = 0; i < line.stations.length; i++) {
        final station = line.stations[i];
        final y = top + i * rowHeight;
        final transfers = data.otherLineCodes(station.name, line.code);
        final interchange = transfers.isNotEmpty;

        canvas.drawCircle(
          Offset(x, y),
          interchange ? 10 : 7,
          Paint()..color = Colors.white,
        );
        canvas.drawCircle(
          Offset(x, y),
          interchange ? 10 : 7,
          Paint()
            ..color = primary
            ..strokeWidth = interchange ? 3.5 : 2
            ..style = PaintingStyle.stroke,
        );
        _text(
          canvas,
          station.id,
          Offset(x - 61, y - 9),
          color: primary,
          size: 12,
          weight: FontWeight.w700,
        );
        _text(
          canvas,
          station.name,
          Offset(x + 19, y - 11),
          color: const Color(0xFF17212E),
          size: 16,
          weight: interchange ? FontWeight.w700 : FontWeight.w500,
        );
        if (interchange) {
          var transferX = x + 229;
          for (final code in transfers) {
            final transferLine = data.lines.firstWhere(
              (item) => code.startsWith(item.code),
            );
            final transferColor = colorOf(transferLine);
            canvas.drawRRect(
              RRect.fromRectAndRadius(
                Rect.fromLTWH(transferX, y - 14, 59, 26),
                const Radius.circular(8),
              ),
              Paint()..color = transferColor.withValues(alpha: 0.12),
            );
            _text(
              canvas,
              '↔ $code',
              Offset(transferX + 5, y - 8),
              color: transferColor,
              size: 11,
              weight: FontWeight.w700,
            );
            transferX += 63;
          }
        }
      }
    }
  }

  static void _text(
    Canvas canvas,
    String value,
    Offset offset, {
    required Color color,
    required double size,
    required FontWeight weight,
  }) {
    final painter = TextPainter(
      text: TextSpan(
        text: value,
        style: TextStyle(
          color: color,
          fontSize: size,
          fontWeight: weight,
        ),
      ),
      textDirection: TextDirection.ltr,
      maxLines: 1,
    )..layout();
    painter.paint(canvas, offset);
  }

  @override
  bool shouldRepaint(covariant _ToeiDiagramPainter oldDelegate) =>
      !identical(data, oldDelegate.data) ||
      oldDelegate.lines.length != lines.length ||
      oldDelegate.lines.first.code != lines.first.code;
}
