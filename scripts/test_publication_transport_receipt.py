import json
import hashlib
import importlib
import io
from contextlib import redirect_stdout
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from publication_transport_receipt import json_after, recorded_run


class PublicationReceiptRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'operation.json'
        self.options = dict(input=b'data', receipt_path=self.path,
                            metadata={'package_sha256':'reviewed-package','mode':'commit'}, timeout=300)

    def read(self):
        return json.loads(self.path.read_text(encoding='utf-8'))

    def test_timeout_keeps_identity_and_partial_output_without_retry(self):
        def interrupted(*args, **kwargs):
            initial = self.read()
            self.assertEqual(initial['package_sha256'], 'reviewed-package')
            self.assertEqual(initial['status'], 'unconfirmed')
            raise subprocess.TimeoutExpired(args[0], 300, output=b'possibly committed\n', stderr=b'partial stderr')
        with patch('publication_transport_receipt.subprocess.run', side_effect=interrupted) as runner:
            result = recorded_run(['ssh'], **self.options)
        self.assertEqual(runner.call_count, 1)
        self.assertEqual(self.read(), result)
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertIsNone(result['returncode'])
        self.assertEqual(result['error'], 'timeout')
        self.assertEqual(result['stdout'], 'possibly committed\n')
        self.assertEqual(result['stderr'], 'partial stderr')

    def test_existing_receipt_prevents_a_second_remote_execution(self):
        self.path.write_text('{"status":"unconfirmed"}', encoding='utf-8')
        before = self.path.read_bytes()
        with patch('publication_transport_receipt.subprocess.run') as runner:
            with self.assertRaises(FileExistsError):
                recorded_run(['ssh'], **self.options)
        runner.assert_not_called()
        self.assertEqual(self.path.read_bytes(), before)

    def test_missing_or_invalid_remote_receipt_is_not_confirmed(self):
        for stdout in [b'no marker', b'MARK[]', b'MARK{broken']:
            with self.subTest(stdout=stdout), tempfile.TemporaryDirectory() as directory:
                options = dict(self.options, receipt_path=Path(directory)/'receipt.json')
                with patch('publication_transport_receipt.subprocess.run', return_value=subprocess.CompletedProcess([],0,stdout,b'')):
                    result = recorded_run(['ssh'], **options,
                        decode_result=lambda text:{'result':json_after(text,'MARK')})
                self.assertEqual(result['status'], 'unconfirmed')
                self.assertEqual(result['error'], 'invalid_remote_receipt')
                self.assertEqual(result['stdout'], stdout.decode())

    def test_completed_remote_receipt_is_saved(self):
        with patch('publication_transport_receipt.subprocess.run', return_value=subprocess.CompletedProcess([],0,b'MARK{"status":"committed"}',b'')):
            result = recorded_run(['ssh'], **self.options,
                decode_result=lambda text:{'result':json_after(text,'MARK')})
        self.assertEqual(self.read(), result)
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(result['result']['status'], 'committed')

    def test_nonzero_ssh_and_start_failure_keep_unconfirmed_receipts(self):
        with patch('publication_transport_receipt.subprocess.run', return_value=subprocess.CompletedProcess([],255,b'partial',b'disconnected')):
            result = recorded_run(['ssh'], **self.options)
        self.assertEqual(result['status'], 'unconfirmed')
        self.assertEqual(result['returncode'], 255)
        self.assertEqual(self.read(), result)
        with tempfile.TemporaryDirectory() as directory:
            with patch('publication_transport_receipt.subprocess.run', side_effect=FileNotFoundError('ssh missing')):
                result = recorded_run(['ssh'], **dict(self.options,receipt_path=Path(directory)/'receipt.json'))
            self.assertEqual(result['status'], 'unconfirmed')
            self.assertEqual(result['error'], 'transport_error')

    def test_all_equipment_publishers_keep_commit_identity_on_timeout(self):
        destination = 'owner@example.test'
        modules = ['publish_equipment_catalog', 'publish_item_translation_pages',
                   'publish_item_context_notes', 'publish_item_original_art']
        for name in modules:
            with self.subTest(publisher=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                image = root/'piece.png'
                image.write_bytes(b'transport fixture; no actual import')
                packet = root/'packet.json'
                packet.write_text(json.dumps({'schema':'dndtools.item-art.v1','entries':[
                    {'image_file':image.name,'sha256':hashlib.sha256(image.read_bytes()).hexdigest()}]}),encoding='utf-8')
                sha = hashlib.sha256(packet.read_bytes()).hexdigest()
                proof = root/'backup.json'
                proof.write_text(json.dumps({'ssh_target':destination,'returncode':0,'restore_verified':True}),encoding='utf-8')
                path = root/'receipts/attempt.json'
                art = name == 'publish_item_original_art'
                flag = '--expected-manifest-sha256' if art else '--expected-package-sha256'
                argv = [name,str(packet),'--ssh-target',destination,'--receipt',str(path),
                        '--commit',flag,sha,'--backup-proof',str(proof)]
                with patch('sys.argv',argv), redirect_stdout(io.StringIO()):
                    with patch('publication_transport_receipt.subprocess.run',
                               side_effect=subprocess.TimeoutExpired('ssh',300,output=b'uncertain')) as runner:
                        with self.assertRaises(SystemExit):
                            importlib.import_module(name).main()
                self.assertEqual(runner.call_count,1)
                receipt = json.loads(path.read_text(encoding='utf-8'))
                self.assertEqual(receipt['status'],'unconfirmed')
                self.assertEqual(receipt['mode'],'commit')
                self.assertEqual(receipt['manifest_sha256' if art else 'package_sha256'],sha)
                self.assertEqual(receipt['stdout'],'uncertain')
                if art:self.assertTrue(receipt['remote_receipt'].startswith('/var/lib/dndtools/item-art-ops/'))


if __name__ == '__main__':unittest.main()
