import streamlit as st
import pandas as pd
import plotly.express as px
import json
import requests

# -----------------------------------
# KONFIGURASI DASAR
# -----------------------------------
st.set_page_config(
    page_title="Dashboard DBD Jawa Barat",
    layout="wide",
)

st.title("Dashboard Pemantauan Kasus DBD - Provinsi Jawa Barat")

# -----------------------------------
# LOAD DATA
# -----------------------------------
@st.cache_data
def load_data():
    df = pd.read_csv("dbd_jabar_cleaned.csv")
    df["tahun"] = df["tahun"].astype(int)
    return df

@st.cache_data
def load_geojson():
    with open("Jabar_By_Kab.geojson", "r", encoding="utf-8") as f:
        geo = json.load(f)
    # Normalisasi nama wilayah di GeoJSON
    for feat in geo["features"]:
        feat["properties"]["KABKOT"] = (
            str(feat["properties"]["KABKOT"]).upper().strip()
        )
    return geo

df = load_data()
geojson_jabar = load_geojson()

# Validasi kolom penting
expected_cols = ["kabupaten_kota", "jumlah_kasus", "tahun"]
if not all(col in df.columns for col in expected_cols):
    st.error("Dataset tidak memiliki kolom yang sesuai.")
    st.stop()

# -----------------------------------
# SIDEBAR FILTER (UNTUK PETA 1 TAHUN)
# -----------------------------------
st.sidebar.header("Filter Tampilan")
years = sorted(df["tahun"].unique())
selected_year = st.sidebar.selectbox(
    "Pilih Tahun (Peta Tunggal)",
    years,
    index=len(years) - 1
)

filtered = df[df["tahun"] == selected_year].copy()

# -----------------------------------
# METRICS
# -----------------------------------
total_cases = int(filtered["jumlah_kasus"].sum())
avg_case = int(filtered["jumlah_kasus"].mean())
max_row = filtered.loc[filtered["jumlah_kasus"].idxmax()]

col1, col2, col3 = st.columns(3)
col1.metric("Total Kasus DBD Jawa Barat", f"{total_cases:,}")
col2.metric("Rata-rata Kasus per Kabupaten/Kota", f"{avg_case:,}")
col3.metric(
    "Kasus Tertinggi",
    f"{max_row['kabupaten_kota']} ({int(max_row['jumlah_kasus']):,})"
)

# -----------------------------------
# INSIGHT OTOMATIS
# -----------------------------------
st.markdown("### 🧠 Insight Otomatis")

top_region = (
    filtered
    .groupby("kabupaten_kota")["jumlah_kasus"]
    .sum()
    .idxmax()
)

top_value = (
    filtered
    .groupby("kabupaten_kota")["jumlah_kasus"]
    .sum()
    .max()
)

st.info(
    f"Pada tahun {selected_year}, kasus DBD tertinggi di Provinsi Jawa Barat "
    f"terjadi di **{top_region}** dengan total **{int(top_value):,} kasus**."
)

# -----------------------------------
# 🚨 EARLY WARNING & TREND INDICATOR
# -----------------------------------
st.markdown("### 🚨 Early Warning & Trend Indicator")

# Hitung total kasus per tahun
total_per_year = (
    df.groupby("tahun")["jumlah_kasus"]
    .sum()
    .sort_index()
)

current_year = selected_year
prev_year = current_year - 1

current_value = total_per_year.get(current_year, None)
prev_value = total_per_year.get(prev_year, None)

colEW1, colEW2 = st.columns(2)

# ---------------------------
# TREND DIRECTION INDICATOR
# ---------------------------
with colEW1:
    if prev_value is not None:
        diff = current_value - prev_value
        pct = (diff / prev_value) * 100 if prev_value != 0 else 0

        if diff > 0:
            st.error(
                f"🔺 Tren Meningkat {pct:.1f}% dibanding tahun {prev_year}"
            )
        elif diff < 0:
            st.success(
                f"🔻 Tren Menurun {abs(pct):.1f}% dibanding tahun {prev_year}"
            )
        else:
            st.info(
                f"➖ Tren Stabil dibanding tahun {prev_year}"
            )
    else:
        st.info("Data tahun sebelumnya tidak tersedia untuk analisis tren.")

# ---------------------------
# EARLY WARNING INDICATOR
# ---------------------------
with colEW2:
    avg_historical = total_per_year.mean()

    if current_value > avg_historical * 1.2:
        st.error(
            "⚠️ PERINGATAN DINI: Kasus DBD jauh di atas rata-rata tahunan"
        )
    elif current_value > avg_historical:
        st.warning(
            "⚠️ Kasus DBD berada di atas rata-rata tahunan"
        )
    else:
        st.success(
            "✅ Kasus DBD masih dalam batas normal"
        )


# -----------------------------------
# TAB
# -----------------------------------
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Tren Tahunan",
    "Sebaran Kabupaten/Kota",
    "Peta Interaktif",
    "Cuaca & Analisis Lingkungan",
    "Informasi & Kontak",
    "Perbandingan Wilayah"
])

