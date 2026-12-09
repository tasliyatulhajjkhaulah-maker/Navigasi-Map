
from pathlib import Path

from services.geocoding import search_location

from PySide6.QtWidgets import (
 QMainWindow, QWidget, QLabel, QPushButton,
 QLineEdit, QComboBox, QVBoxLayout, QHBoxLayout, 
 QFrame, QMessageBox, QScrollArea )

from PySide6.QtCore import Qt, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        # Konfigurasi jendela
        self.setWindowTitle("Navigation Map")
        self.resize(1200, 750)

        # Menyimpan input tujuan
        self.destination_inputs = []

        # Widget utama
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Layout horizontal: sidebar + peta
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Membuat sidebar
        sidebar = self.create_sidebar()

        # Membuat area peta
        self.map_view = QWebEngineView()

        # Mengatur identitas aplikasi saat meminta tile peta
        self.map_view.page().profile().setHttpUserAgent(
            "MultiRoute/1.0 (contact: 5024251027@student.its.ac.id)"
        )

        # Mengatur identitas aplikasi pada permintaan web
        self.map_view.page().profile().setHttpUserAgent(
            "Navigation Map/1.0 (Educational Navigation Project)"
        )

        # Memuat peta melalui server lokal
        self.map_view.load(
            QUrl("http://127.0.0.1:8000/Map/map.html")
     )
     

        # Memasukkan sidebar dan peta
        main_layout.addWidget(sidebar)
        main_layout.addWidget(self.map_view, 1)

    def create_sidebar(self):

        # Wadah sidebar
        sidebar = QFrame()
        sidebar.setFixedWidth(360)
        sidebar.setObjectName("sidebar")

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.setSpacing(14)

        # Judul aplikasi
        title = QLabel("Navigation Map")
        title.setObjectName("title")
        layout.addWidget (title)

        # Garis pemisah
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)

        # Input Start
        start_label = QLabel("Start")

        self.start_input = QLineEdit()
        self.start_input.setPlaceholderText(
            "Lokasi Keberangkatan"
        )

        layout.addWidget(start_label)
        layout.addWidget(self.start_input)

        # Judul tujuan
        destination_label = QLabel("Tujuan")
        layout.addWidget(destination_label)

        # Area scroll untuk Tujuan
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.destination_container = QWidget()
        self.destination_layout = QVBoxLayout(
            self.destination_container
        )
        self.destination_layout.setContentsMargins(0, 0, 0, 0)

        scroll.setWidget(self.destination_container)
        layout.addWidget(scroll, 1)

        # Tambahkan dua input tujuan pertama
        self.add_destination()

        # Tombol tambah tujuan
        add_button = QPushButton("Tambah Tujuan")
        add_button.setObjectName("addButton")
        add_button.clicked.connect(self.add_destination)

        layout.addWidget(add_button)

        # Pilihan metode rute
        method_label = QLabel("Metode Penentuan Rute")

        self.route_method = QComboBox()
        self.route_method.addItem("Sesuai Urutan", "ordered")
        self.route_method.addItem("Otomatis (Greedy)", "greedy")

        layout.addWidget(method_label)
        layout.addWidget(self.route_method)

        # Tombol cari rute
        route_button = QPushButton("Cari Rute")
        route_button.setObjectName("routeButton")
        route_button.clicked.connect(self.calculate_route)

        layout.addWidget(route_button)

        # Informasi hasil
        self.result_label = QLabel(
            "Rute perjalanan"
        )
        self.result_label.setWordWrap(True)
        self.result_label.setObjectName("result")

        layout.addWidget(self.result_label)

        # Styling sidebar
        sidebar.setStyleSheet("""
            QFrame#sidebar {
                background-color: #ffffff;
                border-right: 1px solid #dddddd;
            }

            QLabel#title {
                font-size: 35px;
                font-weight: bold;
                color: #2563eb;
            }

            QLabel#subtitle {
                color: #777777;
                font-size: 11px;
            }

            QLabel {
                color: #333333;
                font-size: 13px;
            }

            QLineEdit {
                background-color: #ffffff;
                color: #333333;
                border: 1px solid #dddddd;
                border-radius: 8px;
                padding: 10px;
                font-size: 13px;
            }

            QLineEdit::placeholder {
                color: #999999;
            }

            QPushButton {
                padding: 11px;
                border-radius: 7px;
                font-weight: bold;
            }

            QPushButton#addButton {
                background-color: #e8f0ff;
                color: #2563eb;
            }

            QPushButton#routeButton {
                background-color: #2563eb;
                color: white;
            }

            QLabel#result {
                background-color: #f3f4f6;
                padding: 12px;
                border-radius: 7px;
            }
        """)

        return sidebar

    def add_destination(self):

        # Nomor tujuan berdasarkan jumlah input
        number = len(self.destination_inputs) + 1

        # Membuat input tujuan
        destination_input = QLineEdit()
        destination_input.setPlaceholderText(
            f"Masukkan lokasi tujuan {number}..."
        )

        # Menambahkan ke daftar
        self.destination_inputs.append(destination_input)
        self.destination_layout.addWidget(destination_input)

    
    def calculate_route(self):

        start = self.start_input.text().strip()

        destinations = [
            field.text().strip()
            for field in self.destination_inputs
            if field.text().strip()
        ]

        # Validasi lokasi awal
        if not start:
            QMessageBox.warning(
                self,
                "Input belum lengkap",
                "Silakan masukkan lokasi awal."
            )
            return

        # Validasi tujuan
        if not destinations:
            QMessageBox.warning(
                self,
                "Input belum lengkap",
                "Masukkan minimal satu tujuan."
            )
            return

        # Menggabungkan semua alamat
        all_locations = [
            ("Start", start)
        ]

        for i, destination in enumerate(destinations, 1):
            all_locations.append(
                (f"Tujuan {i}", destination)
            )

        # Menghapus marker sebelumnya
        self.map_view.page().runJavaScript(
            "window.clearLocationMarkers && window.clearLocationMarkers();"
        )

        # Mencari koordinat setiap alamat
        results = []

        for label, address in all_locations:

            self.result_label.setText(
                f"Mencari lokasi: {label}..."
            )

            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()

            location = search_location(address)

            if location is None:
                QMessageBox.warning(
                    self,
                    "Lokasi tidak ditemukan",
                    f"Alamat berikut tidak ditemukan:\n{address}"
                )
                return

            results.append({
                "label": label,
                "address": location["address"],
                "latitude": location["latitude"],
                "longitude": location["longitude"]
            })

        # Mengirim koordinat ke JavaScript
        for location in results:

            latitude = location["latitude"]
            longitude = location["longitude"]
            label = location["label"]

            javascript = (
                "window.addLocationMarker("
                f"{latitude}, "
                f"{longitude}, "
                f"{__import__('json').dumps(label)}"
                ");"
            )

            self.map_view.page().runJavaScript(
                javascript
            )

        # Menampilkan informasi hasil
        result = "Lokasi berhasil ditemukan!\n\n"

        for location in results:

            result += (
                f"{location['label']}\n"
                f"{location['address']}\n"
                f"Latitude: {location['latitude']}\n"
                f"Longitude: {location['longitude']}\n\n"
            )

        self.result_label.setText(result)
