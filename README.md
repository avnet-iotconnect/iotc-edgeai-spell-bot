# About

This demo is a robot arm that finds letter tiles on a desk and spells words with them.
It runs on Arduino VENTUNO Q or NXP FRDM-IMX95 and drives a Hiwonder MaxArm over USB.

A camera looks down at the desk. The board finds the tiles in the picture, reads the letter on each one,
and the arm picks them up with its suction cup and sets them down in a row.

The demo reports to /IOTCONNECT and streams the camera feed.

![Demo Snapshot](media/avnetdemo.jpg)

# Version History

| Tag          | Description                                             |
|--------------|---------------------------------------------------------|
| v1.0 | Initial release with IMX95 Support                      |
| v1.1 | Added Arduino VENTUNO Q Support. Improved WebRTC start. |

# Required Hardware

- [Hiwonder MaxArm](https://www.amazon.com/LewanSoul-Bluetooth-Connection-Programming-Education/dp/B0CG5YJKQV)
It comes with ESP32 controller board, dedicated power supply, and the three cubes (red, green and blue) 
used for camera calibration.
- Either:
  - [Arduino VENTUNO Q](https://store-usa.arduino.cc/products/ventuno-q) or
  - [NXP FRDM-IMX95](https://www.avnet.com/americas/product/nxp/frdm-imx95/evolve-122131125/) 
    - (Optional for NXP) [ARA2-M2-16G-GT](https://www.nxp.com/design/design-center/development-boards-and-designs/ARA2-M2-16G-GT)
    for LLM chat functionality.
- [Logitech C920s](https://www.amazon.com/Logitech-C920S-Pro-HD-Webcam/dp/B07K986YLL).
  - While other USB camera may work, they may have undesirable properties like barrel effect, 
  or non-uniform pixels or non-matching aspect ratio properties which could make calibration unusable.
- Blank [25 x 25 mm tiles](https://www.amazon.com/dp/B0CWV4PWZK), with a capital letter handwritten on each.
- Additional cabling and power: See below A dedicated USB-C **fast** phone charger or equivalent to power the board.

## Recommended Items

- A webcam stand like this
  [InnoGear Webcam Stand](https://www.amazon.com/InnoGear-Webcam-Flexible-Gooseneck-Logitech/dp/B08M5ZGL9R/) or similar, depending on your desk setup, 
  pick an ideal stand to place and keep the camera in optimal view of the desk.
- If your desk surface is not smooth, packing tape can be applied to the desk below the 
  arm's base suction cup to help hold the arm firmly in place. This way we avoid invalidating calibration
  or causing the suction pump to fail to pick up a tile.


### For Arduino VENTUNO Q

To make things easier to understand, we will lay out the three USB ports available on the board 
and their intended use:
- USB-C port: **Either**:
  - Board power 
  - **or** *Arduino App Lab* connection.
    The PC USB-C port cannot power the board over this port, so you will not be able to use this port for the first time setop.
    As an alternative, you can use a USB-C hub with power passthrough like the
    [Arduino USB-C Hub (8 in 1)](https://store-usa.arduino.cc/products/usb-c-hub-8-in-1)
- USB-A 1: Camera
- USB-A 2: The Hiwonder robot arm.

The Arduino VENTUNO Q box **does not** include a power supply or any cabling in the box,
However if you order form the Arduino website, you will get a free USB-C 64W power supply
and a USB-C to USB-C cable. If using a *fast charger* ensure that it can provide the required power.

There are two other ways to power the board - with a barrel jack or the screw terminal.
To see more about those options, see the [Arduino VENTUNO Q documentation](https://docs.arduino.cc/tutorials/ventuno-q/user-manual/).

The board must be set up with Arduino App Lab - there is no default user password!
If you are using the USB-C to power the board, your only option is to set up the board with
a **mouse, keyboard, and an HDMI monitor** with cabling, so ensure that you have those available 
before you start.

## For NXP FRDM-IMX95

- A separate USB-C USB PD (Power Delivery) adapter rated at least 65 W. The board should not be powered over USB from a PC.
  and cannot be powered wit  the PC if using the Ara 240 (Ara2-M2-16G-GT module)
- A separate USB-C to USB-C **data cable** will be required to connect the arm to the FRDM-IMX95.
The USB-C to USB-C cable that comes with FRDM-IMX95 can be used instead depending on what power cable you connect to it.

# Features
- The camera finds the tiles on the desk and a small ML network reads each tile's letter.
- The arm picks up a tile and sets it down where a word needs it, turned the right way up.
- A Qwen 2.5 7B Instruct model can run on Arduino VENTUNO Q or NXP Ara240 as an agent. 
The user can instruct the aget to place tiles and come up with words.
- The LLM is assisted with a words vector database RAG approach, to help guess words, or answer 
questions with words based on tiles placed on the desk.
- A calibration web app - run once per setup.
- /IOTCONNECT integration:
  - Commands from the cloud: find the tiles, place a word, find the red cube. etc.
  - Telemetry with the tiles found, and an error when a tile is out of the arm's reach.
  - An /IOTCONNECT AWS KVS WebRTC camera feed can be used to view the arm in action and get live agent feedback and updates.


# Board Setup

## Arduino VENTUNO Q

> [!WARNING]
> DO NOT accept the UPGRADE to Ubuntu 26.04 or newer from Ubuntu Desktop (HDMI) 
> or the terminal. Ignore any messages like release '26.04.1 LTS' available.
> It cannot be undone without re-flashing the board, which requires both power and PC USB to be connected and requires special power options.

Follow the instructions in the [Arduino VENTUNO Q documentation](https://docs.arduino.cc/tutorials/ventuno-q/user-manual/)
to set up the board for the first time. All software can safely be updated, but 
do not upgrade to the newest Ubuntu release.

The password you choose will be used to log in to the board over SSH and run superuser (sudo) commands when running
the installer script.

When done, plug the arm and the camera into the board's USB-A ports and connect power.

## NXP FRDM-IMX95

Download LF_v6.18.37-2.1.0_MX95 from the
[NXP Embedded Linux for i.MX Applications Processors](https://www.nxp.com/design/design-center/software/embedded-software/i-mx-software/embedded-linux-for-i-mx-applications-processors:IMXLINUX)
web page, and flash it as the
[Getting Started with FRDM-IMX95](https://www.nxp.com/document/guide/getting-started-with-frdm-imx95:GS-FRDM-IMX95?section=get-software)
guide shows.

> [!NOTE]
> A common error when flashing: Note that the debug cable does not need to be connected to the debug port, 
> but a USB-C cable must be connected to the FRDM-IMX95 USB-C J3 port (on the HDMI side).

* Plug the arm and the camera into the board's USB-A ports.
* Connect the arm's power supply and put its switch in the up position.
* Plug the arm's ESP32 board into the USB-C J3 port (USB-C to USB-C required here).


# /IOTCONNECT Setup

### Create an /IOTCONNECT Account

An /IOTCONNECT account with an AWS backend is required. A free trial is available:

* Option #1 **(Recommended)**
/IOTCONNECT via [AWS Marketplace](https://github.com/avnet-iotconnect/avnet-iotconnect.github.io/blob/main/documentation/iotconnect/subscription/iotconnect_aws_marketplace.md) - 60 day trial; AWS account creation required

* Option #2
/IOTCONNECT via [iotconnect.io](https://subscription.iotconnect.io/subscribe?cloud=aws) - 30 day trial; no credit card required

> [!NOTE]
> Be sure to check any SPAM folder for the temporary password after registering.

Log in at [console.iotconnect.io](https://console.iotconnect.io).

### Device Template

Import `files/device-template.json` from this repo as the device template:
[Importing a Device Template](https://github.com/avnet-iotconnect/avnet-iotconnect.github.io/blob/main/documentation/iotconnect/import_device_template.md).

### Device

Perform the installation steps below first, then when the 
installer prints the autogenerated self-signed device's certificate, 
return to /IOTCONNECT Web UI and:

* Select **Devices** in the left menu, then **Device**, then **Add Device** at the top right.
* Choose a Device Unique ID (for example `imx95-tiles`), an Entity, and the template you imported.
* Choose to upload your own certificate, and paste in the one the installer printed,
including the BEGIN and END lines.
* Click **Save and View**. 
* Download `iotcDeviceConfig.json` (the paper and cog icon at the top right), and copy it to the board:

```bash
scp iotcDeviceConfig.json <your user>@<board's IP>:tiles/config/
```

# Building and Installing The Demo

With this repo cloned or downloaded to your PC, run the following command:

```bash
source/scripts/package.sh
```

SCP generated ```source/tiles.tgz``` that was built with package.sh to your board into your user's home (`root@<board's IP>:` for IMX95 and `arduino@<board's IP>:` for Arduino VENTUNO Q)

SSH to the board or use a terminal emulator. On the board, as your user:

```bash
mkdir -p ~/tiles && cd ~/tiles
tar zxf ../tiles.tgz
./install.sh
```

`install.sh` installs the Python packages the demo needs into `tiles/venv/`,
and adds the arm's USB serial driver on IMX95.
At the end it prints the device's certificate for /IOTCONNECT (above).

If needing to update the sources, SCP an updated tiles.tgz and then run `./install.sh` again.
Your calibration and the device's identity, in `config/`, are kept.

# Running the Demo

First, run the application:
```bash
cd ~/tiles
./run.sh # this runner also has some useful option. See more with ./run.sh --help
```

Then, in a browser, go to the board's IP address on port 8080. The web app has buttons to calibrate the camera and run the demo.

It prints the addresses it can be reached at, like `http://192.168.1.20:8080/`.
Open the printed URL in a browser on your PC, and go through the pages from left to right.

Calibration should be done once per setup. If the camera or the arm is moved,
the calibration process will need to be done again. 
Please see [CALIBRATION.md](CALIBRATION.md) for detailed instructions for calibration.

Once the calibration is complete, click the **Tiles** page to run the actual demo:
- Click the *Locate Tiles* button to find the tiles on the desk.
- Pick a word that can be spelled, and click the *Place* button to have the arm spell it out with the tiles.
- The arm will place the tiles in an arc around the arm.

Feedback and adjustments:
- Orange tiles that are too close together will not be included in the list of available tiles. Spread the tiles apart. 
- Red tiles that are outside the arm's reach will not be included as well.
- Check that each tile has a green wireframe and letter chevron next to it. 
  If not, try simpler handwriting or move the tile closer to the camera.
- Choose a different *Reader Position* to orient placed in desired orientation.
- Adjust *Tile Offset* if the arm tends to not pick up the tiles correctly.

If you have the Arduino VENTUNO Q or the  ARA2-M2-16G-GT board connected to the IMX95, 
you can use the Chat page to challenge the agent to find words,
describe them and place them on the desk. A word library is included to help the agent find words that can be spelled.
The agent can also interpret what you need done like:
- Word with specific number of letters: "A 7-letter word".
- Tell the agent to just give you a word but not run the arm: "Find a word, but don't place".
- Give it a hint for a word that you want it to find and spell: "A farm animal"
- Rather than clicking the button, you can tell it: "Locate tiles".


## Working With /IOTCONNECT

/IOTCONNECT integration supports a custom WebRTC camera feed with an overlay 
that reports agent feedback and tile status.
Commands that can be issued from the cloud to the board.
Telemetry reports status of the tiles on the board.

To see the WebRTC camera feed, go to the /IOTCONNECT console, select your device, and click on the **Video Streaming** tab.

![media/webrtc-overlay.jpg](media/webrtc-overlay.jpg)

To chat with the agent, send the `agent` command with the text you want to send. 
The agent will respond in telemetry as `answer` and in the WebRTC overlay.

See commands and telemetry values at [files/device-template.json](files/device-template.json).


# Tips and Troubleshooting

- Calibration cannot find cubes. Improve lighting. Avoid reflections. Spread out cubes. 
- "Arm has no power": the arm's USB cable powers its controller, not its motors.
Connect the arm's power supply and put its switch in the up position.
- Arm still fails to communicate. Remove both cables from the arm. Plug in the power cable first, then USB-C to IMX-95.
