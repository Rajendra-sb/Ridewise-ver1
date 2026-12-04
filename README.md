# RideWise

Streamlit bike-demand forecasting and reservation app.

## Run on macOS

1. Install **Python 3.11 or newer** from [Python.org for macOS](https://www.python.org/downloads/macos/).
2. Extract the project ZIP in Finder and open Terminal.
3. In Terminal, go to the extracted folder. For example:

   ```bash
   cd ~/Downloads/ridewise
   ```

4. Create the environment, install the requirements, and launch Streamlit manually:

   ```bash
   python3 -m venv .venv
   .venv/bin/python -m pip install --upgrade pip
   .venv/bin/python -m pip install -r requirements.txt
   .venv/bin/python -m streamlit run app.py
   ```

5. Open the address shown, usually `http://localhost:8501`. Keep Terminal open and press **Control+C** there to stop the app.

For later runs, use `.venv/bin/python -m streamlit run app.py` from the project folder.

Do not copy `.venv` from Windows or `.venv311` from another Mac. Each computer needs its own environment.

## Run on Windows

### 1. Install Python

Install [Python 3.11 for Windows](https://www.python.org/downloads/windows/) using the **64-bit** installer. During setup, include the Python launcher (`py`). Then open Command Prompt or PowerShell and confirm:

```powershell
py -3.11 --version
```

### 2. Extract the project

Right-click the project ZIP and choose **Extract All**. Open the extracted project folder. It should contain `app.py`, `requirements.txt`, the `predictor`, `home_slideshow`, `station_map`, and `weather_component` folders.

Do not run the app from inside the ZIP preview. Do not copy a Mac `.venv311` environment to Windows; each computer needs its own `.venv`.

If you are making the ZIP on another computer, include the project files and model files, but leave out `.venv`, `.venv311`, `.git`, `.env`, `.streamlit/secrets.toml`, `__pycache__`, and `.DS_Store`. Include `db.sqlite3` only if you want to carry over the existing accounts and reservations.

### 3. Set up and start RideWise

Open PowerShell in the extracted project folder. Create the environment and install the packages manually:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The first installation needs an internet connection and may take a few minutes because it installs XGBoost. Start Streamlit:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the address shown in the command window, usually `http://localhost:8501`. Keep that window open while using the app. Press **Ctrl+C** in it to stop Streamlit.

For later runs, open PowerShell in the project folder and run the final command again.

## Weather and location

To use OpenWeather as the primary weather source, copy `.env.example` to `.env` in the project root, open `.env` in Notepad, and replace the placeholder after `OPENWEATHER_API_KEY=` with your key. Keep `.env` private. If the key is missing or OpenWeather is unavailable, RideWise falls back to Open-Meteo, so weather lookup still works without it. Allow location access in the browser when prompted.

### Troubleshooting

- If Windows says `py` is not recognized, install Python 3.11 64-bit and the Python launcher, then reopen the terminal.
- If package installation fails, check the internet connection and rerun the failed pip command.
- If `app.py` cannot find a model or component, check that `predictor/models`, `home_slideshow`, `station_map`, and `weather_component` were included in the extracted folder.
- If a port conflict is reported, close the other Streamlit process or restart Windows and run the Streamlit command again.
