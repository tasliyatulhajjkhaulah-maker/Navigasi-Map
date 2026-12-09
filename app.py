# APP.PY: aplikasi desktop (PySide6).
# Peta ditampilkan lewat QWebEngineView (Leaflet + OpenStreetMap di peta.html),
# sedangkan SEMUA perhitungan rute dilakukan di Python (algoritma.py).
import os
import sys
import json

from PySide6.QtCore import QObject, Slot, QUrl, QTimer
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                               QLabel, QPushButton, QRadioButton, QFrame, QScrollArea)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInterceptor, QWebEngineSettings
from PySide6.QtWebChannel import QWebChannel

from data import daftar_lokasi, daftar_jalan
from algoritma import buat_graph, bfs, dfs, semua_terhubung, rute_sesuai_urutan, rute_greedy

graph = buat_graph(daftar_lokasi, daftar_jalan)
lokasi_per_id = {}                         # supaya mencari lokasi dari id cepat
for lokasi in daftar_lokasi:
    lokasi_per_id[lokasi["id"]] = lokasi

warna_ruas = ["#e11d48", "#2563eb", "#059669", "#d97706", "#7c3aed", "#0891b2", "#db2777", "#65a30d"]

GAYA = GAYA = """
QMainWindow, #panel {
    background: #f1f5f9;
}

#kartu {
    background: white;
    border-radius: 14px;
}

#header {
    background: qlineargradient(
        x1:0, y1:0, x2:1, y2:1,
        stop:0 #1e3a8a, stop:1 #3b82f6
    );
    border-radius: 14px;
}

QLabel {
    background: transparent;
    color: #1e293b;
    font-size: 13px;
}

QLineEdit, QComboBox {
    color: #1e293b;
    background: white;
    padding: 9px;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
}

QPushButton {
    color: #1e293b;
    padding: 9px;
    border-radius: 8px;
    border: 1px solid #cbd5e1;
    background: white;
    font-weight: bold;
}

QPushButton#utama {
    background: #2563eb;
    color: white;
    border: none;
}

QRadioButton {
    color: #1e293b;
    padding: 6px;
}
"""


def nama(id_lokasi):
    return lokasi_per_id[id_lokasi]["nama"]


def format_jarak(meter):
    if meter >= 1000:
        return f"{meter / 1000:.2f} km"
    return f"{round(meter)} m"


class PenyisipReferer(QWebEngineUrlRequestInterceptor):
    # Server OpenStreetMap menolak permintaan tile tanpa Referer.
    # Halaman lokal tidak punya, jadi ditambahkan di sini supaya peta tetap muncul.
    def interceptRequest(self, info):
        if info.requestUrl().host().endswith("tile.openstreetmap.org"):
            info.setHttpHeader(b"Referer", b"https://navigasi-multi-tujuan.local/")


class Jembatan(QObject):
    # Penghubung JavaScript -> Python. Dipanggil oleh peta.html saat marker/peta diklik.
    def __init__(self, jendela):
        super().__init__()
        self.jendela = jendela

    @Slot(str)
    def markerDiklik(self, id_lokasi):
        self.jendela.saat_marker_diklik(id_lokasi)

    @Slot()
    def petaDiklik(self):
        self.jendela.label_pesan.setText("Klik salah satu marker di peta, bukan area kosong.")


