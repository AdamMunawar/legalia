# Product Requirements Document (PRD) — LEGALIA

## 1. Informasi Proyek

| Atribut | Detail |
| :--- | :--- |
| **Nama Produk** | **LEGALIA** |
| **Jenis Produk** | AI Chatbot Bantuan Hukum Awal (*Legal Aid & Business Compliance Assistant*) |
| **Mata Kuliah** | Sains Data |
| **Kelompok** | LEGALIA |
| **Anggota Tim** | 1. Madda Athia Rahman<br>2. M. Adam Sirojudin<br>3. Omar Hassan Nor |
| **Tanggal Rancangan** | 27 November 2026 |

---

## 2. Ringkasan Eksekutif

**LEGALIA** adalah chatbot berbasis Artificial Intelligence (AI) yang menyediakan layanan bantuan hukum awal bagi pelaku usaha di Indonesia. Aplikasi ini membantu pengguna mengenali persoalan hukum, memahami kedudukan serta hak dan kewajiban hukumnya, menelusuri dasar hukum yang relevan dari sumber resmi, menyusun draf dokumen hukum, hingga mempersiapkan langkah advokasi, penyelesaian sengketa, maupun pemenuhan legalitas usaha.

Aplikasi dirancang menggunakan Python, Streamlit, Google Gemini, dan LangChain dengan pendekatan *Retrieval-Augmented Generation* (RAG) agar setiap jawaban berbasis pada korpus peraturan perundang-undangan dan panduan resmi yang dapat ditelusuri sumbernya.

---

## 3. Latar Belakang & Identifikasi Masalah

### 3.1 Permasalahan Utama
Terdapat kesenjangan akses terhadap keadilan bagi pelaku usaha, khususnya UMKM dan startup. Pengguna sering kali mengetahui bahwa dirinya dirugikan atau membutuhkan kepatuhan legalitas, tetapi belum mampu:
- Mengenali persoalan hukum yang dihadapi secara tepat.
- Memahami kedudukan hukum, hak, dan kewajiban masing-masing pihak.
- Menghubungkan fakta atau kronologi kejadian dengan norma hukum serta prosedur yang berlaku.
- Menentukan alat bukti yang diperlukan, pihak yang bertanggung jawab, lembaga yang berwenang, serta jalur penyelesaian sengketa yang sesuai.

### 3.2 Kondisi & Kendala Saat Ini
Penanganan persoalan hukum secara konvensional menuntut penggalian fakta dan kronologi, pemeriksaan dokumen/bukti, identifikasi hubungan hukum antarpihak, dan penelusuran regulasi terkait (wanprestasi, sengketa pembayaran, hubungan kerja, perlindungan konsumen, kekayaan intelektual, hingga perizinan usaha). Kendala utama yang dihadapi pengguna meliputi:
1. **Biaya konsultan hukum/notaris yang mahal**, tidak terjangkau oleh pelaku usaha mikro/kecil.
2. **Bahasa regulasi dan pasal-pasal yang rumit**, sulit dipahami oleh kalangan non-hukum.
3. **Ketakutan salah langkah (*compliance anxiety*)** saat mengurus perizinan atau menyepakati kontrak.
4. **Informasi hukum di internet yang tersebar dan kedaluwarsa**, berisiko menyebabkan salah langkah, terlewatnya tenggat waktu, atau lemahnya pembuktian.

### 3.3 Solusi yang Ditawarkan
LEGALIA menyediakan layanan bantuan hukum awal yang terstruktur, mudah dipahami (*jargon-free*), dan berbasis sumber terverifikasi untuk membantu pengguna melakukan *legal triage*, menelusuri dasar hukum, menyusun draf kontrak atau dokumen advokasi awal, serta mengarahkan pengguna kepada advokat atau Lembaga Bantuan Hukum (LBH) untuk kasus yang memerlukan pendampingan profesional.

---

## 4. Target Pengguna & Karakteristik

### 4.1 Target Pengguna
- Pelaku Usaha Mikro, Kecil, dan Menengah (UMKM)
- *Founder* & *Co-Founder* Startup
- Direktur & Manajer Operasional Perusahaan (PT/CV)
- *Freelancer* / Kreator Bisnis
- Lembaga Bantuan Hukum (LBH)

### 4.2 Karakteristik Pengguna
- Berorientasi pada efisiensi dan solusi praktis.
- Melek digital (*digital-savvy*), namun minim literasi hukum.
- Sadar biaya (*cost-conscious*).
- Fokus pada pencegahan risiko bisnis dan kepatuhan hukum.

