| <img width="120" height="140" alt="image" src="https://github.com/user-attachments/assets/d32eac6e-7b00-4eee-9009-2381c1dd9c36" /> |
| :---: |
| SMS app that receives messages over SSH, posts them to a dated log file, and displays them in a desktop viewer. |
| <img width="960" height="660" alt="new_mom" src="https://github.com/user-attachments/assets/451a861e-5922-4fac-8323-5979c4f4d819" /> |

## Features

<table>
  <thead>
    <tr>
      <th align="left">OS</th>
      <th align="center">Desktop Notifications</th>
      <th align="center">View Messages</th>
      <th align="center">Send Messages</th>
      <th align="center">Media Transfers</th>
      <th align="center">Contact Assignment</th>
      <th align="center">Groupchat Support</th>
      <th align="center">Search</th>
      <th align="center">Auto-Refresh</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td>Linux</td>
      <td align="center">✅</td>
      <td align="center" rowspan="3">✅<br>(Desktop Viewer - PySide6)</td>
      <td align="center" rowspan="3">❌<br>(Unsupported in iOS)</td>
      <td align="center" rowspan="3">❌<br>(Pending integration)</td>
      <td align="center" rowspan="3">✅<br>(Manual / vCard Import)</td>
      <td align="center" rowspan="3">✅</td>
      <td align="center" rowspan="3">✅<br>(Sidebar + in-chat)</td>
      <td align="center" rowspan="3">✅<br>(2s Default, Configurable)</td>
    </tr>
    <tr>
      <td>Windows</td>
      <td align="center" rowspan="2">❌<br>(Unwired)</td>
    </tr>
    <tr>
      <td>MacOS</td>
    </tr>
  </tbody>
</table>


## Changelog 

### V5
<details open>
        <summary>Hide</summary>
        
- Settings dialog: General (auto-refresh interval, auto-open from notification, show unknown names, log path), Theme (Dark/Light/System, persisted via QSettings), About (dynamic version v5, MIT License)
- In-chat search: 🔍 button in header or Ctrl+F within a conversation; filters message bubbles, shows match count, jumps to first match; Escape clears
- Message actions: right-click any message bubble → "Copy message text", "Copy all messages in conversation", "Copy sender"
- Multi-line messages: continuation lines in logs are now preserved and rendered as part of their message (previously silently dropped)
- Scroll preservation: when you scroll up to read history, refreshing won't jump your position
- Contact manager: new `edit <phone> <name>` subcommand (add/edit/remove now complete)
- Portability: all hardcoded `/home/brgjr10` paths replaced with `$HOME`; sms-notify.sh hardened with `set -euo pipefail`, arg validation, tool checks, newline sanitization, and log retention (12 months, 10 MiB max per log)
- Packaging: requirements.txt, LICENSE (MIT), updated PyInstaller spec (GUI mode, embedded icon, documented reproducible build), installer installs binary when available
</details>

### V4
<details>
        <summary>View</summary>
    
| Enhanced UI Look | Groupchats |
| :---: | :---: |
| <img width="960" height="660" alt="new_mom" src="https://github.com/user-attachments/assets/451a861e-5922-4fac-8323-5979c4f4d819" /> | <img width="960" height="660" alt="new_group" src="https://github.com/user-attachments/assets/edca9363-35b8-459d-ae52-fbd7e6896d8c" /> |

- Viewer search bar filters the sidebar by contact name/number or message text, and re-applies on refresh.

| Search |
| :---: |
| <img width="480" height="330" alt="new_search" src="https://github.com/user-attachments/assets/b0717510-f87a-4615-acad-0011eb6ed0e8" /> |

- In-app contact manager: add/edit/remove contacts, plus “Name contact” for unknown numeric senders, backed by `~/.config/sms-notify/contacts.json` with atomic writes. Viewer resolves stored numbers to names on load so existing chats relabel.

| Unknown Number Dialog |
| :---: |
| <img width="520" height="400" alt="new_unknown_dialog" src="https://github.com/user-attachments/assets/d218df44-5662-4cb0-a7c7-44ee8d301e3f" /> |

- Auto-refresh: viewer polls the log every 2 s and picks up new messages without reopening.
- Smooth scrolling: scroll-to-bottom on new messages/chat switch, long-hover message highlight with smooth scroll-into-view, and rubber-band bounce at scroll edges.
</details>

### V3
<details>
    <summary>View</summary>
Groupchat support added. 

| Small UI Changes |
| :---: |
| <img width="960" height="660" alt="v4_main" src="https://github.com/user-attachments/assets/8a665ef4-39f7-4c98-927b-4f6879e72c41" /> |

| Integrated Contacts Page |
| :---: |
| <img width="520" height="560" alt="v4_main_contacts" src="https://github.com/user-attachments/assets/ccb40261-b92d-4640-a76c-fa989e55cece" /> |

</details>

### V2
<details>
  <summary>View</summary>
  <img width="622" height="613" alt="image" src="https://github.com/user-attachments/assets/d28b6ca7-1d09-44b2-8b3f-57a57bbfbcbd" />
</details>

### V1
<details>
  <summary>View</summary>
  <img width="765" height="674" alt="image" src="https://github.com/user-attachments/assets/359cfa7d-0246-4101-9f06-5d114ebdd5ee" />
</details>

## Contents

