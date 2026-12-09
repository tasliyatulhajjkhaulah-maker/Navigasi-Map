# APP.PY: tampilan (Tkinter) dan interaksi. Algoritma dipanggil dari algoritma.py.
# Tkinter sudah bawaan Python, jadi tidak perlu install apa pun.
import tkinter as tk
from data import daftar_lokasi, daftar_jalan
from algoritma import (buat_graph, bfs, dfs, semua_terhubung,
                       rute_sesuai_urutan, rute_greedy)

graph = buat_graph(daftar_lokasi, daftar_jalan)
lokasi_per_id = {lokasi["id"]: lokasi for lokasi in daftar_lokasi}
warna_ruas = ["#e11d48", "#2563eb", "#059669", "#d97706", "#7c3aed", "#0891b2", "#db2777", "#65a30d"]


def format_jarak(meter):
    if meter >= 1000:
        return f"{meter / 1000:.2f} km"
    return f"{round(meter)} m"


def nama(id_lokasi):
    return lokasi_per_id[id_lokasi]["nama"]


class AplikasiNavigasi:
    def __init__(self, jendela):
        self.jendela = jendela
        jendela.title("Navigasi Multi Tujuan - EC234303")
        jendela.geometry("1150x720")

        # ---- state (keadaan aplikasi) ----
        self.titik_awal = None
        self.daftar_tujuan = []
        self.hasil_rute = None        # None = belum dihitung
        self.nomor_belajar = {}       # id -> nomor penelusuran BFS/DFS
        self.daftar_timer = []        # supaya animasi bisa dibatalkan
        self.posisi_node = {}         # id -> (x, y) di kanvas

        self.buat_panel()
        self.kanvas = tk.Canvas(jendela, bg="#f8fafc", highlightthickness=0)
        self.kanvas.pack(side="right", fill="both", expand=True)
        self.kanvas.bind("<Configure>", lambda e: self.gambar_ulang())  # ukuran berubah
        self.kanvas.bind("<Button-1>", self.saat_kanvas_diklik)
        self.kanvas.bind("<Motion>", self.saat_mouse_bergerak)
        self.perbarui_info()

    # ---------- PANEL KIRI ----------
    def buat_panel(self):
        panel = tk.Frame(self.jendela, width=380, bg="#f1f5f9")
        panel.pack(side="left", fill="y")
        panel.pack_propagate(False)

        header = tk.Frame(panel, bg="#1e3a8a")
        header.pack(fill="x", padx=10, pady=10)
        tk.Label(header, text="Navigasi Multi Tujuan", bg="#1e3a8a", fg="white",
                 font=("Arial", 16, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
        tk.Label(header, text="Struktur Data dan Analisa Algoritma (EC234303)", bg="#1e3a8a",
                 fg="#dbeafe", font=("Arial", 9)).pack(anchor="w", padx=10, pady=(0, 8))

        tk.Label(panel, text="1. Pilih titik di peta", bg="#f1f5f9",
                 font=("Arial", 11, "bold")).pack(anchor="w", padx=12)
        tk.Label(panel, text="Klik node pertama = titik awal, node lain = tujuan.\nKlik tujuan lagi untuk membatalkan.",
                 bg="#f1f5f9", fg="#64748b", justify="left").pack(anchor="w", padx=12)
        self.label_info = tk.Label(panel, bg="#f1f5f9", justify="left", anchor="w", wraplength=350)
        self.label_info.pack(fill="x", padx=12, pady=4)
        self.label_pesan = tk.Label(panel, bg="#f1f5f9", fg="#dc2626", wraplength=350, justify="left")
        self.label_pesan.pack(fill="x", padx=12)

        tk.Label(panel, text="2. Pilih cara menjalankan rute", bg="#f1f5f9",
                 font=("Arial", 11, "bold")).pack(anchor="w", padx=12, pady=(8, 0))
        self.mode = tk.StringVar(value="urutan")
        tk.Radiobutton(panel, text="Sesuai Urutan (sesuai urutan klik)", variable=self.mode,
                       value="urutan", bg="#f1f5f9").pack(anchor="w", padx=12)
        tk.Radiobutton(panel, text="Otomatis (Greedy: selalu ke yang terdekat)", variable=self.mode,
                       value="greedy", bg="#f1f5f9").pack(anchor="w", padx=12)

        baris = tk.Frame(panel, bg="#f1f5f9")
        baris.pack(fill="x", padx=12, pady=6)
        tk.Button(baris, text="Hitung Rute", bg="#2563eb", fg="white",
                  command=self.hitung_rute).pack(side="left", expand=True, fill="x", padx=(0, 4))
        tk.Button(baris, text="Reset", command=self.reset).pack(side="left", expand=True, fill="x")

        tk.Label(panel, text="3. Hasil rute", bg="#f1f5f9",
                 font=("Arial", 11, "bold")).pack(anchor="w", padx=12)
        self.kotak_hasil = tk.Text(panel, height=14, wrap="word", font=("Arial", 9), state="disabled")
        self.kotak_hasil.pack(fill="x", padx=12, pady=4)

        tk.Label(panel, text="Mode Belajar: BFS & DFS", bg="#f1f5f9",
                 font=("Arial", 11, "bold")).pack(anchor="w", padx=12, pady=(6, 0))
        baris2 = tk.Frame(panel, bg="#f1f5f9")
        baris2.pack(fill="x", padx=12, pady=4)
        tk.Button(baris2, text="Jalankan BFS",
                  command=lambda: self.jalankan_penelusuran("BFS")).pack(side="left", expand=True, fill="x", padx=(0, 4))
        tk.Button(baris2, text="Jalankan DFS",
                  command=lambda: self.jalankan_penelusuran("DFS")).pack(side="left", expand=True, fill="x")
        self.label_belajar = tk.Label(panel, bg="#f1f5f9", fg="#6d28d9", wraplength=350, justify="left")
        self.label_belajar.pack(fill="x", padx=12)

    def perbarui_info(self):
        teks = "Titik awal: " + (nama(self.titik_awal) if self.titik_awal else "-") + "\nTujuan:"
        if not self.daftar_tujuan:
            teks += " -"
        for i, id_lokasi in enumerate(self.daftar_tujuan):
            teks += f"\n  {i + 1}. {nama(id_lokasi)}"
        self.label_info.config(text=teks)

    # ---------- KONVERSI KOORDINAT -> PIKSEL ----------
    def hitung_posisi_node(self):
        # Lintang/bujur diubah ke piksel dengan satu skala yang sama (bentuk peta tidak gepeng)
        lebar = max(self.kanvas.winfo_width(), 100)
        tinggi = max(self.kanvas.winfo_height(), 100)
        margin = 60
        min_lat = min(l["lat"] for l in daftar_lokasi)
        max_lat = max(l["lat"] for l in daftar_lokasi)
        min_lng = min(l["lng"] for l in daftar_lokasi)
        max_lng = max(l["lng"] for l in daftar_lokasi)
        skala = min((lebar - 2 * margin) / (max_lng - min_lng),
                    (tinggi - 2 * margin) / (max_lat - min_lat))
        for l in daftar_lokasi:
            x = margin + (l["lng"] - min_lng) * skala
            y = margin + (max_lat - l["lat"]) * skala   # lintang makin besar = makin ke atas
            self.posisi_node[l["id"]] = (x, y)

    # ---------- GAMBAR ----------
    def gambar_ulang(self):
        self.kanvas.delete("all")
        self.hitung_posisi_node()

        for id_a, id_b in daftar_jalan:      # jalan: garis abu-abu putus-putus
            xa, ya = self.posisi_node[id_a]
            xb, yb = self.posisi_node[id_b]
            self.kanvas.create_line(xa, ya, xb, yb, fill="#94a3b8", width=2, dash=(6, 4))

        if self.hasil_rute:
            self.gambar_rute()

        nomor_hasil = {}
        if self.hasil_rute:
            for i, id_lokasi in enumerate(self.hasil_rute["urutan"]):
                nomor_hasil[id_lokasi] = i
        for l in daftar_lokasi:
            self.gambar_marker(l["id"], nomor_hasil)

    def gambar_rute(self):
        jumlah = len(self.hasil_rute["ruas"])

        def titik_garis(ruas):
            hasil = []
            for id_lokasi in ruas["jalur"]:
                hasil.extend(self.posisi_node[id_lokasi])
            return hasil

        def tebal(i):                       # ruas awal lebih tebal
            return 5 + (jumlah - 1 - i) * 3

        # garis putih SEMUA dulu sebagai alas, baru garis berwarna di atasnya;
        # ruas berikutnya lebih tipis sehingga jalan yang dilewati dua kali tetap terlihat
        for i, ruas in enumerate(self.hasil_rute["ruas"]):
            self.kanvas.create_line(*titik_garis(ruas), fill="white", width=tebal(i) + 4,
                                    capstyle="round", joinstyle="round")
        for i, ruas in enumerate(self.hasil_rute["ruas"]):
            self.kanvas.create_line(*titik_garis(ruas), fill=warna_ruas[i % len(warna_ruas)],
                                    width=tebal(i), capstyle="round", joinstyle="round")

    def gambar_marker(self, id_lokasi, nomor_hasil):
        x, y = self.posisi_node[id_lokasi]
        if id_lokasi in self.nomor_belajar:
            warna, teks, r = "#7c3aed", str(self.nomor_belajar[id_lokasi]), 15
        elif id_lokasi == self.titik_awal:
            warna, teks, r = "#16a34a", "S", 15
        elif id_lokasi in self.daftar_tujuan:
            # sebelum dihitung: urutan klik; sesudah dihitung: urutan kunjungan sebenarnya
            if self.hasil_rute:
                teks = str(nomor_hasil[id_lokasi])
            else:
                teks = str(self.daftar_tujuan.index(id_lokasi) + 1)
            warna, r = "#f97316", 15
        else:
            warna, teks, r = "#2563eb", "", 6
        self.kanvas.create_oval(x - r, y - r, x + r, y + r, fill=warna, outline="white", width=3)
        if teks:
            self.kanvas.create_text(x, y, text=teks, fill="white", font=("Arial", 10, "bold"))

    # ---------- INTERAKSI ----------
    def cari_node_terdekat(self, x, y):
        # node dianggap terklik jika jaraknya dari kursor kurang dari 16 piksel
        terdekat, jarak_min = None, 16
        for id_lokasi, (nx, ny) in self.posisi_node.items():
            jarak = ((nx - x) ** 2 + (ny - y) ** 2) ** 0.5
            if jarak < jarak_min:
                terdekat, jarak_min = id_lokasi, jarak
        return terdekat

    def saat_mouse_bergerak(self, event):
        self.kanvas.delete("tooltip")        # nama muncul saat hover
        id_lokasi = self.cari_node_terdekat(event.x, event.y)
        if id_lokasi:
            self.kanvas.create_text(event.x + 14, event.y - 14, text=nama(id_lokasi), anchor="sw",
                                    font=("Arial", 10, "bold"), fill="#0f172a", tags="tooltip")

    def saat_kanvas_diklik(self, event):
        id_lokasi = self.cari_node_terdekat(event.x, event.y)
        if id_lokasi is None:
            self.label_pesan.config(text="Klik tepat pada node, bukan area kosong.")
            return
        self.label_pesan.config(text="")

        if self.titik_awal is None:
            self.titik_awal = id_lokasi                       # klik pertama = titik awal
        elif id_lokasi == self.titik_awal:
            self.label_pesan.config(text="Itu titik awal. Gunakan Reset untuk menggantinya.")
            return
        elif id_lokasi in self.daftar_tujuan:
            self.daftar_tujuan.remove(id_lokasi)              # klik lagi = batal
        else:
            self.daftar_tujuan.append(id_lokasi)              # tambah tujuan
        self.saat_pilihan_berubah()

    def saat_pilihan_berubah(self):
        self.hasil_rute = None               # hasil lama tidak berlaku lagi
        self.batalkan_penelusuran()
        self.tulis_hasil("")
        self.perbarui_info()
        self.gambar_ulang()

    # ---------- HITUNG RUTE ----------
    def hitung_rute(self):
        if self.titik_awal is None:
            self.label_pesan.config(text="Pilih titik awal dulu.")
            return
        if not self.daftar_tujuan:
            self.label_pesan.config(text="Tambahkan minimal satu tujuan.")
            return
        if not semua_terhubung(graph, self.titik_awal, self.daftar_tujuan):
            self.label_pesan.config(text="Ada tujuan yang tidak bisa dicapai.")
            return
        self.label_pesan.config(text="")
        self.batalkan_penelusuran()

        hasil_urutan = rute_sesuai_urutan(graph, self.titik_awal, self.daftar_tujuan)
        hasil_greedy = rute_greedy(graph, self.titik_awal, self.daftar_tujuan)
        if self.mode.get() == "urutan":
            self.hasil_rute, hasil_lain, nama_lain = hasil_urutan, hasil_greedy, "Otomatis (Greedy)"
        else:
            self.hasil_rute, hasil_lain, nama_lain = hasil_greedy, hasil_urutan, "Sesuai Urutan"

        # teks hasil: urutan, jarak tiap ruas, total, perbandingan
        teks = "Urutan: " + " > ".join(nama(i) for i in self.hasil_rute["urutan"]) + "\n\n"
        for i, ruas in enumerate(self.hasil_rute["ruas"]):
            dilewati = [nama(n) for n in ruas["jalur"][1:-1]]
            lewat = "via " + ", ".join(dilewati) if dilewati else "langsung"
            teks += f"{i + 1}. {nama(ruas['dari'])} -> {nama(ruas['ke'])}: {format_jarak(ruas['jarak'])}\n   ({lewat})\n"
        teks += f"\nTOTAL: {format_jarak(self.hasil_rute['total'])}\n"
        selisih = self.hasil_rute["total"] - hasil_lain["total"]
        if abs(selisih) < 1:
            teks += f"Mode {nama_lain} menghasilkan total yang sama."
        elif selisih > 0:
            teks += f"Mode {nama_lain} lebih hemat {format_jarak(selisih)}."
        else:
            teks += f"Mode {nama_lain} lebih jauh {format_jarak(-selisih)}."
        self.tulis_hasil(teks)
        self.gambar_ulang()

    def tulis_hasil(self, teks):
        self.kotak_hasil.config(state="normal")
        self.kotak_hasil.delete("1.0", "end")
        self.kotak_hasil.insert("1.0", teks)
        self.kotak_hasil.config(state="disabled")

    # ---------- BFS & DFS ----------
    def batalkan_penelusuran(self):
        for timer in self.daftar_timer:
            self.jendela.after_cancel(timer)
        self.daftar_timer = []
        self.nomor_belajar = {}
        self.label_belajar.config(text="")

    def jalankan_penelusuran(self, jenis):
        if self.titik_awal is None:
            self.label_pesan.config(text="Pilih titik awal dulu.")
            return
        self.label_pesan.config(text="")
        self.batalkan_penelusuran()
        self.gambar_ulang()
        urutan = bfs(graph, self.titik_awal) if jenis == "BFS" else dfs(graph, self.titik_awal)

        def nyalakan(i):                      # satu node menyala setiap 0,5 detik
            self.nomor_belajar[urutan[i]] = i + 1
            self.label_belajar.config(text=jenis + ": " + " > ".join(nama(n) for n in urutan[:i + 1]))
            self.gambar_ulang()

        for i in range(len(urutan)):
            self.daftar_timer.append(self.jendela.after(i * 500, nyalakan, i))

    def reset(self):
        self.titik_awal = None
        self.daftar_tujuan = []
        self.label_pesan.config(text="")
        self.saat_pilihan_berubah()


if __name__ == "__main__":
    jendela = tk.Tk()
    AplikasiNavigasi(jendela)
    jendela.mainloop()
