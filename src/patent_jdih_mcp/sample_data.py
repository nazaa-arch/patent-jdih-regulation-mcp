"""Curated sample dataset of patent disclosures and Indonesian JDIH regulations.

Provides an immediate, offline-ready corpus for local exploration, unit tests,
and MCP assistant demonstrations without requiring external API credentials.
"""

from __future__ import annotations

from .models import JdihArticle, JdihRegulation, PatentDisclosure


def get_sample_patents() -> list[PatentDisclosure]:
    """Return representative patent disclosures across DJKI (ID) and WIPO/USPTO."""
    return [
        PatentDisclosure(
            doc_id="PAT-IDP000089412",
            publication_number="IDP000089412",
            title="Sistem Deteksi Anomali Transaksi Keuangan Berbasis Jaringan Saraf Tiruan Terfederasi",
            abstract=(
                "Metode dan sistem komputasi terdistribusi untuk mendeteksi anomali transaksi "
                "pembayaran digital menggunakan federated learning tanpa memindahkan data pribadi "
                "nasabah keluar dari server lokal bank penyelenggara."
            ),
            jurisdiction="ID",
            filing_date="2023-05-12",
            publication_date="2024-11-18",
            status="Published",
            assignees=["PT FinTech Nusantara Tbk", "Institut Teknologi Bandung"],
            inventors=["Raka Pratama", "Siti Rahmawati"],
            ipc_classes=["G06N3/08", "G06Q20/40", "H04L9/32"],
            claims=[
                "1. Sistem komputer terfederasi yang mengagregasi gradien terenkripsi dari simpul perbankan lokal untuk mendeteksi penipuan transaksi.",
                "2. Metode sebagaimana klaim 1 di mana pembaruan bobot model menggunakan differential privacy sebelum transmisi.",
            ],
            technical_domains=["artificial intelligence", "fintech", "data privacy", "software"],
            source_url="https://pdki-indonesia.dgip.go.id/detail/IDP000089412",
            legal_notes="Computer-implemented invention with technical effect in cryptographic aggregation; review under Pasal 4 UU Paten.",
        ),
        PatentDisclosure(
            doc_id="PAT-WO2024102345A1",
            publication_number="WO2024102345A1",
            title="Biodegradable Mangrove Cellulose Composite Film for Food Packaging",
            abstract=(
                "A biopolymer packaging film derived from Indonesian mangrove lignocellulose "
                "blended with cassava starch and natural antimicrobial essential oils, exhibiting "
                "enhanced tensile strength and rapid soil biodegradation."
            ),
            jurisdiction="WO",
            filing_date="2023-11-03",
            publication_date="2024-05-16",
            status="Published",
            assignees=["Badan Riset dan Inovasi Nasional (BRIN)"],
            inventors=["Dewi Lestari", "Budi Santoso"],
            ipc_classes=["C08L3/02", "B65D65/46", "C08J5/18"],
            claims=[
                "1. A biodegradable film comprising 40-65% mangrove cellulose nanofibrils and 25-45% modified cassava starch.",
                "2. The film of claim 1 further comprising clove eugenol microcapsules as an antimicrobial agent.",
            ],
            technical_domains=["biopolymer", "genetic resources", "packaging", "sustainability"],
            source_url="https://patentscope.wipo.int/search/en/detail.jsf?docId=WO2024102345",
            legal_notes="Utilizes Indonesian biological genetic resources; check origin disclosure requirement under Pasal 26 UU Paten.",
        ),
        PatentDisclosure(
            doc_id="PAT-IDP000084105",
            publication_number="IDP000084105",
            title="Formulasi Ekstrak Daun Kelor dan Temulawak Terstandar sebagai Imunomodulator Oral",
            abstract=(
                "Komposisi farmasi oral mengandung fraksi bioaktif Moringa oleifera dan Curcuma "
                "xanthorrhiza dengan pembawa nanoemulsi untuk meningkatkan bioavailabilitas kurkuminoid."
            ),
            jurisdiction="ID",
            filing_date="2022-08-21",
            publication_date="2024-02-09",
            status="Granted",
            assignees=["PT Biofarma Herbal Indonesia"],
            inventors=["Dr. Hendra Wijaya", "Nadia Kusuma"],
            ipc_classes=["A61K36/28", "A61K9/107", "A61P37/04"],
            claims=[
                "1. Komposisi nanoemulsi oral terdiri atas ekstrak terstandar Curcuma xanthorrhiza 15% b/b dan Moringa oleifera 10% b/b.",
                "2. Proses pembuatan nanoemulsi sebagaimana klaim 1 menggunakan homogenisasi bertekanan tinggi.",
            ],
            technical_domains=["pharmaceutical", "herbal", "genetic resources", "traditional knowledge"],
            source_url="https://pdki-indonesia.dgip.go.id/detail/IDP000084105",
            legal_notes="Pharmaceutical and traditional biological source invention; subject to Pasal 20 domestic working & Pasal 26 origin disclosure.",
        ),
        PatentDisclosure(
            doc_id="PAT-US11984210B2",
            publication_number="US11984210B2",
            title="Grid-Forming Inverter Controller for Tropical Microgrid Solar-Battery Hybrids",
            abstract=(
                "A droop-free virtual synchronous machine controller for photovoltaic and lithium-iron-phosphate "
                "battery inverters operating under high humidity and rapid cloud-transient conditions."
            ),
            jurisdiction="US",
            filing_date="2021-09-14",
            publication_date="2024-05-14",
            status="Granted",
            assignees=["Nusantara Clean Grid Pte Ltd"],
            inventors=["Arif Budiman", "Elena Tan"],
            ipc_classes=["H02J3/38", "H02M7/5387", "H02J7/35"],
            claims=[
                "1. A grid-forming inverter control circuit configured to dynamically synthesize virtual inertia based on irradiance ramp rate.",
                "2. The controller of claim 1 coupled to a battery management bus over deterministic CAN-FD telemetry.",
            ],
            technical_domains=["renewable energy", "power electronics", "microgrid", "hardware"],
            source_url="https://patents.google.com/patent/US11984210B2",
            legal_notes="Relevant for national phase entry in Indonesia and TKDN energy infrastructure compliance.",
        ),
        PatentDisclosure(
            doc_id="PAT-IDS000006789",
            publication_number="IDS000006789",
            title="Alat Pengering Biji Kopi Tenaga Surya Hibrida dengan Kontrol Kelembaban Otomatis",
            abstract=(
                "Paten sederhana berupa ruang pengering biji kopi arabika menggunakan kolektor surya "
                "parabola dan pemanas biomassa sekam kopi yang dikendalikan sensor kelembaban DHT22."
            ),
            jurisdiction="ID",
            filing_date="2023-02-07",
            publication_date="2023-12-20",
            status="Granted",
            assignees=["Koperasi Tani Gayo Mandiri"],
            inventors=["Irwan Syahputra"],
            ipc_classes=["F26B3/28", "A23F5/04"],
            claims=[
                "1. Alat pengering biji kopi hibrida dengan ruang rak berlubang tiga tingkat dan katup resirkulasi udara panas otomatis.",
            ],
            technical_domains=["agriculture", "simple patent", "hardware", "solar thermal"],
            source_url="https://pdki-indonesia.dgip.go.id/detail/IDS000006789",
            legal_notes="Indonesian Simple Patent (Paten Sederhana) with 10-year protection term under UU Paten.",
        ),
    ]


