"""Windows Authenticode signing. No automatic certificate selection or key files."""
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
CERT = 'RAILDECK_CERT_SHA1'
DLIB = 'RAILDECK_SIGN_DLIB'
METADATA = 'RAILDECK_SIGN_METADATA'
TOOL = 'RAILDECK_SIGNTOOL'
RECEIPT = 'RAILDECK_UNINSTALL_RECEIPT'

# The only certificate consulted is the explicitly selected public thumbprint.
STORE_CHECK = r"""
$ErrorActionPreference = 'Stop'
$c = Get-Item -LiteralPath ('Cert:\CurrentUser\My\' + $env:RAILDECK_CERT_SHA1)
$now = Get-Date
$usage = $c.Extensions | Where-Object { $_.Oid.Value -eq '2.5.29.37' }
if (-not $c.HasPrivateKey -or $c.NotBefore -gt $now -or $c.NotAfter -le $now -or
    '1.3.6.1.5.5.7.3.3' -notin $usage.EnhancedKeyUsages.Value) {
    throw 'Select a current code signing certificate with a private key.'
}
"""

def configured():
    return any(key in os.environ for key in (CERT, DLIB, METADATA))


def external_file(key, expected=None):
    p = Path(os.environ.get(key, ''))
    if not p.is_absolute() or not p.is_file() or p.stat().st_size == 0:
        raise ValueError(f'Set {key} to the absolute path of a nonempty file.')
    p = p.resolve()
    if p.is_relative_to(ROOT) or (expected and p.name.lower() != expected):
        raise ValueError(f'Check {key}. Use the original file outside the source tree.')
    return str(p)


def check_metadata(file):
    def public_text(value):
        return isinstance(value, str) and value.strip() and value.isprintable()

    try:
        data = json.loads(Path(file).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        raise ValueError('Cannot read Artifact Signing metadata.') from None
    required = {'Endpoint', 'CodeSigningAccountName', 'CertificateProfileName'}
    if (not isinstance(data, dict) or set(data) - required - {'CorrelationId', 'ExcludeCredentials'}
            or not all(public_text(data.get(k)) for k in required)
            or ('CorrelationId' in data and not public_text(data['CorrelationId']))
            or not isinstance(data.get('ExcludeCredentials', []), list)
            or not all(public_text(value) for value in data.get('ExcludeCredentials', []))
            or not re.fullmatch(r'https://[a-z0-9]+\.codesigning\.azure\.net/?', data['Endpoint'])):
        raise ValueError('Use public Artifact Signing profile metadata and a regional Microsoft endpoint.')


@dataclass(frozen=True)
class Signer:
    tool: str
    provider: tuple
    timestamp: str

    @classmethod
    def load(cls):
        cert = os.environ.get(CERT, '')
        azure = DLIB in os.environ or METADATA in os.environ
        if (CERT in os.environ) == azure:
            raise ValueError('Choose exactly one signing identity. See docs/CODE_SIGNING.md.')
        if azure:
            dlib = external_file(DLIB, 'azure.codesigning.dlib.dll')
            metadata = external_file(METADATA)
            check_metadata(metadata)
            provider = ('/dlib', dlib, '/dmdf', metadata)
            timestamp = 'http://timestamp.acs.microsoft.com'
        else:
            if not re.fullmatch('[a-fA-F0-9]{40}', cert):
                raise ValueError(f'Set {CERT} to the 40 hex digits of the certificate thumbprint.')
            provider = ('/s', 'My', '/sha1', cert)
            timestamp = 'http://timestamp.digicert.com'
        return cls(external_file(TOOL, 'signtool.exe'), provider, timestamp)

    def check(self):
        if self.provider[0] == '/s':
            powershell = Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'
            subprocess.run([str(powershell), '-NoProfile', '-NonInteractive', '-Command', STORE_CHECK],
                           check=True, timeout=30)

    def sign(self, path):
        path = str(path.resolve(strict=True))
        # /tr precedes /td so older SDKs also apply SHA-256 to the RFC 3161 request.
        subprocess.run([self.tool, 'sign', '/fd', 'SHA256', '/tr', self.timestamp, '/td', 'SHA256',
                        *self.provider, path], check=True, timeout=300)
        # SignTool returns 2 for warnings, including a missing time stamp with /tw.
        subprocess.run([self.tool, 'verify', '/pa', '/all', '/tw', path], check=True, timeout=120)


def uninstaller(path):
    """NSIS invokes this on its temporary uninstaller before embedding it."""
    receipt = Path(os.environ[RECEIPT])
    if not receipt.is_absolute() or receipt.exists():
        raise ValueError('Missing or reused uninstaller signing stage.')
    # NSIS may use a .tmp filename. Give SignTool the real executable name.
    candidate = receipt.with_name('Uninstall.exe')
    if candidate.exists():
        raise ValueError('Uninstaller staging path already in use.')
    shutil.copyfile(path, candidate)
    Signer.load().sign(candidate)
    shutil.copyfile(candidate, path)
    if path.read_bytes() != candidate.read_bytes():
        raise RuntimeError('NSIS uninstaller differs from the verified copy.')
    with receipt.open('x', encoding='ascii') as proof:
        proof.write(hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] != '--uninstaller':
        raise SystemExit('Invoke installer/build.py.')
    uninstaller(Path(sys.argv[2]))
