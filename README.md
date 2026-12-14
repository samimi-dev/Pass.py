# Pass.py

**Zero-Knowledge Offline Encrypted Password Manager for Windows**

`Version 1.2.0` · `Python 3.9+` · `Windows 10 / 11` · `AES-256-GCM & PBKDF2-HMAC-SHA256`

---

## Overview

**Pass.py** is a portable, modular Python desktop application for offline credential storage on Windows. All secrets are encrypted client-side before being saved to a local SQLite database, all UI icons and popular service logos are embedded directly into the source package, and runtime files are stored cleanly in a portable `vault_data/` directory alongside `Pass.py` or `Pass.exe`.

---

## Screenshots

<table>
  <tr>
    <td align="center" width="50%">
      <img src="screenshots/main-page-theme-dark.jpg" alt="Pass.py Dark Theme Workspace" /><br />
      <sub><strong>Dark Theme Workspace</strong></sub>
    </td>
    <td align="center" width="50%">
      <img src="screenshots/main-page-theme-light.jpg" alt="Pass.py Light Theme Workspace" /><br />
      <sub><strong>Light Theme Workspace</strong></sub>
    </td>
  </tr>
</table>

<details>
<summary><strong>View More Screenshots (Dialogs &amp; Settings)</strong></summary>
<br />

<table>
  <tr>
    <td align="center" width="25%">
      <img src="screenshots/manage-categories.jpg" alt="Manage Categories" /><br />
      <sub><strong>Manage Categories</strong></sub>
    </td>
    <td align="center" width="25%">
      <img src="screenshots/manage-people.jpg" alt="Manage People" /><br />
      <sub><strong>Manage People</strong></sub>
    </td>
    <td align="center" width="25%">
      <img src="screenshots/password-generator.jpg" alt="Password Generator" /><br />
      <sub><strong>Password Generator</strong></sub>
    </td>
    <td align="center" width="25%">
      <img src="screenshots/custom-default-logos.jpg" alt="Custom Default Logos" /><br />
      <sub><strong>Custom Default Logos</strong></sub>
    </td>
  </tr>
</table>

<table>
  <tr>
    <td align="center" width="33%">
      <img src="screenshots/settings-general.jpg" alt="General Settings" /><br />
      <sub><strong>Settings — General</strong></sub>
    </td>
    <td align="center" width="33%">
      <img src="screenshots/settings-backup-sync.jpg" alt="Backup and Sync Settings" /><br />
      <sub><strong>Settings — Backup &amp; Sync</strong></sub>
    </td>
    <td align="center" width="33%">
      <img src="screenshots/settings-login-password.jpg" alt="Login and Security Settings" /><br />
      <sub><strong>Settings — Login &amp; Security</strong></sub>
    </td>
  </tr>
</table>

</details>

---

## Core Features

### Security & Authentication
- **Client-Side Encryption**: Random 256-bit Data Encryption Key (`DEK`) used to encrypt each vault entry individually with **AES-256-GCM** (automatic **CTR-HMAC-SHA256** stdlib fallback when `cryptography` is not installed).
- **Key Derivation**: **PBKDF2-HMAC-SHA256** (`600,000` iterations, random 128-bit salt).
- **Dual Login Modes**:
  - **Custom Master Password**: Portable vault password usable across devices.
  - **Windows Account Password**: Native Win32 `LogonUserW` authentication paired with **Windows DPAPI** key wrapping.
- **Session & Brute-Force Protection**: Exponential cooldown after repeated failed unlock or OTP attempts, configurable inactivity auto-lock, automatic clipboard scrubbing, and full dialog/memory cleanup upon locking or exit.

### Organization & Interface
- **Multi-Person Profiles**: Separate credential profiles with circular avatars (`PNG`, `JPG/JPEG`, `GIF`).
- **Flexible Credentials & Phone/OTP Support**: Supports `Username`, optional `Password` (for phone/OTP accounts), `Phone Number`, and `Email` (`None`, `Same as Username`, or `Custom`).
- **Service Logos & Categories**: Automatic domain-keyword logo matching, editable reusable **Default Logos**, ordered categories, favorites, and sorting.
- **Responsive Workspace & Search**: Field search (`All Fields`, `Title`, `Website`, `Username`, `Phone`, `Email`, `Category`, `Tags`, `Notes`), direct **Open Link** (`http`/`https`), quick **Show/Copy** controls, and animated toast alerts.
- **Password Tools & Themes**: Cryptographic random password generator (`secrets`), real-time strength bar, and smooth Light/Dark theme switching.

### Import, Export, Recovery & Backups
- **Browser Import & Excel Export**: Auto-detecting import from **Chrome**, **Edge**, **Firefox** (`.csv`), or **Pass.py** (`.xlsx`/`.csv`), and category-filtered export to **Excel (`.xlsx`)** or CSV.
- **Email Password Recovery**: 16-character **Personal Recovery Key** (`XXXX-XXXX-XXXX-XXXX`) with optional **Google Gmail SMTP 6-Digit OTP**.
- **Local & E2EE Backups**: Automatic/manual local SQLite backups (retains latest 15) and optional client-side encrypted sync.