def get_sample_regulations() -> list[JdihRegulation]:
    """Return representative Indonesian JDIH regulations covering IP, data, and AI/digital governance."""
    return [
        JdihRegulation(
            doc_id="JDIH-UU-13-2016",
            reg_type="UU",
            reg_number="13",
            year=2016,
            title="Undang-Undang Nomor 13 Tahun 2016 tentang Paten",
            ministry_agency="Kementerian Hukum dan Hak Asasi Manusia (DJKI)",
            status="Diubah Sebagian",
            enacted_date="2016-08-26",
            summary=(
                "Payung hukum utama sistem paten di Indonesia yang mengatur paten dan paten sederhana, "
                "syarat kebaruan dan langkah inventif, pengecualian invensi (termasuk program komputer "
                "semata), pengungkapan asal sumber daya genetik/pengetahuan tradisional, serta kewajiban "
                "pelaksanaan paten dan lisensi wajib."
            ),
            subjects=["paten", "kekayaan intelektual", "sumber daya genetik", "lisensi wajib", "software"],
            related_regulations=["JDIH-UU-65-2024", "JDIH-PP-46-2020", "JDIH-PERMENKUMHAM-38-2018"],
            source_url="https://peraturan.bpk.go.id/Details/37538/uu-no-13-tahun-2016",
            articles=[
                JdihArticle(
                    article_number="Pasal 4",
                    heading="Invensi yang Tidak Mencakup Paten (Program Komputer & Metode Bisnis)",
                    text=(
                        "Invensi tidak mencakup: a. kreasi estetika; b. skema; c. aturan dan metode untuk "
                        "melakukan kegiatan yang melibatkan kegiatan mental, permainan, dan bisnis; d. aturan "
                        "dan metode yang hanya berisi program komputer (kecuali memiliki karakter teknik/efek teknis)."
                    ),
                    keywords=["program komputer", "software", "metode bisnis", "efek teknis", "artificial intelligence"],
                ),
                JdihArticle(
                    article_number="Pasal 9",
                    heading="Invensi yang Tidak Dapat Diberi Paten",
                    text=(
                        "Invensi yang tidak dapat diberi Paten meliputi proses atau produk yang bertentangan dengan "
                        "peraturan perundang-undangan, agama, ketertiban umum, atau kesusilaan; metode pemeriksaan, "
                        "perawatan, pengobatan dan/atau pembedahan pada manusia/hewan; teori dan metode di bidang "
                        "ilmu pengetahuan dan matematika; serta makhluk hidup kecuali jasad renik."
                    ),
                    keywords=["pengecualian paten", "metode pengobatan", "bioteknologi", "farmasi"],
                ),
                JdihArticle(
                    article_number="Pasal 20",
                    heading="Kewajiban Pemegang Paten Membuat Produk atau Menggunakan Proses di Indonesia",
                    text=(
                        "Pemegang Paten wajib membuat produk atau menggunakan proses di Indonesia guna menunjang "
                        "transfer teknologi, penyerapan investasi, dan/atau penyediaan lapangan kerja. Ketentuan ini "
                        "kemudian diperbarui melalui perubahan UU Paten dan UU Cipta Kerja."
                    ),
                    keywords=["pelaksanaan paten", "working requirement", "transfer teknologi", "farmasi", "manufaktur"],
                ),
                JdihArticle(
                    article_number="Pasal 26",
                    heading="Pengungkapan Asal Sumber Daya Genetik dan Pengetahuan Tradisional",
                    text=(
                        "Jika Invensi berkaitan dengan dan/atau berasal dari sumber daya genetik dan/atau pengetahuan "
                        "tradisional, harus disebutkan dengan jelas dan benar asal sumber daya genetik dan/atau "
                        "pengetahuan tradisional tersebut dalam deskripsi permohonan Paten."
                    ),
                    keywords=["sumber daya genetik", "pengetahuan tradisional", "genetic resources", "herbal", "biopolymer"],
                ),
            ],
        ),
        JdihRegulation(
            doc_id="JDIH-UU-65-2024",
            reg_type="UU",
            reg_number="65",
            year=2024,
            title="Undang-Undang Nomor 65 Tahun 2024 tentang Perubahan Ketiga atas UU Nomor 13 Tahun 2016 tentang Paten",
            ministry_agency="Kementerian Hukum",
            status="Berlaku",
            enacted_date="2024-10-28",
            summary=(
                "Pembaruan ketiga UU Paten yang memperluas definisi invensi terkait sistem, metode, dan "
                "penggunaan program komputer dengan efek teknis, memperpanjang masa tenggang pengungkapan "
                "kebaruan (grace period) menjadi 12 bulan, serta menyempurnakan ketentuan pelaksanaan paten "
                "dan pengungkapan sumber daya genetik."
            ),
            subjects=["paten", "perubahan uu paten", "program komputer", "grace period", "sumber daya genetik"],
            related_regulations=["JDIH-UU-13-2016"],
            source_url="https://jdih.kemenkumham.go.id/",
            articles=[
                JdihArticle(
                    article_number="Pasal 4 huruf d (Perubahan)",
                    heading="Patenabilitas Invensi Berbasis Program Komputer",
                    text=(
                        "Menegaskan bahwa invensi berbasis komputer atau algoritma yang menyelesaikan masalah teknis "
                        "dan menghasilkan efek teknis nyata pada perangkat atau sistem dapat diajukan perlindungan paten."
                    ),
                    keywords=["program komputer", "software", "artificial intelligence", "algoritma", "efek teknis"],
                ),
                JdihArticle(
                    article_number="Pasal 20A",
                    heading="Pernyataan Pelaksanaan Paten Tahunan",
                    text=(
                        "Pemegang Paten wajib membuat pernyataan pelaksanaan Paten di Indonesia dan melaporkannya "
                        "kepada Menteri setiap akhir tahun sebagai bukti komersialisasi atau kesiapan lisensi."
                    ),
                    keywords=["pelaksanaan paten", "pelaporan tahunan", "komersialisasi", "lisensi"],
                ),
            ],
        ),
        JdihRegulation(
            doc_id="JDIH-UU-27-2022",
            reg_type="UU",
            reg_number="27",
            year=2022,
            title="Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi",
            ministry_agency="Kementerian Komunikasi dan Digital",
            status="Berlaku",
            enacted_date="2022-10-17",
            summary=(
                "Mengatur tata kelola pemrosesan data pribadi, dasar pemrosesan yang sah, hak subjek data, "
                "penilaian dampak pelindungan data (DPIA) untuk teknologi berisiko tinggi seperti AI, serta "
                "transfer data pribadi lintas batas."
            ),
            subjects=["data pribadi", "privasi", "artificial intelligence", "fintech", "keamanan siber"],
            related_regulations=["JDIH-UU-1-2024"],
            source_url="https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022",
            articles=[
                JdihArticle(
                    article_number="Pasal 16",
                    heading="Prinsip Pemrosesan Data Pribadi",
                    text=(
                        "Pemrosesan data pribadi harus dilakukan secara terbatas dan spesifik, sah secara hukum, "
                        "transparan, serta dilengkapi perlindungan keamanan dari pemrosesan tidak sah."
                    ),
                    keywords=["data pribadi", "fintech", "artificial intelligence", "federated learning", "privasi"],
                ),
                JdihArticle(
                    article_number="Pasal 34",
                    heading="Penilaian Dampak Pelindungan Data Pribadi (DPIA)",
                    text=(
                        "Pengendali data pribadi wajib melakukan penilaian dampak pelindungan data pribadi apabila "
                        "pemrosesan berpotensi tinggi merugikan subjek data, termasuk penggunaan teknologi baru "
                        "dan pengambilan keputusan otomatis/pemrofilan."
                    ),
                    keywords=["dpia", "teknologi baru", "artificial intelligence", "pemrofilan", "risiko tinggi"],
                ),
            ],
        ),
        JdihRegulation(
            doc_id="JDIH-PERMENKUMHAM-38-2018",
            reg_type="Permen",
            reg_number="38",
            year=2018,
            title="Peraturan Menteri Hukum dan HAM Nomor 38 Tahun 2018 tentang Permohonan Paten",
            ministry_agency="Kementerian Hukum dan HAM (DJKI)",
            status="Berlaku",
            enacted_date="2018-12-27",
            summary=(
                "Pedoman teknis pengajuan permohonan paten dan paten sederhana melalui sistem elektronik DJKI, "
                "format deskripsi, klaim, abstrak, gambar teknik, serta prosedur pemeriksaan substantif."
            ),
            subjects=["permohonan paten", "paten sederhana", "klaim", "pemeriksaan substantif", "djki"],
            related_regulations=["JDIH-UU-13-2016"],
            source_url="https://peraturan.bpk.go.id/Details/132920/permenkumham-no-38-tahun-2018",
            articles=[
                JdihArticle(
                    article_number="Pasal 12",
                    heading="Persyaratan Klaim dan Deskripsi Invensi",
                    text=(
                        "Klaim harus mengungkapkan secara jelas dan singkat inti invensi yang dimintakan perlindungan "
                        "hukum dan didukung sepenuhnya oleh uraian deskripsi serta gambar teknik."
                    ),
                    keywords=["klaim", "deskripsi", "paten sederhana", "pemeriksaan substantif"],
                ),
            ],
        ),
        JdihRegulation(
            doc_id="JDIH-PERMEN-ESDM-2-2024",
            reg_type="Permen",
            reg_number="2",
            year=2024,
            title="Peraturan Menteri ESDM Nomor 2 Tahun 2024 tentang PLTS Atap yang Terhubung pada Jaringan Tenaga Listrik",
            ministry_agency="Kementerian Energi dan Sumber Daya Mineral",
            status="Berlaku",
            enacted_date="2024-01-31",
            summary=(
                "Mengatur ketentuan kuota sistem pembangkit listrik tenaga surya atap, standar teknis "
                "inverter interkoneksi jaringan, serta mekanisme persetujuan operasi paralel dengan PLN."
            ),
            subjects=["energi terbarukan", "plts", "inverter", "microgrid", "ketenagalistrikan"],
            related_regulations=[],
            source_url="https://jdih.esdm.go.id/",
            articles=[
                JdihArticle(
                    article_number="Pasal 15",
                    heading="Standar Teknis Inverter dan Keamanan Interkoneksi Jaringan",
                    text=(
                        "Inverter sistem PLTS yang terhubung ke jaringan tenaga listrik wajib memenuhi standar "
                        "keselamatan, proteksi anti-islanding, dan sinkronisasi frekuensi sistem."
                    ),
                    keywords=["inverter", "microgrid", "renewable energy", "power electronics", "interkoneksi"],
                ),
            ],
        ),
    ]
