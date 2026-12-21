import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

wb = openpyxl.Workbook()

# ==========================================================
# SHEET 1: Kebutuhan Belanja Fase 1
# ==========================================================
ws1 = wb.active
ws1.title = 'Kebutuhan Barang Fase 1'
ws1.views.sheetView[0].showGridLines = True

# Title
ws1.merge_cells('A1:F1')
ws1['A1'] = 'DAFTAR KEBUTUHAN BARANG PENGEMBANGAN AWAL (FASE 1)'
ws1['A1'].font = Font(name='Calibri', size=14, bold=True, color='1F4E79')
ws1['A1'].alignment = Alignment(horizontal='center', vertical='center')

ws1.merge_cells('A2:F2')
ws1['A2'] = 'Project: Smart Vision & Ranging Pod - Biometrik Tandan Sawit (Fokus: Core Processing, Kamera, Baterai, Storage, Sensor, GPS & Power Supply)'
ws1['A2'].font = Font(name='Calibri', size=10, italic=True, color='595959')
ws1['A2'].alignment = Alignment(horizontal='center', vertical='center')

headers1 = ['No', 'Nama Barang & Spesifikasi', 'Kuantitas', 'Estimasi Harga Satuan', 'Total Estimasi', 'Link Toko Online']

header_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid')
header_font = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
border_thin = Border(
    left=Side(style='thin', color='D9D9D9'),
    right=Side(style='thin', color='D9D9D9'),
    top=Side(style='thin', color='D9D9D9'),
    bottom=Side(style='thin', color='D9D9D9')
)

ws1.append([]) # row 3 blank
ws1.append(headers1) # row 4

for col_num in range(1, len(headers1) + 1):
    cell = ws1.cell(row=4, column=col_num)
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    cell.border = border_thin
ws1.row_dimensions[4].height = 26

items_fase1 = [
    (1, 'Raspberry Pi 5 (RAM 8GB)\nSBC Utama inferensi model biometrik & database SpatiaLite', '1 unit', 5000000, 'https://www.tokopedia.com/search?q=raspberry+pi+5+8gb'),
    (2, 'Official Active Cooler Raspberry Pi 5\nHeatsink aluminium + blower PWM resmi pencegah thermal throttling', '1 unit', 120000, 'https://www.tokopedia.com/search?q=raspberry+pi+5+official+active+cooler'),
    (3, 'Official Raspberry Pi Camera Module V2 (8MP)\nSensor resmi Sony IMX219 antarmuka pita CSI resolusi tinggi', '1 unit', 795000, 'https://www.tokopedia.com/search?q=raspberry+pi+camera+v2+8mp'),
    (4, 'Baterai Mandiri Modul Payload (Power Bank PD 65W Fast Charging)\nCatu daya mandiri portabel USB-C PD 65W khusus modul pod tanpa beban baterai drone', '1 unit', 550000, 'https://www.tokopedia.com/search?q=power+bank+65w+type+c'),
    (5, 'MicroSD 128GB SanDisk Extreme A2 V30\nSpeed R:190MB/s W:90MB/s tahan guncangan untuk OS & citra', '1 unit', 385000, 'https://www.tokopedia.com/search?q=microsd+128gb+sandisk+extreme'),
    (6, 'Official Power Supply 27W USB-C (5V/5A)\nAdaptor daya resmi Raspberry Pi 5 EU Plug untuk bench-test & setup lab', '1 unit', 270000, 'https://www.tokopedia.com/search?q=raspberry+pi+5+official+power+supply+27w'),
    (7, 'Sensor Jarak Laser ToF VL53L1X\nModul sensor jarak Time-of-Flight I2C presisi tinggi (jangkauan s.d 4 meter)', '2 unit', 95000, 'https://www.tokopedia.com/search?q=sensor+tof+vl53l1x'),
    (8, 'Modul GPS Ublox Neo-M8N with Compass\nReceiver GNSS WGS84 antarmuka UART mandiri modul (kepatuhan EUDR)', '1 unit', 260000, 'https://www.tokopedia.com/search?q=modul+gps+ublox+neo+m8n'),
    (9, 'Case / Housing Sensor Laser ToF VL53L1X (Siap Pakai)\nCasing pelindung jadi dengan jendela filter optik (ganti filamen mentah)', '2 unit', 35000, 'https://www.tokopedia.com/search?q=case+sensor+tof+vl53l1x'),
    (10, 'Bracket Mount & Casing Kamera Raspberry Pi (Siap Pakai)\nDudukan holder kamera terkalibrasi siap pasang ke modul pod (ganti filamen mentah)', '1 unit', 45000, 'https://www.tokopedia.com/search?q=bracket+kamera+raspberry+pi'),
]

