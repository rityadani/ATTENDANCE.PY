# AI Exam Cheating Detector

## Features
- **Face Movement Detection**: Monitors excessive head movements
- **Eye Tracking**: Detects suspicious gaze patterns  
- **Tab Switch Detection**: Alerts when switching away from exam
- **Real-time Risk Scoring**: Calculates cheating probability
- **Comprehensive Reporting**: Generates detailed exam reports

## Quick Setup

### Desktop Version
```bash
pip install -r requirements.txt
python exam_cheating_detector.py
```

### Web Version
Open `exam_detector_web.html` in browser (requires camera permissions)

## Detection Methods

### 1. Face Movement Analysis
- Uses MediaPipe face mesh for precise tracking
- Monitors head pose changes and excessive movements
- Flags rapid or suspicious head movements

### 2. Eye Tracking
- Tracks eye landmarks and gaze direction
- Detects rapid eye movements indicating screen scanning
- Monitors for looking away from exam content

### 3. Tab/Window Monitoring
- Detects when user switches tabs or applications
- Monitors window focus changes
- Tracks time spent away from exam interface

## Risk Scoring
- **0-29%**: Low Risk (Normal behavior)
- **30-59%**: Medium Risk (Some suspicious activity)
- **60-100%**: High Risk (Multiple violations detected)

## Industry Applications
- Online education platforms
- Professional certification exams
- Remote proctoring services
- Corporate training assessments

## Technical Stack
- **Computer Vision**: OpenCV + MediaPipe
- **Machine Learning**: Real-time behavioral analysis
- **Web Integration**: HTML5 + JavaScript APIs
- **Cross-platform**: Windows/Mac/Linux support

Press 'q' to quit desktop version or use browser controls for web version.