# app.py
import streamlit as st
import pandas as pd
import io
from datetime import datetime, timedelta
import requests

st.set_page_config(page_title="BateriKu Auto Route Planner", layout="wide")
st.title("BateriKu — Auto Route Planner (Prototype)")

def default_settings():
    return pd.DataFrame({
        "Setting": ["Depart Time (HH:MM)", "Unload Time (minutes)", "Lunch After Stops", "Lunch Duration (minutes)",
                    "Units per Pallet (min)","Units per Pallet (max)","Lorry Pallet Capacity","Van Pallet Capacity"],
        "Value": ["10:00", 60, 2, 60, 100, 120, 5, 2]
    })

def default_vehicles():
    return pd.DataFrame([{"Vehicle ID":"Lorry-1","Type":"Lorry"},
                         {"Vehicle ID":"Lorry-2","Type":"Lorry"},
                         {"Vehicle ID":"Van-1","Type":"Van"},
                         {"Vehicle ID":"Van-2","Type":"Van"}])

def default_drivers():
    return pd.DataFrame([{"Driver ID":"D1","Name":"Driver 1","Status":"Active"},
                         {"Driver ID":"D2","Name":"Driver 2","Status":"Active"},
                         {"Driver ID":"D3","Name":"Driver 3","Status":"Active"},
                         {"Driver ID":"D4","Name":"Driver 4","Status":"Active"},
                         {"Driver ID":"D5","Name":"Driver 5","Status":"Active"},
                         {"Driver ID":"D6","Name":"Driver 6","Status":"Active"},
                         {"Driver ID":"D7","Name":"Backup","Status":"Backup"}])

def default_routes():
    return pd.DataFrame([
        {"Stop ID":"R1","Location":"Sendayan (N9)","Pallets":1,"Est Units":200,"Vehicle Restriction":"Any","Order":1},
        {"Stop ID":"R2","Location":"Saujana Putra","Pallets":1,"Est Units":200,"Vehicle Restriction":"Any","Order":2},
        {"Stop ID":"R3","Location":"Kelana Jaya","Pallets":1,"Est Units":200,"Vehicle Restriction":"Any","Order":3},
        {"Stop ID":"R4","Location":"Damansara Damai","Pallets":1,"Est Units":200,"Vehicle Restriction":"Any","Order":4},
        {"Stop ID":"R5","Location":"Saujana Utama","Pallets":1,"Est Units":200,"Vehicle Restriction":"Any","Order":5},
        {"Stop ID":"R6","Location":"Meru","Pallets":1,"Est Units":150,"Vehicle Restriction":"VanPreferred","Order":6},
        {"Stop ID":"R7","Location":"Penchala (Topup NX110 & Q85)","Pallets":0,"Est Units":2,"Vehicle Restriction":"VanOnly","Order":7},
        {"Stop ID":"R9","Location":"Gombak (RediFleet)","Pallets":0.5,"Est Units":66,"Vehicle Restriction":"VanOnly","Order":9},
    ])

st.sidebar.header("Data Input")
use_defaults = st.sidebar.checkbox("Use default demo data", value=True)

if use_defaults:
    df_settings = default_settings()
    df_vehicles = default_vehicles()
    df_drivers = default_drivers()
    df_routes = default_routes()
else:
    uploaded = st.sidebar.file_uploader("Upload Excel", type=["xlsx"])
    if uploaded:
        x = pd.ExcelFile(uploaded)
        try:
            df_settings = pd.read_excel(x, "Settings")
            df_vehicles = pd.read_excel(x, "Vehicles")
            df_drivers = pd.read_excel(x, "Drivers")
            df_routes = pd.read_excel(x, "Routes")
        except Exception as e:
            st.error("Uploaded file missing required sheets or invalid format. Using defaults. Error: "+str(e))
            df_settings = default_settings()
            df_vehicles = default_vehicles()
            df_drivers = default_drivers()
            df_routes = default_routes()

st.subheader("Settings")
st.dataframe(df_settings)

st.subheader("Vehicles")
st.dataframe(df_vehicles)

st.subheader("Drivers")
st.dataframe(df_drivers)

