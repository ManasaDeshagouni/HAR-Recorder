#!/bin/bash
# HAR Recorder: double-click to start the dashboard (macOS).
# Keep this window open while you use the dashboard; closing it stops the dashboard.

cd "$(dirname "$0")" || exit 1
echo "Starting HAR Recorder..."

fail() {
  echo
  echo "$1"
  read -r -p "Press Enter to close."
  exit 1
}

# 1. Is a working Python 3.9 or newer installed?
#    (On a new Mac, "python3" may exist but only pops up an "install developer tools" window.)
if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
  fail "Python 3.9 or newer is needed. Install it from https://www.python.org/downloads/ and double-click this file again."
fi

# 2. A private Python environment inside this folder, so nothing else on the Mac is changed.
#    If it is broken (half-made, folder moved, Python updated), throw it away and make it again.
if ! .venv/bin/python -m pip --version >/dev/null 2>&1; then
  rm -rf .venv
  echo "First start: setting things up. This takes a minute or two..."
  python3 -m venv .venv || fail "Could not create the Python environment."
  .venv/bin/python -m pip install --quiet --disable-pip-version-check --upgrade pip \
    || fail "Could not set up pip. Check your internet connection and try again."
fi

# 3. Install the packages, but only when requirements.txt is new or changed.
#    (So the dashboard also starts without internet once it has been set up.)
if ! cmp -s requirements.txt .venv/requirements.installed; then
  echo "Installing the required packages..."
  .venv/bin/python -m pip install --quiet --disable-pip-version-check -r requirements.txt \
    || fail "Could not install the required packages. Check your internet connection and try again."
  cp requirements.txt .venv/requirements.installed
fi

# 4. Start the dashboard (it opens the browser by itself).
.venv/bin/python dashboard.py
echo
read -r -p "The dashboard has stopped. Press Enter to close this window."
