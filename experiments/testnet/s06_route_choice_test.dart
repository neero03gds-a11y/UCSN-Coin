import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import '../lib/ucsn_lab/ws03/account.dart';
import '../lib/ucsn_lab/ws03/payment_route.dart';
import '../lib/ucsn_lab/ws03/s05.dart';

void main() {
  const coin = String.fromEnvironment('UCSN_COIN_ROOT');
  test(
    'Choose between two live producers and fall back after receiver link loss',
    () async {
      final owner = List.filled(32, 7);
      final address = 'ws03-local-${base64Url.encode(owner)}';
      final server = await Process.start('python3', [
        '-B',
        'tool/s05_test_network.py',
        coin,
        '09' * 32,
        '07' * 32,
      ]);
      server.stderr.listen(stderr.add);
      final lines = StreamIterator(
        server.stdout.transform(utf8.decoder).transform(const LineSplitter()),
      );
      Future<dynamic> next() async {
        expect(
          await lines.moveNext().timeout(const Duration(seconds: 20)),
          isTrue,
        );
        return jsonDecode(lines.current);
      }

      addTearDown(() async {
        await server.stdin.close();
        await lines.cancel();
        await server.exitCode;
      });
      final first = S05Peer.fromJson(await next() as Json);
      server.stdin.writeln('notice-links');
      final receiver = S05Peer.fromJson(await next() as Json);
      final directory = {
        ...first.profile,
        'payment_peers': [receiver.profile],
      };
      final initial = await first.balance(address);
      final request = ReceiveRequest.issue(address, receiver, 1000000, initial);
      final normal = await selectPaymentPeer(
        directory,
        preferredMember: receiver.member,
      );
      expect(normal.member, receiver.member);

      final heldOpen = await Socket.connect(receiver.host, receiver.port);
      addTearDown(heldOpen.destroy);
      String? hint;
      final deadline = DateTime.now().add(const Duration(seconds: 12));
      do {
        await Future<void>.delayed(const Duration(milliseconds: 400));
        hint = await probeReceiverRoute(directory, request);
      } while (hint != first.member && DateTime.now().isBefore(deadline));
      expect(hint, first.member);
      expect(
        (await selectPaymentPeer(directory, preferredMember: hint)).member,
        first.member,
      );
      heldOpen.destroy();
      server.stdin.writeln('cut');
      expect(await next(), 'cut');
      expect(await probeReceiverRoute(directory, request), isNull);
      expect(
        (await selectPaymentPeer(
          directory,
          preferredMember: receiver.member,
        )).member,
        first.member,
      );
      expect(await first.balance(address), initial);
    },
    skip: coin.isEmpty,
    timeout: const Timeout(Duration(minutes: 1)),
  );
}