zebra_fill = PatternFill(start_color='F2F5F9', end_color='F2F5F9', fill_type='solid')

row_start = 5
for i, item in enumerate(items_fase1):
    current_row = row_start + i
    no, name, qty_str, price, url = item
    
    qty_num = int(qty_str.split()[0])
    
    cell_no = ws1.cell(row=current_row, column=1, value=no)
    cell_no.alignment = Alignment(horizontal='center', vertical='center')
    
    cell_name = ws1.cell(row=current_row, column=2, value=name)
    cell_name.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
    
    cell_qty = ws1.cell(row=current_row, column=3, value=qty_str)
    cell_qty.alignment = Alignment(horizontal='center', vertical='center')
    
    cell_price = ws1.cell(row=current_row, column=4, value=price)
    cell_price.number_format = '"Rp" #,##0'
    cell_price.alignment = Alignment(horizontal='right', vertical='center')
    
    # Formula for Total: qty_num * price
    cell_total = ws1.cell(row=current_row, column=5, value=f'={qty_num}*D{current_row}')
    cell_total.number_format = '"Rp" #,##0'
    cell_total.alignment = Alignment(horizontal='right', vertical='center')
    
    cell_link = ws1.cell(row=current_row, column=6)
    cell_link.value = f'=HYPERLINK("{url}", "Cek di Tokopedia")'
    cell_link.font = Font(name='Calibri', size=10, color='0563C1', underline='single')
    cell_link.alignment = Alignment(horizontal='center', vertical='center')
    
    ws1.row_dimensions[current_row].height = 36
    
    for c in range(1, 7):
        cell = ws1.cell(row=current_row, column=c)
        cell.border = border_thin
        if i % 2 == 1:
            cell.fill = zebra_fill

total_row = row_start + len(items_fase1)
ws1.merge_cells(f'A{total_row}:D{total_row}')
cell_tot_label = ws1.cell(row=total_row, column=1, value='TOTAL ESTIMASI KEBUTUHAN AWAL (FASE 1)')
cell_tot_label.font = Font(name='Calibri', size=11, bold=True)
cell_tot_label.alignment = Alignment(horizontal='right', vertical='center')

cell_sum = ws1.cell(row=total_row, column=5, value=f'=SUM(E{row_start}:E{total_row-1})')
cell_sum.font = Font(name='Calibri', size=11, bold=True, color='1F4E79')
cell_sum.number_format = '"Rp" #,##0'
cell_sum.alignment = Alignment(horizontal='right', vertical='center')

border_total = Border(
    top=Side(style='thin', color='1F4E79'),
    bottom=Side(style='double', color='1F4E79')
)
for c in range(1, 7):
    cell = ws1.cell(row=total_row, column=c)
    cell.border = border_total
    cell.fill = PatternFill(start_color='E8EEF5', end_color='E8EEF5', fill_type='solid')

ws1.row_dimensions[total_row].height = 28

# Note row
note_row = total_row + 2
ws1.merge_cells(f'A{note_row}:F{note_row}')
cell_note = ws1.cell(row=note_row, column=1)
cell_note.value = '* Catatan: Fokus pengadaan awal (Fase 1) adalah pemrosesan utama (Raspberry Pi 5 8GB Rp 5.000.000), kamera resmi V2, baterai mandiri 65W, MicroSD high endurance, power supply 27W, sensor ToF, GPS, dan housing/bracket jadi (tanpa filamen 3D printing mentah).'
cell_note.font = Font(name='Calibri', size=9, italic=True, color='595959')
cell_note.alignment = Alignment(horizontal='left', vertical='center')

