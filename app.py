import folium
from folium.plugins import AntPath
import networkx as nx
import osmnx as ox
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(page_title="Lagos AI Mobility Command", layout="wide")
st.title("🚦 Lagos AI Mobility Engine: Ikeja Underbridge → Maryland")

# Initialize simulation step in session state
if "step" not in st.session_state:
    st.session_state.step = 0

# Sidebar Controls
st.sidebar.header("Live Simulation Controls")
incident_active = st.sidebar.toggle(
    "🚨 Simulate Gridlock at Maryland Underpass", value=False
)

col_btn1, col_btn2 = st.sidebar.columns(2)
if col_btn1.button("▶️ Advance +2 Mins"):
    st.session_state.step = (st.session_state.step + 1) % 6
if col_btn2.button("🔄 Reset"):
    st.session_state.step = 0

st.sidebar.caption(
    f"Simulation Clock: **+{st.session_state.step * 2} mins** elapsed"
)


# Cache road network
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
        "Main Road Traffic", "Gridlocked", "+23 mins delay", delta_color="inverse"
    )
    col2.metric("AI Dispatch Bikes", "Rerouted (GRA)", "19 mins saved")
    col3.metric("Onigbongbo Danfo ETA", "14 mins", "Surge Fare: ₦700")
    col4.metric("LASUTH Smart Signal", "75s Green", "AI Extended (+45s)")
else:
    col1.metric("Main Road Traffic", "Smooth Flow", "15 mins avg")
    col2.metric("AI Dispatch Bikes", "On Main Corridor", "12 mins avg")
    col3.metric("Onigbongbo Danfo ETA", "4 mins", "Standard: ₦400")
    col4.metric("LASUTH Smart Signal", "30s Green", "Balanced")

# Build Map
m = folium.Map(
    location=[6.5835, 3.3545], zoom_start=14, tiles="CartoDB positron"
)

# 1. Animated Flow Lines (AntPath shows live movement direction & speed)
AntPath(
    std_coords,
    color="red" if incident_active else "blue",
    weight=6,
    delay=1800 if incident_active else 600,  # Slower animation when gridlocked!
    tooltip="Main Corridor (Danfo/BRT + General Traffic)",
).add_to(m)

if incident_active:
    AntPath(
        ai_coords,
        color="green",
        weight=6,
        delay=400,  # Fast flow on AI inner-street detour
        tooltip="AI Detour Route (Active Dispatch Riders)",
    ).add_to(m)


# 2. Helper to place moving vehicles along a coordinate path based on step
def get_vehicle_pos(coords, progress_ratio):
    idx = min(int(len(coords) * progress_ratio), len(coords) - 1)
    return coords[idx]


step = st.session_state.step

# Simulate 3 Danfo Buses stuck/moving on Main Road
bus_offsets = [0.15, 0.45, 0.75]
for i, offset in enumerate(bus_offsets):
    # Buses move slowly if incident is active
    speed = 0.03 if incident_active else 0.08
    pos = get_vehicle_pos(std_coords, (offset + step * speed) % 0.95)
    folium.Marker(
        pos,
        popup=f"🚌 Danfo #{i+1} | {'Delayed in Gridlock' if incident_active else 'On Schedule'}",
        icon=folium.Icon(color="orange", icon="bus", prefix="fa"),
    ).add_to(m)

# Simulate 4 Dispatch Bikes (automatically switch to AI green route when incident is active!)
active_bike_path = ai_coords if incident_active else std_coords
bike_offsets = [0.10, 0.35, 0.60, 0.80]
for i, offset in enumerate(bike_offsets):
    pos = get_vehicle_pos(active_bike_path, (offset + step * 0.12) % 0.95)
    folium.Marker(
        pos,
        popup=f"🏍️ Dispatch Rider #{i+1} | {'AI Rerouted via GRA' if incident_active else 'Standard Route'}",
        icon=folium.Icon(
            color="green" if incident_active else "cadetblue",
            icon="motorcycle",
            prefix="fa",
        ),
    ).add_to(m)

# 3. Fixed Landmarks & Smart Junctions
folium.Marker(
    [6.5936, 3.3426],
    popup="Ikeja Underbridge Hub",
    icon=folium.Icon(color="black", icon="play"),
).add_to(m)
folium.Marker(
    [6.5714, 3.3665],
    popup="Maryland Underpass",
    icon=folium.Icon(
        color="red" if incident_active else "green", icon="flag"
    ),
).add_to(m)
folium.Marker(
    [6.5882, 3.3475],
    popup="🚦 LASUTH/GRA Smart Signal (AI Controlled)",
    icon=folium.Icon(color="purple", icon="info-sign"),
).add_to(m)

st_folium(m, width=1200, height=550)