### 4.3 Kebutuhan Utama Pengguna
- Panduan pendirian badan usaha & perizinan (PT, PT Perorangan, CV, NIB/OSS RBA, PIRT/BPOM/Halal).
- Penyusunan dan *review* draf kontrak bisnis (NDA, MoU, perjanjian kerja sama vendor, PKWT/PKWTT).
- Perlindungan Kekayaan Intelektual (HKI: Merek, Hak Cipta).
- Kepatuhan ketenagakerjaan dan perpajakan dasar.
- Mitigasi sengketa awal dan penanganan wanprestasi.

### 4.4 Persona & Gaya Komunikasi Chatbot
- **Profesional namun ramah (*approachable expert*)**.
- **Jelas, terstruktur, dan *actionable***.
- **Bebas jargon hukum (*jargon-free*)** — menerjemahkan bahasa pasal ke bahasa bisnis yang sederhana.
- **Objektif, hati-hati, dan selalu menyertakan *disclaimer* batasan hukum**.

---

## 5. Tujuan Bisnis & Indikator Keberhasilan

### 5.1 Tujuan Utama
Memperluas akses terhadap informasi dan bantuan hukum awal bagi pelaku usaha melalui penyediaan informasi hukum yang mudah dipahami, relevan, dan memiliki sumber referensi yang dapat ditelusuri.

### 5.2 Indikator Keberhasilan (Success Metrics)
Keberhasilan diukur melalui pengujian skenario kasus (ditinjau oleh dosen atau praktisi hukum), pemeriksaan ketepatan rujukan hukum, serta evaluasi pemahaman pengguna sebelum dan sesudah menggunakan chatbot:

| No. | Indikator Keberhasilan | Target yang Diharapkan |
| :-: | :--- | :--- |
| 1 | **Ketepatan identifikasi isu hukum dan arahan penyelesaian** | Minimal **85%** skenario uji dinilai tepat oleh peninjau hukum dalam mengidentifikasi isu, hak & kewajiban, serta jalur penyelesaian. |
| 2 | **Validitas dan relevansi dasar hukum** | **100%** rujukan yang dicantumkan dapat ditelusuri ke sumbernya dan minimal **90%** dinilai relevan serta berlaku untuk konteks kasus yang diuji. |
| 3 | **Peningkatan pemahaman dan kesiapan pengguna mengambil langkah hukum** | Minimal **80%** pengguna uji menunjukkan peningkatan skor pemahaman dan mampu menyebutkan langkah berikutnya beserta dokumen atau bukti yang diperlukan. |

---

## 6. Ruang Lingkup & Kebutuhan Fungsional

| No. | Fitur Utama | Deskripsi & Fungsi | Alasan Dibutuhkan |
| :-: | :--- | :--- | :--- |
| 1 | **Legal Triage & Pemetaan Kronologi** | Memandu pengguna menceritakan duduk perkara secara bertahap untuk menyusun ringkasan kronologi, memetakan hubungan hukum antarpihak, mengklasifikasikan jenis sengketa, dan menentukan unsur yang harus dibuktikan. | Pengguna sering mengetahui dirinya dirugikan, tetapi kesulitan merangkai fakta menjadi isu hukum yang jelas serta menentukan pihak yang bertanggung jawab. |
| 2 | **Penelusuran Dasar Hukum Terverifikasi (RAG)** | Menghubungkan fakta kasus pengguna dengan korpus peraturan perundang-undangan Indonesia yang berlaku dan menerjemahkan pasal-pasalnya ke dalam bahasa bisnis yang sederhana (*jargon-free*). | Mengatasi kerumitan bahasa regulasi, mencegah pengguna terjebak informasi kadaluarsa, dan memberikan kepastian dasar hukum atas hak serta kewajibannya. |
| 3 | **Asisten Drafting & Review Kontrak** | Membantu menyusun draf perjanjian bisnis sederhana (NDA, MoU, kontrak vendor, PKWT/PKWTT) sesuai parameter pengguna serta mengidentifikasi klausul berisiko pada draf yang diunggah. | Pelaku UMKM dan startup memiliki anggaran terbatas untuk menyewa konsultan hukum konvensional sehingga rentan salah langkah saat menyepakati perjanjian. |
| 4 | **Navigator Perizinan & Kekayaan Intelektual (HKI)** | Memberikan panduan langkah demi langkah dan *checklist* persyaratan pendirian badan usaha (PT, PT Perorangan, CV), pengurusan NIB/izin edar (OSS RBA, BPOM, Halal), serta pendaftaran merek/hak cipta. | Mengurangi rasa takut salah langkah (*compliance anxiety*) dan melindungi aset merek maupun legalitas usaha agar terhindar dari sanksi administratif atau klaim pihak lain. |
| 5 | **Generator Dokumen Advokasi & Rujukan Profesional** | Menyusun draf surat peringatan/somasi awal, pengaduan, dan daftar alat bukti yang perlu dikumpulkan, serta memberikan opsi jalur penyelesaian sengketa dan rujukan ke advokat/LBH untuk kasus kompleks. | Membantu pengguna mempersiapkan langkah hukum awal secara terstruktur serta memastikan kasus kompleks tetap mendapat penanganan profesional. |