st.subheader("Routes")
st.dataframe(df_routes)

st.sidebar.header("Optional: Google Distance Matrix")
google_key = st.sidebar.text_input("Google Maps API Key (optional)", type="password")

st.sidebar.header("Planner")
use_distance_matrix = st.sidebar.checkbox("Use Google Distance Matrix for travel times (experimental)", value=False)
run_btn = st.sidebar.button("Run Auto Planner")

def fetch_distance_matrix(origins, destinations, api_key):
    url = "https://maps.googleapis.com/maps/api/distancematrix/json"
    params = {"origins": "|".join(origins), "destinations": "|".join(destinations), "key": api_key, "departure_time": "now", "traffic_model": "best_guess"}
    resp = requests.get(url, params=params, timeout=30)
    data = resp.json()
    if data.get("status") != "OK":
        st.error("Distance Matrix API error: " + str(data.get("error_message", data.get("status"))))
        return None
    matrix = []
    for row in data["rows"]:
        durations = []
        for element in row["elements"]:
            if element.get("status") == "OK":
                durations.append(element["duration"]["value"])
            else:
                durations.append(None)
        matrix.append(durations)
    return matrix

def run_planner(df_settings, df_vehicles, df_drivers, df_routes, use_dm=False, api_key=None):
    import pandas as pd
from datetime import datetime

try:
    # Handle departure time robustly
    depart_val = df_settings.loc[0, "Value"]

    # If Excel stored as time (float), convert from Excel date format
    if isinstance(depart_val, (int, float)):
        depart_time = pd.to_datetime(depart_val, unit="d", origin="1899-12-30").strftime("%H:%M")
    else:
        # If text or timestamp
        depart_time = str(depart_val).strip()

        # Handle pandas Timestamp
        if "Timestamp" in str(type(depart_val)):
            depart_time = depart_val.strftime("%H:%M")

    # Finally parse safely
    depart = datetime.strptime(depart_time, "%H:%M")

except Exception as e:
    st.warning(f"⚠️ Could not read departure time from Settings. Defaulting to 10:00. Error: {e}")
    depart = datetime.strptime("10:00", "%H:%M")
    unload_mins = int(df_settings.loc[1,"Value"])
    lunch_after = int(df_settings.loc[2,"Value"])
    lunch_mins = int(df_settings.loc[3,"Value"])
    lorry_cap = int(df_settings.loc[6,"Value"])
    van_cap = int(df_settings.loc[7,"Value"])
    vehicles = []
    for _,row in df_vehicles.iterrows():
        vehicles.append({"id":row["Vehicle ID"], "type":row["Type"], "cap":lorry_cap if "lorry" in row["Type"].lower() else van_cap, "pallets":0, "stops":[]})
    # ---------------------------
# Imports
# ---------------------------
import streamlit as st
import pandas as pd
from datetime import datetime

# ---------------------------
# Load Settings
# ---------------------------
@st.cache_data
def load_settings(file_path="settings.xlsx"):
    """Load settings from Excel."""
    try:
        df_settings = pd.read_excel(file_path)
        return df_settings
    except Exception as e:
        st.warning(f"[WARNING] Could not load settings file. Default settings will be used. Error: {e}")
        return pd.DataFrame(columns=["Key", "Value"])

df_settings = load_settings()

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
    st.warning(f"[WARNING] Could not read departure time from Settings. Defaulting to 10:00. Error: {e}")
    depart = datetime.strptime("10:00", "%H:%M")

# Use Direct Messaging (DM) flag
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
# Example usage
# ---------------------------
st.write(f"Departure time: {depart.strftime('%H:%M')}")
st.write(f"Use DM: {use_dm}")
st.write(f"API Key: {'Set' if api_key else 'Not Set'}")

if use_dm:
    # Only run this loop if DM is enabled
    for key in df_settings['Key']:
        st.write(f"Setting key: {key}")

if use_dm and api_key:
    st.success("DM is enabled and API Key is set!")
else:
    st.info("DM is disabled or API Key is missing.")

for key in df_settings['Key']:
    st.write(f"Setting: {key}")

                # ---------------------------
# Imports
# ---------------------------
import streamlit as st
import pandas as pd
from datetime import datetime

