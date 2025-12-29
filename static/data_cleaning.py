import requests
import pandas as pd

# -----------------------------------
# EXTRACT (CORE DATA JABAR API)
# -----------------------------------
API_URL = (
    "https://opendata.jabarprov.go.id"
    "/api-backend/bigdata/dinkes/"
    "od_18509_jml_kasus_penyakit_demam_berdarah_dengue_dbd__kabu_v3"
)

response = requests.get(API_URL, timeout=30)
response.raise_for_status()

data_json = response.json()

# Biasanya data ada di key 'data'
df_raw = pd.DataFrame(data_json["data"])

print("Jumlah data mentah:", len(df_raw))

# -----------------------------------
# TRANSFORM
# -----------------------------------
df = df_raw[[
    "nama_kabupaten_kota",
    "jumlah_kasus",
    "tahun"
]].copy()

df.rename(columns={
    "nama_kabupaten_kota": "kabupaten_kota"
}, inplace=True)

df["tahun"] = pd.to_numeric(df["tahun"], errors="coerce")
df["jumlah_kasus"] = pd.to_numeric(df["jumlah_kasus"], errors="coerce")

df["kabupaten_kota"] = (
    df["kabupaten_kota"]
    .str.upper()
    .str.replace("KABUPATEN ", "", regex=False)
    .str.replace("KOTA ", "", regex=False)
    .str.strip()
)

df = df.dropna()
df = df[df["jumlah_kasus"] >= 0]

print("Jumlah data setelah transform:", len(df))

# -----------------------------------
# LOAD
# -----------------------------------
df.to_csv("dbd_jabar_cleaned.csv", index=False)
print("✅ Data berhasil disimpan ke dbd_jabar_cleaned.csv")