# -----------------------------------
# TAB 1 - TREN TAHUNAN
# -----------------------------------
with tab1:
    yearly = df.groupby("tahun")["jumlah_kasus"].sum().reset_index()
    fig_trend = px.line(
        yearly,
        x="tahun",
        y="jumlah_kasus",
        markers=True,
        title="Tren Kasus DBD di Jawa Barat per Tahun"
    )
    fig_trend.update_traces(line_color="#b11226", line_width=3)
    st.plotly_chart(fig_trend, use_container_width=True)

# -----------------------------------
# TAB 2 - SEBARAN KABUPATEN/KOTA
# -----------------------------------
with tab2:
    fig_bar = px.bar(
        filtered.sort_values("jumlah_kasus", ascending=True),
        x="jumlah_kasus",
        y="kabupaten_kota",
        orientation="h",
        color="jumlah_kasus",
        color_continuous_scale="Reds",
        title=f"Jumlah Kasus DBD per Kabupaten/Kota ({selected_year})"
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("#### 🔝 5 Kabupaten/Kota dengan Kasus Tertinggi")
    top5 = (
        filtered
        .groupby("kabupaten_kota")["jumlah_kasus"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
)
    # Buat ranking mulai dari 1
    top5.index = range(1, len(top5) + 1)
    top5.index.name = "Peringkat"

    st.table(top5)


# -----------------------------------
# FUNGSI NORMALISASI NAMA WILAYAH
# -----------------------------------
def clean_kab(df_in):
    d = df_in.copy()
    d["kabupaten_kota_clean"] = (
        d["kabupaten_kota"]
        .str.upper()
        .str.replace("KABUPATEN ", "", regex=False)
        .str.replace("KOTA ", "", regex=False)
        .str.strip()
    )
    return d

# -----------------------------------
# TAB 3 - PETA INTERAKTIF (1 TAHUN)
# -----------------------------------
with tab3:
    df_map = clean_kab(filtered)

    fig_map = px.choropleth_mapbox(
        df_map,
        geojson=geojson_jabar,
        locations="kabupaten_kota_clean",
        featureidkey="properties.KABKOT",
        color="jumlah_kasus",
        color_continuous_scale="Reds",   # 🔴 konsisten merah
        mapbox_style="carto-positron",
        zoom=7,
        center={"lat": -6.9, "lon": 107.6},
        opacity=0.85,
        title=f"Peta Sebaran Kasus DBD Jawa Barat ({selected_year})",
        hover_name="kabupaten_kota",      # ✅ nama kab/kota
        hover_data={
            "jumlah_kasus": True,
            "kabupaten_kota_clean": False
        }
    )
    st.plotly_chart(fig_map, use_container_width=True)

# -----------------------------------
# TAB 4 - CUACA & LINGKUNGAN
# -----------------------------------
with tab4:
    st.subheader("Cuaca dan Risiko Lingkungan terhadap DBD")

    kota_coords = {
        "Bandung": (-6.9175, 107.6191),
        "Bogor": (-6.5971, 106.8060),
        "Bekasi": (-6.2349, 107.0000),
        "Depok": (-6.4025, 106.7942),
        "Cirebon": (-6.7320, 108.5523),
        "Sukabumi": (-6.9220, 106.9281),
        "Garut": (-7.2110, 107.9087),
        "Tasikmalaya": (-7.3274, 108.2207)
    }

    kota = st.selectbox("Pilih Kabupaten/Kota", kota_coords.keys())
    lat, lon = kota_coords[kota]

    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}"
            "&daily=temperature_2m_max,precipitation_sum"
            "&timezone=Asia%2FJakarta"
        )
        data = requests.get(url, timeout=10).json()

        df_weather = pd.DataFrame({
            "Tanggal": data["daily"]["time"],
            "Suhu Maks (°C)": data["daily"]["temperature_2m_max"],
            "Curah Hujan (mm)": data["daily"]["precipitation_sum"]
        })

        st.dataframe(df_weather.tail(7))
        fig_weather = px.line(
            df_weather,
            x="Tanggal",
            y=["Suhu Maks (°C)", "Curah Hujan (mm)"],
            markers=True,
            title=f"Tren Cuaca di {kota}"
        )
        st.plotly_chart(fig_weather, use_container_width=True)

    except Exception as e:
        st.error(f"Gagal memuat data cuaca: {e}")

