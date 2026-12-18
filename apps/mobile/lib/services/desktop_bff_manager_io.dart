import 'dart:io';

/// Launches and manages the bundled `globalvalue-bff` sidecar binary on Windows/macOS/Linux Desktop.
class DesktopBffManager {
  DesktopBffManager._();
  static final DesktopBffManager instance = DesktopBffManager._();

  Process? _process;
  final int port = 18080;

  String get defaultBaseUrl {
    const envUrl = String.fromEnvironment('GLOBALVALUE_BFF_URL', defaultValue: '');
    if (envUrl.isNotEmpty) return envUrl;
    if (Platform.isWindows || Platform.isMacOS || Platform.isLinux) {
      return 'http://127.0.0.1:$port';
    }
    return 'http://localhost:8080';
  }

  File? _locateBundledBff() {
    final exeDir = File(Platform.resolvedExecutable).parent;
    final candidates = <String>[
      if (Platform.isWindows) '${exeDir.path}\\bff\\globalvalue-bff.exe',
      if (Platform.isWindows) '${exeDir.path}\\globalvalue-bff.exe',
      if (Platform.isMacOS) '${exeDir.path}/globalvalue-bff',
      if (Platform.isLinux) '${exeDir.path}/globalvalue-bff',
    ];
    for (final p in candidates) {
      final f = File(p);
      if (f.existsSync()) return f;
    }
    return null;
  }

  Future<void> ensureStarted() async {
    if (_process != null) return;
    if (!(Platform.isWindows || Platform.isMacOS || Platform.isLinux)) return;
    final bffBin = _locateBundledBff();
    if (bffBin == null) return;
    try {
      _process = await Process.start(
        bffBin.path,
        const [],
        environment: {
          ...Platform.environment,
          'GLOBALVALUE_PORT': '$port',
          'GLOBALVALUE_OPEN_BROWSER': '0',
        },
        mode: ProcessStartMode.detachedWithStdio,
      );
    } catch (_) {
      // Graceful fallback: app remains 100% functional in local-first offline mode.
    }
  }

  void stop() {
    _process?.kill();
    _process = null;
  }
}
