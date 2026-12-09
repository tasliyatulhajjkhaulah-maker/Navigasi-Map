        if not semua_terhubung(graph, self.titik_awal, self.daftar_tujuan):
            self.label_pesan.setText("Ada tujuan yang tidak bisa dicapai dari titik awal.")
            return

# **Project EAS II **   
Membuat Aplikasi desktop Navigasi Map sederhana seperti Gojek atau Grab
1. Titik pertama yang dipilih otomatis seb gai starting point, titik yang dipilih selanjutnya maka akan menjadi tujuan. 
2. Rute ke tujuan dapat dipilih dengan metode sesuai urutan atau metode greedy
3. Analisis ryte BFS dan DFS

## Fitur
- Menapilkan peta digital dengan OpenStreetMap
- Menampilkan beberapa titik lokasi dan rute penghubungnya
- Menentukan rute perjalanan berdasarkan titak awal dan tujuan
- Menentukan titik lokasi yang harus dilewati untuk sampai ke tujuan
- Mwngimplementasikan analisis data graph untuk 
  - BFS      = Menulusuri node berdasarkan jarak terdekat
  - DFS      = Menelusuri node dari paling ujung
  - Greedy   = Menentukan rute terdekat saat ini
  - Dijkstra = Menentukan rute terdea=kat berdasarkan total bobot paling sedikit
- Menggunaka koordinat geografis untuk menghitung jarak antartitik lokasi

Python   
PySide6 : Framework untuk aplikasi desktop
OpenStreetMap : Sumber data peta digital
HTML : Mendukung tampilan peta

## Simulasi 
https://github.com/tasliyatulhajjkhaulah-maker/Navigasi-Map/issues/1#issue-6902988759
