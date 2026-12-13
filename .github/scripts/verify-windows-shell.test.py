import contextlib
import importlib.util
import io
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile


VERIFIER_PATH = Path(__file__).with_name('verify-windows-shell.py')
SPEC = importlib.util.spec_from_file_location('verify_windows_shell', VERIFIER_PATH)
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)

NS = {
    'appx': 'http://schemas.microsoft.com/appx/manifest/foundation/windows10',
    'com': 'http://schemas.microsoft.com/appx/manifest/com/windows10',
    'desktop4': 'http://schemas.microsoft.com/appx/manifest/desktop/windows10/4',
    'desktop5': 'http://schemas.microsoft.com/appx/manifest/desktop/windows10/5',
}
ROOT = Path(__file__).resolve().parents[2]
MANIFEST = (ROOT / 'native/WinExplorerCommand/AppxManifest.xml.in').read_text(encoding='utf-8')
ICON = (ROOT / 'docs/assets/reforked.png').read_bytes()


def manifest_fixture(architecture):
    return ET.fromstring(MANIFEST.replace('@ARCHITECTURE@', architecture)
                         .replace('@PUBLISHER@', VERIFIER.TEST_PUBLISHER)
                         .replace('@VERSION@', '1.2.1.0')
                         .replace('@DESCRIPTION@', 'Open files and folders in Reforked'))


def pe_fixture(architecture):
    image = bytearray(0x86)
    image[:2] = b'MZ'
    struct.pack_into('<I', image, 0x3c, 0x80)
    struct.pack_into('<4sH', image, 0x80, b'PE\0\0', {'x64': 0x8664, 'arm64': 0xAA64}[architecture])
    return bytes(image)


def package_fixture(root, signature=False):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as package:
        package.writestr('AppxManifest.xml', ET.tostring(root, encoding='utf-8', xml_declaration=True))
        if signature:
            package.writestr('AppxSignature.p7x', b'an unexpected signature')
    return buffer.getvalue()


def payload_fixture(architecture):
    return {
        'reforked-shell.dll': pe_fixture(architecture),
        'reforked-shell.msix': package_fixture(manifest_fixture(architecture)),
        'reforked-shell.png': ICON,
        'reforked-shell-integration.ps1': b'param([string] $Action, [string] $InstallDirectory)\n',
        'reforked-shell.properties': b'menu.open.folder=Open with Reforked\nmenu.edit.file=Edit with Reforked\n',
    }


class WindowsShellPackagingTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)

    def distribution(self, architecture='x64', payload=None, prefix='Reforked/', filename=None):
        if filename is None:
            filename = 'reforked.win.zip' if architecture == 'x64' else 'reforked-aarch64.win.zip'
        path = self.directory / filename
        if payload is None:
            payload = payload_fixture(architecture)
        with zipfile.ZipFile(path, 'w') as archive:
            for name, data in payload.items():
                archive.writestr(f'{prefix}bin/{name}', data)
        return path

    def reject_manifest(self, root):
        payload = payload_fixture('x64')
        payload['reforked-shell.msix'] = package_fixture(root)
        with self.assertRaises(ValueError):
            VERIFIER.verify_archive(self.distribution(payload=payload), 'x64')

    def test_accepts_both_architectures_with_flat_or_product_root(self):
        for architecture in ('x64', 'arm64'):
            for prefix in ('', 'Reforked/'):
                with self.subTest(architecture=architecture, prefix=prefix):
                    VERIFIER.verify_archive(self.distribution(architecture, prefix=prefix), architecture)

    def test_command_line_accepts_a_complete_distribution_pair(self):
        self.distribution('x64')
        self.distribution('arm64')
        result = subprocess.run([sys.executable, str(VERIFIER_PATH), str(self.directory)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_public_build_excludes_the_menu_on_both_architectures(self):
        payload = {'reforked64.exe': b'launcher', 'reforked-shell-integration.ps1': b'script'}
        self.distribution('x64', payload)
        arm = self.distribution('arm64', payload)
        command = [sys.executable, str(VERIFIER_PATH), str(self.directory), '--without-menu']
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        with zipfile.ZipFile(arm, 'a') as archive:
            archive.writestr('other/Bin/Reforked-Shell.MSIX', b'test package')
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unexpected Windows menu test file', result.stderr)

    def test_rejects_missing_or_empty_payload_files(self):
        for name in payload_fixture('x64'):
            for missing in (True, False):
                with self.subTest(name=name, missing=missing):
                    payload = payload_fixture('x64')
                    if missing:
                        del payload[name]
                    else:
                        payload[name] = b''
                    with self.assertRaises(ValueError):
                        VERIFIER.verify_archive(self.distribution(payload=payload), 'x64')

    def test_rejects_duplicate_entries(self):
        path = self.distribution()
        with zipfile.ZipFile(path, 'a') as archive, self.assertWarns(UserWarning):
            archive.writestr('Reforked/bin/reforked-shell.dll', pe_fixture('x64'))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            VERIFIER.verify_archive(path, 'x64')

    def test_rejects_payload_split_between_products(self):
        payload = payload_fixture('x64')
        dll = payload.pop('reforked-shell.dll')
        path = self.distribution(payload=payload)
        with zipfile.ZipFile(path, 'a') as archive:
            archive.writestr('AnotherProduct/bin/reforked-shell.dll', dll)
        with self.assertRaisesRegex(ValueError, 'same bin directory'):
            VERIFIER.verify_archive(path, 'x64')

    def test_rejects_dll_from_the_other_architecture(self):
        for expected, actual in (('x64', 'arm64'), ('arm64', 'x64')):
            with self.subTest(expected=expected):
                payload = payload_fixture(expected)
                payload['reforked-shell.dll'] = pe_fixture(actual)
                with self.assertRaises(ValueError):
                    VERIFIER.verify_archive(self.distribution(expected, payload), expected)

    def test_rejects_package_from_the_other_architecture(self):
        for expected, actual in (('x64', 'arm64'), ('arm64', 'x64')):
            with self.subTest(expected=expected):
                payload = payload_fixture(expected)
                payload['reforked-shell.msix'] = package_fixture(manifest_fixture(actual))
                with self.assertRaises(ValueError):
                    VERIFIER.verify_archive(self.distribution(expected, payload), expected)

    def test_rejects_invalid_pe_signatures(self):
        for offset in (0, 0x80):
            with self.subTest(offset=offset):
                payload = payload_fixture('x64')
                dll = bytearray(payload['reforked-shell.dll'])
                dll[offset:offset + 2] = b'??'
                payload['reforked-shell.dll'] = bytes(dll)
                with self.assertRaises(ValueError):
                    VERIFIER.verify_archive(self.distribution(payload=payload), 'x64')

    def test_rejects_truncated_dll_headers(self):
        payload = payload_fixture('x64')
        for size in (2, 0x84):
            with self.subTest(size=size):
                payload['reforked-shell.dll'] = pe_fixture('x64')[:size]
                with self.assertRaises(ValueError):
                    VERIFIER.verify_archive(self.distribution(payload=payload), 'x64')

    def test_rejects_incorrect_package_identity(self):
        for attribute, value in (('Name', 'Another.Explorer'), ('Publisher', 'CN=Reforked'),
                                 ('ProcessorArchitecture', 'neutral')):
            with self.subTest(attribute=attribute):
                root = manifest_fixture('x64')
                root.find('appx:Identity', NS).set(attribute, value)
                self.reject_manifest(root)

    def test_rejects_missing_identity(self):
        root = manifest_fixture('x64')
        root.remove(root.find('appx:Identity', NS))
        self.reject_manifest(root)

    def test_rejects_a_signature_in_the_unsigned_test_package(self):
        payload = payload_fixture('x64')
        payload['reforked-shell.msix'] = package_fixture(manifest_fixture('x64'), signature=True)
        with self.assertRaises(ValueError):
            VERIFIER.verify_archive(self.distribution(payload=payload), 'x64')

    def test_rejects_each_missing_context_menu(self):
        for item_type in ('*', 'Directory', 'Directory\\Background'):
            with self.subTest(item_type=item_type):
                root = manifest_fixture('x64')
                menu = root.find('.//desktop4:FileExplorerContextMenus', NS)
                item = next(item for item in menu if item.get('Type') == item_type)
                menu.remove(item)
                self.reject_manifest(root)

    def test_rejects_menu_types_without_commands(self):
        for item_type in ('*', 'Directory', 'Directory\\Background'):
            with self.subTest(item_type=item_type):
                root = manifest_fixture('x64')
                item = next(item for item in root.findall('.//desktop5:ItemType', NS)
                            if item.get('Type') == item_type)
                item.remove(item.find('desktop5:Verb', NS))
                self.reject_manifest(root)

    def test_rejects_incorrect_or_missing_command_bindings(self):
        for attribute, value in (('Id', 'UnrelatedCommand'), ('Clsid', None),
                                 ('Clsid', '11111111-1111-1111-1111-111111111111')):
            with self.subTest(attribute=attribute, value=value):
                root = manifest_fixture('x64')
                command = root.find('.//desktop5:Verb', NS)
                if value is None:
                    del command.attrib[attribute]
                else:
                    command.set(attribute, value)
                self.reject_manifest(root)

    def test_rejects_missing_or_misbound_com_server(self):
        for mutation in ('missing', 'wrong_id', 'wrong_path'):
            with self.subTest(mutation=mutation):
                root = manifest_fixture('x64')
                server = root.find('.//com:SurrogateServer', NS)
                command_class = server.find('com:Class', NS)
                if mutation == 'missing':
                    server.remove(command_class)
                elif mutation == 'wrong_id':
                    command_class.set('Id', '11111111-1111-1111-1111-111111111111')
                else:
                    command_class.set('Path', 'bin\\missing-shell.dll')
                self.reject_manifest(root)

    def test_rejects_a_non_png_menu_icon(self):
        payload = payload_fixture('x64')
        payload['reforked-shell.png'] = b'<svg xmlns="http://www.w3.org/2000/svg"/>'
        with self.assertRaises(ValueError):
            VERIFIER.verify_archive(self.distribution(payload=payload), 'x64')

    def test_rejects_a_missing_distribution_architecture(self):
        for present in ('x64', 'arm64'):
            with self.subTest(present=present):
                path = self.distribution(present)
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(ValueError):
                    VERIFIER.verify_distributions(self.directory)
                path.unlink()

    def test_rejects_duplicate_distribution_architectures(self):
        self.distribution('x64')
        self.distribution('arm64')
        self.distribution('x64', filename='older-reforked.win.zip')
        with self.assertRaises(ValueError):
            VERIFIER.verify_distributions(self.directory)

    def test_command_line_fails_for_a_damaged_distribution(self):
        self.distribution('x64')
        payload = payload_fixture('arm64')
        del payload['reforked-shell.msix']
        self.distribution('arm64', payload)
        result = subprocess.run([sys.executable, str(VERIFIER_PATH), str(self.directory)],
                                capture_output=True, text=True, check=False)
        self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
