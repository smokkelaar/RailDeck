# Windows code signing

RailDeck can sign the app, the embedded uninstaller and the final setup executable. A signed release needs a verified publisher identity. Microsoft notes that [SmartScreen reputation can still take time to build](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options).

Use the [Windows build instructions](../installer/README.md) to prepare a clean build environment and run the tests. Work from the repository root in an activated PowerShell session. Use a reviewed checkout and a trusted build machine. Keep private keys, passwords, PINs and tokens out of the repository, build arguments and logs.

## Choose one identity

**Windows certificate store.** Use a publicly trusted code signing certificate in `Cert:\CurrentUser\My`. Its private key can stay on a hardware token or in a provider's secure key store. Install the provider's middleware and use its own prompt for authorization. Copy the public thumbprint from the chosen certificate. Windows uses this identifier to select a single certificate. The file and timestamp digests use SHA-256.

```powershell
$env:RAILDECK_CERT_SHA1 = (Read-Host 'Public certificate thumbprint') -replace '\s',''
```

**Azure Artifact Signing.** Use a public trust profile with a validated publisher and the Certificate Profile Signer role. Check [Microsoft’s current eligibility rules](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/code-signing-options) first. Microsoft currently lists EU organizations as eligible and limits individual enrollment to the US and Canada.

Install the [Microsoft signing client and matching x64 tools](https://learn.microsoft.com/en-us/azure/trusted-signing/how-to-signing-integrations). Authenticate through a supported identity such as a signed-in Azure CLI account or a managed identity. In a separate PowerShell session, point to the official DLL and your external metadata file.

```powershell
$env:RAILDECK_SIGN_DLIB = Read-Host 'Full path to Azure.CodeSigning.Dlib.dll'
$env:RAILDECK_SIGN_METADATA = Read-Host 'Full path to the signing metadata JSON'
```

Use the regional endpoint shown in your Azure account. The following example uses West Europe. Store only public profile information in this file outside the checkout.

```json
{
  "Endpoint": "https://weu.codesigning.azure.net",
  "CodeSigningAccountName": "your-signing-account",
  "CertificateProfileName": "your-release-profile"
}
```

## Check and build

Set the full path to Microsoft's x64 [SignTool](https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool) from the Windows SDK or the signing client. Adjust the NSIS path if needed.

```powershell
$env:RAILDECK_SIGNTOOL = Read-Host 'Full path to signtool.exe'
python -B installer\build.py --check-signing
if ($LASTEXITCODE -ne 0) { throw 'Signing configuration failed' }
python -B installer\build.py --sign --out dist\signed --makensis "C:\Program Files (x86)\NSIS\makensis.exe"
if ($LASTEXITCODE -ne 0) { throw 'Do not publish this build' }
```

The check validates local settings and, for the Windows store, the certificate’s validity period, code signing usage and private key association. Cloud permissions, token access and timestamp connectivity are tested only during signing.

The build signs a staged copy of `RailDeck.exe`. [NSIS runs its uninstaller hook](https://nsis.sourceforge.io/Docs/Chapter5.html) before packaging `Uninstall.exe`. SignTool then signs the completed setup. Each signature uses an RFC 3161 timestamp from DigiCert or Microsoft and must pass `verify /pa /all /tw`. Warnings stop the build. The SHA-256 file covers the final signed installer. A failed signing step can leave an older release in the output directory.

Before publishing, use [test mode](../installer/README.md) to inspect all three files. Confirm the intended publisher and timestamp in **Properties → Digital Signatures**. Publish only the verified installer and its matching checksum.

For local testing use `--unsigned` and a separate output directory. With signing credentials configured, omitting the choice stops the build. Never sign a reused `--payload` unless you have verified its source and contents.