---

## 7. Contoh Skenario Penggunaan (*Use Cases*)

| No. | Contoh Pertanyaan Pengguna | Informasi yang Dibutuhkan Chatbot |
| :-: | :--- | :--- |
| 1 | *"Saya memiliki pelanggan yang belum membayar tagihan sesuai kesepakatan. Apa langkah hukum yang dapat saya lakukan?"* | Ketentuan hukum wanprestasi, hak dan kewajiban para pihak, bukti transaksi, isi perjanjian, serta prosedur penyelesaian sengketa. |
| 2 | *"Saya ingin membuat kontrak kerja sama dengan vendor. Apa saja klausul yang harus dicantumkan agar bisnis saya terlindungi?"* | Struktur dan jenis kontrak kerja sama, klausul penting, hak dan kewajiban para pihak, ketentuan wanprestasi, serta contoh template perjanjian yang relevan. |
| 3 | *"Saya ingin mendirikan usaha secara resmi. Bagaimana cara mendapatkan NIB dan menentukan KBLI yang sesuai?"* | Persyaratan pendirian badan usaha, prosedur pendaftaran melalui OSS RBA, ketentuan NIB, klasifikasi KBLI, serta peraturan perizinan berusaha yang berlaku. |
| 4 | *"Bagaimana cara mendaftarkan merek dagang agar tidak digunakan atau diklaim oleh pihak lain?"* | Ketentuan perlindungan merek, persyaratan pendaftaran, klasifikasi kelas merek, prosedur pengajuan melalui DJKI, serta informasi pemeriksaan merek melalui PDKI. |
| 5 | *"Saya merasa dirugikan oleh mitra bisnis dan ingin mengirimkan surat somasi. Bagaimana cara menyusunnya dan bukti apa saja yang harus disiapkan?"* | Dasar hukum somasi, persyaratan dan struktur surat somasi, kronologi kejadian, dokumen atau alat bukti yang diperlukan, serta alternatif penyelesaian sengketa dan rujukan LBH. |

---

## 8. Kebutuhan Data & Basis Pengetahuan (*Knowledge Base*)

### 8.1 Inventaris Sumber Data
Seluruh dokumen basis pengetahuan didominasi oleh dokumen berbahasa Indonesia dari sumber resmi pemerintah dan kurasi internal:

| No. | Nama Dokumen / Sumber | Asal Data | Format | Ketersediaan |
| :-: | :--- | :--- | :--- | :--- |
| 1 | **UU Cipta Kerja & PP Turunannya** (UU No. 6/2023, PP No. 5/2021 Perizinan Berbasis Risiko, PP No. 7/2021 Kemudahan UMKM, PP No. 35/2021 PKWT & PHK) | JDIHN / Peraturan.go.id | PDF | Publik (Open Access) |
| 2 | **KUHPerdata Buku III & UU Perseroan Terbatas** (UU No. 40/2007 beserta perubahannya terkait kontrak, wanprestasi, dan pendirian PT/PT Perorangan) | JDIHN Kemenkumham / Portal Legislasi Resmi | PDF | Publik (Open Access) |
| 3 | **UU Perlindungan Konsumen & UU Kekayaan Intelektual** (UU No. 8/1999, UU No. 20/2016 tentang Merek, UU No. 28/2014 tentang Hak Cipta) | JDIHN Kemenkumham & DJKI | PDF | Publik (Open Access) |
| 4 | **Buku Panduan & Modul Teknis Perizinan OSS RBA serta Pendaftaran HKI** (NIB, KBLI, izin edar PIRT/BPOM/Halal, alur permohonan merek) | Portal OSS (BKPM), BPOM, BPJPH, DJKI | PDF, HTML / Web | Publik (Open Access) |
| 5 | **PERMA No. 4 Tahun 2019** tentang Tata Cara Penyelesaian Gugatan Sederhana & Panduan Mediasi | Mahkamah Agung RI, BPSK, BANI | PDF | Publik (Open Access) |
| 6 | **Repositori Templat Kontrak Bisnis & Draf Surat Advokasi Awal** (NDA, MoU, kontrak vendor, PKWT/PKWTT, somasi awal) | Kementerian Ketenagakerjaan & Kurasi Internal Tim | DOCX, Markdown / TXT | Internal / Kurasi Terbatas |
| 7 | **Direktori Lembaga Bantuan Hukum (LBH) Terakreditasi & Kontak Instansi Pengaduan** | Badan Pembinaan Hukum Nasional (BPHN) Kemenkumham | CSV, JSON / Web | Publik (Open Access) |

