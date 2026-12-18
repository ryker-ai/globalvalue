/// No-op stub for Web/PWA builds (served directly by desktop_launcher.py or Firebase Hosting).
class DesktopBffManager {
  DesktopBffManager._();
  static final DesktopBffManager instance = DesktopBffManager._();

  String get defaultBaseUrl => const String.fromEnvironment('GLOBALVALUE_BFF_URL', defaultValue: '');

  Future<void> ensureStarted() async {}

  void stop() {}
}
