# Smart Cat Feeder

An automatic cat feeder that uses computer vision to identify individual cats and dispense customized food portions.

## Features

- **Cat Recognition**: Uses a camera + ML model to identify which cat is approaching
- **Per-Cat Portioning**: Configurable food amount for each cat
- **Feeding Schedule**: Tracks daily intake and enforces feeding limits
- **Feeding Log**: Records every feeding event with timestamp, cat ID, and portion size
- **Hardware Control**: Drives a servo/motor to dispense precise food amounts

## Project Structure

```
smart-cat-feeder/
├── src/
│   ├── recognition/     # Cat identification (camera + ML model)
│   ├── feeder/          # Feeding logic, scheduling, portion control
│   ├── hardware/        # Servo/motor driver, sensor interface
│   ├── config/          # Per-cat profiles, system settings
│   └── api/             # Optional: web dashboard / mobile notifications
├── data/
│   └── cat_profiles/    # Training images per cat
├── models/              # Trained model weights
├── tests/               # Unit and integration tests
├── docs/                # Documentation and diagrams
├── config.yaml          # Main configuration file
├── requirements.txt     # Python dependencies
└── main.py              # Entry point
```

## Hardware Requirements

- Raspberry Pi 4 (or similar SBC)
- Camera module (Pi Camera / USB webcam)
- Servo motor (for food dispensing)
- IR proximity sensor (to detect cat approach)
- Food storage container with dispensing mechanism

## Quick Start

```bash
pip install -r requirements.txt
# Register your cats
python main.py register --name "Mimi" --portion 30
# Start the feeder
python main.py run
```
