import os
import math
import requests
import pandas as pd
import folium
import openrouteservice
from openrouteservice import convert
from sklearn.cluster import KMeans
from random import uniform, choice

# Constants
ORS_API_KEY = '5b3ce3597851110001cf624893643bae2b334efd89f4398bede6bfd5'  # Replace with your actual ORS key
MAP_FOLDER = os.path.join("static", "maps")
os.makedirs(MAP_FOLDER, exist_ok=True)

def geocode_location(place):
    """Convert location name to (lat, lon) using Nominatim API."""
    try:
        res = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={'q': f"{place}, Uttarakhand, India", 'format': 'json'},
            headers={'User-Agent': 'SafePathApp'}
        )
        data = res.json()
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
    except Exception as e:
        print(f"Geocoding error for {place}: {e}")
    return None

def fetch_dummy_crime_data(center, radius=0.05, count=50):
    """Generate random dummy crime data around a center point."""
    lat0, lon0 = center
    return pd.DataFrame([{
        'lat': lat0 + uniform(-radius, radius),
        'lon': lon0 + uniform(-radius, radius),
        'category': choice(['theft', 'assault', 'burglary'])
    } for _ in range(count)])

def detect_hotspots(df, n_clusters=4):
    """Use KMeans clustering to detect hotspots from crime data."""
    coords = df[['lat', 'lon']]
    kmeans = KMeans(n_clusters=n_clusters, random_state=0, n_init='auto')
    df['cluster'] = kmeans.fit_predict(coords)
    return df, kmeans.cluster_centers_

def get_safe_route(client, source, dest):
    """Get route between source and destination using ORS."""
    try:
        coords = [(source[1], source[0]), (dest[1], dest[0])]
        route = client.directions(
            coordinates=coords,
            profile='driving-car',
            format='geojson',
            optimize_waypoints=True
        )
        geometry = route['features'][0]['geometry']['coordinates']
        summary = route['features'][0]['properties']['summary']
        distance_km = summary['distance'] / 1000
        duration_min = summary['duration'] / 60
        route_coords = [(lat, lon) for lon, lat in geometry]
        return route_coords, distance_km, duration_min
    except Exception as e:
        print("Route generation failed:", e)
        return None, None, None

def run_safe_path(src_name, dest_name):
    """Main callable function to generate safe path map between two places."""
    print(f"Generating route from '{src_name}' to '{dest_name}'...")
    
    src = geocode_location(src_name)
    dest = geocode_location(dest_name)

    if not src or not dest:
        print("❌ Geocoding failed.")
        return None

    center_point = ((src[0] + dest[0]) / 2, (src[1] + dest[1]) / 2)
    crime_df = fetch_dummy_crime_data(center_point)
    crime_df, hotspots = detect_hotspots(crime_df)

    client = openrouteservice.Client(key=ORS_API_KEY)
    route_coords, dist_km, dur_min = get_safe_route(client, src, dest)

    if route_coords:
        m = folium.Map(location=center_point, zoom_start=11)

        # Add crime points
        for _, row in crime_df.iterrows():
            folium.CircleMarker(
                location=[row['lat'], row['lon']],
                radius=3,
                color='red',
                fill=True,
                fill_opacity=0.4
            ).add_to(m)

        # Add hotspots
        for center in hotspots:
            folium.Marker(
                location=[center[0], center[1]],
                icon=folium.Icon(color='black', icon='warning-sign'),
                popup='Hotspot'
            ).add_to(m)

        # Add route
        folium.PolyLine(route_coords, color='blue', weight=5, popup=f"{dist_km:.1f} km / {dur_min:.1f} min").add_to(m)
        folium.Marker(route_coords[0], icon=folium.Icon(color='green'), popup="Source").add_to(m)
        folium.Marker(route_coords[-1], icon=folium.Icon(color='darkred'), popup="Destination").add_to(m)

        # Save map file in static/maps
        map_filename = f"{src_name}_to_{dest_name}.html".replace(" ", "_")
        map_path = os.path.join("static", "maps", map_filename)
        m.save(map_path)
        print(f"✅ Map saved: {map_path}")

        return map_filename

    print("⚠️ No safe route found.")
    return None
