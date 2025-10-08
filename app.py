# ---------------------------
# Imports
# ---------------------------
import streamlit as st
import pandas as pd
from datetime import datetime

# ---------------------------
# Streamlit Sidebar: Upload Excel Files
# ---------------------------
st.sidebar.header("Upload Excel Files")
settings_file = st.sidebar.file_uploader("Upload Settings.xlsx", type=["xlsx"])
assign_file = st.sidebar.file_uploader("Upload Assignments.xlsx", type=["xlsx"])
plan_file = st.sidebar.file_uploader("Upload Plans.xlsx", type=["xlsx"])
veh_file = st.sidebar.file_uploader("Upload Vehicles.xlsx", type=["xlsx"])

# ---------------------------
# Load Settings with Validation
# ---------------------------
def load_settings(file):
    if file is not None:
        try:
            df = pd.read_excel(file)
            # Validate required columns
            if "Key" not in df.columns or "Value" not in df.columns:
                st.warning("Settings file missing required columns 'Key' or 'Value'. Using defaults.")
                return pd.DataFrame(columns=["Key", "Value"])
            return df
        except Exception as e:
            st.warning(f"Could not load settings file. Using defaults. Error: {e}")
    # Default settings if file not provided or invalid
    return pd.DataFrame({
        "Key": ["depart_time", "use_dm", "api_key"],
        "Value": ["10:00", False, ""]
    })

df_settings = load_settings(settings_file)

# ---------------------------
# Initialize key variables
# ---------------------------
# Departure time
try:
    depart_val = df_settings.loc[df_settings["Key"] == "depart_time", "Value"].iloc[0]

    if isinstance(depart_val, (int, float)):
        depart_time = pd.to_datetime(depart_val, unit="d", origin="1899-12-30").strftime("%H:%M")
    else:
        depart_time = str(depart_val).strip()
        if "Timestamp" in str(type(depart_val)):
            depart_time = depart_val.strftime("%H:%M")

    depart = datetime.strptime(depart_time, "%H:%M")
except Exception as e:
    st.warning(f"Could not read departure time. Defaulting to 10:00. Error: {e}")
    depart = datetime.strptime("10:00", "%H:%M")

# DM flag
try:
    use_dm_val = df_settings.loc[df_settings["Key"] == "use_dm", "Value"].iloc[0]
    use_dm = bool(use_dm_val)
except:
    use_dm = False

# API Key
try:
    api_key_val = df_settings.loc[df_settings["Key"] == "api_key", "Value"].iloc[0]
    api_key = str(api_key_val).strip()
except:
    api_key = ""

# ---------------------------
# Display basic info
# ---------------------------
st.write(f"Departure time: {depart.strftime('%H:%M')}")
st.write(f"Use DM: {use_dm}")
st.write(f"API Key: {'Set' if api_key else 'Not Set'}")

if use_dm and api_key:
    st.success("DM is enabled and API Key is set!")
else:
    st.info("DM is disabled or API Key is missing.")

# ---------------------------
# Load DataFrames
# ---------------------------
def load_dataframe(file, name):
    if file is not None:
        try:
            return pd.read_excel(file)
        except Exception as e:
            st.warning(f"Could not load {name}. Creating empty dataframe. Error: {e}")
    return pd.DataFrame()

df_assign = load_dataframe(assign_file, "Assignments")
df_plan = load_dataframe(plan_file, "Plans")
df_veh = load_dataframe(veh_file, "Vehicles")

st.write("Assignments:", df_assign.head())
st.write("Plans:", df_plan.head())
st.write("Vehicles:", df_veh.head())

# ---------------------------
# Vehicle assignment function
# ---------------------------
def assign_vehicles(vehicle_list):
    assigned_vehicles = []

    for veh in vehicle_list:
        note = ""

        if veh is None or veh.get("name") is None:
            st.warning("Vehicle is missing. Skipping this entry.")
            note = "Vehicle missing"
            continue

        restr = veh.get("restriction", "")

        if restr == "Car":
            note = "Car assigned"
        elif restr == "VanPreferred":
            note = "VanPreferred assigned"
        elif restr == "VanOnly":
            note = "VanOnly assigned"
        elif restr == "TruckPreferred":
            note = "TruckPreferred assigned"
        elif restr == "TruckOnly":
            note = "TruckOnly assigned"
        else:
            st.warning(f"Unknown restriction for vehicle {veh.get('name', 'Unknown')}: {restr}")
            note = f"Unknown restriction: {restr}"

        veh["note"] = note
        assigned_vehicles.append(veh)

    return assigned_vehicles

# ---------------------------
# Prepare vehicle list from df_veh
# ---------------------------
vehicle_list = []
if not df_veh.empty:
    for _, row in df_veh.iterrows():
        vehicle_list.append({
            "name": row.get("VehicleName"),
            "restriction": row.get("Restriction")
        })

# ---------------------------
# Assign vehicles
# ---------------------------
assigned_vehicles = assign_vehicles(vehicle_list)

# ---------------------------
# Vehicle map
# ---------------------------
veh_map = {}
for veh in assigned_vehicles:
    veh_map[veh['name']] = veh.get('note', '')

# ---------------------------
# Display results
# ---------------------------
st.write("Assigned vehicles:", [v['name'] for v in assigned_vehicles])
st.write("Notes:", [v.get('note', '') for v in assigned_vehicles])
st.write("Vehicle map:", veh_map)

# ---------------------------
# Optional: Save results to Excel
# ---------------------------
if st.sidebar.button("Download Vehicle Map"):
    output_file = "vehicle_map.xlsx"
    pd.DataFrame(list(veh_map.items()), columns=["VehicleName", "Note"]).to_excel(output_file, index=False)
    st.success(f"Vehicle map saved as {output_file}")
