
import math

def hitung_jarak_meter(lat1, lng1, lat2, lng2):
    selisih_lat = math.radians(lat2 - lat1)
    selisih_lng = math.radians(lng2 - lng1)
    a = (math.sin(selisih_lat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(selisih_lng / 2) ** 2)
    return 6371000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))   

def buat_graph(daftar_lokasi, daftar_jalan):
    graph = {}
    lokasi_per_id = {}
    for lokasi in daftar_lokasi:
        graph[lokasi["id"]] = []              
        lokasi_per_id[lokasi["id"]] = lokasi

    for id_a, id_b in daftar_jalan:
        a = lokasi_per_id[id_a]
        b = lokasi_per_id[id_b]
        jarak = hitung_jarak_meter(a["lat"], a["lng"], b["lat"], b["lng"])
        graph[id_a].append({"ke": id_b, "jarak": jarak})
        graph[id_b].append({"ke": id_a, "jarak": jarak})  
    return graph



def bfs(graph, asal):
    urutan = []
    antrian = [asal]

    while len(antrian) > 0:
        node = antrian.pop(0)                         
        urutan.append(node)

        for tetangga in graph[node]:
            sudah_dilihat = tetangga["ke"] in urutan or tetangga["ke"] in antrian
            if not sudah_dilihat:
                antrian.append(tetangga["ke"])  
    return urutan     


def dfs(graph, asal, urutan=None):
    if urutan is None:
        urutan = []
        
    urutan.append(asal)
    for tetangga in graph[asal]:
        if tetangga["ke"] not in urutan:
            dfs(graph, tetangga["ke"], urutan)        
    return urutan

def dijkstra(graph, asal, tujuan):
    jarak = {}            
    sebelumnya = {}        
    selesai = []

    for node in graph:
        jarak[node] = math.inf
    jarak[asal] = 0

    while True:
        # Cari node belum selesai yang jaraknya paling kecil
        sekarang = None
        for node in graph:
            if node not in selesai and jarak[node] < math.inf:
                if sekarang is None or jarak[node] < jarak[sekarang]:
                    sekarang = node

        if sekarang is None or sekarang == tujuan:     
            break
        selesai.append(sekarang)

        # Cek: apakah lewat node ini ke tetangga lebih pendek dari yang tercatat?
        for tetangga in graph[sekarang]:
            jarak_baru = jarak[sekarang] + tetangga["jarak"]
            if jarak_baru < jarak[tetangga["ke"]]:
                jarak[tetangga["ke"]] = jarak_baru
                sebelumnya[tetangga["ke"]] = sekarang

    if jarak[tujuan] == math.inf:
        return {"jarak": math.inf, "jalur": []}

    # Susun jalur dari tujuan mundur ke asal memakai catatan "sebelumnya".
    jalur = []
    node = tujuan
    while node is not None:
        jalur.insert(0, node)
        node = sebelumnya.get(node)                   
    return {"jarak": jarak[tujuan], "jalur": jalur}


# jika urutan kunjungan sudah ditentukan, hitung jalur tiap ruas dengan Dijkstra.
def susun_hasil(graph, titik_awal, urutan_tujuan):
    urutan = [titik_awal] + urutan_tujuan
    ruas = []
    total = 0
    for i in range(len(urutan) - 1):
        hasil = dijkstra(graph, urutan[i], urutan[i + 1])
        ruas.append({"dari": urutan[i], "ke": urutan[i + 1],
                     "jarak": hasil["jarak"], "jalur": hasil["jalur"]})
        total += hasil["jarak"]
    return {"urutan": urutan, "ruas": ruas, "total": total}


# 7. RUTE SESUAI URUTAN: urutan kunjungan = urutan input.
def rute_sesuai_urutan(graph, titik_awal, daftar_tujuan):
    return susun_hasil(graph, titik_awal, daftar_tujuan)


# 8. RUTE GREEDY (nearest neighbor): urutan input diabaikan.
# Dari posisi sekarang selalu pilih tujuan yang PALING DEKAT LEWAT JALAN (jarak Dijkstra,
# bukan garis lurus). Cepat, tetapi belum tentu total terpendek.
def rute_greedy(graph, titik_awal, daftar_tujuan):
    sisa = list(daftar_tujuan)          # salin supaya daftar asli tidak berubah
    urutan_tujuan = []
    posisi = titik_awal

    while len(sisa) > 0:
        terdekat = sisa[0]
        jarak_terdekat = math.inf
        for tujuan in sisa:
            jarak = dijkstra(graph, posisi, tujuan)["jarak"]
            if jarak < jarak_terdekat:
                terdekat = tujuan
                jarak_terdekat = jarak
        urutan_tujuan.append(terdekat)
        sisa.remove(terdekat)
        posisi = terdekat               # pencarian berikutnya mulai dari sini

    return susun_hasil(graph, titik_awal, urutan_tujuan)
