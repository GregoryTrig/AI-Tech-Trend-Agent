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

Both Windows launchers now:
- Start from the project directory automatically
- Try `py -3` first, then fallback to `python`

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

3. **Test Connection**:
   - Use **🔌 Test Connection** before saving settings
   - Confirms server reachability and whether your selected model exists

## Troubleshooting

### "Python is not recognized"
- Make sure Python is installed and added to PATH
- Restart Command Prompt/PowerShell after installing Python

### "Cannot connect to AI server"
- Check if Ollama/LM Studio is running
- Verify the correct endpoint URL in Settings
- Try `http://localhost:8000` for LM Studio
- Use **Test Connection** in Settings to validate endpoint and model

### "Analysis completed with warnings"
- Some sources may fail temporarily (network/rate limits/feed downtime)
- The app now shows warning details and still returns results from available sources

### Need deeper troubleshooting data
- Use **🧪 Export Diagnostics** from the app footer to save a run diagnostics report
- Application logs are written to `~/.ai_db_searcher/app.log`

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
- 🔌 Built-in endpoint/model connection tester
- ⚠️ Partial-success mode with source warning details
- 📊 Source-by-source item breakdown (HN / GitHub / RSS) in run summary
- 🧪 One-click diagnostics export for support/debugging
- 📝 Rotating application logs (`~/.ai_db_searcher/app.log`)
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

## Development

Run tests:

```bash
py -3 -m unittest discover -s tests -v
```

Automated CI:
- GitHub Actions runs the same test suite on pushes and pull requests.
- Workflow file: `.github/workflows/tests.yml`

## Final Verification Checklist

Automated checks completed:
- `py -3 -m unittest discover -s tests -v`

Manual checks to mark release-ready:
1. Run with Ollama endpoint and confirm successful analysis.
2. Run with LM Studio endpoint and confirm successful analysis.
3. Test offline/timeout scenario and verify actionable UI error.
4. Verify `launch.bat`, `launch.ps1`, and `launch.sh` on target machines.
5. Export Markdown and Export Diagnostics and confirm file contents.
