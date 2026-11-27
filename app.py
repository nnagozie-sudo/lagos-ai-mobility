import folium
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
* **🔵 Solid Blue Line:** Normal traffic flow on Mobolaji Bank Anthony Way.
* **🔴 Thick Red Line:** Gridlocked main corridor when incident toggle is ON.
* **🟢 Dashed Green Line:** AI-calculated detour route through Ikeja GRA inner streets.
* **🚌 Orange Icons:** Danfo buses stuck on the main corridor.
* **🏍️ Green Icons:** Dispatch riders rerouted onto the fast green path.
""")


@st.cache_resource
def load_lagos_network():
    center = (6.5850, 3.3560)
    G = ox.graph_from_point(center, dist=3500, network_type="drive")
    orig = ox.distance.nearest_nodes(G, X=3.3426, Y=6.5936)  # Ikeja Underbridge
    dest = ox.distance.nearest_nodes(G, X=3.3665, Y=6.5714)  # Maryland Junction
    return G, orig, dest


G, orig, dest = load_lagos_network()

# 1. Standard Route (Shortest Main Road)
standard_route = nx.shortest_path(G, orig, dest, weight="length")

# 2. Force AI Detour by penalizing the exact road segments used by standard_route
G_ai = G.copy()
standard_edges = set(zip(standard_route[:-1], standard_route[1:]))

for u, v, k, data in G_ai.edges(keys=True, data=True):
    # Keep first 2 and last 2 segments open so rider can enter/exit origin & destination
    if (u, v) in list(standard_edges)[2:-2]:
        data["travel_time"] = data["length"] * 12.0  # Heavy gridlock penalty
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
    col3.metric("3. Onigbongbo Danfo ETA", "4 mins", "Standard: ₦400")
    col4.metric("4. AI Dispatch Riders", "On Main Road", "12 mins avg")

# Build Map
m = folium.Map(
    location=[6.5835, 3.3545], zoom_start=14, tiles="OpenStreetMap"
)

# Draw Main Corridor Route (Blue normally, Thick Red during Gridlock)
folium.PolyLine(
    std_coords,
    color="#E63946" if incident_active else "#1D3557",
    weight=8 if incident_active else 6,
    opacity=0.85,
    tooltip=folium.Tooltip(
        "🔴 GRIDLOCKED: Main Road (Mobolaji Bank Anthony)"
        if incident_active
        else "🔵 NORMAL FLOW: Main Road",
        permanent=True,
    ),
).add_to(m)

# Draw Distinct Green AI Detour Route when Incident is Active
if incident_active:
    folium.PolyLine(
        ai_coords,
        color="#2A9D8F",
        weight=8,
        opacity=0.95,
        dash_array="12, 8",
        tooltip=folium.Tooltip(
            "🟢 AI FAST DETOUR: Ikeja GRA Inner Roads", permanent=True
        ),
    ).add_to(m)


# Helper for moving vehicle positions
def get_vehicle_pos(coords, progress_ratio):
    idx = min(int(len(coords) * progress_ratio), len(coords) - 1)
    return coords[idx]


step = st.session_state.step

# Danfo Buses on Main Corridor
for i, offset in enumerate([0.25, 0.60]):
    speed = 0.03 if incident_active else 0.08
    pos = get_vehicle_pos(std_coords, (offset + step * speed) % 0.90)
    folium.Marker(
        pos,
        tooltip=folium.Tooltip(
            f"🚌 Danfo #{i+1} ({'Stuck in Red' if incident_active else 'Moving'})",
            permanent=True,
        ),
        icon=folium.Icon(color="orange", icon="bus", prefix="fa"),
    ).add_to(m)

# Dispatch Riders (Jump onto Green AI Detour during Gridlock)
active_bike_path = ai_coords if incident_active else std_coords
for i, offset in enumerate([0.15, 0.45, 0.75]):
    pos = get_vehicle_pos(active_bike_path, (offset + step * 0.12) % 0.90)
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

# Permanent Landmarks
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

# Dynamic key forces Streamlit to re-render the map cleanly on every toggle/click
st_folium(
    m, width=1200, height=580, key=f"lagos_map_{incident_active}_{step}"
)