# Auto width
col_widths = {1: 6, 2: 50, 3: 14, 4: 24, 5: 24, 6: 20}
for col_idx, width in col_widths.items():
    ws1.column_dimensions[get_column_letter(col_idx)].width = width

# ==========================================================
# SHEET 2: Ringkasan & Rincian RAB BPDP (20 Juta)
# ==========================================================
ws2 = wb.create_sheet(title='RAB Resmi BPDP (20 Juta)')
ws2.views.sheetView[0].showGridLines = True

ws2.merge_cells('A1:D1')
ws2['A1'] = 'TABEL 1. RINGKASAN ANGGARAN BIAYA (BAB VI PANDUAN BPDP)'
ws2['A1'].font = Font(name='Calibri', size=13, bold=True, color='1B4D3E')
ws2['A1'].alignment = Alignment(horizontal='center', vertical='center')

headers_t1 = ['No', 'Jenis Pengeluaran', 'Persentase Pendanaan', 'Estimasi Biaya (Rp)']
ws2.append([]) # A2 blank
ws2.append(headers_t1) # A3

fill_green = PatternFill(start_color='1B4D3E', end_color='1B4D3E', fill_type='solid')
for c in range(1, 5):
    cell = ws2.cell(row=3, column=c)
    cell.fill = fill_green
    cell.font = header_font
    cell.alignment = Alignment(horizontal='center', vertical='center')
    cell.border = border_thin
ws2.row_dimensions[3].height = 24

ringkasan_data = [
    (1, 'Peralatan penunjang (Board Edge-AI Raspberry Pi 5, modul kamera CSI resmi, sensor jarak laser ToF, GPS WGS84, adaptor resmi 27W & UBEC, antarmuka telemetri, dan instrumen kalibrasi)', '30%', 6000000),
    (2, 'Bahan habis pakai (Sampel fisik TBS sawit, dataset citra anotasi biometrik per-image, baterai mandiri modul, peredam getaran silikon, housing & enclosure sensor pod siap pakai, dan bahan fabrikasi)', '40%', 8000000),
    (3, 'Perjalanan (Transportasi operasional & konsumsi tim dari Jakarta ke Kebun IPB Jonggol Bogor untuk akuisisi citra & uji lapangan)', '15%', 3000000),
    (4, 'Lain-lain (Langganan cloud GPU pelatihan AI, sewa server VPS backend PWA & database Bio-UID, administrasi laporan, publikasi ilmiah & pendaftaran HKI)', '15%', 3000000),
]

for idx, r in enumerate(ringkasan_data):
    rn = 4 + idx
    c1 = ws2.cell(row=rn, column=1, value=r[0])
    c1.alignment = Alignment(horizontal='center', vertical='center')
    
    c2 = ws2.cell(row=rn, column=2, value=r[1])
    c2.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
    
    c3 = ws2.cell(row=rn, column=3, value=r[2])
    c3.alignment = Alignment(horizontal='center', vertical='center')
    
    c4 = ws2.cell(row=rn, column=4, value=r[3])
    c4.number_format = '"Rp" #,##0'
    c4.alignment = Alignment(horizontal='right', vertical='center')
    
    ws2.row_dimensions[rn].height = 36
    for c in range(1, 5):
        cell = ws2.cell(row=rn, column=c)
        cell.border = border_thin
        if idx % 2 == 1:
            cell.fill = PatternFill(start_color='F3F8F5', end_color='F3F8F5', fill_type='solid')

# Total row Tabel 1
tot_rn = 8
ws2.merge_cells(f'A{tot_rn}:B{tot_rn}')
ws2.cell(row=tot_rn, column=1, value='TOTAL KESELURUHAN').font = Font(bold=True)
ws2.cell(row=tot_rn, column=1).alignment = Alignment(horizontal='right', vertical='center')
ws2.cell(row=tot_rn, column=3, value='100%').font = Font(bold=True)
ws2.cell(row=tot_rn, column=3).alignment = Alignment(horizontal='center', vertical='center')
c_tot4 = ws2.cell(row=tot_rn, column=4, value='=SUM(D4:D7)')
c_tot4.font = Font(bold=True, color='1B4D3E')
c_tot4.number_format = '"Rp" #,##0'
c_tot4.alignment = Alignment(horizontal='right', vertical='center')

