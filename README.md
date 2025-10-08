# BateriKu Full Solution Repo

This repo contains multiple delivery planning solutions:
- Excel template (edit & import macro)
- VBA macro module file (AutoRoutePlannerModule.bas) to automate the Excel template
- Streamlit web app (app.py) — ready to run locally or deploy to Streamlit Cloud
- OR-Tools VRP starter script (or_tools_vrp.py) — uses distance matrix + OR-Tools
- Dockerfile & Procfile for containerized or Heroku deployments

## Files in this ZIP
- app.py - Streamlit application
- requirements.txt - Python dependencies
- README.md - this file
- Dockerfile - optional for Docker deployment
- Procfile - for Heroku (simple Streamlit run)
- or_tools_vrp.py - OR-Tools VRP starter template
- AutoRoutePlannerModule.bas - VBA module text (import into Excel)
- BateriKu_AutoRouteTemplate_9Oct2025.xlsx - Excel template (no macros) generated earlier

## Google Distance Matrix
You confirmed you have a Google Maps API key.
- In `app.py` paste your API key into the sidebar input when running the app, or set as an environment variable `GOOGLE_MAPS_API_KEY` if you prefer.
- The Streamlit app can optionally call Distance Matrix to obtain travel times (experimental).

## How to run Streamlit locally
1. Create venv and install deps:
   ```bash
   python -m venv venv
   source venv/bin/activate   # mac/linux
   venv\\Scripts\\activate    # windows
   pip install -r requirements.txt
   ```
2. Run:
   ```bash
   streamlit run app.py
   ```
3. Enter your Google API key in the sidebar if you want real travel times and check 'Use Google Distance Matrix'.

## Excel VBA
- Open `BateriKu_AutoRouteTemplate_9Oct2025.xlsx` in Excel.
- Open VBA Editor (Alt+F11) -> File -> Import File... -> select `AutoRoutePlannerModule.bas` to import the macro.
- Save workbook as `.xlsm` and run macro `AutoRoutePlanner_Run` or assign to a button.

## OR-Tools
- Install ortools: `pip install ortools`
- Use `or_tools_vrp.py` as a starting point. You must build a full NxN travel-time matrix first (use Google Distance Matrix API).
- The VRP solver will output optimized routes respecting vehicle capacities.
