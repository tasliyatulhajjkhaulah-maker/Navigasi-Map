# SEMUA ALGORITMA ada di file ini. Tidak ada kode tampilan di sini.
import math


# 1. HAVERSINE: jarak dua koordinat di permukaan bumi (meter).
# Dipakai karena bumi bulat, jadi Pythagoras biasa kurang akurat.
def hitung_jarak_meter(lat1, lng1, lat2, lng2):
    selisih_lat = math.radians(lat2 - lat1)
    selisih_lng = math.radians(lng2 - lng1)
    a = (math.sin(selisih_lat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(selisih_lng / 2) ** 2)
    return 6371000 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))   # 6371000 = radius bumi (m)


# 2. ADJACENCY LIST: tiap lokasi menyimpan daftar tetangganya.
# Contoh: { "perpus": [{"ke": "rektorat", "jarak": 250}, ...] }
def buat_graph(daftar_lokasi, daftar_jalan):
    graph = {}
    lokasi_per_id = {}
    for lokasi in daftar_lokasi:
        graph[lokasi["id"]] = []              # awalnya belum punya tetangga
        lokasi_per_id[lokasi["id"]] = lokasi

    for id_a, id_b in daftar_jalan:
        a = lokasi_per_id[id_a]
        b = lokasi_per_id[id_b]
        jarak = hitung_jarak_meter(a["lat"], a["lng"], b["lat"], b["lng"])
        graph[id_a].append({"ke": id_b, "jarak": jarak})
        graph[id_b].append({"ke": id_a, "jarak": jarak})   # jalan dua arah
    return graph


# 3. BFS memakai QUEUE: yang masuk lebih dulu, keluar lebih dulu.
# Akibatnya penelusuran melebar per lapisan (tetangga dekat dulu).
def bfs(graph, asal):
    urutan = []
    antrian = [asal]
    while len(antrian) > 0:
        node = antrian.pop(0)                          # ambil dari depan antrian
        urutan.append(node)
        for tetangga in graph[node]:
            sudah_dilihat = tetangga["ke"] in urutan or tetangga["ke"] in antrian
            if not sudah_dilihat:
                antrian.append(tetangga["ke"])         # masuk di belakang antrian
    return urutan


# 4. DFS memakai REKURSI: masuk sedalam mungkin dulu, baru mundur.
# "urutan" ikut dikirim ke pemanggilan berikutnya, jadi semua pemanggilan memakai daftar yang sama.
def dfs(graph, asal, urutan=None):
    if urutan is None:
        urutan = []
    urutan.append(asal)
    for tetangga in graph[asal]:
        if tetangga["ke"] not in urutan:
            dfs(graph, tetangga["ke"], urutan)         # masuk lebih dalam
    return urutan


# 5. Cek semua tujuan bisa dicapai dari titik awal (memakai BFS).
def semua_terhubung(graph, titik_awal, daftar_tujuan):
    terjangkau = bfs(graph, titik_awal)
    for tujuan in daftar_tujuan:
        if tujuan not in terjangkau:
            return False
    return True


# 6. DIJKSTRA: mencari jalur terpendek lewat jalan.
# Ide: terus proses node dengan jarak terkecil yang belum selesai, lalu perbarui jarak tetangganya.
def dijkstra(graph, asal, tujuan):
    jarak = {}              # jarak terbaik sementara dari asal ke tiap node
    sebelumnya = {}         # catatan: untuk sampai ke node ini, lewat node mana
    selesai = []
    for node in graph:
        jarak[node] = math.inf                         # awalnya dianggap tak terjangkau
    jarak[asal] = 0

    while True:
        # Cari node belum selesai yang jaraknya paling kecil
        sekarang = None
        for node in graph:
            if node not in selesai and jarak[node] < math.inf:
                if sekarang is None or jarak[node] < jarak[sekarang]:
                    sekarang = node

        if sekarang is None or sekarang == tujuan:     # sudah habis, atau tujuan sudah pasti terpendek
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
    # insert(0, ...) memasukkan di depan, jadi hasilnya sudah urut dari asal.
    jalur = []
    node = tujuan
    while node is not None:
        jalur.insert(0, node)
        node = sebelumnya.get(node)                    # asal tidak punya catatan -> None -> berhenti
    return {"jarak": jarak[tujuan], "jalur": jalur}


# Fungsi bantu: jika urutan kunjungan sudah ditentukan, hitung jalur tiap ruas dengan Dijkstra.
# Dipakai oleh kedua mode supaya tidak menulis kode yang sama dua kali.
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
