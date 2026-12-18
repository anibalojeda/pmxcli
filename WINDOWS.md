# ProxmoxCLI for Windows x64

## 1. Put the app in a folder

Use a standard Windows account on an Intel or AMD 64-bit PC. No Python installation, administrator privileges or PATH changes are required. The preview is unsigned. Follow your organization's software policy and do not bypass security warnings.

1. Sign in to GitHub and open the [Windows preview builds](https://github.com/anibalojeda/proxmoxcli/actions/workflows/binaries.yml?query=branch%3Awindows-preview). Select a successful run and download **proxmoxcli-windows-amd64** under **Artifacts**.
2. In File Explorer, enter `%USERPROFILE%` in the address bar and create a folder called **ProxmoxCLI**.
3. Extract the ZIP into that folder. Rename `proxmoxcli-windows-amd64.exe` to `proxmoxcli.exe`. Turn on **View → Show → File name extensions** first to avoid a double extension. Keep `SHA256SUMS.txt` for verification.

The GitHub build is a single executable. The earlier local portable ZIP has a separate runtime folder and predates the Windows ownership fix. Use the GitHub build for testing.

For a Windows user named Alex, the two locations are:

| File | Example location |
| --- | --- |
| Application | `C:\Users\Alex\ProxmoxCLI\proxmoxcli.exe` |
| Private settings | `C:\Users\Alex\.proxmox\config` |

Only the application belongs in the downloaded folder. Your settings stay in your Windows profile when you replace the app.

## 2. Verify the app and try it offline

Open PowerShell. The commands use your own profile automatically. Do not type “Alex”.

```powershell
cd "$HOME\ProxmoxCLI"
Get-FileHash .\proxmoxcli.exe -Algorithm SHA256
```

Compare the result with the proxmoxcli.exe entry in SHA256SUMS.txt. Stop if it differs.

```powershell
.\proxmoxcli.exe --version
.\proxmoxcli.exe resources --preview
```

The first command prints the version. The second shows a request without contacting a server. The leading `.\` tells PowerShell to run the file in the current folder.

## 3. Set up your connection once

```powershell
.\proxmoxcli.exe config-init
notepad.exe "$HOME\.proxmox\config"
```

The first command creates a private template. It refuses to overwrite an existing config. If you already have one, keep it. If Windows reports a permission error, stop before entering your token.

In Notepad, replace the template with your own settings, using this example as a guide:

```ini
cluster=pve.example.org
port=8006
key=reader@pve!inventory=REPLACE_WITH_TOKEN_SECRET
```

- **cluster** is the server hostname or IP, without https:// or a port.
- **port** defaults to 8006. Leave the line out for the default.
- **key** combines your Proxmox token ID, an equals sign and the secret. Start with read-only access. Never paste the secret into PowerShell or a support message.
- For a private certificate, add `fingerprint=` followed by the independently verified SHA-256 certificate fingerprint. Never accept an unknown fingerprint.

Press **Ctrl+S** and close Notepad. Keep the filename **config** without a .txt suffix.

## 4. Check settings and connect

```powershell
.\proxmoxcli.exe config-check
```

This verifies local file permissions and format. It does not test the token against Proxmox. When the server is reachable through your network or VPN, try these read-only queries:

```powershell
.\proxmoxcli.exe cluster
.\proxmoxcli.exe resources
```

## Run from any directory

Use the full path in PowerShell:

```powershell
& "$HOME\ProxmoxCLI\proxmoxcli.exe" resources
```

For a shorter command, add the application folder to your **user** Path under **Edit environment variables for your account → Path → Edit → New**. Use the full folder path printed by `Join-Path $HOME 'ProxmoxCLI'`. Open a new PowerShell window and run `proxmoxcli --version`.

## Common problems

- **Command not found** — open the app folder and use `.\proxmoxcli.exe`. Check that the ZIP was extracted and that the folder is not nested twice.
- **Config not found** — check `$HOME\.proxmox\config` and make sure Notepad did not add .txt.
- **Access rejected** — the config must belong to your account. Only your account, SYSTEM and local Administrators may have access.
- **HTTP 401 or 403** — check your token ID and secret, then verify the token's permissions on the requested resources.