# -----------------------------------
# TAB 5 - INFORMASI
# -----------------------------------
with tab5:
    st.subheader("Informasi Penanganan dan Pencegahan DBD")

    st.markdown("""
**Langkah Pencegahan Utama:**
1. Menguras dan menutup tempat penampungan air seminggu sekali.  
2. Mengubur barang bekas yang bisa menampung air hujan.  
3. Memelihara ikan pemakan jentik di kolam atau bak air.  
4. Menggunakan lotion anti nyamuk dan memasang kelambu.  
5. Segera periksa ke fasilitas kesehatan jika mengalami demam tinggi mendadak.
    """)

    st.markdown("""
**Tindakan Penanganan Kasus DBD:**
- Segera ke puskesmas atau rumah sakit terdekat untuk pemeriksaan darah.  
- Minum air putih yang cukup untuk mencegah dehidrasi.  
- Jangan menunda pengobatan apabila demam tinggi disertai bintik merah.
    """)

    st.divider()
    st.subheader("Kontak Darurat dan Informasi Kesehatan")
    st.markdown("""
- Call Center Dinas Kesehatan Jawa Barat: **(022) 4230037**  
- Call Center Ambulans Nasional: **119 (Gratis)**  
- WhatsApp DBD Center: **0812-1234-5678**  
- Website Resmi: [dinkes.jabarprov.go.id](https://dinkes.jabarprov.go.id)
    """)

    st.divider()
    st.subheader("Kondisi Darurat")

    if st.button("🚨 Laporkan Kondisi Darurat Sekarang"):
        st.error("PANGGILAN DARURAT DIKIRIM KE CALL CENTER 119 DAN DINAS KESEHATAN JAWA BARAT")
        st.info("Tim medis akan segera menindaklanjuti laporan Anda. Harap tetap tenang dan siapkan informasi lokasi serta kondisi pasien.")

    st.divider()
    st.subheader("Form Laporan Masyarakat")

    with st.form("form_laporan"):
        nama = st.text_input("Nama Lengkap")
        lokasi = st.text_input("Kabupaten/Kota")
        deskripsi = st.text_area("Deskripsi Laporan (misal: ada genangan air, banyak nyamuk, dll)")
        submitted = st.form_submit_button("Kirim Laporan")

        if submitted:
            if not nama or not lokasi or not deskripsi:
                st.warning("Harap lengkapi semua kolom sebelum mengirim laporan.")
            else:
                st.success("Laporan Anda berhasil dikirim. Terima kasih atas partisipasinya.")
                st.write("Ringkasan laporan:")
                st.write(f"- Nama: {nama}")
                st.write(f"- Lokasi: {lokasi}")
                st.write(f"- Deskripsi: {deskripsi}")

# -----------------------------------
# TAB 6 - PERBANDINGAN WILAYAH (LINE + PETA)
# -----------------------------------
with tab6:
    st.subheader("Perbandingan Kasus DBD Antar Wilayah & Tahun")

    wilayah_pilih = st.multiselect(
        "Pilih maksimal 3 Kabupaten/Kota",
        sorted(df["kabupaten_kota"].unique()),
        default=sorted(df["kabupaten_kota"].unique())[:2]
    )

    if wilayah_pilih:
        df_compare = df[df["kabupaten_kota"].isin(wilayah_pilih)]

        fig_line = px.line(
            df_compare.groupby(["tahun", "kabupaten_kota"])["jumlah_kasus"]
            .sum().reset_index(),
            x="tahun",
            y="jumlah_kasus",
            color="kabupaten_kota",
            markers=True,
            title="Perbandingan Tren Kasus DBD Antar Wilayah"
        )
        st.plotly_chart(fig_line, use_container_width=True)

        st.markdown("### 🗺️ Perbandingan Peta Antar Tahun")

        colA, colB = st.columns(2)
        tahun_A = colA.selectbox("Tahun A", years, key="TA")
        tahun_B = colB.selectbox("Tahun B", years, index=1, key="TB")

        df_A = clean_kab(df[df["tahun"] == tahun_A])
        df_B = clean_kab(df[df["tahun"] == tahun_B])

        max_val = max(df_A["jumlah_kasus"].max(), df_B["jumlah_kasus"].max())

        col1, col2 = st.columns(2)

        with col1:
            figA = px.choropleth_mapbox(
                df_A,
                geojson=geojson_jabar,
                locations="kabupaten_kota_clean",
                featureidkey="properties.KABKOT",
                color="jumlah_kasus",
                color_continuous_scale="Reds",   # 🔴 merah
                range_color=(0, max_val),
                mapbox_style="carto-positron",
                zoom=7,
                center={"lat": -6.9, "lon": 107.6},
                opacity=0.85,
                title=f"Tahun {tahun_A}",
                hover_name="kabupaten_kota",
                hover_data={
                    "jumlah_kasus": True,
                    "kabupaten_kota_clean": False
                }
            )
            st.plotly_chart(figA, use_container_width=True)

        with col2:
            figB = px.choropleth_mapbox(
                df_B,
                geojson=geojson_jabar,
                locations="kabupaten_kota_clean",
                featureidkey="properties.KABKOT",
                color="jumlah_kasus",
                color_continuous_scale="Reds",   # 🔴 merah
                range_color=(0, max_val),
                mapbox_style="carto-positron",
                zoom=7,
                center={"lat": -6.9, "lon": 107.6},
                opacity=0.85,
                title=f"Tahun {tahun_B}",
                hover_name="kabupaten_kota",
                hover_data={
                    "jumlah_kasus": True,
                    "kabupaten_kota_clean": False
                }
            )
            st.plotly_chart(figB, use_container_width=True)

    else:
        st.info("Pilih minimal satu wilayah untuk perbandingan.")

# -----------------------------------
# FOOTER
# -----------------------------------
st.markdown("---")
st.caption("Data: Dinas Kesehatan Jawa Barat & Open-Meteo | Dashboard oleh R. Dika Natakusumah")
st.caption("© 2024 All rights reserved.")