class JendelaUtama(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Navigasi Multi Tujuan - EC234303")
        self.resize(1250, 780)
        self.setStyleSheet(GAYA)

        # State: semua data yang berubah saat aplikasi dipakai
        self.titik_awal = None             # id titik awal (None = belum dipilih)
        self.daftar_tujuan = []            # id tujuan sesuai urutan klik
        self.hasil_rute = None             # None = rute belum dihitung
        self.urutan_belajar = []           # urutan hasil BFS/DFS
        self.jumlah_belajar = 0            # berapa marker yang sudah menyala
        self.jenis_belajar = ""            # "BFS" atau "DFS"
        self.timer_belajar = QTimer(self)
        self.timer_belajar.timeout.connect(self.langkah_penelusuran)

        self.buat_tampilan()
        self.siapkan_peta()
        self.perbarui_daftar()

    # ---------- TAMPILAN ----------
    def buat_teks(self, teks, warna="#64748b"):
        label = QLabel(teks)
        label.setWordWrap(True)
        label.setStyleSheet(f"color: {warna};")
        return label

    def buat_kartu(self, judul):
        kartu = QFrame()
        kartu.setObjectName("kartu")
        tata = QVBoxLayout(kartu)
        tata.addWidget(QLabel(f"<b style='font-size:11pt'>{judul}</b>"))
        return kartu, tata

    def buat_tampilan(self):
        isi = QWidget()
        isi.setObjectName("panel")
        panel = QVBoxLayout(isi)

        header = QLabel("<b style='font-size:15pt'>Navigasi Multi Tujuan</b><br>"
                        "Struktur Data dan Analisa Algoritma (EC234303)")
        header.setStyleSheet("background:#1e3a8a; color:white; padding:12px; border-radius:12px;")
        panel.addWidget(header)

        # Kartu 1: titik awal dan tujuan
        kartu1, tata1 = self.buat_kartu("1. Pilih titik di peta")
        tata1.addWidget(self.buat_teks("Klik marker pertama = titik awal, marker lain = tujuan. "
                                       "Klik tombol di daftar bawah untuk menghapus."))
        self.label_pesan = self.buat_teks("", "#dc2626")
        tata1.addWidget(self.label_pesan)
        self.kotak_daftar = QVBoxLayout()
        tata1.addLayout(self.kotak_daftar)
        panel.addWidget(kartu1)

        # Kartu 2: pilihan mode + tombol
        kartu2, tata2 = self.buat_kartu("2. Pilih cara menjalankan rute")
        self.radio_urutan = QRadioButton("Sesuai Urutan (sesuai urutan klik)")
        self.radio_greedy = QRadioButton("Otomatis (Greedy: selalu ke yang terdekat)")
        self.radio_urutan.setChecked(True)
        tata2.addWidget(self.radio_urutan)
        tata2.addWidget(self.radio_greedy)
        baris = QHBoxLayout()
        tombol_hitung = QPushButton("Hitung Rute")
        tombol_hitung.setObjectName("utama")
        tombol_hitung.clicked.connect(self.hitung_rute)
        tombol_reset = QPushButton("Reset")
        tombol_reset.clicked.connect(self.reset)
        baris.addWidget(tombol_hitung)
        baris.addWidget(tombol_reset)
        tata2.addLayout(baris)
        panel.addWidget(kartu2)

        # Kartu 3: hasil (disembunyikan sampai rute dihitung)
        self.kartu_hasil, tata3 = self.buat_kartu("3. Hasil rute")
        self.label_hasil = QLabel()
        self.label_hasil.setWordWrap(True)
        tata3.addWidget(self.label_hasil)
        self.kartu_hasil.hide()
        panel.addWidget(self.kartu_hasil)

        # Kartu 4: mode belajar
        kartu4, tata4 = self.buat_kartu("Mode Belajar: BFS & DFS")
        baris2 = QHBoxLayout()
        tombol_bfs = QPushButton("Jalankan BFS")
        tombol_bfs.clicked.connect(lambda: self.jalankan_penelusuran("BFS"))
        tombol_dfs = QPushButton("Jalankan DFS")
        tombol_dfs.clicked.connect(lambda: self.jalankan_penelusuran("DFS"))
        baris2.addWidget(tombol_bfs)
        baris2.addWidget(tombol_dfs)
        tata4.addLayout(baris2)
        self.label_belajar = self.buat_teks("", "#6d28d9")
        tata4.addWidget(self.label_belajar)
        panel.addWidget(kartu4)
        panel.addStretch()

        # Panel kiri (bisa di-scroll) + peta di kanan
        gulir = QScrollArea()
        gulir.setWidget(isi)
        gulir.setWidgetResizable(True)
        gulir.setFixedWidth(400)
        gulir.setFrameShape(QFrame.NoFrame)

        self.peta = QWebEngineView()
        pusat = QWidget()
        tata_pusat = QHBoxLayout(pusat)
        tata_pusat.setContentsMargins(0, 0, 0, 0)
        tata_pusat.addWidget(gulir)
        tata_pusat.addWidget(self.peta, 1)
        self.setCentralWidget(pusat)

    def perbarui_daftar(self):
        # Kosongkan daftar lama, lalu buat ulang dari state terbaru
        while self.kotak_daftar.count() > 0:
            self.kotak_daftar.takeAt(0).widget().setParent(None)

        if self.titik_awal is None:
            self.kotak_daftar.addWidget(self.buat_teks("Belum ada titik yang dipilih"))
        else:
            self.tambah_tombol_daftar(f"S   {nama(self.titik_awal)}   ×", "#16a34a", self.hapus_titik_awal)

        for i, id_lokasi in enumerate(self.daftar_tujuan):
            self.tambah_tombol_daftar(f"{i + 1}   {nama(id_lokasi)}   ×", "#f97316",
                                      lambda x=id_lokasi: self.hapus_tujuan(x))

    def tambah_tombol_daftar(self, teks, warna, fungsi_hapus):
        tombol = QPushButton(teks)
        tombol.setStyleSheet(f"text-align:left; color:{warna}; font-weight:bold;")
        tombol.clicked.connect(lambda: fungsi_hapus())
        self.kotak_daftar.addWidget(tombol)

    # ---------- PETA ----------
    def siapkan_peta(self):
        self.penyisip = PenyisipReferer()
        self.peta.page().profile().setUrlRequestInterceptor(self.penyisip)
        pengaturan = self.peta.settings()
        pengaturan.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        pengaturan.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)

        # Hubungkan peta.html ke Python lewat objek "jembatan"
        self.jembatan = Jembatan(self)
        self.kanal = QWebChannel()
        self.kanal.registerObject("jembatan", self.jembatan)
        self.peta.page().setWebChannel(self.kanal)

        self.peta.loadFinished.connect(self.saat_peta_siap)
        lokasi_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "peta.html")
        self.peta.load(QUrl.fromLocalFile(lokasi_file))

    def kirim_js(self, fungsi, data=None):
        # Memanggil fungsi JavaScript di peta.html; data diubah ke teks JSON dulu
        argumen = "" if data is None else json.dumps(data)
        self.peta.page().runJavaScript(f"{fungsi}({argumen});")

    def saat_peta_siap(self, berhasil):
        if not berhasil:
            self.label_pesan.setText("Peta gagal dimuat. Periksa koneksi internet.")
            return
        self.kirim_js("gambarDasar", {"lokasi": daftar_lokasi, "jalan": daftar_jalan})
        self.kirim_marker()

    def kirim_marker(self):
        # Mulai dari semua marker biasa, lalu ditimpa berurutan: tujuan -> titik awal -> penelusuran.
        # Yang ditulis terakhir menang, jadi ungu (belajar) tampil di atas yang lain.
        status = {}
        for lokasi in daftar_lokasi:
            status[lokasi["id"]] = {"kelas": "biasa", "teks": ""}

        for i, id_lokasi in enumerate(self.daftar_tujuan):
            nomor = i + 1
            if self.hasil_rute:                    # setelah dihitung: pakai urutan kunjungan sebenarnya
                nomor = self.hasil_rute["urutan"].index(id_lokasi)
            status[id_lokasi] = {"kelas": "tujuan", "teks": str(nomor)}

        if self.titik_awal is not None:
            status[self.titik_awal] = {"kelas": "awal", "teks": "S"}

        for i, id_lokasi in enumerate(self.urutan_belajar[:self.jumlah_belajar]):
            status[id_lokasi] = {"kelas": "belajar", "teks": str(i + 1)}

        self.kirim_js("perbaruiMarker", status)

    # ---------- INTERAKSI ----------
    def saat_marker_diklik(self, id_lokasi):
        self.label_pesan.setText("")
        if self.titik_awal is None:
            self.titik_awal = id_lokasi                   # klik pertama = titik awal
        elif id_lokasi == self.titik_awal:
            self.label_pesan.setText("Itu titik awal. Hapus lewat tombol di daftar.")
            return
        elif id_lokasi in self.daftar_tujuan:
            self.daftar_tujuan.remove(id_lokasi)          # klik lagi = batal
        else:
            self.daftar_tujuan.append(id_lokasi)          # klik berikutnya = tambah tujuan
        self.saat_pilihan_berubah()

    def hapus_titik_awal(self):
        self.titik_awal = None
        self.saat_pilihan_berubah()

    def hapus_tujuan(self, id_lokasi):
        self.daftar_tujuan.remove(id_lokasi)
        self.saat_pilihan_berubah()

    def saat_pilihan_berubah(self):
        # Hasil rute lama tidak berlaku lagi karena pilihan titik berubah, jadi dibersihkan
        self.hasil_rute = None
        self.kartu_hasil.hide()
        self.kirim_js("hapusRute")
        self.batalkan_penelusuran()
        self.perbarui_daftar()
        self.kirim_marker()

    def reset(self):
        self.titik_awal = None
        self.daftar_tujuan = []
        self.label_pesan.setText("")
        self.saat_pilihan_berubah()
        self.kirim_js("kembaliKeAwal")

    # ---------- HITUNG RUTE ----------
    def hitung_rute(self):
        if self.titik_awal is None or len(self.daftar_tujuan) == 0:
            self.label_pesan.setText("Pilih titik awal dan minimal satu tujuan dulu.")
            return
        if not semua_terhubung(graph, self.titik_awal, self.daftar_tujuan):
            self.label_pesan.setText("Ada tujuan yang tidak bisa dicapai dari titik awal.")
            return
        self.label_pesan.setText("")
        self.batalkan_penelusuran()

        # Hitung kedua mode: satu untuk ditampilkan, satu untuk perbandingan
        hasil_urutan = rute_sesuai_urutan(graph, self.titik_awal, self.daftar_tujuan)
        hasil_greedy = rute_greedy(graph, self.titik_awal, self.daftar_tujuan)
        if self.radio_urutan.isChecked():
            self.hasil_rute, hasil_lain, nama_lain = hasil_urutan, hasil_greedy, "Otomatis (Greedy)"
        else:
            self.hasil_rute, hasil_lain, nama_lain = hasil_greedy, hasil_urutan, "Sesuai Urutan"

        # Kirim ke peta: tiap ruas = daftar koordinat jalur + warna
        ruas_untuk_peta = []
        for i, ruas in enumerate(self.hasil_rute["ruas"]):
            titik = []
            for id_lokasi in ruas["jalur"]:
                titik.append([lokasi_per_id[id_lokasi]["lat"], lokasi_per_id[id_lokasi]["lng"]])
            ruas_untuk_peta.append({"titik": titik, "warna": warna_ruas[i % len(warna_ruas)]})
        self.kirim_js("gambarRute", ruas_untuk_peta)

        self.tampilkan_hasil(hasil_lain, nama_lain)
        self.kirim_marker()

    def tampilkan_hasil(self, hasil_lain, nama_lain):
        # Urutan kunjungan, mis. "S Graha → 1 Kantin → 2 Lapangan"
        bagian = []
        for i, id_lokasi in enumerate(self.hasil_rute["urutan"]):
            bagian.append(("S" if i == 0 else str(i)) + " " + nama(id_lokasi))
        html = "<b>" + " → ".join(bagian) + "</b><br><br>"

        # Jarak tiap ruas, dengan warna yang sama seperti garis di peta
        for i, ruas in enumerate(self.hasil_rute["ruas"]):
            warna = warna_ruas[i % len(warna_ruas)]
            dilewati = [nama(n) for n in ruas["jalur"][1:-1]]
            lewat = "via " + ", ".join(dilewati) if dilewati else "langsung"
            html += (f"<span style='color:{warna}'>█</span> <b>{nama(ruas['dari'])} → {nama(ruas['ke'])}</b>: "
                     f"{format_jarak(ruas['jarak'])}<br><small style='color:#64748b'>{lewat}</small><br>")

        html += f"<br><b style='font-size:14pt'>Total: {format_jarak(self.hasil_rute['total'])}</b><br>"

        # Satu kalimat perbandingan dengan mode lain
        selisih = self.hasil_rute["total"] - hasil_lain["total"]
        if abs(selisih) < 1:
            html += f"Mode {nama_lain} menghasilkan total yang sama."
        elif selisih > 0:
            html += f"Mode {nama_lain} lebih hemat {format_jarak(selisih)}."
        else:
            html += f"Mode {nama_lain} lebih jauh {format_jarak(-selisih)}."

        self.label_hasil.setText(html)
        self.kartu_hasil.show()

    # ---------- BFS & DFS ----------
    def jalankan_penelusuran(self, jenis):
        if self.titik_awal is None:
            self.label_pesan.setText("Pilih titik awal dulu.")
            return
        self.label_pesan.setText("")
        self.batalkan_penelusuran()
        self.jenis_belajar = jenis
        if jenis == "BFS":
            self.urutan_belajar = bfs(graph, self.titik_awal)
        else:
            self.urutan_belajar = dfs(graph, self.titik_awal)
        self.timer_belajar.start(500)                     # satu marker menyala tiap 0,5 detik

    def langkah_penelusuran(self):
        # Dipanggil timer berulang kali; tiap panggilan menyalakan satu marker lagi
        if self.jumlah_belajar >= len(self.urutan_belajar):
            self.timer_belajar.stop()
            return
        self.jumlah_belajar += 1
        nama_nama = [nama(n) for n in self.urutan_belajar[:self.jumlah_belajar]]
        self.label_belajar.setText(self.jenis_belajar + ": " + " → ".join(nama_nama))
        self.kirim_marker()

    def batalkan_penelusuran(self):
        self.timer_belajar.stop()
        self.urutan_belajar = []
        self.jumlah_belajar = 0
        self.label_belajar.setText("")


if __name__ == "__main__":
    aplikasi = QApplication(sys.argv)
    jendela = JendelaUtama()
    jendela.show()
    sys.exit(aplikasi.exec())
