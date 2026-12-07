# adb guide: connect a watch or phone from scratch

**adb** (Android Debug Bridge) is a small, free tool from Google that lets a laptop talk to an Android watch or phone: install an app, change a setting, look at files. In this project you need it to **install the apps** and to **fix things on the watch**. You do **not** need it for recording or for the dashboard.

**Contents**
1. [Install adb](#1-install-adb)
2. [Prepare the watch](#2-prepare-the-watch)
3. [Connect the watch](#3-connect-the-watch-over-wi-fi)
4. [Connect a phone](#4-connect-a-phone-with-a-usb-cable)
5. [Commands for this project](#5-commands-for-this-project)
6. [If something goes wrong](#6-if-something-goes-wrong)

> [!TIP]
> `Grey boxes` are typed in a **terminal**: on a Mac the **Terminal** app; on Windows, Start menu → type **cmd** → **Command Prompt**. Press Enter after each line.

---

## 1. Install adb

Pick **one** way. You only do this once per laptop.

### Mac, way A: with Homebrew (easiest)

If you have Homebrew (check with `brew --version`):

```bash
brew install --cask android-platform-tools
```

### Mac, way B: without Homebrew

```bash
cd ~
curl -L -o platform-tools.zip https://dl.google.com/android/repository/platform-tools-latest-darwin.zip
unzip -o platform-tools.zip
echo 'export PATH="$HOME/platform-tools:$PATH"' >> ~/.zshrc
```

Then **close the Terminal window and open a new one**, so it picks up the new setting.

### Mac, way C: you already have Android Studio

Android Studio already includes adb; the terminal just can't find it yet:

```bash
echo 'export PATH="$HOME/Library/Android/sdk/platform-tools:$PATH"' >> ~/.zshrc
```

Then **close the Terminal window and open a new one**.

### Windows

1. Download **SDK Platform-Tools for Windows** from Google: https://dl.google.com/android/repository/platform-tools-latest-windows.zip
2. Unzip it so that you have the folder **`C:\platform-tools`** (with `adb.exe` inside).
3. In every new Command Prompt window, first go to that folder:

```bat
cd C:\platform-tools
```

(If you have Android Studio instead, the folder is `%LOCALAPPDATA%\Android\Sdk\platform-tools`.)

### Check that it works

```bash
adb version
```

✅ It prints `Android Debug Bridge version 1.0.41` (or similar). If it says *command not found*, see [section 6](#6-if-something-goes-wrong).

---

## 2. Prepare the watch

Once per watch, on the watch itself (pictures in [SETUP.md, step 3.1 and 3.2](SETUP.md#31-turn-on-developer-mode-on-the-watch)):

1. **Settings → About watch → Software information** → tap **Software version** 5 times, until it says *Developer mode turned on*.
2. **Settings → Developer options** (new, at the very bottom) → turn on **ADB debugging**.
3. Connect the watch to the **same Wi-Fi as the laptop** (Settings → Connections → Wi-Fi).

---

## 3. Connect the watch over Wi-Fi

### 3.1 Pair (only the first time on a laptop)

1. On the watch: **Settings → Developer options → Wireless debugging** → turn it **on** (allow the Wi-Fi network if asked).
2. Tap **Pair new device**. The watch shows a **pairing code** (6 digits) and an **IP address & port**, like `192.168.1.198:44951`.
3. While that screen is still open, type (with *your* numbers):

```bash
adb pair 192.168.1.198:44951
```

4. When asked, type the **pairing code**. ✅ It says **Successfully paired**.

### 3.2 Connect (every time)

1. Go back to the main **Wireless debugging** screen on the watch. It shows an **IP address & port** too. **This port is different from the pairing port**, and it changes every time Wireless debugging is turned off and on.
2. Connect with that one:

```bash
adb connect 192.168.1.198:37005
adb devices
```

✅ `adb devices` lists the watch with the word **device** after it, for example:

```
List of devices attached
192.168.1.198:37005    device
```

If it says **unauthorized**, look at the watch and tap **Allow**. If it says **offline**, see [section 6](#6-if-something-goes-wrong).

> [!NOTE]
> Wireless debugging uses battery. Turn it off on the watch when you are done (**Settings → Developer options → Wireless debugging → off**).

---

## 4. Connect a phone with a USB cable

A phone is easier: a cable instead of pairing.

1. On the phone: **Settings → About phone** (Samsung: **About phone → Software information**) → tap **Build number** 7 times.
2. **Settings → Developer options** (some phones: **Settings → System → Developer options**) → turn on **USB debugging**.
3. Connect the phone to the laptop with a USB cable. On the phone, tap **Allow** when it asks *Allow USB debugging?* (tick *Always allow from this computer*).
4. Check:

```bash
adb devices
```

✅ The phone is listed with the word **device** after it.

---

## 5. Commands for this project

The apps' names on the device (used in the commands below):

| App | Name in commands |
|---|---|
| Watch app (HAR Recorder) | `com.example.myapplication` |
| Phone app (HAR Phone) | `com.example.harphone` |

The examples use the watch. For the phone, replace `com.example.myapplication` with `com.example.harphone`.

> [!IMPORTANT]
> **Watch and phone connected at the same time?** Then adb needs to know which one you mean. Put `-s` and the name from `adb devices` right after `adb`, for example `adb -s 192.168.1.198:37005 shell …`.

### Let the app run in the background

If the app shows **⚠ Allow background use** and tapping it doesn't help:

```bash
adb shell dumpsys deviceidle whitelist +com.example.myapplication
adb shell cmd appops set com.example.myapplication RUN_ANY_IN_BACKGROUND allow
```

### How many files are waiting on the watch?

```bash
adb shell run-as com.example.myapplication ls files/har/chunks
```

With internet, you should see only one or two files. Many files = a backlog that is still being sent.

### Delete old test files (clear a backlog)

For example after the watch recorded for weeks without internet and you **don't need** that data. **This deletes data for good.**

1. On the watch, tap **Stop recording** twice.
2. Then:

```bash
adb shell run-as com.example.myapplication sh -c 'rm -f files/har/chunks/*.bin files/har/chunks/*.sha256'
adb shell run-as com.example.myapplication ls files/har/chunks
```

3. The second line should print nothing. Tap **Start recording** again. The dashboard is live again within a minute.

### Copy the files to the laptop instead (keep the data)

This goes over your local Wi-Fi, not the broker, so it doesn't use the free 1 GB. Each file is checked, then deleted from the watch:

```bash
cd ~/Desktop/HAR-Recorder/laptop
.venv/bin/python pull_from_watch.py
```

(Windows: `.venv\Scripts\python pull_from_watch.py`. Add `--keep-on-watch` to copy without deleting. This script works with the watch app.)

### Read the watch's diary

The last 30 lines (recording started/stopped, battery, activities, sending…):

```bash
adb shell run-as com.example.myapplication tail -n 30 files/har/events.log
```

### Install the app without Android Studio

Someone with Android Studio can build the app once: **Build → Generate App Bundles or APKs → Generate APKs** (older versions: **Build → Build Bundle(s) / APK(s) → Build APK(s)**). The file appears in `watch-app/app/build/outputs/apk/debug/app-debug.apk`. It contains the broker login from `broker.properties`, so share it privately, never on GitHub. Anyone with adb can then install it:

```bash
adb install -r app-debug.apk
```

### Other useful commands

| Command | What it does |
|---|---|
| `adb devices` | List connected watches and phones |
| `adb disconnect` | Disconnect all Wi-Fi connections |
| `adb kill-server` then `adb start-server` | Restart adb when it's stuck |
| `adb shell am force-stop com.example.myapplication` | Close the app completely (recording stops; open the app and tap **Start recording** to continue) |
| `adb exec-out screencap -p > screen.png` | Save a screenshot of the watch's screen to the laptop |
| `adb uninstall com.example.myapplication` | Remove the app **and all its data** from the watch |

---

## 6. If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| `adb: command not found` (Mac) | The terminal can't find adb | Do [section 1](#1-install-adb) again, then **open a new Terminal window**. Or use the full path: `~/platform-tools/adb` (way B) or `~/Library/Android/sdk/platform-tools/adb` (way C). |
| `'adb' is not recognized` (Windows) | You're not in its folder | Run `cd C:\platform-tools` first. |
| `adb: no devices/emulators found` | Nothing is connected | Run `adb connect IP:PORT` ([3.2](#32-connect-every-time)) with the port from the main Wireless debugging screen, or plug in the phone. |
| `failed to connect` / `Connection refused` | Wrong port, or Wireless debugging is off | Check Wireless debugging is **on** and use the port shown **now** on its main screen (it changes). Both must be on the same Wi-Fi. |
| `adb pair` says **failed** | The code expired or the port is wrong | Tap **Pair new device** again and use the numbers from *that* screen, while it is open. |
| The device shows **unauthorized** | You haven't allowed this laptop yet | Look at the watch or phone and tap **Allow**. |
| The device shows **offline** | The connection got stuck | `adb disconnect`, then `adb kill-server`, then `adb connect IP:PORT` again. |
| `more than one device/emulator` | Watch and phone are both connected | Add `-s <name from adb devices>` after `adb` ([section 5](#5-commands-for-this-project)). |
| `run-as: package not debuggable` | The installed app wasn't built from Android Studio | `run-as` works only with apps installed with **Run ▶** or a debug APK. Reinstall that way. |
| `run-as: unknown package` | Wrong app name, or the app isn't installed | Check the name in the table in [section 5](#5-commands-for-this-project). |
| Campus Wi-Fi: `adb connect` never works | Many campus networks block devices from reaching each other | Use a **phone hotspot** for both the watch and the laptop, or a home Wi-Fi. |
