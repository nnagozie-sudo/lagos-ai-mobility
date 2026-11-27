import folium
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Lagos AI Mobility Command", layout="wide")
st.title("🚦 Lagos AI Mobility Engine: Ikeja Underbridge → Maryland")
st.caption(
    "Unified AI integrating Traffic Control (#1), Danfo Transit (#2), and Last-Mile Dispatch (#3)"
)

if "step" not in st.session_state:
    st.session_state.step = 0

# Sidebar Controls
st.sidebar.header("Live Demo Controls")
incident_active = st.sidebar.toggle(
    "🚨 Simulate Gridlock at Maryland Underpass", value=False
)

col_btn1, col_btn2 = st.sidebar.columns(2)
if col_btn1.button("▶️ Move Vehicles (+2m)"):
    st.session_state.step = (st.session_state.step + 1) % 6
if col_btn2.button("🔄 Reset"):
    st.session_state.step = 0

st.sidebar.markdown("---")
st.sidebar.markdown("""
### 🗺️ How to Read This Map
* **🔵 Solid Blue Line:** Normal traffic flow on Mobolaji Bank Anthony Way.
* **🔴 Thick Red Line:** Gridlocked main corridor when incident toggle is ON.
* **🟢 Dashed Green Line:** AI-calculated detour route through Ikeja GRA inner streets.
* **🚌 Orange Icons:** Danfo buses stuck on the main corridor.
* **🏍️ Green Icons:** Dispatch riders rerouted onto the fast green path.
""")

# Exact Real-World GPS Coordinates: Ikeja Underbridge -> Mobolaji Bank Anthony -> Maryland
std_coords = [
    (6.5936, 3.3426),  # Ikeja Underbridge (Start)
    (6.5912, 3.3448),  # Ikeja Bus Stop / Awolowo Junction
    (6.5882, 3.3475),  # LASUTH / GRA Junction
    (6.5855, 3.3508),  # Police College / Sheraton Link
    (6.5825, 3.3542),  # Bola Memorial / General Hospital Axis
    (6.5795, 3.3578),  # Onigbongbo Bus Stop
    (6.5762, 3.3615),  # Idi-Iroko / Cane Village
    (6.5735, 3.3645),  # Maryland Approach
    (6.5714, 3.3665),  # Maryland Underpass (End)
]

# Exact Real-World GPS Coordinates: AI Inner-Street Detour (Ikeja GRA -> Isaac John -> Sobo Arobiodu -> Maryland)
ai_coords = [
    (6.5936, 3.3426),  # Ikeja Underbridge (Start)
    (6.5912, 3.3448),  # Turn right into GRA access
    (6.5875, 3.3435),  # Oba Akinjobi Way (Ikeja GRA)
    (6.5830, 3.3450),  # Isaac John Street
    (6.5790, 3.3485),  # Sobo Arobiodu Street
    (6.5755, 3.3535),  # Joel Ogunnaike / GRA Exit
    (6.5730, 3.3595),  # Mende / Maryland Inner Link
    (6.5714, 3.3665),  # Maryland Underpass (End)
]

# Top KPI Metrics
col1, col2, col3, col4 = st.columns(4)
if incident_active:
    col1.metric(
        "1. Main Highway Status",
        "GRIDLOCKED",
        "+23 mins delay",
        delta_color="inverse",
    )
    col2.metric(
        "2. Smart Signal (LASUTH)", "75s Green", "AI Extended (+45s)"
    )
    col3.metric(
        "3. Onigbongbo Danfo ETA", "14 mins", "Dynamic Fare: ₦700"
    )
    col4.metric(
        "4. AI Dispatch Riders", "Rerouted (GRA)", "19 mins saved"
    )
else:
    col1.metric("1. Main Highway Status", "SMOOTH FLOW", "15 mins avg")
    col2.metric("2. Smart Signal (LASUTH)", "30s Green", "Normal Cycle")
    col3.metric("3. Onigbongbo Danfo ETA", "4 mins", "Standard Fare: ₦400")
    col4.metric("4. AI Dispatch Riders", "On Main Road", "12 mins avg")

# Build Map
m = folium.Map(
    location=[6.5825, 3.3535], zoom_start=14, tiles="OpenStreetMap"
)

# 1. Draw Main Corridor Route (Blue normally, Thick Red during Gridlock)
folium.PolyLine(
    std_coords,
    color="#E63946" if incident_active else "#1D3557",
    weight=8 if incident_active else 6,
    opacity=0.85,
    tooltip=folium.Tooltip(
        "🔴 GRIDLOCKED: Mobolaji Bank Anthony Way"
        if incident_active
        else "🔵 NORMAL FLOW: Main Highway",
        permanent=True,
    ),
).add_to(m)

# 2. Draw Distinct Green AI Detour Route when Incident is Active
if incident_active:
    folium.PolyLine(
        ai_coords,
        color="#2A9D8F",
        weight=8,
        opacity=0.95,
        dash_array="12, 8",
        tooltip=folium.Tooltip(
            "🟢 AI FAST DETOUR: Ikeja GRA (Isaac John / Sobo Arobiodu)",
            permanent=True,
        ),
    ).add_to(m)


# Helper for moving vehicle positions
def get_vehicle_pos(coords, progress_ratio):
    idx = min(int(len(coords) * progress_ratio), len(coords) - 1)
    return coords[idx]


step = st.session_state.step

# 3. Danfo Buses on Main Corridor
for i, offset in enumerate([0.25, 0.60]):
    speed = 0.04 if incident_active else 0.12
    pos = get_vehicle_pos(std_coords, (offset + step * speed) % 0.90)
    folium.Marker(
        pos,
        tooltip=folium.Tooltip(
            f"🚌 Danfo #{i+1} ({'Stuck in Red' if incident_active else 'Moving'})",
            permanent=True,
        ),
        icon=folium.Icon(color="orange", icon="bus", prefix="fa"),
    ).add_to(m)

# 4. Dispatch Riders (Jump onto Green AI Detour during Gridlock)
active_bike_path = ai_coords if incident_active else std_coords
for i, offset in enumerate([0.15, 0.50, 0.75]):
    pos = get_vehicle_pos(active_bike_path, (offset + step * 0.15) % 0.90)
    folium.Marker(
        pos,
        tooltip=folium.Tooltip(
            f"🏍️ Rider #{i+1} ({'AI Green Detour' if incident_active else 'Main Rd'})",
            permanent=True,
        ),
        icon=folium.Icon(
            color="green" if incident_active else "cadetblue",
            icon="motorcycle",
            prefix="fa",
        ),
    ).add_to(m)

# 5. Permanent Landmarks
landmarks = [
    (
        [6.5936, 3.3426],
        "📍 START: Ikeja Underbridge",
        "black",
        "play",
    ),
    (
        [6.5882, 3.3475],
        f"🚦 LASUTH Smart Light ({'75s' if incident_active else '30s'})",
        "purple",
        "info-sign",
    ),
    (
        [6.5714, 3.3665],
        f"🏁 END: Maryland ({'🚨 INCIDENT' if incident_active else 'Clear'})",
        "red" if incident_active else "green",
        "flag",
    ),
]

for coords, label, color, icon_name in landmarks:
    folium.Marker(
        coords,
        tooltip=folium.Tooltip(label, permanent=True),
        icon=folium.Icon(color=color, icon=icon_name, prefix="fa"),
    ).add_to(m)

st_folium(
    m, width=1200, height=580, key=f"lagos_map_{incident_active}_{step}"
)