# ---------------------------
# Load Settings
# ---------------------------
@st.cache_data
def load_settings(file_path="settings.xlsx"):
    """Load settings from Excel."""
    try:
        df_settings = pd.read_excel(file_path)
        return df_settings
    except Exception as e:
        st.warning(f"[WARNING] Could not load settings file. Default settings will be used. Error: {e}")
        return pd.DataFrame(columns=["Key", "Value"])

df_settings = load_settings()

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
    st.warning(f"[WARNING] Could not read departure time from Settings. Defaulting to 10:00. Error: {e}")
    depart = datetime.strptime("10:00", "%H:%M")

# Use Direct Messaging (DM) flag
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
# Example usage
# ---------------------------
st.write(f"Departure time: {depart.strftime('%H:%M')}")
st.write(f"Use DM: {use_dm}")
st.write(f"API Key: {'Set' if api_key else 'Not Set'}")

if use_dm and api_key:
    st.success("DM is enabled and API Key is set!")
else:
    st.info("DM is disabled or API Key is missing.")

        # Example restriction-handling block
# Assume `restr` is a string like "Car", "VanPreferred", etc.

if restr == "Car":
    # Handle Car restriction logic
    st.write("Restriction: Car selected")
    # Add your processing logic here

elif restr == "VanPreferred":
    # Handle VanPreferred logic
    st.write("Restriction: VanPreferred selected")
    # Add your processing logic here

elif restr == "VanOnly":
    # Handle VanOnly logic
    st.write("Restriction: VanOnly selected")
    # Add your processing logic here

# ---------------------------
# Vehicle assignment and note handling
# ---------------------------
def assign_vehicles(vehicle_list):
    """
    Assign vehicles from the list, handle restrictions, and set notes.
    """
    assigned_vehicles = []

    for veh in vehicle_list:
        note = ""  # Initialize note at the start of each loop

        # Handle missing vehicle
        if veh is None or veh.get("name") is None:
            st.warning("Vehicle is missing. Skipping this entry.")
            note = "Vehicle missing"
            continue  # Skip to next vehicle

        # Retrieve restriction
        restr = veh.get("restriction", "")

        # Restriction logic
        if restr == "Car":
            st.write(f"Assigning Car: {veh['name']}")
            note = "Car assigned"
            assigned_vehicles.append(veh)

        elif restr == "VanPreferred":
            st.write(f"Assigning VanPreferred: {veh['name']}")
            note = "VanPreferred assigned"
            assigned_vehicles.append(veh)

        elif restr == "VanOnly":
            st.write(f"Assigning VanOnly: {veh['name']}")
            note = "VanOnly assigned"
            assigned_vehicles.append(veh)

        elif restr == "TruckPreferred":
            st.write(f"Assigning TruckPreferred: {veh['name']}")
            note = "TruckPreferred assigned"
            assigned_vehicles.append(veh)

        elif restr == "TruckOnly":
            st.write(f"Assigning TruckOnly: {veh['name']}")
            note = "TruckOnly assigned"
            assigned_vehicles.append(veh)

        else:
            st.warning(f"Unknown restriction for vehicle {veh['name']}: {restr}")
            note = f"Unknown restriction: {restr}"

        # Optional: log or store the note
        veh["note"] = note

    return assigned_vehicles


# ---------------------------
# Example usage
# ---------------------------
vehicle_list = [
    {"name": "Vehicle1", "restriction": "Car"},
    {"name": "Vehicle2", "restriction": "VanPreferred"},
    {"name": None, "restriction": "TruckOnly"},  # Example of missing vehicle
    {"name": "Vehicle4", "restriction": "UnknownRestriction"},
]