for c in range(1, 5):
    cell = ws2.cell(row=tot_rn, column=c)
    cell.border = Border(top=Side(style='thin', color='1B4D3E'), bottom=Side(style='double', color='1B4D3E'))
    cell.fill = PatternFill(start_color='E2EFE7', end_color='E2EFE7', fill_type='solid')
ws2.row_dimensions[tot_rn].height = 26

# Space before Tabel 2
ws2.cell(row=10, column=1, value='TABEL 2. FORMAT RINCIAN KEBUTUHAN DANA RISET (LAMPIRAN 7)').font = Font(size=13, bold=True, color='1B4D3E')

headers_t2 = ['Material', 'Justifikasi Pemakaian', 'Kuantitas', 'Harga Satuan (Rp)', 'Jumlah (Rp)']
ws2.append([]) # row 11 blank
ws2.append(headers_t2) # row 12

for c in range(1, 6):
    cell = ws2.cell(row=12, column=c)
    cell.fill = fill_green
    cell.font = header_font
    cell.alignment = Alignment(horizontal='center', vertical='center')
    cell.border = border_thin
ws2.row_dimensions[12].height = 24

rincian_rows = [
    # Sub 1
    ('HEADER_SUB', '1. Peralatan Penunjang (30%)', '', '', '', ''),
    ('Raspberry Pi 5 (RAM 8GB) Dev Board & Active Cooler', 'Komputer mikro Edge-AI utama pada modul untuk komputasi onboard, inferensi ekstraksi biometrik tandan, dan estimasi koordinat.', '1 unit', 3300000, 3300000),
    ('Kamera Resmi Raspberry Pi Camera Module V2 (8MP IMX219)', 'Sensor kamera optik digital resmi resolusi tinggi antarmuka pita CSI untuk akuisisi citra kanopi dan tandan buah sawit.', '1 unit', 795000, 795000),
    ('MicroSD High Endurance 128GB (SanDisk Extreme A2 V30)', 'Media penyimpanan cepat tahan guncangan (R:190MB/s W:90MB/s) untuk OS Linux, bobot model AI, database SpatiaLite, dan logging citra.', '1 unit', 385000, 385000),
    ('Sensor Jarak Laser ToF VL53L1X (Dual Sensor)', 'Sensor pengukur jarak laser Time-of-Flight ganda untuk kalibrasi visual ground-truth dan normalisasi RoI biometrik tandan.', '2 unit', 95000, 190000),
    ('Modul GPS Ublox Neo-M8N with Compass', 'Sensor GNSS mandiri modul untuk akuisisi koordinat geospasial pohon sawit berstandar WGS84 secara independen (kepatuhan EUDR).', '1 unit', 260000, 260000),
    ('Adaptor Daya Resmi 27W USB-C & Modul UBEC Step-Down 5V 5A', 'Adaptor daya 27W resmi untuk kestabilan bench-test lab dan regulator UBEC 5V 5A penurun tegangan baterai drone ke modul.', '1 set', 370000, 370000),
    ('Modul Interface Telemetri UART & USB-to-TTL Adapter', 'Antarmuka serial UART & konverter TTL untuk komunikasi data posisi drone dan pemantauan realtime ground station.', '1 set', 250000, 250000),
    ('Digital Caliper, Lux Meter, & Target Kalibrasi Optik', 'Instrumen ground-truth kalibrasi dimensi fisik tandan buah sawit (diameter), pengukur lux, dan papan target optik.', '1 set', 300000, 300000),
    ('Kabel Antarmuka CSI Shielded & Kabel Interkoneksi Modul', 'Kabel data pita CSI berpelindung interferensi elektromagnetik dan set kabel jumper konektor antarsensor modul pod.', '1 set', 150000, 150000),
    ('SUBTOTAL_1', 'SUB TOTAL PERALATAN PENUNJANG (Rp)', '', '', 6000000),

    # Sub 2
    ('HEADER_SUB', '2. Bahan Habis Pakai (40%)', '', '', '', ''),
    ('Pengadaan Sampel Fisik Tandan Buah Segar (TBS) Sawit', 'Pembelian sampel tandan sawit fisik utuh (5 mentah, 5 matang, 5 lewat matang) untuk pengujian laboratorium & durabilitas ciri.', '15 tandan', 100000, 1500000),
    ('Pengadaan Dataset Citra Biometrik TBS (Per-Image)', 'Biaya kompensasi petani mitra kebun dan tenaga lapang untuk pengambilan 700 sampel citra beranotasi RoI dan kematangan.', '700 citra', 5000, 3500000),
    ('Baterai Mandiri Modul Payload (Power Bank PD 65W)', 'Sumber daya mandiri khusus modul Edge-AI Raspberry Pi selama pengujian lab dan uji gantung dengan degradasi cycle pakai.', '2 unit', 550000, 1100000),
    ('Housing Sensor ToF, Bracket Mount Kamera, & Enclosure Pod Siap Pakai', 'Komponen fisik jadi (ready-made) pelindung ToF ganda, bracket kamera, dan bodi enclosure pod siap pakai tahan cuaca (ganti filamen).', '1 paket', 700000, 700000),
    ('Damping Balls Silikon & Pelindung Kaca Lensa Kamera', 'Bola silikon peredam getaran frekuensi tinggi motor drone (anti-jello) dan kaca filter pelindung optik dari getah sawit/debu.', '1 paket', 300000, 300000),
    ('Bahan Penunjang Elektrikal & Fastener Perakitan Modul', 'Kabel silikon AWG, timah solder, heatshrink, konektor I2C/UART, terminal board, dan set spacer baut kuningan M2 & M3.', '1 paket', 500000, 500000),
    ('Paket Kuota Internet & Kartu SIM IoT Lapangan', 'Akses internet seluler pada modul lapangan untuk transmisi telemetri daring, sinkronisasi data cloud, dan pengujian PWA.', '4 paket', 100000, 400000),
    ('SUBTOTAL_2', 'SUB TOTAL BAHAN HABIS PAKAI (Rp)', '', '', 8000000),

    # Sub 3
    ('HEADER_SUB', '3. Perjalanan (15%)', '', '', '', ''),
    ('Transportasi Operasional Lapangan (DKI Jakarta – Kab. Bogor PP)', 'Sewa kendaraan operasional lapangan, BBM, dan tol dari Kampus Trisakti ke Kebun IPB Jonggol Bogor untuk 4x kunjungan sesuai PMK SBM 2025.', '4 kali', 500000, 2000000),
    ('Konsumsi & Uang Harian Lapangan Tim Peneliti', 'Dukungan konsumsi dan uang harian kegiatan lapangan bagi 4 mahasiswa peneliti selama 4 sesi pengujian modul sesuai SBM 2025.', '4 paket', 250000, 1000000),
    ('SUBTOTAL_3', 'SUB TOTAL PERJALANAN (Rp)', '', '', 3000000),

    # Sub 4
    ('HEADER_SUB', '4. Lain-lain (15%)', '', '', '', ''),
    ('Langganan Cloud GPU Server (Google Colab Pro / RunPod)', 'Komputasi cloud akselerasi GPU selama 3 bulan untuk pelatihan model deep learning YOLOv8 dan ekstraksi ciri biometrik citra.', '3 bulan', 300000, 900000),
    ('Sewa Cloud VPS & Domain Hosting', 'Server hosting cloud untuk penyimpanan database SpatiaLite/PostgreSQL, endpoint REST API ketertelusuran, dan staging PWA.', '4 bulan', 150000, 600000),
    ('Administrasi, Penggandaan, Penjilidan & Materai', 'Pengadaan materai legalitas surat pernyataan proposal, logbook riset harian, form survei, serta penjilidan laporan riset BPDP.', '1 paket', 500000, 500000),
    ('Publikasi Artikel Ilmiah / Diseminasi Seminar & HKI', 'Biaya registrasi diseminasi prosiding seminar nasional / jurnal ilmiah pascapanen sawit serta pencatatan Hak Cipta perangkat lunak ke DJKI.', '1 paket', 1000000, 1000000),
    ('SUBTOTAL_4', 'SUB TOTAL LAIN-LAIN (Rp)', '', '', 3000000),
]

