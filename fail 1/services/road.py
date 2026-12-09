
import osmnx as ox


def get_road_network(latitude, longitude, distance=300):

    print("Mengambil jaringan jalan...")

    graph = ox.graph_from_point(
        (latitude, longitude),
        dist=distance,
        network_type="drive",
        simplify=True
    )

    print("Jaringan jalan berhasil diambil!")

    return graph
