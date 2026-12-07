# First-time setup

This guide sets everything up from zero. You only do it **once** per watch, phone and laptop. It takes about 45 minutes, mostly waiting for downloads.

> [!TIP]
> **Is the app already on the watch (or phone)?** For example, because the person who set up the project installed it. Then you only need **Part 2.1, 2.3, Part 4 and Part 5**. You don't need Android Studio or adb.

**You need:**

- a **Samsung Galaxy Watch 6** (other Wear OS watches with the same sensors may also work), and/or an **Android phone** with Android 11 or newer
- a **laptop**, Mac or Windows
- **Wi-Fi** that both the watch and the laptop can join. This is only needed for installing the watch app. Afterwards, any internet works.
- the **broker details**: an address, a username and a password. If someone already set up the broker for you (for example your teacher), ask them for these and skip Part 1.

**Overview**

| Part | What | Who |
|---|---|---|
| [1](#part-1--create-the-mailbox-broker) | Create the mailbox (broker) | **One person** for the whole group |
| [2](#part-2--prepare-the-laptop) | Prepare the laptop | Everyone |
| [3](#part-3--put-the-app-on-the-watch) | Put the app on the watch | Once per watch |
| [3B](#part-3b--put-the-app-on-an-android-phone) | Put the app on an Android phone (optional) | Once per phone |
| [4](#part-4--start-the-dashboard) | Start the dashboard | Everyone |
| [5](#part-5--check-that-everything-works) | Check that everything works | Everyone |

> [!TIP]
> Words in **bold** are things you will see on the screen. `Grey boxes` are things to type exactly.

---

## Part 1 – Create the mailbox (broker)

*Skip this part if someone gave you a broker address, username and password.*

The **broker** is a mailbox on the internet. The watch drops its data in, and the laptop picks it up. We use **EMQX Cloud**, which is free.

1. Go to **[emqx.com](https://www.emqx.com/en/cloud)** and create a free account.
2. In the EMQX Cloud console, click **New Deployment**, choose **Serverless** (the free one), pick the region closest to you, and click **Deploy**. Wait about a minute until it says **Running**.
3. Open the deployment. Go to **Access Control → Authentication** and click **Add**. Choose a **username** (for example `har-user`) and a strong **password**. Write both down.
4. On the deployment's **Overview** page, copy the **Address**. It looks like `abc123.ala.us-east-1.emqxsl.com`. The port for **MQTT over TLS** is `8883`.

You now have the 3 broker details: **address**, **username**, **password**. Share them privately (never on GitHub).

> [!NOTE]
> EMQX sometimes renames buttons. If you can't find one, look for anything named *deployment*, *authentication* or *connection address*.

---

## Part 2 – Prepare the laptop

### 2.1 Install Python

1. Go to **[python.org/downloads](https://www.python.org/downloads/)** and install the newest **Python 3**.
   - **Windows:** on the first screen of the installer, tick **Add python.exe to PATH**.
   - **Mac:** when it's done, open **Applications → Python 3.x** and double-click **Install Certificates.command**. Without this, the secure connection to the broker fails.

### 2.2 Install Android Studio

Android Studio is the program that puts the app on the watch.

1. Download it from **[developer.android.com/studio](https://developer.android.com/studio)** and install it with the normal settings.
2. Open it once and let it finish downloading its parts (this takes a while).

### 2.3 Download this project

1. On this project's GitHub page, click the green **Code** button → **Download ZIP**.
2. Unzip it. Remember where the folder is. In this guide we call it `HAR-Recorder`.

### 2.4 Make the `adb` command work

> [!TIP]
> No Android Studio, or something doesn't work? **[ADB_GUIDE.md](ADB_GUIDE.md)** shows every way to install adb, how to connect the watch and phone, and the commands this project uses.

`adb` is a small tool that comes with Android Studio. It talks to the watch. Open a terminal:

- **Mac:** open the **Terminal** app.
- **Windows:** open the Start menu and type **cmd**, then open **Command Prompt**.

<details open>
<summary><b>Mac</b></summary>

Type this and press Enter, then **close the Terminal and open a new one**:

```bash
echo 'export PATH="$PATH:$HOME/Library/Android/sdk/platform-tools"' >> ~/.zshrc
```
</details>

<details>
<summary><b>Windows</b></summary>

Every time you need `adb`, first go to its folder:

```bat
cd %LOCALAPPDATA%\Android\Sdk\platform-tools
```
</details>

Check that it works:

```bash
adb version
```

You should see `Android Debug Bridge version …`. If you see *command not found*, see [Problems](#if-something-goes-wrong).

---

## Part 3 – Put the app on the watch

Do this **once per watch**. The watch and the laptop must be on the **same Wi-Fi** for this part.

### 3.1 Turn on Developer mode on the watch

<p align="center"><img src="images/watch-1-developer-mode.png" alt="Settings, About watch, Software information, tap Software version 5 times" width="100%"></p>

### 3.2 Turn on Wireless debugging

<p align="center"><img src="images/watch-2-wireless-debugging.png" alt="Developer options, ADB debugging on, Wireless debugging, Pair new device" width="100%"></p>

> [!NOTE]
> These pictures are simplified drawings. The menus on your watch may look a little different or use slightly different names, but the steps are the same.

### 3.3 Pair the laptop with the watch

After you tap **Pair new device**, the watch shows a **pairing code** and an **IP address & port**:

<p align="center"><img src="images/watch-3-pairing-code.png" alt="The pairing screen on the watch, with the code and the IP address and port marked" width="80%"></p>

In the terminal, type `adb pair` followed by **the IP address & port from that screen** (yours will be different):

```bash
adb pair 10.0.0.160:40311
```

When it asks for the **pairing code**, type the 6 digits from the watch. It should say **Successfully paired**.

Now go back one screen on the watch, to the main **Wireless debugging** screen. It shows another **IP address & port**. Note that **the port is different** from the pairing one. Connect to it:

```bash
adb connect 10.0.0.160:37005
adb devices
```

`adb devices` should list your watch with the word **device** after it. 🎉

### 3.4 Enter the broker details in the app

The broker login is **not** written in the code. It goes in a small private file called `broker.properties`, which never goes to GitHub.

1. In Android Studio, click **File → Open** and choose the `watch-app` folder inside `HAR-Recorder`. Wait until the bottom bar stops showing progress (the first time can take several minutes). If a yellow bar says **Sync Now**, click it.
2. In your file manager (Finder or Explorer), open the folder **`watch-app/app/src/main/assets`**. It has a file called `broker.properties.example`.
3. **Make a copy** of it in the same folder and name the copy **`broker.properties`**. Use exactly this name, without `.example` and without `.txt` at the end.
4. Open `broker.properties` in a text editor (TextEdit, Notepad or VS Code) and fill in the 3 broker details:

```properties
broker_url=abc123.ala.us-east-1.emqxsl.com
username=har-user
password=your-password
```

The address can be written with or without `ssl://` and `:8883`; the app adds them if they're missing.

> [!WARNING]
> If `broker.properties` is missing or still says `YOUR-…`, the app still records, but only on the watch. The screen then says **RECORDING** instead of **REC · LIVE**.

### 3.5 Install the app

<p align="center"><img src="images/android-studio-run.png" alt="Android Studio toolbar: choose the watch, then press Run" width="100%"></p>

1. At the top of Android Studio, choose your **watch** in the device menu (it appears after the `adb connect` step).
2. Press the green **Run ▶** button. After a minute or two, **HAR Recorder** opens on the watch.

### 3.6 First start on the watch

1. If the watch asks to **allow notifications**, tap **Allow**. The notification is how Android lets the app keep running.
2. If you see **⚠ Allow background use** in yellow on the app's screen, tap it and choose **Allow**. Otherwise the watch may pause recording to save battery.
3. If the yellow warning **doesn't go away**, type these two lines in the terminal (the watch must still be connected with `adb`):

```bash
adb shell dumpsys deviceidle whitelist +com.example.myapplication
adb shell cmd appops set com.example.myapplication RUN_ANY_IN_BACKGROUND allow
```

That's it for the watch. **From now on, the watch does not need Android Studio, adb or the same Wi-Fi.**

---

## Part 3B – Put the app on an Android phone

*Optional. Skip this part if you only use the watch.*

The phone app (**HAR Phone**) works exactly like the watch app: the same sensors, the same live sending and the same activity labels. Instead of "which wrist", it asks **where the phone is carried**: front pocket, back pocket, hand, bag, waist or arm. It also records the phone's **proximity sensor**, which shows when the phone is in a pocket or bag.

1. **Turn on Developer options on the phone:** **Settings → About phone** (on Samsung: **Settings → About phone → Software information**), then tap **Build number** 7 times until it says *You are now a developer*.
2. Go back to **Settings → Developer options** (on some phones: **Settings → System → Developer options**) and turn on **USB debugging**.
3. **Connect the phone to the laptop with a USB cable.** On the phone, tap **Allow** when it asks *Allow USB debugging?*
4. In Android Studio: **File → Open** → choose the **`phone-app`** folder. Wait for the sync to finish.
5. Make its `broker.properties` exactly like [step 3.4](#34-enter-the-broker-details-in-the-app), but in the folder **`phone-app/app/src/main/assets`**. Use the same three broker details.
6. Choose your **phone** in the device menu at the top and press **Run ▶**. **HAR Phone** opens on the phone.
7. On the phone, allow **notifications**, then tap **⚠ Allow background use** and choose **Allow**.
8. **Samsung phones only:** also go to **Settings → Battery → Background usage limits → Never sleeping apps** and add **HAR Phone**. Otherwise Samsung may stop the recording after a while.

You can unplug the cable now. **The phone does not need Android Studio again.**

---

## Part 4 – Start the dashboard

The **dashboard** is a program on your laptop. It receives the data and shows it in your web browser.

### 4.1 Double-click to start

In the project's **`laptop`** folder:

- **Mac:** double-click **`HAR Recorder.command`**. The very first time, macOS may say it *can't be opened because it is from an unidentified developer*. Then **right-click** the file → **Open** → **Open**. After that, a normal double-click works.
- **Windows:** double-click **`HAR Recorder.bat`**. If a blue window says *Windows protected your PC*, click **More info → Run anyway**.

A window with text opens. The first time, it sets things up, which takes a minute or two. Then your browser opens **http://localhost:8765** by itself. **Keep that text window open**, because closing it stops the dashboard.

The launcher checks for Python, makes a private Python space for this project (`.venv`, so nothing else on your laptop changes) and installs what's needed. After the first time, it starts in seconds, even without internet.

<details>
<summary><b>If double-clicking doesn't work: start it with commands</b></summary>

Open a terminal and go to the `laptop` folder of the project. Change the path to where your folder is.

**Mac:**

```bash
cd ~/Downloads/HAR-Recorder/laptop
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python dashboard.py
```

**Windows:**

```bat
cd %USERPROFILE%\Downloads\HAR-Recorder\laptop
py -3 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python dashboard.py
```

Next time, only the first and last lines are needed.
</details>

### 4.2 Fill in the setup form

The first time, the dashboard asks for the broker details:

<p align="center"><img src="images/dashboard-0-setup.png" alt="The setup form: broker address, username, password, data folder, Check and save" width="85%"></p>

Click **Check and save**. The dashboard tests the login first. If something is wrong, it tells you what in plain words, for example **Wrong username or password.**

### 4.3 Every next time

Double-click **`HAR Recorder.command`** (Mac) or **`HAR Recorder.bat`** (Windows) again. If the dashboard is already running, it just opens the browser page.

---

## Part 5 – Check that everything works

1. On the watch, open **HAR Recorder** and tap **Start recording**. Within a few seconds it should say **REC · LIVE**.
2. On the dashboard, your watch appears with a green **LIVE** label, and the plots start moving when you move your arm.
3. Tap **Start activity** on the watch, pick **Walking**, walk for a minute, then stop it. The dashboard shows **NOW Walking** while you walk.

With a phone, do the same in **HAR Phone**. The phone gets its own card on the dashboard, called **Phone …**.

If all three work, you're done. Continue with the **[User guide](USER_GUIDE.md)**.

---

## If something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| `adb: command not found` (Mac) or `'adb' is not recognized` (Windows) | The terminal can't find adb | Mac: do [step 2.4](#24-make-the-adb-command-work) again and **open a new Terminal**. Windows: run the `cd …platform-tools` line first. |
| `adb pair` says **failed** | Wrong port or code, or the code expired | Tap **Pair new device** again for a fresh code, and use the port from *that* screen. |
| The watch isn't in Android Studio's device menu | Not connected | Run `adb connect` again with the port from the main **Wireless debugging** screen. Check both are on the same Wi-Fi. |
| Android Studio shows red `eclipse` errors | Its parts aren't downloaded yet | Click **Sync Now** in the yellow bar (or **File → Sync Project with Gradle Files**). |
| Watch or phone says **REC · OFFLINE** | It can't reach the broker | Check it has internet. Check the address, username and password in `broker.properties` ([step 3.4](#34-enter-the-broker-details-in-the-app)). Then install again with **Run ▶**. |
| Watch or phone says **RECORDING** (not REC · LIVE) | It has no broker login, so it records offline only | `broker.properties` is missing, misnamed (e.g. `broker.properties.txt`) or still says `YOUR-…`. Fix it as in [step 3.4](#34-enter-the-broker-details-in-the-app), then **Run ▶** again. |
| Mac: *"HAR Recorder.command" can't be opened* | macOS blocks downloaded scripts the first time | **Right-click** it → **Open** → **Open**. If it says you don't have permission, run `chmod +x "HAR Recorder.command"` in Terminal inside the `laptop` folder. |
| The launcher says **Python 3.9 or newer is needed** | Python isn't installed (or is too old) | Install it from [python.org](https://www.python.org/downloads/) ([step 2.1](#21-install-python)), then double-click again. |
| The launcher says **Could not install the required packages** | No internet the first time | The very first start needs internet. Connect and double-click again. |
| The phone isn't in Android Studio's device menu | USB debugging is off, or not allowed | Check **USB debugging** is on, unplug and plug the cable back in, and tap **Allow** on the phone. Some cables only charge: try another. |
| The phone stops recording after a while | The phone's battery saver closed the app | Tap **⚠ Allow background use** in the app. On Samsung: add HAR Phone to **Never sleeping apps** ([Part 3B](#part-3b--put-the-app-on-an-android-phone), step 8). |
| **⚠ Allow background use** won't go away | The watch's battery saver still limits the app | Run the two `adb shell` lines in [step 3.6](#36-first-start-on-the-watch). |
| Dashboard: **Wrong username or password.** | The login doesn't match the broker | Check for typos and spaces. It must be exactly what was set in EMQX (Part 1, step 3). |
| Dashboard: **The encrypted connection failed…** (Mac) | Python is missing its certificates | Open **Applications → Python 3.x → Install Certificates.command**, then try again. |
| Dashboard: **Can't reach the broker…** | The network blocks the broker | Some campus networks block port 8883. Try another Wi-Fi or a phone hotspot. |
| Dashboard stays on **Connecting to broker…**, and everything says **OFFLINE**, although the login used to work | The free EMQX broker was **paused**. EMQX pauses it after **5 days with no connections**, or when the month's free amount (1 GB) is used up. | Log in at **emqx.com** → Cloud Console → your deployment → **Start** (or **Resume**). Wait until it says **Running**. The address and login stay the same, so nothing else needs changing. If the free amount ran out, it can only restart at the start of next month (or with a paid plan). |
| The dashboard says LIVE, but **behind real time** is huge (hours or days) and the plots don't follow your arm | The watch is still sending old recordings from a time it couldn't send (oldest first) | Wait until it catches up, or, if you don't need that old data, delete it: [ADB_GUIDE.md, *Delete old test files*](ADB_GUIDE.md#delete-old-test-files-clear-a-backlog). |
| The dashboard shows the watch as **OFFLINE** although the watch says LIVE | Two dashboards are using the same login | Close the other dashboard (on this or another laptop). Only one may run at a time per login. |
| A gap in the data says **app restarted (reinstall or crash)** | Pressing **Run ▶** in Android Studio restarts the app | Normal while installing. Nothing to do. |
