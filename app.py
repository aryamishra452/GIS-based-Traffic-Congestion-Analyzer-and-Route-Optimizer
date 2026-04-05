import streamlit as st
import osmnx as ox
import networkx as nx
import folium
from streamlit_folium import st_folium
import pickle
import os
import sklearn

st.set_page_config(page_title="Kanpur Traffic System", layout="wide")

# --------------------------------------------------
# PAGE SIDEBAR
# --------------------------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select Page",
    ["Traffic Congestion Heatmap","Route Optimizer"]
)

# --------------------------------------------------
# LOAD GRAPH (FAST VERSION)
# --------------------------------------------------

@st.cache_resource
def load_graph():

    if os.path.exists("kanpur_graph.pkl"):

        with open("kanpur_graph.pkl","rb") as f:
            G = pickle.load(f)

    else:

        st.write("Downloading Kanpur road network (first run only)...")

        # smaller area for faster performance
        center = (26.4499,80.3319)

        G = ox.graph_from_point(center, dist=6000, network_type="drive")

        with open("kanpur_graph.pkl","wb") as f:
            pickle.dump(G,f)

    return G

G = load_graph()

# --------------------------------------------------
# TRAFFIC SIMULATION
# --------------------------------------------------

for u,v,key,data in G.edges(keys=True,data=True):

    highway = data.get("highway","residential")

    if isinstance(highway,list):
        highway = highway[0]

    if highway == "motorway":
        factor = 1.2
    elif highway == "primary":
        factor = 1.5
    elif highway == "secondary":
        factor = 2
    else:
        factor = 3

    data["traffic_weight"] = data["length"] * factor

# --------------------------------------------------
# PREDEFINED LOCATIONS (USER FRIENDLY)
# --------------------------------------------------

locations = {
"Kanpur Central Railway Station": (26.4499,80.3319),
"IIT Kanpur": (26.5123,80.2329),
"Govind Nagar": (26.4490,80.3050),
"Kalyanpur": (26.5000,80.2600),
"Rawatpur": (26.4800,80.2800),
"Z Square Mall": (26.4670,80.3520),
"Green Park Stadium": (26.4880,80.3500)
}



# --------------------------------------------------
# PAGE 1 : TRAFFIC HEATMAP
# --------------------------------------------------

# if page == "Traffic Congestion Heatmap":

#     st.title("Kanpur Traffic Congestion Heatmap")

#     st.write("Red areas indicate higher congestion probability.")

#     centrality = nx.betweenness_centrality(G,k=100)

#     heat_data = []

#     for node,value in centrality.items():

#         lat = G.nodes[node]['y']
#         lon = G.nodes[node]['x']

#         heat_data.append([lat,lon,value])

#     m = folium.Map(location=[26.4499,80.3319], zoom_start=13)

#     from folium.plugins import HeatMap

#     HeatMap(heat_data).add_to(m)

#     st_folium(m,width=1000,height=600)

@st.cache_data
def generate_heatmap_data(_G):

    centrality = nx.betweenness_centrality(G, k=100)

    heat_data = []

    for node,value in centrality.items():

        lat = G.nodes[node]['y']
        lon = G.nodes[node]['x']

        heat_data.append([lat,lon,value])

    return heat_data

heat_data = generate_heatmap_data(G)

if page == "Traffic Congestion Heatmap":

    st.title("Kanpur Traffic Congestion Heatmap")

    st.write("Red areas indicate higher congestion probability.")

    if "heatmap_data" not in st.session_state:

        st.session_state.heatmap_data = generate_heatmap_data(G)

    heat_data = st.session_state.heatmap_data

    m = folium.Map(location=[26.4499,80.3319], zoom_start=13)

    from folium.plugins import HeatMap

    HeatMap(heat_data, radius=15, blur=10).add_to(m)

    st_folium(m,width=1000,height=600)

# --------------------------------------------------
# PAGE 2 : ROUTE OPTIMIZER
# --------------------------------------------------

elif page == "Route Optimizer":

    st.title("Kanpur Route Optimizer")
    st.write("Select start and destination to find the best route.")

    start = st.selectbox("Start Location", list(locations.keys()))
    end = st.selectbox("Destination", list(locations.keys()))

    if "route_coords" not in st.session_state:
        st.session_state.route_coords = None
        st.session_state.start_coord = None
        st.session_state.end_coord = None

    if st.button("Find Best Route"):

        start_coord = locations[start]
        end_coord = locations[end]

        orig_node = ox.distance.nearest_nodes(G, start_coord[1], start_coord[0])
        dest_node = ox.distance.nearest_nodes(G, end_coord[1], end_coord[0])

        route = nx.shortest_path(G, orig_node, dest_node, weight="traffic_weight")

        route_coords = [(G.nodes[node]['y'], G.nodes[node]['x']) for node in route]

        st.session_state.route_coords = route_coords
        st.session_state.start_coord = start_coord
        st.session_state.end_coord = end_coord

    if st.session_state.route_coords is not None:

        m = folium.Map(location=st.session_state.start_coord, zoom_start=13)

        folium.PolyLine(
            st.session_state.route_coords,
            color="blue",
            weight=6
        ).add_to(m)

        folium.Marker(
            st.session_state.start_coord,
            popup="Start",
            icon=folium.Icon(color="green")
        ).add_to(m)

        folium.Marker(
            st.session_state.end_coord,
            popup="Destination",
            icon=folium.Icon(color="red")
        ).add_to(m)

        st_folium(m, width=1000, height=600)