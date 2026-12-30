# RoadWatch AI — Intelligent Road Damage Detection System

An AI-powered desktop application that detects and analyzes road surface damage using **YOLOv8, Python, OpenCV, and CustomTkinter**.

RoadWatch AI aims to support road condition monitoring by identifying common road defects and presenting detection results through an interactive dashboard.

## Features

- **AI-Based Detection:** Uses a custom-trained YOLOv8 model.
- **Multiple Damage Classes:** Detects cracks, potholes, and surface erosion.
- **Image Analysis:** Select and analyze road images.
- **Live Camera Capture:** Capture road images using a connected camera.
- **Severity Assessment:** Categorizes road conditions based on detected damage.
- **Interactive Dashboard:** Displays road analysis statistics and detection summaries.
- **Detection History:** Stores previous analysis records locally.
- **Confidence Settings:** Adjust the model's detection confidence threshold.
- **Email Reporting:** Send quick reports using configurable email credentials.

## Supported Detection Classes

| Class | Description |
|---|---|
| Crack | Detects visible cracks on road surfaces |
| Pothole | Identifies potholes and surface depressions |
| Surface Erosion | Detects visible road surface deterioration |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| YOLOv8 | Object detection model |
| Ultralytics | Model loading and inference |
| OpenCV | Image processing and camera capture |
| CustomTkinter | Desktop graphical interface |
| Pillow | Image handling and display |
| JSON | Local settings and detection history |
| SMTP | Email reporting |

## Project Structure

```text
Road_Damage_Detection/
│
├── detection/
│   ├── detector.py
│   └── __init__.py
│
├── gui/
│   ├── main_window.py
│   └── __init__.py
│
├── results/
│   └── __init__.py
│
├── main.py
├── requirements.txt
├── README.md
├── .gitignore
└── best.pt (local model file, not included in Git)
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/prince-h4x/Road_Damage_Detection.git
cd Road_Damage_Detection
```

### 2. Create a virtual environment

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## Model Configuration

This project requires a trained YOLOv8 model named `best.pt`.

The trained model is not included in this repository because model weights are excluded from Git version control.

Place your trained model in the project root directory:

```text
Road_Damage_Detection/
│
├── best.pt
├── main.py
├── requirements.txt
└── ...
```

Alternatively, specify a custom model location using the `ROAD_DAMAGE_MODEL` environment variable.

**macOS / Linux**

```bash
export ROAD_DAMAGE_MODEL="/path/to/best.pt"
```

**Windows PowerShell**

```powershell
$env:ROAD_DAMAGE_MODEL = "C:\path\to\best.pt"
```

## Running the Application

After installing dependencies and configuring the model, launch the application:

```bash
python main.py
```

A connected camera is required for live camera functionality. Image-based detection can be used with supported image files.

## Email Configuration

The email reporting feature uses environment variables to protect account credentials.

Configure the following variables before using email reporting:

```bash
export EMAIL_ADDRESS="your-email@example.com"
export EMAIL_APP_PASSWORD="your-app-password"
export RECIPIENT_EMAIL="recipient@example.com"
```

Never upload actual email credentials, app passwords, or `.env` files to GitHub.

## Data and Privacy

- Detection history and settings are stored locally.
- Generated outputs and personal history are excluded from version control.
- Training datasets and generated training runs are excluded.
- Model weight files are not committed to the repository.

## Future Improvements

- Improved detection accuracy and model optimization.
- Advanced road condition analytics.
- Geographic tagging of detected road damage.
- Exportable PDF reports.
- Cloud-based storage and reporting.
- Integration with civic road maintenance systems.

## Author

**Prince Bhardwaj**

B.Tech Computer Science and Engineering — Cyber Security

- GitHub: https://github.com/prince-h4x
- LinkedIn: https://www.linkedin.com/in/prince-bhardwaj-9846892a5/

---

*RoadWatch AI — Using Artificial Intelligence to support smarter road monitoring and safer infrastructure.*