- `sms-notify.sh` — SSH message receiver. Decodes the Base64 sender/message,
  normalizes the phone number, looks up the contact name, appends the message
  to `~/.local/share/sms-notify/logs/YYYY-MM.log`, and fires a desktop
  notification.
- `sms-contact-manager.sh` — Contact manager (`add`/`remove`/`list`/`show`)
  backed by `~/.config/sms-notify/contacts.json`.
- `sms-viewer.spec` — PyInstaller spec that builds the `sms-viewer` binary
  from `sms-viewer/main.py`.
- `sms-viewer-dist/` — Built viewer distribution:
  - `sms-viewer.bin` — packaged PyInstaller binary
  - `sms-viewer` — launcher shell script
  - `install.sh` — installs the binary when built, otherwise falls back to source, plus the launcher, desktop entry, and icon
- `sms-viewer.desktop` — application menu entry

## Platform Support

| Component | Linux | macOS | Windows |
| :--- | :---: | :---: | :---: |
| **Desktop Viewer (`sms-viewer/main.py`)** | Native (Prebuilt `.bin` or Python) | Native (Python / PySide6) | Native (Python / PySide6) |
| **SSH Receiver (`sms-notify.sh`)** | Native | Native (Bash) | WSL / Git Bash + OpenSSH |
| **Desktop Notifications & App Menu** | Native (`notify-send` + `.desktop`) | Manual / Terminal | Manual / Terminal |

## Setup SSH

| Receiver |  Sender |
| :---: | :---: |
| <img width="1632" height="2112" alt="IMG_6329" src="https://github.com/user-attachments/assets/7e7434e7-f495-4bd6-8094-90f1d25fe67e" /> | <img width="1632" height="2112" alt="IMG_6330" src="https://github.com/user-attachments/assets/0fd41323-0a22-402f-9b05-0504a9600156" /> |

Point your SSH/SMS forwarding at `sms-notify.sh`, passing the Base64-encoded
sender, recipients, and content as the first three arguments:

```
./sms-notify.sh "<base64 sender>" "<base64 recipients>" "<base64 content>"
```

| Shortcut | Continued |
| :---: | :---: |
| <img width="660" height="1434" alt="IMG_6349" src="https://github.com/user-attachments/assets/fba1cb31-a4ad-49d7-887a-627028025920" /> | <img width="660" height="1434" alt="IMG_6350" src="https://github.com/user-attachments/assets/1893e74c-17c1-46ed-b179-a3db4f675740" /> |

## Install the viewer

### Linux (Recommended: Prebuilt Binary & App Menu)
From the repo directory:
```bash
./sms-viewer-dist/install.sh
```
Then launch `sms-viewer` from your terminal or application menu.

### Windows, macOS, & Linux (Run from Source)
The PySide6 desktop viewer works cross-platform anywhere Python 3 is installed:
```bash
pip install -r requirements.txt
python sms-viewer/main.py
```
> **Note for macOS & Windows:** `sms-viewer-dist/sms-viewer.bin` is compiled for Linux. To run the SSH receiver (`sms-notify.sh`) on Windows, enable Windows OpenSSH Server and point your iOS Shortcut to run the script through WSL or Git Bash.

## Rebuild the binary

```
pip install pyinstaller
pyinstaller sms-viewer.spec
```

The built binary appears in `sms-viewer-dist/sms-viewer.bin` (tracked in this
repo; do not commit `*.bak`/`*.pre` backups).


## Manage contacts

Contacts live in `~/.config/sms-notify/contacts.json` as a
phone-number → name map:

```
./sms-contact-manager.sh add <phone> <name>
./sms-contact-manager.sh list
./sms-contact-manager.sh show <phone>
```

### Import contacts from iCloud
<details>
On iCloud.com:

1. Go to **icloud.com/contacts** and sign in.
2. Select the contacts you want (Ctrl/Cmd+A for all).
3. Click the **gear icon** (bottom left) → **Export vCard…** → save as `contacts.vcf`.
4. Convert the vCard to the JSON the contact manager expects. Run this
   Python snippet, adjusting `vcf_path` to your exported file:

```python
import json, re

vcf_path = "contacts.vcf"
out = {}

with open(vcf_path, encoding="utf-8") as f:
    blocks = f.read().split("BEGIN:VCARD")

for block in blocks:
    name_match = re.search(r"FN:(.*)", block)
    tel_match  = re.search(r"TEL[^:]*:(.*)", block)
    if not name_match or not tel_match:
        continue
    name = name_match.group(1).strip()
    # Keep only digits, strip a leading +1 country code
    digits = re.sub(r"\D", "", tel_match.group(1))
    if digits.startswith("1") and len(digits) == 11:
        digits = digits[1:]
    if digits and name:
        out[digits] = name

with open("contacts.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
```

5. Drop the resulting `contacts.json` into
   `~/.config/sms-notify/contacts.json` (create the folder if needed):

```bash
mkdir -p ~/.config/sms-notify
cp contacts.json ~/.config/sms-notify/contacts.json
```

6. Verify it loaded:

```bash
./sms-contact-manager.sh list
```

Phone numbers are normalized the same way in `sms-notify.sh` (digits only,
leading `1` stripped), so a contact saved as `+1 (555) 123-4567` matches an
incoming `5551234567`.
</details>
