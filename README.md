# Kindle weather display (Kindle 4/5, model D01100)

A GitHub Action renders a 600x800 grayscale weather image every 30 minutes (Austin, TX by default)
and publishes it with GitHub Pages. A small script on the Kindle downloads it and draws it on screen.

## Part 1: Publish the image (about 5 minutes)

1. Create a new **public** GitHub repository named `kindle-weather`.
2. Upload everything in this folder to it (`render_weather.py`, `.github/`, `kindle/`, this README).
3. In the repo go to **Settings > Pages** and set **Source** to **GitHub Actions**.
4. Go to the **Actions** tab, open "Update weather image", and click **Run workflow**.
5. When it finishes, open `https://YOUR-USERNAME.github.io/kindle-weather/weather.png` in a browser to confirm.

To change location, add repository variables under Settings > Secrets and variables > Actions > Variables:
`WX_LAT`, `WX_LON`, `WX_PLACE`, `WX_TZ`. Defaults are Austin, TX (30.2672, -97.7431, America/Chicago).

## Part 2: Jailbreak the Kindle

Follow the current instructions for the Kindle 4/5 in the MobileRead "Kindle Developer's Corner" forum
(search "Kindle 4 5 jailbreak"). Keep Wi-Fi off until it's done so the Kindle can't auto-update, and
do not update the firmware afterward. Instructions change, so use the forum rather than any copy here.

## Part 3: Install on the Kindle

1. Connect the Kindle by USB. It appears as a drive.
2. Copy the `kual/weather` folder into the `extensions` folder on the Kindle drive.
3. Create a folder named `weather` on the Kindle drive and copy `kindle/weather.sh` into it.
4. Open `weather.sh` and change the `URL=` line to your GitHub Pages address.
5. Eject, turn on Wi-Fi, open KUAL, and choose **Weather Display > Start**.
   Choose **Stop** to end it. If something fails, check `weather/weather.log` on the Kindle drive.

## Known risks (not tested on real hardware)

- **HTTPS:** GitHub Pages is https-only, and the Kindle 4/5's built-in `wget` is very old and may not be
  able to connect. If the download fails, the fix is to have a plain-http host serve the image, for example
  a cheap web host or a router or Raspberry Pi on your network that copies `weather.png` every 30 minutes.
  Tell me if you hit this and I'll adapt the setup.
- `eips -g` (draw a PNG) and the power-management commands in `weather.sh` are standard on Kindle firmware
  4.x, but I couldn't test them on a device. Run the script by hand first and watch for errors.
- GitHub scheduled workflows can run several minutes late, and GitHub pauses them if the repo has no
  activity for 60 days. Re-enable the workflow from the Actions tab if the image stops updating.
