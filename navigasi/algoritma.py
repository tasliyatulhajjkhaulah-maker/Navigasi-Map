# SEMUA ALGORITMA ada di file ini. Tidak ada kode tampilan di sini.
import math


# 1. HAVERSINE: jarak dua koordinat di permukaan bumi (meter).
# Bumi bulat, jadi rumus Pythagoras biasa kurang akurat.
def hitung_jarak_meter(lat1, lng1, lat2, lng2):
    radius_bumi = 6371000  # meter
    selisih_lat = math.radians(lat2 - lat1)
    selisih_lng = math.radians(lng2 - lng1)

    a = (math.sin(selisih_lat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(selisih_lng / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_bumi * c


# 2. ADJACENCY LIST: { "perpus": [{"ke": "rektorat", "jarak": 250}, ...] }
# Dipilih daripada matriks karena jalan kampus jarang-jarang (hemat memori,
# dan mudah mencari tetangga sebuah node).
def buat_graph(daftar_lokasi, daftar_jalan):
    graph = {}
    lokasi_per_id = {}

    for lokasi in daftar_lokasi:
        graph[lokasi["id"]] = []          # awalnya tanpa tetangga
        lokasi_per_id[lokasi["id"]] = lokasi

    for id_a, id_b in daftar_jalan:
        a = lokasi_per_id[id_a]
        b = lokasi_per_id[id_b]
        jarak = hitung_jarak_meter(a["lat"], a["lng"], b["lat"], b["lng"])
        graph[id_a].append({"ke": id_b, "jarak": jarak})
        graph[id_b].append({"ke": id_a, "jarak": jarak})   # dua arah

    return graph


# 3. BFS memakai QUEUE (list + pop(0)). FIFO: masuk pertama, keluar pertama,
# sehingga penelusuran berjalan per lapisan (tetangga dekat dulu).
def bfs(graph, asal):
    antrian = [asal]
    sudah_dikunjungi = {asal}   # ditandai saat MASUK antrian agar tidak masuk dua kali
    urutan = []

    while len(antrian) > 0:
        node_sekarang = antrian.pop(0)      # ambil dari depan
        urutan.append(node_sekarang)

        for tetangga in graph[node_sekarang]:
            if tetangga["ke"] not in sudah_dikunjungi:
                sudah_dikunjungi.add(tetangga["ke"])
                antrian.append(tetangga["ke"])   # masuk di belakang

    return urutan


# 4. DFS memakai REKURSI: masuk sedalam mungkin dulu, baru mundur (backtrack).
def dfs(graph, asal):
    sudah_dikunjungi = set()
    urutan = []

    def kunjungi(node):
        sudah_dikunjungi.add(node)
        urutan.append(node)
        for tetangga in graph[node]:
            if tetangga["ke"] not in sudah_dikunjungi:
                kunjungi(tetangga["ke"])    # masuk lebih dalam

    kunjungi(asal)
    return urutan


# 5. Cek semua tujuan bisa dicapai dari titik awal (memakai BFS).
def semua_terhubung(graph, titik_awal, daftar_tujuan):
    terjangkau = bfs(graph, titik_awal)
    for tujuan in daftar_tujuan:
        if tujuan not in terjangkau:
            return False
    return True


# 6. DIJKSTRA sederhana tanpa heap: selalu proses node belum selesai yang
# jaraknya dari asal paling kecil (dicari dengan loop biasa; cukup untuk graph kecil).
def dijkstra(graph, asal, tujuan):
    jarak_terpendek = {id_node: math.inf for id_node in graph}
    node_sebelumnya = {}       # catatan: untuk sampai ke node ini, lewat mana
    sudah_selesai = set()
    jarak_terpendek[asal] = 0

    while True:
        # cari node belum selesai dengan jarak paling kecil
        node_terdekat = None
        jarak_minimum = math.inf
        for id_node in graph:
            if id_node not in sudah_selesai and jarak_terpendek[id_node] < jarak_minimum:
                jarak_minimum = jarak_terpendek[id_node]
                node_terdekat = id_node

        if node_terdekat is None:       # tidak ada lagi yang terjangkau
            break
        if node_terdekat == tujuan:     # jarak tujuan sudah pasti terpendek
            break

        sudah_selesai.add(node_terdekat)

        # relaksasi: apakah lewat node ini ke tetangga lebih pendek?
        for tetangga in graph[node_terdekat]:
            jarak_baru = jarak_minimum + tetangga["jarak"]
            if jarak_baru < jarak_terpendek[tetangga["ke"]]:
                jarak_terpendek[tetangga["ke"]] = jarak_baru
                node_sebelumnya[tetangga["ke"]] = node_terdekat

    if jarak_terpendek[tujuan] == math.inf:
        return {"jarak": math.inf, "jalur": []}

    # susun jalur MUNDUR dari tujuan memakai catatan node_sebelumnya,
    # lalu dibalik supaya urut dari asal ke tujuan
    jalur = []
    sekarang = tujuan
    while sekarang is not None:
        jalur.append(sekarang)
        sekarang = node_sebelumnya.get(sekarang)   # asal tidak punya catatan -> None
    jalur.reverse()

    return {"jarak": jarak_terpendek[tujuan], "jalur": jalur}


# 7. RUTE SESUAI URUTAN: tujuan dikunjungi persis sesuai urutan input.
def rute_sesuai_urutan(graph, titik_awal, daftar_tujuan):
    urutan = [titik_awal]
    ruas = []
    total = 0
    posisi_sekarang = titik_awal

    for tujuan in daftar_tujuan:
        hasil = dijkstra(graph, posisi_sekarang, tujuan)
        ruas.append({"dari": posisi_sekarang, "ke": tujuan,
                     "jarak": hasil["jarak"], "jalur": hasil["jalur"]})
        urutan.append(tujuan)
        total += hasil["jarak"]
        posisi_sekarang = tujuan     # ruas berikutnya mulai dari sini

    return {"urutan": urutan, "ruas": ruas, "total": total}


# 8. RUTE GREEDY (nearest neighbor): urutan input diabaikan. Selalu ke tujuan
# belum dikunjungi yang PALING DEKAT LEWAT JALAN (Dijkstra), bukan garis lurus,
# karena garis lurus bisa menipu. Cepat, tetapi belum tentu total terpendek.
def rute_greedy(graph, titik_awal, daftar_tujuan):
    belum_dikunjungi = list(daftar_tujuan)   # salin agar list asli tidak berubah
    urutan = [titik_awal]
    ruas = []
    total = 0
    posisi_sekarang = titik_awal

    while len(belum_dikunjungi) > 0:
        tujuan_terdekat = None
        hasil_terdekat = None
        for tujuan in belum_dikunjungi:
            hasil = dijkstra(graph, posisi_sekarang, tujuan)
            if hasil_terdekat is None or hasil["jarak"] < hasil_terdekat["jarak"]:
                hasil_terdekat = hasil
                tujuan_terdekat = tujuan

        ruas.append({"dari": posisi_sekarang, "ke": tujuan_terdekat,
                     "jarak": hasil_terdekat["jarak"], "jalur": hasil_terdekat["jalur"]})
        urutan.append(tujuan_terdekat)
        total += hasil_terdekat["jarak"]
        belum_dikunjungi.remove(tujuan_terdekat)
        posisi_sekarang = tujuan_terdekat

    return {"urutan": urutan, "ruas": ruas, "total": total}
