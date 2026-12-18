import 'package:core_domain/core_domain.dart';
import 'package:drive_sync/drive_sync.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:globalvalue/data/local/drift_schema.dart';
import 'package:globalvalue/main.dart';

void main() {
  test('Section 0 guardrail blocks deterministic wording', () {
    expect(ProbabilisticGuardrail.isCompliant('Escenario de compra (evaluación condicional)'), isTrue);
    expect(ProbabilisticGuardrail.isCompliant('Precio objetivo 500 USD'), isFalse);
    expect(ProbabilisticGuardrail.isCompliant('Va a subir seguro'), isFalse);
    expect(ProbabilisticGuardrail.isCompliant('Vender ahora'), isFalse);
  });

  test('Module G Drive AES-256 roundtrip and newerWins conflict resolution', () {
    final cipher = DriveAes256Cipher(accountId: 'user-123');
    const payload = '{"portfolio":[{"ticker":"V","shares":10}]}';
    final encrypted = cipher.encryptPayload(payload);
    expect(encrypted['ciphertext'], isNot(payload));
    expect(cipher.decryptPayload(encrypted), equals(payload));
    expect(driveAppDataScope, equals('https://www.googleapis.com/auth/drive.appdata'));

    final older = SyncSnapshot.fromJsonString(
      fileName: 'portfolio.json',
      payloadJson: '{"v":1}',
      lastModifiedUtc: DateTime.utc(2026, 12, 17, 10),
    );
    final newer = SyncSnapshot.fromJsonString(
      fileName: 'portfolio.json',
      payloadJson: '{"v":2}',
      lastModifiedUtc: DateTime.utc(2026, 12, 18, 10),
    );
    expect(NewerWinsConflictResolver.resolve(local: older, remote: newer).payloadJson, '{"v":2}');
  });

  test('Section 3.2 Drift schema defines all 20 required tables', () {
    expect(GlobalValueSchemaSql.requiredTables.length, equals(20));
    expect(GlobalValueSchemaSql.createTableStatements.length, equals(20));
  });

  testWidgets('GlobalValueApp renders Home screen with Drive sync status', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: GlobalValueApp()));
    await tester.pumpAndSettle();
    expect(find.text('GlobalValue'), findsOneWidget);
    expect(find.text('Cartera GlobalValue (Local-First)'), findsOneWidget);
  });
}
