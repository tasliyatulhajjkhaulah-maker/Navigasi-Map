
import osmnx as ox
import time

# Pengaturan OSMnx
ox.settings.requests_timeout = 180
ox.settings.overpass_rate_limit = True
ox.settings.use_cache = True

latitude = -7.282
longitude = 112.795

print("Memulai pengujian...")
print("Mengambil jaringan jalan radius 300 meter...")

start = time.time()

try:
    graph = ox.graph_from_point(
        (latitude, longitude),
        dist=300,
        network_type="drive",
        simplify=True
    )

    print("\nBERHASIL!")
    print("Jumlah Node:", len(graph.nodes))
    print("Jumlah Edge:", len(graph.edges))
    print("Waktu:", round(time.time() - start, 2), "detik")

except Exception as error:
    print("\nTERJADI ERROR:")
    print(type(error).__name__)
    print(error)

