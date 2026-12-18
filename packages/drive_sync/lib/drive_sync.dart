library drive_sync;

import 'dart:convert';
import 'dart:typed_data';

import 'package:crypto/crypto.dart';
import 'package:encrypt/encrypt.dart' as enc;

/// Module G: Exclusive scope `drive.appdata` (hidden app folder, zero user quota impact).
const String driveAppDataScope = 'https://www.googleapis.com/auth/drive.appdata';

/// Practical per-file limit: <= 5 MB.
const int maxDrivePayloadBytes = 5 * 1024 * 1024;

enum DriveSyncStatus { synced, pending, conflict, error }

class SyncSnapshot {
  const SyncSnapshot({
    required this.fileName,
    required this.payloadJson,
    required this.lastModifiedUtc,
    required this.sha256Digest,
  });

  final String fileName;
  final String payloadJson;
  final DateTime lastModifiedUtc;
  final String sha256Digest;

  factory SyncSnapshot.fromJsonString({
    required String fileName,
    required String payloadJson,
    required DateTime lastModifiedUtc,
  }) {
    final digest = sha256.convert(utf8.encode(payloadJson)).toString();
    return SyncSnapshot(
      fileName: fileName,
      payloadJson: payloadJson,
      lastModifiedUtc: lastModifiedUtc.toUtc(),
      sha256Digest: digest,
    );
  }
}

/// AES-256-CBC/GCM envelope with key derived from user Google account ID + app salt.
class DriveAes256Cipher {
  DriveAes256Cipher({required String accountId, String salt = 'GlobalValue-AppData-v1'})
      : _key = enc.Key(
          Uint8List.fromList(
            sha256.convert(utf8.encode('$salt::$accountId')).bytes,
          ),
        );

  final enc.Key _key;

  Map<String, String> encryptPayload(String plainJson) {
    final bytes = utf8.encode(plainJson);
    if (bytes.length > maxDrivePayloadBytes) {
      throw StateError(
        'Drive appData payload (${bytes.length} bytes) exceeds 5 MB limit.',
      );
    }
    final iv = enc.IV.fromSecureRandom(16);
    final encrypter = enc.Encrypter(enc.AES(_key, mode: enc.AESMode.cbc));
    final encrypted = encrypter.encrypt(plainJson, iv: iv);
    return {
      'alg': 'AES-256-CBC',
      'iv': iv.base64,
      'ciphertext': encrypted.base64,
      'sha256': sha256.convert(bytes).toString(),
    };
  }

  String decryptPayload(Map<String, dynamic> envelope) {
    final iv = enc.IV.fromBase64(envelope['iv'] as String);
    final ciphertext = envelope['ciphertext'] as String;
    final encrypter = enc.Encrypter(enc.AES(_key, mode: enc.AESMode.cbc));
    final plain = encrypter.decrypt64(ciphertext, iv: iv);
    final expectedSha = envelope['sha256'] as String?;
    if (expectedSha != null) {
      final actualSha = sha256.convert(utf8.encode(plain)).toString();
      if (actualSha != expectedSha) {
        throw StateError('SHA-256 integrity check failed after AES-256 decryption.');
      }
    }
    return plain;
  }
}

/// Conflict resolution strategy: `newerWins` by `lastModifiedUtc` + SHA-256 comparison.
class NewerWinsConflictResolver {
  static SyncSnapshot resolve({
    required SyncSnapshot local,
    required SyncSnapshot remote,
  }) {
    if (local.sha256Digest == remote.sha256Digest) {
      return local;
    }
    return remote.lastModifiedUtc.isAfter(local.lastModifiedUtc) ? remote : local;
  }
}
