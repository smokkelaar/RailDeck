# RailDeck quick start

On 64-bit Windows 10 or 11, download the file ending in `Windows-x64-Setup.exe` from the [latest release](https://github.com/smokkelaar/RailDeck/releases/latest). Run it and choose a language. No separate Python installation is needed.

## Try the demo

Open **RailDeck Demo** from the Windows Start menu. All you need is a mouse. You can practise offline without Train Sim World 7 (TSW). The Koploper is ready to drive.

1. Drag **Power** upwards on the right. Watch the speed on the second key.
2. Press **Idle**, then drag **Train brake** upwards. Once stopped, press **Release**.
3. Choose **Trains**, a country and another train. **Restart** starts a fresh run.

The demo uses a fictional route and simplified train protection.

## Find the controls

Press **Menu** or **Esc** to return. Open **Drive** for doors, direction and horn, **Lights** for cab and passenger lighting, or **Gauges** for instrument readings.

Select **Language** in the window or **Menu → Deck → Language** on the XL. RailDeck remembers your choice.

## Connect your hardware

**Stream Deck XL** — Connect the 32-key XL by USB. If **Virtual XL** stays on screen, close other apps using the deck and reconnect it. Look for **XL connected**.

**TSC-X** — Click **Calibrate**, select your controller and assign each lever an axis. Click **Min** at rest and **Max** at full travel. Click **Learn**, then press a physical button. Select **Enable TSC-X** and **Save**.

Match each lever to its displayed position before taking over. For trains with a combined handle, braking takes priority. Release the brake and return **Power** to zero before applying power again.

## Drive in TSW

Open **RailDeck Auto** or select **Auto TSW**. Press **Start TSW** to launch through Steam with `-HTTPAPI`. If RailDeck stays **Offline**, check that `-HTTPAPI` is in TSW’s Steam launch options and restart the game.

At **Pick service**, choose a run and sit in the driver’s seat. RailDeck follows the active train. Keep TSW in the foreground and use your physical controls. Virtual levers display available readings. **Keyboard** means a control uses TSW’s default keys for step-by-step changes.

On the SNG, stop and go to **Menu → SNG extras** to apply or release the parking brake. The highlighted key follows the valve and brake force. **…** means the brake is changing state. If neither key lights up, check the cab.

## Remove RailDeck

Close RailDeck and uninstall it through Windows Settings under **Apps**. Your calibration and language preference remain in `%LOCALAPPDATA%\RailDeck`.
