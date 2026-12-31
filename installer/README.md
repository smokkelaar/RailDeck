# Windows build

Use Windows x64 with Python 3.12 including Tk and NSIS 3.13. Open PowerShell in the repository root. Start with a clean checkout and a new virtual environment. These commands use the environment's Python directly.

## Prepare and test

```powershell
$ErrorActionPreference = 'Stop'
py -3.12 -m venv .venv-build
if ($LASTEXITCODE -ne 0) { throw 'Could not create the build environment' }
.\.venv-build\Scripts\python.exe -m pip install -r requirements.txt pyinstaller==6.22.3
if ($LASTEXITCODE -ne 0) { throw 'Could not install the build dependencies' }
.\.venv-build\Scripts\python.exe -B -m unittest discover -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
```

For a signed release, continue with [Windows code signing](../docs/CODE_SIGNING.md).

## Build an unsigned installer

Adjust the path to NSIS if needed.

```powershell
.\.venv-build\Scripts\python.exe -B installer\build.py --unsigned --makensis "C:\Program Files (x86)\NSIS\makensis.exe"
if ($LASTEXITCODE -ne 0) { throw 'Installer build failed' }
```

The build runs the app's offline self-test and writes a per-user installer and its SHA-256 file to **dist**. It stops if either filename already exists. To keep an earlier build, choose a fresh directory with `--out`. Third-party notices ship under **_internal/licenses**.

## Test a package

Use the full path of the setup file printed by a successful build. This example checks the matching checksum and installs a test copy in a new temporary directory. NSIS expects `/D=` last, with the path unquoted even if it contains spaces. The `/TEST` switch skips shortcuts and registration.

```powershell
$ErrorActionPreference = 'Stop'
$setup = Get-Item -LiteralPath (Read-Host 'Full path to the new setup executable').Trim('"')
$expected = (Get-Content -LiteralPath ($setup.FullName + '.sha256') -Raw).Trim()
$actual = (Get-FileHash -LiteralPath $setup.FullName -Algorithm SHA256).Hash
if ($expected -ne "$actual  $($setup.Name)") { throw 'Checksum mismatch' }
$testDir = Join-Path $env:TEMP ('RailDeck QA ' + [guid]::NewGuid().ToString('N'))
$install = Start-Process -FilePath $setup.FullName -ArgumentList "/S /TEST /D=$testDir" -Wait -PassThru -WindowStyle Hidden
if ($install.ExitCode -ne 0) { throw 'Test installation failed' }
$app = Join-Path $testDir 'RailDeck.exe'
$test = Start-Process -FilePath $app -ArgumentList '--self-test' -Wait -PassThru -WindowStyle Hidden
if ($test.ExitCode -ne 0) { throw 'Installed app self-test failed' }
Write-Output $testDir
```

For a signed build, inspect the setup file, `RailDeck.exe` and `Uninstall.exe` before cleanup. Check the publisher and timestamp under **Properties → Digital Signatures**. Then remove the test copy from the same PowerShell session.

```powershell
$uninstaller = Join-Path $testDir 'Uninstall.exe'
$remove = Start-Process -FilePath $uninstaller -ArgumentList '/S /TEST' -Wait -PassThru -WindowStyle Hidden
if ($remove.ExitCode -ne 0 -or (Test-Path -LiteralPath $app)) { throw 'Test uninstall failed' }
```