---

## Project Structure

```text
Pass.py/
├── Pass.py                     # Application entry point
├── build_portable.bat          # Windows portable .exe builder
├── LICENSE                     # MIT License
├── README.md
├── screenshots/                # UI screenshots for GitHub README
└── pass_vault/
    ├── __init__.py
    ├── app.py                  # Main window, lock screen, sidebar, list & detail views
    ├── assets.py               # Embedded PNG icons, site presets & default categories
    ├── calendar_picker.py      # Date picker dialog
    ├── dialogs_entries.py      # Entry, category, logo, people & generator dialogs
    ├── dialogs_security.py     # Settings, password recovery & About dialog
    ├── dialogs_transfer.py     # Browser import & category-filtered Excel/CSV export UI
    ├── icons.py                # Image cache & circular avatar renderer
    ├── image_validator.py      # PNG/JPG/GIF validation, Win32 GDI+ support & domain matching
    ├── password_generator.py   # Random password generator & strength evaluator
    ├── paths.py                # Portable vault_data/ path resolver
    ├── recovery.py             # Gmail SMTP OTP & Recovery Key logic
    ├── repository.py           # Encrypted SQLite persistence, backups & E2EE sync
    ├── scroll_helper.py        # Bounded scroll helper
    ├── security.py             # AES-256-GCM / CTR-HMAC engine & password validation
    ├── strength_bar.py         # Password strength bar widget
    ├── theme.py                # Light/Dark palettes & color interpolation
    ├── theme_switch.py         # Day/Night theme toggle widget
    ├── transfer_service.py     # Pure-Python Chrome/Edge/Firefox CSV & OOXML .xlsx engine
    └── windows_auth.py         # Win32 LogonUserW & DPAPI bindings
```

---

## Installation & Running

### Prerequisites
- **Windows 10 / 11** (recommended for Windows Account login, DPAPI, High-DPI scaling, and GDI+ support)
- **Python 3.9+** with **Tkinter** enabled (included by default in the official [python.org](https://www.python.org/downloads/) installer)

### Run from Source
```bat
git clone https://github.com/samimi-dev/Pass.py.git
cd Pass.py
pip install cryptography pillow
python Pass.py
```

> **Note:** `Pass.py` also runs without external packages using built-in standard-library fallbacks. Installing `cryptography` and `pillow` enables hardware-accelerated AES-256-GCM and faster image processing.

---

## Building a Portable Windows Package

Double-click **`build_portable.bat`** or run it from Command Prompt inside the project folder:

```bat
build_portable.bat
```

The script verifies Python and Tkinter, installs `cryptography`, `pillow`, and `pyinstaller`, embeds the application icon and Windows version metadata (`--onedir --noupx`), and creates:
- Portable folder: **`dist\Pass\Pass.exe`**
- Ready-to-distribute archive: **`dist\Pass-v1.2.0-Windows-Portable.zip`**

Manual command:
```bat
python -m pip install --upgrade cryptography pillow pyinstaller
python -m PyInstaller --noconfirm --clean --onedir --noupx --windowed --name Pass --collect-submodules pass_vault --hidden-import=cryptography --hidden-import=PIL.ImageTk --hidden-import=PIL.ImageOps --hidden-import=PIL.ImageDraw Pass.py
```

---

## Quick Start

1. **Create Your Vault**: Choose either a **Custom Master Password** or your **Windows Account Password**.
2. **Set Up Profiles**: Open **Manage People** in the sidebar to add profiles and upload circular avatars.
3. **Add Credentials**: Click **Add New Password** at the top of the sidebar, choose a Person, fill fields (leave Password empty for phone/OTP logins), and pick or upload a logo.
4. **Configure Recovery**: Under **Settings -> Login & Security**, add a Recovery Email and save your **16-character Recovery Key** offline.
5. **Back Up or Import/Export**: Use **Import / Export** for browser migration/Excel backups, and configure **Local Backup Folder** under **Settings -> Backup & Sync**.

---

## Portable Data Layout

All user data stays inside `vault_data/` next to `Pass.py` or `Pass.exe`:

```text
vault_data/
├── pass_vault.db   # Encrypted SQLite database
├── backups/        # Local SQLite backups (last 15 retained)
├── logos/          # Custom site logos
└── avatars/        # Profile avatars
```

`vault_data/`, `*.db`, `build/`, `dist/`, and `__pycache__/` are excluded via `.gitignore` so personal data is never committed.

---

## Troubleshooting

- **Python or Tkinter error when running `build_portable.bat`**:
  Install Python 3.9+ and make sure **Add python.exe to PATH** and **tcl/tk and IDLE** are checked.
- **Windows Defender warns about `Pass.exe`**:
  Unsigned PyInstaller apps using Windows login/encryption APIs can sometimes trigger a false warning. If blocked, allow the file in Windows Security or run from source with `python Pass.py`.
- **Gmail OTP fails to send**:
  Turn on **2-Step Verification** on your Google Account and enter a 16-character **App Password** instead of your normal Gmail password.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Author

Developed by **samimi-dev** — [github.com/samimi-dev](https://github.com/samimi-dev/)