current_r2 = 13
sub_fill = PatternFill(start_color='E2EFE7', end_color='E2EFE7', fill_type='solid')

for r_item in rincian_rows:
    if r_item[0] == 'HEADER_SUB':
        ws2.merge_cells(f'A{current_r2}:E{current_r2}')
        c = ws2.cell(row=current_r2, column=1, value=r_item[1])
        c.font = Font(name='Calibri', size=11, bold=True, color='1B4D3E')
        c.fill = PatternFill(start_color='D3E8DC', end_color='D3E8DC', fill_type='solid')
        c.alignment = Alignment(horizontal='left', vertical='center')
        ws2.row_dimensions[current_r2].height = 24
        current_r2 += 1
    elif r_item[0].startswith('SUBTOTAL_'):
        ws2.merge_cells(f'A{current_r2}:D{current_r2}')
        c_sub = ws2.cell(row=current_r2, column=1, value=r_item[1])
        c_sub.font = Font(bold=True)
        c_sub.alignment = Alignment(horizontal='right', vertical='center')
        
        c_val = ws2.cell(row=current_r2, column=5, value=r_item[4])
        c_val.font = Font(bold=True, color='1B4D3E')
        c_val.number_format = '"Rp" #,##0'
        c_val.alignment = Alignment(horizontal='right', vertical='center')
        
        for c in range(1, 6):
            cell = ws2.cell(row=current_r2, column=c)
            cell.border = Border(top=Side(style='thin', color='1B4D3E'), bottom=Side(style='thin', color='1B4D3E'))
            cell.fill = sub_fill
        ws2.row_dimensions[current_r2].height = 24
        current_r2 += 1
    else:
        mat, just, qty, h_sat, h_tot = r_item
        
        c1 = ws2.cell(row=current_r2, column=1, value=mat)
        c1.alignment = Alignment(horizontal='left', vertical='center')
        
        c2 = ws2.cell(row=current_r2, column=2, value=just)
        c2.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
        
        c3 = ws2.cell(row=current_r2, column=3, value=qty)
        c3.alignment = Alignment(horizontal='center', vertical='center')
        
        c4 = ws2.cell(row=current_r2, column=4, value=h_sat)
        c4.number_format = '"Rp" #,##0'
        c4.alignment = Alignment(horizontal='right', vertical='center')
        
        c5 = ws2.cell(row=current_r2, column=5, value=h_tot)
        c5.number_format = '"Rp" #,##0'
        c5.alignment = Alignment(horizontal='right', vertical='center')
        
        for c in range(1, 6):
            cell = ws2.cell(row=current_r2, column=c)
            cell.border = border_thin
        ws2.row_dimensions[current_r2].height = 36
        current_r2 += 1