### 8.2 Manajemen Kualitas Data & Mitigasi Risiko
| No. | Potensi Permasalahan Data | Dampak terhadap Chatbot | Solusi / Penanganan |
| :-: | :--- | :--- | :--- |
| 1 | **Data tidak terbaca / hasil scan** | Chatbot kesulitan mengekstrak informasi sehingga jawaban tidak lengkap atau kurang akurat. | Menerapkan OCR untuk konversi ke teks yang dapat diproses dan memverifikasi hasil ekstraksinya. |
| 2 | **Informasi tidak lengkap** | Penjelasan hukum kurang menyeluruh karena pasal, syarat, atau prosedur hilang. | Melengkapi dokumen dari sumber resmi dan memeriksa kelengkapan isi sebelum masuk ke basis pengetahuan. |
| 3 | **Informasi sudah tidak relevan** | Jawaban mengacu pada peraturan lama yang sudah dicabut/diubah. | Memprioritaskan regulasi terbaru dari sumber resmi, memeriksa status keberlakuan, dan memperbarui basis pengetahuan secara berkala. |
| 4 | **Format dokumen beragam** | Ekstraksi data lebih sulit karena perbedaan struktur (PDF, HTML, DOCX, CSV, JSON, Markdown, TXT). | Melakukan *preprocessing*, pembersihan teks, dan konversi ke format teks terstruktur sebelum diindeks ke sistem RAG. |
| 5 | **Sumber informasi tidak konsisten** | Jawaban berpotensi bertentangan antar-sumber. | Mengutamakan sumber resmi pemerintah/otoritas, melakukan verifikasi silang, dan mencantumkan sumber referensi di setiap jawaban. |

---

## 9. Arsitektur Teknis & Rencana Implementasi

### 9.1 *Tech Stack*
- **Bahasa Pemrograman**: Python
- **Framework Antarmuka (UI)**: Streamlit (memanfaatkan komponen chat seperti `st.chat_input()`, `st.chat_message()`, dan manajemen memori sesi `st.session_state`)
- **Model AI (LLM)**: Google Gemini
- **Framework Integrasi & Orchestration**: LangChain
- **Metode Pengetahuan**: *Retrieval-Augmented Generation* (RAG)

### 9.2 Alur Kerja Aplikasi
1. Pengguna memasukkan pertanyaan atau menceritakan permasalahan hukum melalui antarmuka chat Streamlit.
2. Riwayat percakapan dikelola dalam sesi (`st.session_state`) untuk menjaga konteks percakapan.
3. Sistem memproses kueri pengguna dan melakukan pencarian informasi yang relevan pada korpus hukum terverifikasi menggunakan arsitektur **RAG**.
4. Konteks hukum yang ditemukan bersama `SystemMessage` (peran, batasan, gaya bahasa *jargon-free*, dan instruksi *disclaimer*) dan riwayat percakapan dikirimkan ke **Google Gemini** melalui **LangChain**.
5. Jawaban yang dihasilkan ditampilkan kepada pengguna melalui antarmuka chatbot dengan menyertakan referensi dasar hukum yang relevan.

---

## 10. Batasan Sistem & Risiko (*Limitations & Risks*)

1. **Bukan Pengganti Konsultasi Hukum Profesional**: LEGALIA hanya berfungsi sebagai layanan bantuan hukum awal. Untuk perkara kompleks atau yang membutuhkan perwakilan hukum resmi, pengguna diarahkan ke advokat atau LBH terakreditasi.
2. **Dinamika Peraturan Perundang-undangan**: Perubahan atau pencabutan peraturan dapat memengaruhi relevansi jawaban jika basis pengetahuan belum diperbarui.
3. **Risiko Ketidaktepatan AI (*Hallucination*)**: Model generatif berpotensi menghasilkan interpretasi yang keliru apabila konteks RAG tidak mencukupi atau dokumen sumber memiliki kualitas ekstraksi yang rendah.
4. **Keterbatasan Akses & Kualitas Dokumen**: Beberapa dokumen hukum berbentuk hasil pindaian (*scan*) atau memiliki kelengkapan yang bervariasi sehingga membutuhkan kurasi dan *preprocessing* yang ketat.
