// Real WS06 wallet screen and S05 loopback network. Tested with UCSN-Coin
// 9178bbc0 and UCSN-Wallet 597b68ef. From Wallet's integration/cake/keys,
// copy this file into test/, install the package and Coin lab dependencies,
// export UCSN_COIN_ROOT pointing to the Coin checkout, and run:
// flutter test test/s05_exit_roundtrip_test.dart
// These are Flutter target-platform variants running on the test host.
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ucsn_ws03_lab/ucsn_lab/ws03/community.dart';
import 'package:ucsn_ws03_lab/ucsn_lab/ws03/s05.dart';
import 'package:ucsn_ws03_lab/ucsn_lab/ws03/send_panel.dart';
import 'package:ucsn_ws03_lab/ucsn_lab/ws03/vault.dart';

void main() {
  testWidgets(
    'confirmed exit, two wallet previews and final S05 receipts',
    (tester) async {
      await tester.binding.setSurfaceSize(const Size(1280, 1700));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      final dir = Directory.systemTemp.createTempSync('s05-wallet-roundtrip-');
      addTearDown(() => dir.deleteSync(recursive: true));
      late VaultSession anna, bela;
      late S05Peer peer;
      await tester.runAsync(() async {
        Future<VaultSession> create(String name) => VaultSession.create(
          VaultFile(File('${dir.path}/$name.vault')),
          'Disposable test password for $name',
        );
        anna = await create('Anna');
        bela = await create('Bela');
        addTearDown(anna.close);
        addTearDown(bela.close);
        final server = await Process.start('python3', [
          '-B',
          'tool/s05_test_network.py',
          Platform.environment['UCSN_COIN_ROOT']!,
          publicHex(anna.address),
          publicHex(bela.address),
          '--ws06',
        ]);
        server.stderr.listen(stderr.add);
        final lines = StreamIterator(
          server.stdout.transform(utf8.decoder).transform(const LineSplitter()),
        );
        addTearDown(() async {
          await server.stdin.close();
          await lines.cancel();
          expect(await server.exitCode.timeout(const Duration(seconds: 15)), 0);
        });
        expect(await lines.moveNext(), isTrue);
        peer = S05Peer.fromJson(jsonDecode(lines.current) as Json);
        server.stdin.writeln('quorum');
        expect(await lines.moveNext(), isTrue);
        expect(jsonDecode(lines.current), 'joined');
        final state = await communityInfo(peer, anna.address, anna.address);
        expect(state['participating'], true);
        final exit = communityIntent(
          peer,
          state,
          anna.address,
          'participation',
          false,
        );
        expect(
          (await sendCommunity(peer, anna, anna.address, exit))['status'],
          'finalized',
        );
        expect(
          (await communityInfo(
            peer,
            anna.address,
            anna.address,
          ))['participating'],
          false,
        );
        expect(
          (await communityInfo(
            peer,
            bela.address,
            bela.address,
          ))['participating'],
          true,
        );
      });

      Future<void> waitForText(String text) async {
        final deadline = DateTime.now().add(const Duration(seconds: 25));
        while (find.textContaining(text).evaluate().isEmpty) {
          if (DateTime.now().isAfter(deadline))
            fail('Timed out waiting for $text');
          await tester.runAsync(
            () => Future<void>.delayed(const Duration(milliseconds: 60)),
          );
          await tester.pump(const Duration(milliseconds: 100));
        }
      }

      Future<void> transfer(
        VaultSession from,
        VaultSession to,
        int amount,
        int bps,
        int fee,
        int debit,
      ) async {
        late Json q;
        late List before;
        await tester.runAsync(() async {
          before = (await peer.call('status', {}))['balances'] as List;
          q = await peer.call('wallet-quote', {
            'sender': publicHex(from.address),
            'recipient': publicHex(to.address),
            'amount': amount,
          });
          expect(
            [q['bps'], q['commission'], q['ops'], q['debit']],
            [bps, fee, 5, debit],
          );
        });
        await tester.runAsync(
          () => tester.pumpWidget(
            MaterialApp(
              theme: ThemeData(splashFactory: NoSplash.splashFactory),
              home: Scaffold(
                body: SingleChildScrollView(
                  child: S05SendPanel(from, key: ValueKey(from.address)),
                ),
              ),
            ),
          ),
        );
        await waitForText('Utalás ellenőrzése');
        final fields = find.byType(TextField);
        await tester.enterText(fields.at(0), jsonEncode(peer.profile));
        await tester.enterText(fields.at(1), to.address);
        await tester.enterText(fields.at(2), amount.toString());
        for (final button in [
          'Utalás ellenőrzése',
          'Jóváhagyás, aláírás és küldés',
        ]) {
          await waitForText(button);
          if (button.startsWith('Jóváhagyás')) {
            final preview = tester
                .widget<SelectableText>(
                  find.byWidgetPredicate(
                    (w) =>
                        w is SelectableText &&
                        (w.data ?? '').contains('Total debit'),
                  ),
                )
                .data!;
            for (final line in [
              'Recipient: ${to.address}',
              'Network: ${peer.network}',
              'Amount: $amount atoms',
              'Community commission (${bps == 0 ? '0%' : '0.5%'}): $fee atoms',
              'Operating fee: 5 atoms',
              'Total debit: $debit atoms',
            ]) {
              expect(preview.split('\n'), contains(line));
            }
            await tester.runAsync(() async {
              expect((await from.readTransfer()).$2, isNull);
              expect((await peer.call('status', {}))['balances'], before);
            });
          }
          await tester.ensureVisible(find.text(button));
          await tester.runAsync(() => tester.tap(find.text(button)));
          await tester.pump();
        }
        await waitForText('Végleges nyugta');
        await tester.runAsync(() async {
          final saved = (await from.readTransfer()).$2!;
          final i = saved.order.intent;
          for (final k in S05Order.fields.where(
            (k) => k != 'nonce' && !k.endsWith('_key'),
          )) {
            expect(i[k], q[k], reason: k);
          }
          expect(i['source_key'], publicHex(from.address));
          expect(i['destination_key'], publicHex(to.address));
          final receipt = await saved.receipt();
          expect(receipt['status'], 'finalized');
          expect(
            [
              receipt['amount'],
              receipt['commission'],
              receipt['operations'],
              receipt['debit'],
            ],
            [amount, fee, 5, debit],
          );
          expect(
            find.textContaining(receipt['block'] as String),
            findsOneWidget,
          );
          final balances = (await peer.call('status', {}))['balances'] as List;
          expect(balances[i['source']], before[i['source']] - debit);
          expect(balances[i['destination']], before[i['destination']] + amount);
          print(
            'height=${receipt['height']} bps=$bps amount=$amount fee=$fee ops=5 debit=$debit balances=${balances.sublist(3)}',
          );
        });
      }

      await transfer(anna, bela, 1000000, 0, 0, 1000005);
      await transfer(bela, anna, 250000, 50, 1250, 251255);
    },
    variant: TargetPlatformVariant({
      TargetPlatform.windows,
      TargetPlatform.macOS,
      TargetPlatform.iOS,
    }),
    timeout: const Timeout(Duration(minutes: 2)),
  );
}