assigned_vehicles = assign_vehicles(vehicle_list)
st.write("Assigned vehicles:", [v['name'] for v in assigned_vehicles])
st.write("Notes:", [v.get('note', '') for v in assigned_vehicles])

    veh_map = {}
    for i,v in enumerate(vehicles):
        veh_map[v["id"]] = {"vehicle":v, "driver_pair":",".join(driver_pairs[i]) if i < len(driver_pairs) else "UNASSIGNED"}
    plan_rows = []
    for v in vehicles:
        cur_time = depart
        for idx, s in enumerate(v["stops"]):
            if use_dm and s["Location"] in travel_time_map:
                travel_first = travel_time_map[s["Location"]]
                travel_between = max(20, int(travel_first/2))
            else:
                if v["type"].lower().startswith("lorry"):
                    travel_first = 70 if "Sendayan" in s["Location"] else 30 if "Dengkil" in s["Location"] else 30
                    travel_between = 45
                else:
                    travel_first = 40 if "Gombak" in s["Location"] else 35 if "Meru" in s["Location"] else 20
                    travel_between = 30
            return_min = 60 if v["type"].lower().startswith("lorry") else 30
            if idx==0:
                arrival = cur_time + timedelta(minutes=travel_first)
            else:
                arrival = cur_time + timedelta(minutes=travel_between)
            unload_end = arrival + timedelta(minutes=unload_mins)
            lunch_start = ""
            lunch_end = ""
            if idx+1 == lunch_after:
                lunch_start = unload_end.strftime("%H:%M")
                unload_end = unload_end + timedelta(minutes=lunch_mins)
                lunch_end = (unload_end).strftime("%H:%M")
            return_est = unload_end + timedelta(minutes=return_min)
            plan_rows.append({
                "Vehicle": v["id"],
                "Driver Pair": veh_map[v["id"]]["driver_pair"],
                "Stop Seq": idx+1,
                "Location": s["Location"],
                "Pallets": s["Pallets"],
                "Est Units": s["Est Units"],
                "Arrival": arrival.strftime("%H:%M"),
                "Unload End": (arrival + timedelta(minutes=unload_mins)).strftime("%H:%M"),
                "Lunch Start": lunch_start,
                "Lunch End": lunch_end,
                "Return to Base (est)": return_est.strftime("%H:%M")
            })
            cur_time = unload_end
    df_plan = pd.DataFrame(plan_rows)
    df_assign = pd.DataFrame(assignments)
    df_veh = pd.DataFrame([{"Vehicle":v["id"],"Type":v["type"],"PalletsAssigned":v["pallets"],"Capacity":v["cap"]} for v in vehicles])
    import pandas as pd

def load_and_prepare_data():
    """
    Load and prepare assignment, plan, and vehicle dataframes.
    Returns:
        df_assign (pd.DataFrame)
        df_plan (pd.DataFrame)
        df_veh (pd.DataFrame)
    """
    # Example: load or process your dataframes here
    df_assign = pd.read_excel("assignments.xlsx")  # replace with your actual source
    df_plan = pd.read_excel("plans.xlsx")
    df_veh = pd.read_excel("vehicles.xlsx")

    # Any processing you need
    # e.g., df_assign['Date'] = pd.to_datetime(df_assign['Date'])

    return df_assign, df_plan, df_veh


# Call the function from your main code
df_assign, df_plan, df_veh = load_and_prepare_data()


if run_btn:
    df_assign, df_plan, df_veh = run_planner(df_settings, df_vehicles, df_drivers, df_routes, use_distance_matrix and bool(google_key), google_key)
    st.subheader("Assignments (raw)")
    st.dataframe(df_assign)
    st.subheader("Generated Plan")
    st.dataframe(df_plan)
    st.subheader("Vehicle Summary")
    st.dataframe(df_veh)
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df_settings.to_excel(writer, sheet_name="Settings", index=False)
        df_vehicles.to_excel(writer, sheet_name="Vehicles", index=False)
        df_drivers.to_excel(writer, sheet_name="Drivers", index=False)
        df_routes.to_excel(writer, sheet_name="Routes", index=False)
        df_assign.to_excel(writer, sheet_name="Assignments", index=False)
        df_plan.to_excel(writer, sheet_name="GeneratedPlan", index=False)
        df_veh.to_excel(writer, sheet_name="VehicleSummary", index=False)
    buffer.seek(0)
    st.download_button("Download Plan as Excel", data=buffer, file_name="BateriKu_Plan.xlsx")
else:
    st.info("Press 'Run Auto Planner' in the sidebar to generate plan.")
