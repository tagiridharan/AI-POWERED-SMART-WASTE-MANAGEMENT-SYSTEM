# Smart Solar Bin - AI-powered smart waste management system

HACKSPRINT prototype. Mixed waste goes in at **one input point**, sensors and an AI camera
identify it, and the system routes it into **six bins** (metal, glass, food/biodegradable,
recyclable plastic, non-recyclable plastic, paper) - all running on **solar power** with IoT bin-full alerts.

This repo is a **software prototype**: a Python simulator of the full pipeline plus an interactive
browser dashboard. The hardware design is in [`docs/hardware.md`](docs/hardware.md).

## What is in here

```
smartbin/        Python simulator (sensors, AI camera, sorting, bins, solar/battery)
main.py          Command-line runner
tests/           Unit tests
dashboard/       index.html - live animated demo (no install, no build)
docs/            Hardware plan and mapping from the deck to the code
```

## Run it

**Dashboard** - open `dashboard/index.html` in any browser. Drop items on the belt, wrap one in a bag,
fill a bin to trigger the alert, press the emergency stop, slide the clock to night or add clouds.

**Simulator** (Python 3.9+, no dependencies):

```bash
python main.py                                   # 300 items, daytime
python main.py --items 2000 --auto-empty         # watch bin-full alerts
python main.py --start-hour 20 --cloud 0.3       # night + cloudy: battery behaviour
python main.py --estop-at 50                     # emergency stop test
python main.py --camera-accuracy 0.9 --noise 0.15  # stress the sensors
python main.py --verbose --json report.json
python -m unittest discover -s tests -v
```

## How it decides

1. **Pre-sort**: bagged waste is sent to the manual tray (deck challenge 1).
2. **Sensor fusion**: metal, glass, plastic, paper-fibre and moisture readings give a first guess.
3. **AI camera verification**: the camera must be at least 95 % confident, and must agree with the sensors.
4. **Metal false positives** (foil wrappers, bottle caps) are overridden by the camera (challenge 2).
5. Anything uncertain, mixed-material, grease-soaked or ceramic goes to the **manual tray** instead of the wrong bin.
6. Bins alert at 90 % full; a full bin diverts items to the spillage tray.

## Honest limits

- The camera is **simulated** (`camera_predict`). No real model is trained or run.
- Accuracy numbers come from a synthetic model, not field data. The 98.5 % in the deck is a design target.
- Sensor values, power draw and timings are modelled from the deck's specifications.

## Push to GitHub

```bash
cd smart-solar-bin
git init
git add .
git commit -m "Initial commit: smart solar bin prototype"
git branch -M main
git remote add origin https://github.com/<your-username>/<repo-name>.git
git push -u origin main
```

To host the dashboard for judges: repo **Settings -> Pages -> Deploy from branch -> main / (root)**,
then open `https://<your-username>.github.io/<repo-name>/dashboard/`.
