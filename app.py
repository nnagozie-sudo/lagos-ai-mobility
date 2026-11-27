import folium
from folium.plugins import AntPath
import networkx as nx
import osmnx as ox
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
* **🔵 Blue Line:** Normal traffic flow on Mobolaji Bank Anthony Way.
* **🔴 Red Slow Line:** Heavy gridlock triggered by an incident.
* **🟢 Green Fast Line:** AI-calculated inner-street detour through Ikeja GRA.
* **🚌 Orange Icons:** Danfo buses (feed live speed data & update commuter ETAs).
* **🏍️ Green/Blue Icons:** Dispatch riders automatically rerouted away from gridlock.
""")


@st.cache_resource
def load_lagos_network():
    center = (6.5850, 3.3560)
    G = ox.graph_from_point(center, dist=3000, network_type="drive")
    orig = ox.distance.nearest_nodes(G, X=3.3426, Y=6.5936)  # Ikeja Underbridge
    dest = ox.distance.nearest_nodes(G, X=3.3665, Y=6.5714)  # Maryland Junction
    return G, orig, dest


G, orig, dest = load_lagos_network()

# Compute Routes
standard_route = nx.shortest_path(G, orig, dest, weight="length")

G_ai = G.copy()
for u, v, k, data in G_ai.edges(keys=True, data=True):
    road_name = str(data.get("name", ""))
    if incident_active and "Mobolaji Bank Anthony" in road_name:
        data["travel_time"] = data["length"] * 6.0
    else:
        data["travel_time"] = data["length"] * 1.0

ai_route = nx.shortest_path(G_ai, orig, dest, weight="travel_time")


def route_coords(route):
    return [(G.nodes[n]["y"], G.nodes[n]["x"]) for n in route]


std_coords = route_coords(standard_route)
ai_coords = route_coords(ai_route)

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

# Build Map with OpenStreetMap
m = folium.Map(
    location=[6.5835, 3.3545], zoom_start=14, tiles="OpenStreetMap"
)

# 1. Animated Moving Strips (AntPath)
AntPath(
    std_coords,
    color="red" if incident_active else "blue",
    weight=7,
    delay=1800 if incident_active else 600,
    tooltip="Mobolaji Bank Anthony Way (Main Corridor)",
).add_to(m)

if incident_active:
    AntPath(
        ai_coords,
        color="green",
        weight=7,
        delay=400,
        tooltip="AI Detour via Ikeja GRA Inner Streets",
    ).add_to(m)


# 2. Moving Vehicles with Always-Visible Labels
def get_vehicle_pos(coords, progress_ratio):
    idx = min(int(len(coords) * progress_ratio), len(coords) - 1)
    return coords[idx]


step = st.session_state.step

# Danfo Buses on Main Corridor
for i, offset in enumerate([0.20, 0.55]):
    speed = 0.03 if incident_active else 0.08
    pos = get_vehicle_pos(std_coords, (offset + step * speed) % 0.90)
    folium.Marker(
        pos,
        tooltip=folium.Tooltip(
            f"🚌 Danfo #{i+1} ({'Stuck' if incident_active else 'Moving'})",
            permanent=True,
        ),
        icon=folium.Icon(color="orange", icon="bus", prefix="fa"),
    ).add_to(m)

# Dispatch Riders (Switch to Green AI Detour during Gridlock)
active_bike_path = ai_coords if incident_active else std_coords
for i, offset in enumerate([0.15, 0.50, 0.80]):
    pos = get_vehicle_pos(active_bike_path, (offset + step * 0.12) % 0.90)
    folium.Marker(
        pos,
        tooltip=folium.Tooltip(
            f"🏍️ Rider #{i+1} ({'AI Detour' if incident_active else 'Main Rd'})",
            permanent=True,
        ),
        icon=folium.Icon(
            color="green" if incident_active else "cadetblue",
            icon="motorcycle",
            prefix="fa",
        ),
    ).add_to(m)

# 3. Permanent Landmark Labels (So the audience immediately knows where everything is)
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
        [6.5795, 3.3578],
        f"🚏 Onigbongbo Stop (Danfo: {'14m' if incident_active else '4m'})",
        "orange",
        "bus",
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

st_folium(m, width=1200, height=580)
