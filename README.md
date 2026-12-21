# ssh-message-sync
<img width="120" height="140" alt="image" src="https://github.com/user-attachments/assets/d32eac6e-7b00-4eee-9009-2381c1dd9c36" />

SMS app that receives messages over SSH, posts them to a dated log file, and
displays them in a desktop viewer.

| V1 | V2 |
| :---: | :---: |
| <img width="765" height="674" alt="image" src="https://github.com/user-attachments/assets/359cfa7d-0246-4101-9f06-5d114ebdd5ee" /> | <img width="622" height="613" alt="image" src="https://github.com/user-attachments/assets/d28b6ca7-1d09-44b2-8b3f-57a57bbfbcbd" /> |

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
  - `install.sh` — installs the binary, launcher, desktop entry, and icon
  - `sms-viewer.desktop` — application menu entry
  - `sms-notify/logs/2026-12.log` — sample message log

## Setup the SSH Receiver

<img width="1632" height="2112" alt="IMG_6329" src="https://github.com/user-attachments/assets/7e7434e7-f495-4bd6-8094-90f1d25fe67e" />

## Setup the SSH Sender

<img width="1632" height="2112" alt="IMG_6330" src="https://github.com/user-attachments/assets/0fd41323-0a22-402f-9b05-0504a9600156" />

Point your SSH/SMS forwarding at `sms-notify.sh`, passing the Base64-encoded
sender and message as the first two arguments:

```
./sms-notify.sh "<base64 sender>" "<base64 message>"
```

| Shortcut | Continued |
| :---: | :---: |
| <img width="660" height="1434" alt="IMG_6327" src="https://github.com/user-attachments/assets/dc96d7ee-3e68-4757-8dd9-6306672a873b" /> | <img width="660" height="1434" alt="IMG_6328" src="https://github.com/user-attachments/assets/927cd55d-51f9-4d2e-ae68-382c1e1d7ee0" /> |


## Install the viewer

From the repo directory:

```
./sms-viewer-dist/install.sh
```

Then run `sms-viewer` from your terminal or application menu.

## Run from source

```
pip install PySide6
python sms-viewer/main.py
```

## Rebuild the binary

```
pip install pyinstaller
pyinstaller sms-viewer.spec
```

The built binary appears in `sms-viewer-dist/sms-viewer.bin` (tracked in this
repo; do not commit `*.bak`/`*.pre` backups).


## Manage contacts

```
./sms-contact-manager.sh add <phone> <name>
./sms-contact-manager.sh list
./sms-contact-manager.sh show <phone>
```