# Grand Total row
ws2.merge_cells(f'A{current_r2}:D{current_r2}')
c_grand = ws2.cell(row=current_r2, column=1, value='TOTAL ANGGARAN KESELURUHAN (Rp)')
c_grand.font = Font(size=11, bold=True, color='1B4D3E')
c_grand.alignment = Alignment(horizontal='right', vertical='center')

c_grand_val = ws2.cell(row=current_r2, column=5, value=20000000)
c_grand_val.font = Font(size=11, bold=True, color='1B4D3E')
c_grand_val.number_format = '"Rp" #,##0'
c_grand_val.alignment = Alignment(horizontal='right', vertical='center')

for c in range(1, 6):
    cell = ws2.cell(row=current_r2, column=c)
    cell.border = Border(top=Side(style='thin', color='1B4D3E'), bottom=Side(style='double', color='1B4D3E'))
    cell.fill = PatternFill(start_color='C2E2D0', end_color='C2E2D0', fill_type='solid')
ws2.row_dimensions[current_r2].height = 28

col_widths_s2 = {1: 30, 2: 50, 3: 14, 4: 20, 5: 22}
for col_idx, width in col_widths_s2.items():
    ws2.column_dimensions[get_column_letter(col_idx)].width = width

wb.save('RAB_dan_Kebutuhan_Barang_Project.xlsx')
print('Workbook saved successfully as RAB_dan_Kebutuhan_Barang_Project.xlsx')
