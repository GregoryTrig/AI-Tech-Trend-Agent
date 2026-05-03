# AI Tech Trend Agent

Finds the Top 20 technology topics of the last 10 days and presents them as ready-to-use blog article titles.

## System Requirements

- **Python 3.8+**
- **Ollama** or **LM Studio** (for AI analysis)
- **Internet connection** (for fetching news sources)

## Installation

### 1. Install Python
Download and install from [python.org](https://www.python.org/downloads/)
- ✅ Check "Add Python to PATH" during installation (important!)

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Install & Run AI Service

**Option A: Ollama (Recommended)**
```bash
# Download from https://ollama.ai
# Run Ollama:
ollama serve
```

**Option B: LM Studio**
```bash
# Download from https://lmstudio.ai
# Start LM Studio and load a model
# Server runs at http://localhost:8000
```

## Running the Application

### Windows Users

**Method 1: Double-click** (recommended for no console)
- Right-click `run_silent.vbs`
- Select "Open"

**Method 2: Command Prompt**
```cmd
launch.bat
```

**Method 3: PowerShell**
```powershell
.\launch.ps1
```

**Method 4: Python directly**
```bash
python main.py
```

### macOS & Linux Users

```bash
bash launch.sh
# or
python main.py
```

## Configuration

Click the **⚙️ AI Settings / Ρυθμίσεις** button to configure:

1. **AI Endpoint**: The connection URL
   - Ollama (default): `http://localhost:11434`
   - LM Studio: `http://localhost:8000`
   - Remote server: `http://<IP_ADDRESS>:<PORT>`

2. **Model Name**: 
   - Ollama: `qwen2.5:14b` (default)
   - LM Studio: Your loaded model name

## Troubleshooting

### "Python is not recognized"
- Make sure Python is installed and added to PATH
- Restart Command Prompt/PowerShell after installing Python

### "Cannot connect to AI server"
- Check if Ollama/LM Studio is running
- Verify the correct endpoint URL in Settings
- Try `http://localhost:8000` for LM Studio

### ImportError for PyQt6 or other packages
```bash
pip install --upgrade -r requirements.txt
```

## Features

- 📰 Analyzes 300+ articles from multiple sources (Hacker News, TechCrunch, The Verge, etc.)
- 🤖 AI-powered analysis using Ollama/LM Studio
- 📋 Copy results to clipboard
- 💾 Export to Markdown format
- ⚙️ Configurable AI endpoint and model
- 🎨 Beautiful dark UI with emoji support

## Sources

- Hacker News
- TechCrunch RSS
- The Verge RSS
- Ars Technica RSS
- Wired RSS
- MIT Technology Review RSS

## License

Free to use and modify.
