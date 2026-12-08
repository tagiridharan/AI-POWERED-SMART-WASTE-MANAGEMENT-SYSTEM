# Hardware plan (from the HACKSPRINT deck)

| Subsystem | Specification |
|---|---|
| Conveyor | 500 W DC motor with speed control, food-grade stainless belt with anti-slip coating, aluminium alloy frame, adjustable tension pulley, 2 m long, 5-15 degree angle, mesh guards + e-stops |
| Sorting | 6 servo-controlled arms/actuators, six 50 L bins with RFID tags, automated divider gates, secondary overflow tray with spillage alarm, weatherproof covers |
| Power | 2 kW solar array (2 x 1 kW, 200 W modules), 10 kWh Li-ion battery + charge controller, 3 kW pure-sine inverter, MPPT, 72 h autonomy |
| Control | Arduino-based PLC with real-time OS compatibility |
| Vision / AI | 4K IP camera (120 degree lens), edge AI processor (Jetson Nano class), deep-learning model trained on 100,000+ waste images, 95 % confidence gate, IR LED night vision (15 m) |
| Sensors | Inductive metal sensor, moisture sensor, plastic (NIR) sensors, load cells under the bins |
| Lighting / safety | 100 W LED flood lights (5000 K) with PIR dusk-to-dawn trigger, red emergency beacon, 85 dB buzzer, steel mesh guard, large red kill switch |
| Connectivity | Cloud/IoT dashboard and mobile app, bin-full alerts |

## How the software prototype maps to it

| Deck item | Where it lives |
|---|---|
| Sensor detection (step 2) | `smartbin/sensors.py` -> `read_sensors`, `classify` |
| AI verification, 95 % gate (step 3) | `smartbin/sensors.py` -> `camera_predict`; `smartbin/pipeline.py` -> `CONFIDENCE_THRESHOLD` |
| Automated sorting, 6 bins (step 4) | `smartbin/pipeline.py` -> `SmartBin.process` |
| Bin-full alert, overflow tray (step 5) | `smartbin/bins.py`, `SmartBin._check_alert` |
| Solar management (step 6) | `smartbin/power.py` |
| Challenge 1: bagged waste | `_decide` -> sent to pre-sort / manual tray |
| Challenge 2: foil/bottle-cap metal false positives | `_decide` -> camera override |
| Known limitations (ceramic, grease, coated paper) | `smartbin/items.py` catalogue, rejected to manual tray |
| Emergency stop / manual override | `SmartBin.emergency_stop` / `reset` |

## Next steps to go from simulation to hardware

1. Replace `camera_predict` with a real model running on the Jetson (train on TrashNet / TACO or your own images).
2. Replace `read_sensors` with GPIO / serial reads from the Arduino.
3. Replace the log + alerts with MQTT or HTTP calls to your cloud dashboard.
