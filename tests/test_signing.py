"""Offline packaging checks. No real certificates, signing, network or installation."""
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from installer import build, signing


class Signing(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=ROOT/'installer', prefix='QA & signing ')
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.out = self.root/'out'
        self.payload = self.root/'payload'
        (self.payload/'_internal').mkdir(parents=True)
        self.app = self.payload/'RailDeck.exe'
        self.app.write_bytes(b'unsigned fixture')
        self.tool = self.root/'signtool.exe'
        self.tool.touch()
        self.args = ['--payload',str(self.payload),'--out',str(self.out)]
        env = {'SystemRoot':str(self.root),signing.TOOL:str(self.tool)}
        for context in (patch.dict(os.environ,env,clear=True),
                        patch.object(signing,'ROOT',self.root/'checkout'),
                        patch.object(sys,'platform','win32'), redirect_stdout(io.StringIO()),
                        redirect_stderr(io.StringIO())):
            self.enterContext(context)
        self.process = self.enterContext(patch('subprocess.run',side_effect=self.simulate))
        self.steps = []
        self.error = None

    def simulate(self, cmd, **kwargs):
        self.assertTrue(kwargs['check'])
        if cmd[0]=='makensis.exe':
            self.steps.append('compile')
            options = dict(a[2:].split('=',1) for a in cmd if a.startswith('/D') and '=' in a)
            output = Path(options['OUTPUT'])
            if '/DSIGN_UNINSTALLER' in cmd:
                self.assertEqual((Path(options['PAYLOAD'])/'RailDeck.exe').read_bytes(),b'signed')
                if self.error!='skipped hook':
                    uninstaller = output.parent/'temporary uninstaller.tmp'
                    uninstaller.touch()
                    with patch.dict(os.environ,kwargs['env']):
                        signing.uninstaller(uninstaller)
                    self.assertEqual(uninstaller.read_bytes(),b'signed')
                    if self.error=='modified uninstaller':
                        (output.parent/'Uninstall.exe').write_bytes(b'changed')
            output.write_bytes(b'compiled')
        elif cmd[0].endswith('powershell.exe'):
            self.steps.append('preflight')
            self.assertIn('-NonInteractive',cmd)
        else:
            self.assertEqual(cmd[0],str(self.tool))
            file = Path(cmd[-1])
            self.steps.append((cmd[1],file.name if file.name in ('RailDeck.exe','Uninstall.exe') else 'setup'))
            if cmd[1]=='sign':
                self.assertEqual(cmd[2:5],['/fd','SHA256','/tr'])
                self.assertEqual(cmd[6:8],['/td','SHA256'])
                self.assertFalse(set(cmd).intersection(('/p','/f','/a','/t')))
                file.write_bytes(b'signed')
            else:
                self.assertEqual(cmd[1:-1],['verify','/pa','/all','/tw'])
        if self.steps[-1]==self.error:
            raise subprocess.CalledProcessError(2,cmd)

    def test_no_identity_or_invalid_thumbprint_never_builds(self):
        for cert in (None,'','A'*39,'-'*40):
            if cert is not None:os.environ[signing.CERT]=cert
            with self.assertRaises(SystemExit):
                build.main(['--sign',*self.args])
        self.process.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_missing_certificate_stops_before_build(self):
        os.environ[signing.CERT]='C'*40
        self.error='preflight'
        with self.assertRaises(SystemExit):
            build.main(['--sign',*self.args])
        self.assertEqual(self.steps,['preflight'])
        self.assertFalse(self.out.exists())

    def test_check_only(self):
        os.environ[signing.CERT]='C'*40
        build.main(['--check-signing'])
        self.assertEqual(self.steps,['preflight'])

    def test_explicit_unsigned_build(self):
        os.environ[signing.CERT]='C'*40
        with self.assertRaises(SystemExit):
            build.main(self.args)
        build.main(['--unsigned',*self.args])
        self.assertEqual(self.steps,['compile'])
        self.assertEqual(next(self.out.glob('*.exe')).read_bytes(),b'compiled')

    def test_signing_order_and_final_checksum(self):
        os.environ[signing.CERT]='C'*40
        build.main(['--sign',*self.args])
        self.assertEqual(self.steps,['preflight',('sign','RailDeck.exe'),('verify','RailDeck.exe'),
                         'compile',('sign','Uninstall.exe'),('verify','Uninstall.exe'),
                         ('sign','setup'),('verify','setup')])
        self.assertEqual(self.process.call_args_list[1].args[0][8:-1],['/s','My','/sha1','C'*40])
        self.assertEqual(self.app.read_bytes(),b'unsigned fixture')
        exe=next(self.out.glob('*.exe'))
        self.assertEqual(exe.with_suffix('.exe.sha256').read_text(),
                         hashlib.sha256(b'signed').hexdigest()+'  '+exe.name+'\n')

    def test_no_release_after_missing_hook_or_warning(self):
        os.environ[signing.CERT]='C'*40
        for failure in ('skipped hook','modified uninstaller',('verify','Uninstall.exe'),
                        ('sign','RailDeck.exe'),('verify','RailDeck.exe'),('verify','setup')):
            self.error=failure
            with self.subTest(failure=failure), self.assertRaises((RuntimeError,subprocess.CalledProcessError)):
                build.main(['--sign',*self.args])
            self.assertFalse(list(self.out.iterdir()))
        self.assertIn("!uninstfinalize", (ROOT/'installer'/'RailDeck.nsi').read_text(encoding='utf8'))

    def test_no_private_files_in_reused_payload(self):
        (self.payload/'_internal'/'credentials.pfx').touch()
        with self.assertRaises(RuntimeError):
            build.main(['--unsigned',*self.args])
        self.process.assert_not_called()

    def test_cloud_identity_and_public_metadata_only(self):
        dll=self.root/'Azure.CodeSigning.Dlib.dll'
        dll.touch()
        profile=self.root/'profile.json'
        os.environ.update({signing.DLIB:str(dll),signing.METADATA:str(profile)})
        data=dict(Endpoint='https://weu.codesigning.azure.net',CodeSigningAccountName='example',
                  CertificateProfileName='release')
        profile.write_text(json.dumps(data))
        build.main(['--sign',*self.args])
        cmd=self.process.call_args_list[0].args[0]
        self.assertEqual(cmd[8:-1],['/dlib',str(dll),'/dmdf',str(profile)])
        self.assertNotIn('preflight',self.steps)
        for change in (dict(Endpoint='https://weu.codesigning.azure.net.example.com'),dict(Secret='invalid')):
            profile.write_text(json.dumps({**data,**change}))
            with self.assertRaises(ValueError):signing.Signer.load()
        os.environ[signing.CERT]='A'*40
        with self.assertRaisesRegex(ValueError,'exactly one'):signing.Signer.load()
