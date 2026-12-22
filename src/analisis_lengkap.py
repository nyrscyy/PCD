# -*- coding: utf-8 -*-
# Sumber semua sel kode notebook. Jangan sunting salah satu tanpa menyinkronkan yang lain.

# %% 0. Persiapan runtime dan konfigurasi
import os, sys, importlib.util, subprocess, csv, json, math, hashlib, zipfile, shutil
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from PIL import Image as PILImage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from IPython.display import Image as DisplayImage, Markdown, display as ipy_display
from IPython import get_ipython
from io import BytesIO

IN_COLAB = importlib.util.find_spec("google.colab") is not None if importlib.util.find_spec("google") else False
if IN_COLAB and importlib.util.find_spec("pyproj") is None:
    subprocess.check_call([sys.executable,"-m","pip","install","-q","pyproj"])

# Pastikan display tidak bergantung pada variabel tersembunyi milik notebook.
# Di terminal, tabel tetap dicetak dan gambar disimpan sebagai PNG.
def display(value):
    if get_ipython() is not None:
        ipy_display(value)
    elif isinstance(value, pd.DataFrame):
        print(value.to_string(index=False, max_rows=20, max_cols=15))
    elif isinstance(value, Markdown):
        print(value.data)
    elif not isinstance(value, DisplayImage):
        print(value)

_default_base = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path.cwd()
BASE = Path(os.environ["PCD_WORK"]).expanduser().resolve() if os.environ.get("PCD_WORK") else (Path("/content/PCD_Kel8_final") if IN_COLAB else _default_base)
BASE.mkdir(parents=True, exist_ok=True)
DATA_DIR=BASE/"data"
DATA_DIR.mkdir(exist_ok=True)
OUT=BASE/"output"
GAMBAR_DIR=OUT/"gambar"
TABEL_DIR=OUT/"tabel_laporan"
VALIDASI_DIR=OUT/"validasi"
BUKTI_DIR=OUT/"bukti"
ARSIP_DIR=BASE/"arsip"
GEOTIFF_DIR=ARSIP_DIR/"geotiff"
EKSTRAKSI_DIR=ARSIP_DIR/"data_mentah_ekstraksi"
for _dir in (OUT,GAMBAR_DIR,TABEL_DIR,VALIDASI_DIR,BUKTI_DIR,GEOTIFF_DIR,EKSTRAKSI_DIR):
    _dir.mkdir(parents=True,exist_ok=True)

# Parameter utama sama dengan PPT dan versi ZIP sinkronisasi.
DELTA_DB=-3.0
MIN_PIXELS=20
MEDIAN_SIZE=5
RES_M=10.0
EVENT="banjir_20261031"
METHODS=("Backscatter Difference","Otsu air baru")
DATES=[("kering_20260808","Kering 8 Agu"),("kering_20260820","Kering 20 Agu"),
       ("kering_20260901","Kering 1 Sep"),("kering_20260913","Kering 13 Sep"),
       ("sebelum_20261025","Sebelum 25 Okt"),("banjir_20261031","Pengamatan 31 Okt"),
       ("surut_20261106","Pasca 6 Nov")]
EXPECTED_SHA256={'banjir_20261031.npy': '9924ca0867eea514e35265503fb7abe59eea16f3ef550f9f26afc7c040cc5732', 'kering_20260808.npy': 'd4705083a9b79fad8ccadc885f7f4ab1fbaa5d9c146fdce331b95b4913a32276', 'kering_20260820.npy': '6b2d2c1bc17d17644c0831a80cae74017707e9d3c4208af1993701a21f9d20cb', 'kering_20260901.npy': '1fd68a89fff53833915a4eed51c7c99cc0c11ae42a30dd40383726e6ee33f83b', 'kering_20260913.npy': 'fdd1800707640ab82098036d185f91f96fa8c3672c7e864054523fc7c25b2cc6', 'sebelum_20261025.npy': '5532423d98d6630afa34509039f3500ea53495380756f9cc73a38a3c383962cf', 'surut_20261106.npy': '5a1533b0affd52a2cbe1777dd730078e3add16a9eb838525bdf27d26bc0d4dcc'}

# Opsi tambahan. Default tidak memerlukan internet untuk analisis.
MODE_AOI="BBOX" # "BBOX": cocok dengan PPT; "ADMIN": wajib AOI riil.
COBA_UNDUH_AOI_BNPB=False # aktifkan jika ingin mencoba layanan resmi InaRISK.
FILE_AOI="" # contoh: "/content/aoi_delitua.geojson"
SUMBER_AOI="" # wajib untuk AOI manual; tulis institusi, tanggal dan URL.
FILE_VALIDASI="" # contoh: "/content/validasi_independen.csv"
FILE_MASK_REFERENSI="" # contoh: "/content/referensi.npy" (0/1/255, grid sama)
SUMBER_MASK_REFERENSI="" # sumber, tanggal, metode registrasi
PAKAI_GOOGLE_DRIVE=False # jika dataset belum ada, coba mount Drive; jika tidak gunakan Upload
AUTO_DOWNLOAD=True # True bila ingin langsung mengunduh ZIP hasil di akhir.

def tampilkan_gambar(path, max_width=1050):
    with PILImage.open(path) as img:
        img=img.convert("RGB")
        if img.width>max_width: img.thumbnail((max_width,2000),PILImage.Resampling.LANCZOS)
        buf=BytesIO();img.save(buf, format="PNG")
    if get_ipython() is not None:
        display(DisplayImage(data=buf.getvalue(),format="png"))
    else:
        print("Gambar:",path)

print("Runtime:", "Google Colab" if IN_COLAB else "Python lokal untuk pengujian")
print("Folder kerja:", BASE)
EXTRA_SHA256={'metadata_dataset.json': '00c95b70835e7d286325ecaeb2b2a07c881eafb4094366ddcfae845d2042e56f', 'study_bbox.geojson': 'e373bcf771067bccd10121875261495eecb432932932fdb76ac2f7d0139b8f30', 'ne_110m_admin_0_countries.geojson': '6866c877d39cba9c357620878839b336d569f8c662d3cfab4cb1dbe2d39c977f', 'sumber_data.json': 'f9357d57e6078705a1e2ed833da120ca87016a8c6327fe9d70729050ca0575b7'}
# Hash untuk peta dan metadata menambah transparansi sumber; tujuh NPY tetap asli.

# %% 1. Akuisisi data dan pemeriksaan integritas
ZIP_NAME="PCD_Kel8_Data_Colab_Sesuai_Laporan.zip"
expected_inputs={**EXPECTED_SHA256,**EXTRA_SHA256}
allowed=set(expected_inputs)
custom=os.environ.get("PCD_DATA_ZIP")
choices=([Path(custom)] if custom else [])+[BASE/ZIP_NAME,Path.cwd()/ZIP_NAME,Path("/content")/ZIP_NAME,Path("/content/drive/MyDrive")/ZIP_NAME]
dataset_zip=next((p for p in choices if p.is_file()),None)
local_complete=all((DATA_DIR/name).is_file() for name in allowed)
if not local_complete or custom:
    if dataset_zip is None and IN_COLAB and PAKAI_GOOGLE_DRIVE:
        from google.colab import drive
        drive.mount("/content/drive")
        candidate=Path("/content/drive/MyDrive")/ZIP_NAME
        if candidate.is_file():dataset_zip=candidate
    if dataset_zip is None and IN_COLAB:
        from google.colab import files
        print("Unggah file",ZIP_NAME)
        uploaded=files.upload()
        matches=[Path(name) for name in uploaded if name.lower().endswith(".zip")]
        if len(matches)!=1:raise ValueError("Unggah tepat satu ZIP dataset, bukan ZIP hasil.")
        dataset_zip=matches[0]
    if dataset_zip is None:
        raise FileNotFoundError("Folder data belum lengkap. Ekstrak paket VS Code atau tetapkan PCD_DATA_ZIP.")
    with zipfile.ZipFile(dataset_zip) as z:
        lookup={}
        for member in z.infolist():
            name=Path(member.filename).name
            if not member.is_dir() and name in allowed:
                if name in lookup:raise ValueError("File dataset duplikat: "+name)
                lookup[name]=member
        if set(lookup)!=allowed:raise ValueError("ZIP dataset belum lengkap: "+str(allowed-set(lookup)))
        # Validasi semua byte sebelum menulis; hindari path traversal dan data salah.
        payloads={name:z.read(member) for name,member in lookup.items()}
        for name,payload in payloads.items():
            if hashlib.sha256(payload).hexdigest()!=expected_inputs[name]:raise ValueError(f"Hash tidak cocok: {name}")
        for name,payload in payloads.items():(DATA_DIR/name).write_bytes(payload)
for name,digest in expected_inputs.items():
    if hashlib.sha256((DATA_DIR/name).read_bytes()).hexdigest()!=digest:
        raise ValueError(f"Hash tidak cocok: {name}. Gunakan dataset asli yang disediakan.")
dataset_metadata=json.loads((DATA_DIR/"metadata_dataset.json").read_text(encoding="utf-8"))
records=[]
arr={}
for scene,title in DATES:
    name=scene+".npy"; path=DATA_DIR/name
    array=np.load(path,allow_pickle=False)
    if array.shape!=(404,459,2) or array.dtype!=np.float32:raise ValueError(f"Dimensi/dtype tidak cocok: {name}")
    arr[scene]=array
    records.append({"scene":scene,"fase":title,"shape":str(array.shape),"dtype":str(array.dtype),
                    "noData_dataMask_pct":float((array[...,1]<=0).mean()*100),"hash_ok":True})
display(pd.DataFrame(records))
product_meta=pd.DataFrame(dataset_metadata["records"])[["file","date_from_filename","product_id","actual_acquisition_utc","sha256"]]
product_meta.to_csv(BUKTI_DIR/"template_metadata_produk.csv",index=False)
print("7/7 NPY identik dengan data sumber; 4/4 berkas metadata/peta juga cocok SHA-256.")
shutil.copyfile(DATA_DIR/"sumber_data.json",BUKTI_DIR/"sumber_data.json")
print("Sumber: metadata_dataset.json dan sumber_data.json; ID produk/jam aktual tetap belum diketahui.")

# %% 1.1 Opsi unduh ulang Sentinel-1 dari CDSE (tidak dijalankan default)
"""Grid spasial rekonstruksi dari BBox skrip akuisisi asli.
Koordinat keluaran bukan batas administratif; ketelitian georeferensi perlu dicek
terhadap metadata GeoTIFF asli. pyproj dipakai jika tersedia; pada Linux tersedia
fallback PROJ system (opsional), tanpa mengunduh atau menjalankan program luar.
"""
import ctypes as C
import ctypes.util
import numpy as np
import json
from pathlib import Path

BBOX_WGS84=(98.762798,3.498,98.804083,3.534581)
EPSG="EPSG:32647"


def transform_xy(x,y,source="EPSG:4326",target=EPSG):
    try:
        from pyproj import Transformer
    except ImportError:
        Transformer=None
    if Transformer:
        return Transformer.from_crs(source,target,always_xy=True).transform(x,y)
    # PROJ C API fallback untuk lingkungan dengan libproj tetapi tanpa pyproj.
    # API proj_trans_generic beroperasi pada array x/y float64.
    libpath=ctypes.util.find_library("proj")
    if not libpath:
        raise ImportError("Instal pyproj: python -m pip install pyproj")
    lib=C.CDLL(libpath)
    ptr=C.c_void_p
    lib.proj_context_create.restype=ptr
    lib.proj_context_destroy.argtypes=[ptr]
    lib.proj_create_crs_to_crs.argtypes=[ptr,C.c_char_p,C.c_char_p,ptr]
    lib.proj_create_crs_to_crs.restype=ptr
    lib.proj_normalize_for_visualization.argtypes=[ptr,ptr]
    lib.proj_normalize_for_visualization.restype=ptr
    lib.proj_destroy.argtypes=[ptr]
    lib.proj_trans_generic.argtypes=[ptr,C.c_int,C.POINTER(C.c_double),C.c_size_t,C.c_size_t,
                                     C.POINTER(C.c_double),C.c_size_t,C.c_size_t,
                                     ptr,C.c_size_t,C.c_size_t,ptr,C.c_size_t,C.c_size_t]
    lib.proj_trans_generic.restype=C.c_size_t
    bx,by=np.broadcast_arrays(np.asarray(x,dtype=float),np.asarray(y,dtype=float))
    shape=bx.shape; a=np.ascontiguousarray(bx).copy().ravel();b=np.ascontiguousarray(by).copy().ravel()
    ctx=lib.proj_context_create()
    p=lib.proj_create_crs_to_crs(ctx,source.encode(),target.encode(),None)
    if not p:
        lib.proj_context_destroy(ctx)
        raise ValueError(f"Transform tidak tersedia: {source} -> {target}")
    norm=lib.proj_normalize_for_visualization(ctx,p)
    try:
        if not norm:
            raise ValueError("Normalisasi PROJ gagal")
        done=lib.proj_trans_generic(norm,1,a.ctypes.data_as(C.POINTER(C.c_double)),8,a.size,
                                    b.ctypes.data_as(C.POINTER(C.c_double)),8,b.size,
                                    None,0,0,None,0,0)
        if done!=a.size or not np.isfinite(a).all() or not np.isfinite(b).all():
            raise ValueError("Koordinat tidak dapat diproyeksikan")
    finally:
        if norm:lib.proj_destroy(norm)
        lib.proj_destroy(p)
        lib.proj_context_destroy(ctx)
    if shape==():return float(a[0]),float(b[0])
    return a.reshape(shape),b.reshape(shape)


def projected_bounds():
    x0,y0=transform_xy(*BBOX_WGS84[:2])
    x1,y1=transform_xy(*BBOX_WGS84[2:])
    return float(x0),float(y0),float(x1),float(y1)


def centers(shape,rows,cols):
    h,w=shape;x0,y0,x1,y1=projected_bounds()
    return x0+(np.asarray(cols)+.5)*(x1-x0)/w,y1-(np.asarray(rows)+.5)*(y1-y0)/h


def sample_lonlat(shape,rows,cols):
    x,y=centers(shape,rows,cols)
    return transform_xy(x,y,EPSG,"EPSG:4326")


def bbox_geojson(path):
    x0,y0,x1,y1=BBOX_WGS84
    geo={"type":"FeatureCollection","features":[{"type":"Feature","properties":{
        "nama":"Bingkai studi BBox Deli Tua (bukan batas administratif)",
        "sumber":"Koordinat BBox dari skrip akuisisi proyek"},
        "geometry":{"type":"Polygon","coordinates":[[[x0,y0],[x1,y0],[x1,y1],[x0,y1],[x0,y0]]]}}]}
    Path(path).write_text(json.dumps(geo,ensure_ascii=False,indent=2),encoding="utf-8")


def points_geojson(path, rows, shape):
    """Ekspor titik kandidat ke WGS84, dengan georeferensi rekonstruksi."""
    lon,lat=sample_lonlat(shape,[r["baris_y"] for r in rows],[r["kolom_x"] for r in rows])
    feat=[]
    for row,x,y in zip(rows,lon,lat):
        feat.append({"type":"Feature","properties":dict(row,georeferensi="BBox rekonstruksi; belum diverifikasi"),
                     "geometry":{"type":"Point","coordinates":[float(x),float(y)]}})
    Path(path).write_text(json.dumps({"type":"FeatureCollection","features":feat},ensure_ascii=False),encoding="utf-8")

# %% 1.1 Opsi unduh ulang Sentinel-1 dari CDSE (tidak dijalankan default)
EVALSCRIPT="""
//VERSION=3
function setup() {
  return {input: [{bands: ["VV", "dataMask"]}],
          output: {bands: 2, sampleType: "FLOAT32"}};
}
function evaluatePixel(s) { return [s.VV, s.dataMask]; }
"""


def get_secret(name):
    value=os.environ.get(name)
    if not value:
        try:
            from google.colab import userdata
            value=userdata.get(name)
        except Exception:
            value=None
    if not value:
        raise RuntimeError(f"Isi {name} pada environment atau Colab Secrets terlebih dahulu.")
    return value

def download(data_dir,force=False):
    # Hanya dibutuhkan untuk download, bukan analisis offline.
    try:
        from sentinelhub import SHConfig,DataCollection,SentinelHubRequest,BBox,CRS,MimeType,bbox_to_dimensions
    except ImportError as e:
        raise RuntimeError("Instal requirements-acquisition.txt untuk download CDSE") from e
    config=SHConfig()
    config.sh_client_id=get_secret("CDSE_ID")
    config.sh_client_secret=get_secret("CDSE_SECRET")
    config.sh_base_url="https://sh.dataspace.copernicus.eu"
    config.sh_token_url="https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
    data_dir=Path(data_dir);data_dir.mkdir(parents=True,exist_ok=True)
    aoi=BBox(BBOX_WGS84,crs=CRS.WGS84).transform(CRS(32647))
    size=bbox_to_dimensions(aoi,resolution=10)
    s1=DataCollection.SENTINEL1_IW.define_from("s1_cdse",service_url=config.sh_base_url)
    records=[]
    for name,_ in DATES:
        dst=data_dir/f"{name}.npy"
        date=name[-8:];date=f"{date[:4]}-{date[4:6]}-{date[6:]}"
        interval=(date+"T23:00:00Z",date+"T23:30:00Z")
        record={"scene":name,"requested_interval_utc":interval,"orbit_requested":"DESCENDING",
                "backCoeff":"SIGMA0_ELLIPSOID","orthorectify":True,"dem":"COPERNICUS_30",
                "product_id":None,"actual_acquisition_utc":None}
        if dst.exists() and not force:
            record["status"]="file sudah ada; metadata produk belum diverifikasi"
        else:
            request=SentinelHubRequest(evalscript=EVALSCRIPT,
                input_data=[SentinelHubRequest.input_data(data_collection=s1,time_interval=interval,
                    other_args={"dataFilter":{"orbitDirection":"DESCENDING"},
                        "processing":{"backCoeff":"SIGMA0_ELLIPSOID","orthorectify":True,"demInstance":"COPERNICUS_30"}})],
                responses=[SentinelHubRequest.output_response("default",MimeType.TIFF)],
                bbox=aoi,size=size,config=config,data_folder=str(data_dir/"raw_cdse"/name))
            arr=request.get_data(save_data=True)[0]
            if arr.ndim!=3 or arr.shape[2]!=2 or not np.any(arr[...,1]>0):
                raise RuntimeError(f"Scene tidak memiliki data valid: {name}; periksa interval/orbit di CDSE")
            tmp=dst.with_suffix(".tmp.npy");np.save(tmp,arr);tmp.replace(dst)
            record["status"]="diunduh; ID produk/jam aktual perlu dicatat dari metadata CDSE"
            record["shape"]=list(arr.shape)
        records.append(record);print(name,record["status"])
    (data_dir/"metadata_akuisisi.json").write_text(json.dumps({"bbox_wgs84":BBOX_WGS84,
                "projected_size_requested":list(size),"records":records},indent=2),encoding="utf-8")
# Jangan aktifkan kecuali punya kredensial dan ingin melakukan akuisisi ulang.
UNDUH_ULANG_CDSE=False
if UNDUH_ULANG_CDSE:
    if importlib.util.find_spec("sentinelhub") is None:
        subprocess.check_call([sys.executable,"-m","pip","install","-q","sentinelhub"])
    download(BASE/"unduhan_cdse",force=False)
else:
    print("Akuisisi online dilewati; menggunakan NPY asli terverifikasi.")

# %% 2. Penetapan AOI dan eksplorasi citra
def to_db(arr):
    if arr.ndim != 3 or arr.shape[-1] != 2:
        raise ValueError("Array harus berbentuk (tinggi, lebar, 2): VV dan dataMask")
    vv = arr[..., 0]
    valid = (arr[..., 1] > 0) & np.isfinite(vv) & (vv >= 0)
    return np.where(valid, 10 * np.log10(np.clip(vv, 1e-6, None)), np.nan)

def polygon_mask(path, shape):
    """Rasterisasi GeoJSON WGS84 ke grid UTM 47N sesuai BBox pada skrip asli.
    Membutuhkan pyproj atau PROJ sistem. Tidak mengklaim poligon jika file tidak ada.
    """
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    x0,y0,x1,y1=projected_bounds()
    h, w = shape
    # Rasterisasi pada koordinat pusat piksel: uji pusat piksel terhadap poligon.
    # matplotlib.path menyediakan point-in-polygon untuk eksterior dan lubang.
    from matplotlib.path import Path as MplPath
    cols, rows = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5)
    pts = np.column_stack((x0 + cols.ravel() * (x1-x0)/w,
                           y1 - rows.ravel() * (y1-y0)/h))
    del cols, rows
    def geometries(g):
        typ = g.get("type")
        if typ == "FeatureCollection":
            for f in g["features"]:
                yield from geometries(f)
        elif typ == "Feature":
            if g.get("geometry"):
                yield from geometries(g["geometry"])
        elif typ == "GeometryCollection":
            for sub in g["geometries"]:
                yield from geometries(sub)
        elif typ == "Polygon":
            yield g["coordinates"]
        elif typ == "MultiPolygon":
            yield from g["coordinates"]
        else:
            raise ValueError(f"Tipe geometri tidak didukung: {typ}")
    def ring_inside(ring):
        xy = np.asarray(ring, dtype=float)
        if xy.ndim != 2 or xy.shape[1] < 2 or xy.shape[0] < 4 or not np.array_equal(xy[0,:2], xy[-1,:2]):
            raise ValueError("Ring poligon tidak valid")
        x, y = transform_xy(xy[:,0], xy[:,1])
        return MplPath(np.column_stack((x,y)), closed=True).contains_points(pts)
    mask = np.zeros(h*w, dtype=bool)
    for polygon in geometries(doc):
        interior = ring_inside(polygon[0])
        for hole in polygon[1:]:
            interior &= ~ring_inside(hole)
        mask |= interior
    if not mask.any():
        raise ValueError("Poligon AOI tidak beririsan dengan bingkai citra; periksa CRS/koordinat")
    return mask.reshape(shape)

def locate(root, name):
    for path in (root / f"{name}.npy", root / "data" / f"{name}.npy"):
        if path.is_file():
            return path
    raise FileNotFoundError(f"Data tidak ditemukan: {name}.npy (di {root} atau {root/'data'})")

def write_csv(path, rows, fields):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

def smooth(x, size=5):
    if size<1 or size%2==0:
        raise ValueError("Ukuran median harus ganjil positif")
    valid = np.isfinite(x)
    if not np.any(valid):
        raise ValueError("Citra tidak memiliki piksel valid")
    y = ndi.median_filter(np.where(valid, x, np.nanmedian(x)), size=size)
    return np.where(valid, y, np.nan)

def otsu_threshold(values, bins=256):
    """Ambang Otsu: maksimum variansi antara dua kelas histogram."""
    values = np.asarray(values)
    values = values[np.isfinite(values)]
    if values.size < 2 or values.min() == values.max():
        raise ValueError("Otsu memerlukan minimal dua nilai intensitas berbeda")
    hist, edges = np.histogram(values, bins=bins)
    centers = (edges[:-1] + edges[1:]) / 2
    weight = np.cumsum(hist, dtype=float)
    weighted = np.cumsum(hist * centers, dtype=float)
    total = weight[-1]
    valid = (weight[:-1] > 0) & (weight[:-1] < total)
    variance = np.full(bins - 1, -np.inf)
    w0 = weight[:-1][valid]
    w1 = total - w0
    mean0 = weighted[:-1][valid] / w0
    mean1 = (weighted[-1] - weighted[:-1][valid]) / w1
    variance[valid] = w0 * w1 * (mean0 - mean1) ** 2
    return float(edges[int(np.argmax(variance)) + 1])

def clean(mask, min_pixels=MIN_PIXELS):
    """Penghapusan komponen kecil: 4-konektivitas; label akhir: 8-konektivitas."""
    lab, _ = ndi.label(mask, structure=ndi.generate_binary_structure(2, 1))
    keep = np.bincount(lab.ravel()) >= min_pixels
    keep[0] = False
    cleaned = keep[lab]
    components, count = ndi.label(cleaned, structure=ndi.generate_binary_structure(2, 2))
    return cleaned, components, int(count)

# %% 2. Penetapan AOI dan eksplorasi citra
# Cari AOI yang benar-benar tersedia; jangan memberi nama aoi_delitua pada BBox.
aoi_path=None; aoi_source=None
if FILE_AOI:
    aoi_path=Path(FILE_AOI)
    if not aoi_path.is_file():raise FileNotFoundError(aoi_path)
    if not SUMBER_AOI.strip():raise ValueError("Isi sumber AOI manual.")
    aoi_source=SUMBER_AOI
elif COBA_UNDUH_AOI_BNPB:
    endpoint="https://gis.bnpb.go.id/server/rest/services/inarisk/batas_administrasi/MapServer/3/query"
    params={"where":"UPPER(WADMKC) IN ('DELI TUA','DELITUA') AND UPPER(WADMKK) LIKE '%DELI SERDANG%'",
            "outFields":"WADMKC,WADMKK,WADMPR,KDCPUM","returnGeometry":"true","outSR":"4326","f":"geojson"}
    try:
        req=Request(endpoint+"?"+urlencode(params),headers={"User-Agent":"PCD-Kelompok8/1.0 (academic research)"})
        with urlopen(req,timeout=25) as resp:geo=json.load(resp)
        feats=geo.get("features",[])
        if geo.get("type")!="FeatureCollection" or not feats:raise ValueError("Tidak ada poligon dari layanan.")
        for f in feats:
            pr=f["properties"];k=pr.get("WADMKC","").upper().replace(" ","")
            kab=pr.get("WADMKK","").upper()
            if k!="DELITUA" or "DELI SERDANG" not in kab or f["geometry"]["type"] not in ("Polygon","MultiPolygon"):
                raise ValueError("Identitas/geometri AOI tidak sesuai.")
        aoi_path=DATA_DIR/"aoi_delitua.geojson"
        aoi_path.write_text(json.dumps(geo,ensure_ascii=False),encoding="utf-8")
        aoi_source=endpoint+" (GeoJSON, WGS84; verifikasi versi batas)"
        print("Poligon tersedia, periksa geometri dan sumber sebelum digunakan.")
    except Exception as exc:
        aoi_path=None; aoi_source=None
        print("Layanan batas tidak tersedia; BBox tetap dapat dianalisis:",str(exc))
shape=arr[EVENT].shape[:2]
raw={k:to_db(v) for k,v in arr.items()}
if MODE_AOI=="ADMIN":
    if aoi_path is None:raise ValueError("Mode ADMIN memerlukan poligon AOI yang terverifikasi.")
    area=polygon_mask(aoi_path,shape)
    OUT=BASE/"output"
    scope="Irisan AOI administratif dengan bingkai citra"
else:
    if MODE_AOI!="BBOX":raise ValueError("MODE_AOI harus BBOX atau ADMIN.")
    area=np.ones(shape,dtype=bool)
    scope="Bingkai BBox (belum poligon administratif)"
OUT.mkdir(parents=True,exist_ok=True)
if MODE_AOI=="ADMIN" and aoi_path.resolve()!=(BUKTI_DIR/"aoi_delitua.geojson").resolve():
    shutil.copy(aoi_path,BUKTI_DIR/"aoi_delitua.geojson")
shutil.copy(DATA_DIR/"study_bbox.geojson",BUKTI_DIR/"study_bbox.geojson")
shutil.copyfile(DATA_DIR/"sumber_data.json",BUKTI_DIR/"sumber_data.json")
product_meta.to_csv(BUKTI_DIR/"template_metadata_produk.csv",index=False)
shared=area & np.logical_and.reduce([np.isfinite(v) for v in raw.values()])
if not shared.any():raise ValueError("Tidak ada piksel valid di AOI.")
print("Lingkup:", scope)
print(f"Piksel valid bersama: {shared.sum():,} | Luas nominal area valid: {shared.sum()*RES_M**2/1e6:.4f} km²")
# Peta AOI di atas citra; garis batas BBox ditunjukkan secara eksplisit.
fig,ax=plt.subplots(figsize=(7.3,6.3))
ax.imshow(raw[EVENT],cmap="gray",vmin=-25,vmax=0)
ax.plot([-.5,shape[1]-.5,shape[1]-.5,-.5,-.5],[-.5,-.5,shape[0]-.5,shape[0]-.5,-.5],
        color="#f0bd4d",lw=2,label="Batas bingkai BBox")
if MODE_AOI=="ADMIN":
    ax.contour(area.astype(float),levels=[.5],colors=["#00c9cc"],linewidths=1.5)
    ax.plot([],[],color="#00c9cc",label="Mask AOI (irisan)")
ax.set_title("Area pengamatan pada grid Sentinel-1 | WGS84 rekonstruksi")
ax.set_xlabel("Kolom piksel");ax.set_ylabel("Baris piksel");ax.legend(loc="lower left")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"peta_aoi.png",dpi=170);plt.close(fig)
tampilkan_gambar(GAMBAR_DIR/"peta_aoi.png")

# %% 2. Penetapan AOI dan eksplorasi citra
stats=[]
for k,_ in DATES:
    z=raw[k][shared]
    stats.append({"scene":k,"baris":shape[0],"kolom":shape[1],"piksel_aoi":int(area.sum()),
                  "piksel_valid_bersama":int(shared.sum()),
                  "nodata_dataMask_pct":float((arr[k][...,1][area]<=0).mean()*100),
                  "min_db":float(z.min()),"max_db":float(z.max()),"mean_db":float(z.mean()),
                  "p05_db":float(np.percentile(z,5)),"p50_db":float(np.percentile(z,50)),
                  "p95_db":float(np.percentile(z,95))})
write_csv(BUKTI_DIR/"statistik_citra.csv",stats,list(stats[0]))
display(pd.DataFrame(stats).round(3))

# Sentinel-1 adalah single-band; gunakan komposit RGB SEMU antar waktu.
# Semua fase memakai stretch persentil yang sama agar dapat dibandingkan.
lo,hi=np.percentile(np.concatenate([v[shared] for v in raw.values()]),[2,98])
def stretch(v):
    return np.where(shared,np.clip((v-lo)/(hi-lo),0,1),0)
rgb=np.dstack([stretch(raw["kering_20260913"]),stretch(raw[EVENT]),stretch(raw["surut_20261106"])])
fig,axs=plt.subplots(1,2,figsize=(12,5))
axs[0].imshow(np.where(shared,raw[EVENT],np.nan),cmap="gray",vmin=lo,vmax=hi)
axs[0].set_title("VV grayscale 31 Oktober | stretch P2–P98")
axs[1].imshow(rgb);axs[1].set_title("RGB semu temporal | R kering, G 31 Okt, B pasca")
for axis in axs:axis.axis("off")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"komposit_temporal_rgb.png",dpi=170);plt.close(fig)
fig,ax=plt.subplots(figsize=(10,4.2))
for k,title in DATES:ax.hist(raw[k][shared],bins=np.linspace(-35,10,100),density=True,histtype="step",label=title)
ax.set(xlabel="VV (dB)",ylabel="Densitas",title="Histogram intensitas sebelum median filter")
ax.legend(fontsize=8,ncol=2);fig.tight_layout();fig.savefig(GAMBAR_DIR/"histogram_backscatter.png",dpi=170);plt.close(fig)
tampilkan_gambar(GAMBAR_DIR/"komposit_temporal_rgb.png")
tampilkan_gambar(GAMBAR_DIR/"histogram_backscatter.png")

# %% 3. Prapemrosesan
db={k:smooth(v,MEDIAN_SIZE) for k,v in raw.items()}
ref=np.nanmedian(np.stack([v for k,v in db.items() if k.startswith("kering")]),axis=0)
threshold=otsu_threshold(db[EVENT][shared])
diag=[]
for k,_ in DATES:
    diff=raw[k]-db[k]
    diag.append({"scene":k,"mean_raw_db":float(raw[k][shared].mean()),
                 "mean_filtered_db":float(db[k][shared].mean()),
                 "std_raw_db":float(raw[k][shared].std()),"std_filtered_db":float(db[k][shared].std()),
                 "std_residual_db":float(diff[shared].std())})
write_csv(BUKTI_DIR/"diagnostik_preprocessing.csv",diag,list(diag[0]))
display(pd.DataFrame(diag).round(3))
fig,axs=plt.subplots(1,3,figsize=(13,4.4))
for i,(v,t) in enumerate([(raw[EVENT],"Sebelum filter"),(db[EVENT],"Median 5×5"),(ref,"Komposit 4 citra kering")]):
    axs[i].imshow(np.where(shared,v,np.nan),cmap="gray",vmin=lo,vmax=hi)
    axs[i].set_title(t);axs[i].axis("off")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"preprocessing_perbandingan.png",dpi=170);plt.close(fig)
tampilkan_gambar(GAMBAR_DIR/"preprocessing_perbandingan.png")
print(f"Ambang Difference {DELTA_DB} dB | Otsu {threshold:.4f} dB")

# %% 4. Segmentasi dua metode + morfologi
masks={}; labels={}; summaries=[]
for k,_ in DATES:
    candidates=[(db[k]-ref<DELTA_DB)&shared,(db[k]<threshold)&(ref>=threshold)&shared]
    for method,candidate in zip(METHODS,candidates):
        mask,lab,count=clean(candidate,MIN_PIXELS)
        masks[(k,method)]=mask; labels[(k,method)]=lab
        n=int(mask.sum()); ha=n*RES_M**2/10000
        summaries.append({"scene":k,"metode":method,"piksel_sebelum_filter":int(candidate.sum()),
                          "piksel_kandidat":n,"luas_km2":ha/100,"luas_ha":ha,
                          "persen_area_valid":float(n/shared.sum()*100),"jumlah_objek":count})
display(pd.DataFrame(summaries)[["scene","metode","piksel_sebelum_filter","piksel_kandidat","luas_ha","jumlah_objek"]].round(3))
# Periksa perbedaan mask sebelum/sesudah morfologi.
fig,axs=plt.subplots(2,2,figsize=(10,8))
for i,method in enumerate(METHODS):
    rawmask=((db[EVENT]-ref<DELTA_DB) if i==0 else ((db[EVENT]<threshold)&(ref>=threshold)))&shared
    for j,(m,phase) in enumerate([(rawmask,"Sebelum"),(masks[(EVENT,method)],"Sesudah")]):
        axs[i,j].imshow(m,cmap="Blues",vmin=0,vmax=1)
        axs[i,j].set_title(method+" | "+phase+f" ({m.sum():,} px)");axs[i,j].axis("off")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"morfologi_sebelum_sesudah.png",dpi=170);plt.close(fig)
tampilkan_gambar(GAMBAR_DIR/"morfologi_sebelum_sesudah.png")

# %% 5. Ekstraksi fitur objek
def glcm_features(values, mask, levels=16):
    """GLCM simetris; intensitas dB -25..0, tetangga 1 piksel horizontal/vertikal
    yang keduanya berada dalam objek. Fitur agregat dari matriks gabungan.
    """
    q = np.floor((np.clip(np.where(np.isfinite(values),values,-25),-25,0)+25)/25*levels)
    q = np.minimum(q, levels-1).astype(int)
    mat = np.zeros((levels,levels), dtype=float)
    for a,b,valid in [
        (q[:,:-1],q[:,1:],mask[:,:-1]&mask[:,1:]),
        (q[:-1,:],q[1:,:],mask[:-1,:]&mask[1:,:]),
    ]:
        np.add.at(mat,(a[valid], b[valid]),1)
        np.add.at(mat,(b[valid], a[valid]),1)
    if mat.sum() == 0:
        return {"glcm_contrast": None, "glcm_homogeneity": None, "glcm_energy": None}
    p = mat/mat.sum()
    i,j=np.indices(p.shape)
    return {"glcm_contrast": float(np.sum(p*(i-j)**2)),
            "glcm_homogeneity": float(np.sum(p/(1+(i-j)**2))),
            "glcm_energy": float(np.sqrt(np.sum(p*p)))}

def extract_features(lab, intensity, scene, method):
    for index, region in enumerate(ndi.find_objects(lab),1):
        if region is None:
            continue
        m = lab[region] == index
        coords=np.column_stack(np.nonzero(m))
        n=len(coords)
        perimeter=(np.count_nonzero(np.diff(np.pad(m,1).astype(np.int8),axis=0))+
                   np.count_nonzero(np.diff(np.pad(m,1).astype(np.int8),axis=1)))*RES_M
        area=n*RES_M**2
        if n>1:
            eig=np.maximum(np.linalg.eigvalsh(np.cov(coords, rowvar=False, bias=True)),0)
            ecc=float(np.sqrt(max(0,1-eig[0]/eig[1]))) if eig[1]>0 else 0.
        else:
            ecc=0.
        patch=intensity[region]
        vals=patch[m]
        yield {"scene":scene,"metode":method,"id_objek":index,"jumlah_piksel":n,
               "luas_m2":area,"luas_ha":area/10000,
               "keliling_grid_m":float(perimeter),
               "kekompakan":4*math.pi*area/perimeter**2,
               "eksentrisitas":ecc,"rerata_db":float(vals.mean()),
               "std_db":float(vals.std()),**glcm_features(patch,m)}

# %% 5. Ekstraksi fitur objek
features=[]
for row in summaries:
    k,method=row["scene"],row["metode"]
    sf=list(extract_features(labels[(k,method)],db[k],k,method))
    row["keliling_total_grid_m"]=sum(f["keliling_grid_m"] for f in sf);features.extend(sf)

summary_lookup={(r["scene"],r["metode"]):r for r in summaries}
order=[k for k,_ in DATES]
for r in summaries:
    idx=order.index(r["scene"])
    prior=summary_lookup[(order[idx-1],r["metode"])] if idx else None
    r["perubahan_ha_vs_scene_sebelumnya"]=None if prior is None else r["luas_ha"]-prior["luas_ha"]
    r["perubahan_persen_vs_scene_sebelumnya"]=None if prior is None or prior["luas_ha"]==0 else (r["luas_ha"]/prior["luas_ha"]-1)*100
write_csv(BUKTI_DIR/"ringkasan_luas.csv",summaries,list(summaries[0]))
feature_fields=["scene","metode","id_objek","jumlah_piksel","luas_m2","luas_ha","keliling_grid_m","kekompakan",
                "eksentrisitas","rerata_db","std_db","glcm_contrast","glcm_homogeneity","glcm_energy"]
write_csv(EKSTRAKSI_DIR/"fitur_objek.csv",features,feature_fields)
aggs=[]
fields=["luas_ha","keliling_grid_m","kekompakan","eksentrisitas","rerata_db",
        "std_db","glcm_contrast","glcm_homogeneity","glcm_energy"]
for scene,_ in DATES:
    for method in METHODS:
        subset=[r for r in features if r["scene"]==scene and r["metode"]==method]
        row={"scene":scene,"metode":method,"n_objek":len(subset)}
        for f in fields:
            vals=[r[f] for r in subset if r[f] is not None];row["mean_"+f]=float(np.mean(vals)) if vals else None
        row["maks_luas_ha"]=max((r["luas_ha"] for r in subset),default=None);aggs.append(row)
write_csv(BUKTI_DIR/"ringkasan_fitur.csv",aggs,list(aggs[0]))
print(f"Jumlah objek seluruh fase/metode: {len(features)}")
display(pd.DataFrame(aggs).loc[lambda x:x.scene==EVENT].round(4))
display(pd.DataFrame(features).head(8).round(4))

# %% 6. Representasi objek (kode lengkap)
def trace_grid_contours(mask):
    """Lintasan grid-edge (4 arah), menutup loop luar maupun lubang.
    Setiap sisi antara piksel foreground dan background dipakai tepat sekali.
    Kode arah E=0, S=1, W=2, N=3 dengan koordinat baris bertambah ke bawah.
    Pada titik diagonal, belok kanan dahulu agar batas tidak melompati piksel.
    """
    from collections import defaultdict
    mask = np.asarray(mask, bool)
    h, w = mask.shape
    edges = set()
    for rr, cc in np.argwhere(mask):
        r, c = int(rr), int(cc)
        if r == 0 or not mask[r-1,c]: edges.add(((r,c),0))
        if c == w-1 or not mask[r,c+1]: edges.add(((r,c+1),1))
        if r == h-1 or not mask[r+1,c]: edges.add(((r+1,c+1),2))
        if c == 0 or not mask[r,c-1]: edges.add(((r+1,c),3))
    directions = ((0,1),(1,0),(0,-1),(-1,0))
    outgoing = defaultdict(set)
    for vertex,d in edges: outgoing[vertex].add(d)
    unseen = edges.copy()
    loops = []
    while unseen:
        start, d = min(unseen)
        v = start
        points, chain = [start], []
        while True:
            edge = (v,d)
            if edge not in unseen:
                raise RuntimeError("Tepi kontur digunakan dua kali")
            unseen.remove(edge)
            chain.append(d)
            dr,dc = directions[d]
            v = (v[0]+dr,v[1]+dc)
            points.append(v)
            if v == start:
                break
            choices = [(d+1)%4,d,(d-1)%4,(d+2)%4]
            next_d = next((k for k in choices if k in outgoing[v] and (v,k) in unseen),None)
            if next_d is None:
                raise RuntimeError("Kontur tidak tertutup")
            d = next_d
        loops.append((np.asarray(points,dtype=np.int32), chain))
    return loops

def signed_area_grid(points):
    y,x = np.asarray(points,dtype=float).T
    return float(.5*np.sum(x[:-1]*y[1:]-x[1:]*y[:-1]))

def radial_signature(points, n=128):
    """Resampling panjang lintasan seragam; signature jarak radial / rerata.
    Magnitudo FFT harmonik rendah adalah deskriptor bentuk; bukan skor akurasi.
    """
    z = np.asarray(points,dtype=float)
    lengths = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(z,axis=0),axis=1))]
    uniform = np.linspace(0,lengths[-1],n,endpoint=False)
    y = np.interp(uniform,lengths,z[:,0])
    x = np.interp(uniform,lengths,z[:,1])
    rad = np.hypot(y-y.mean(),x-x.mean())
    norm = rad / rad.mean() if rad.mean() else np.ones(n)
    return norm, np.abs(np.fft.rfft(norm)/n)[1:9]

def vertex_lonlat(points,shape):
    h,w = shape
    x0,y0,x1,y1=projected_bounds()
    r,c=np.asarray(points).T
    xx=x0+c*(x1-x0)/w
    yy=y1-r*(y1-y0)/h
    return transform_xy(xx,yy,EPSG,"EPSG:4326")

def represent_objects(labels,masks,features,output,raw_event):
    """Keluaran untuk setiap objek pada ketujuh tanggal, kedua metode."""
    features_index={(f["scene"],f["metode"],f["id_objek"]):f for f in features}
    chain_rows, signatures, descriptors = [], [], []
    records, contour_map = [], {}
    # Proyeksikan seluruh simpul grid sekali (efisien untuk ratusan objek).
    shape = next(iter(labels.values())).shape
    h,w=shape
    x0,y0,x1,y1=projected_bounds()
    grid_x,grid_y=np.meshgrid(np.linspace(x0,x1,w+1),np.linspace(y1,y0,h+1))
    grid_lon,grid_lat=transform_xy(grid_x,grid_y,EPSG,"EPSG:4326")
    for (scene,method),label in labels.items():
        for obj_id,region in enumerate(ndi.find_objects(label),start=1):
            if region is None: continue
            local = label[region] == obj_id
            y0,x0=region[0].start,region[1].start
            loops = trace_grid_contours(local)
            loops = [(p+np.array([y0,x0]),c) for p,c in loops]
            loops.sort(key=lambda item:abs(signed_area_grid(item[0])),reverse=True)
            key=(scene,method,obj_id)
            contour_map[key]=loops
            f=features_index[key]
            npix=int(local.sum())
            nedge=sum(len(chain) for _,chain in loops)
            assert np.isclose(nedge*RES_M,float(f["keliling_grid_m"]))
            assert np.isclose(sum(signed_area_grid(p) for p,_ in loops),npix)
            largest=loops[0][0]
            sig,fd=radial_signature(largest)
            for i,v in enumerate(sig):
                signatures.append(dict(scene=scene,metode=method,id_objek=obj_id,
                                       sample=i,radius_normalisasi=float(v)))
            descriptors.append(dict(scene=scene,metode=method,id_objek=obj_id,jumlah_loop=len(loops),
                                    panjang_tepi_grid=nedge,keliling_nominal_m=float(nedge*RES_M),
                                    luas_grid_piksel=npix,**{f"FD{i+1}":float(v) for i,v in enumerate(fd)}))
            for i,(pt,chain) in enumerate(loops,start=1):
                cand=signed_area_grid(pt)
                chain_rows.append(dict(scene=scene,metode=method,id_objek=obj_id,id_loop=i,
                    jenis="luar" if cand>0 else "lubang",start_baris=int(pt[0,0]),start_kolom=int(pt[0,1]),
                    kode_rantai="".join(map(str,chain)),jumlah_sisi=len(chain),
                    luas_signed_piksel=cand,keliling_nominal_m=len(chain)*RES_M))
                lon,lat=grid_lon[pt[:,0],pt[:,1]],grid_lat[pt[:,0],pt[:,1]]
                records.append(dict(type="Feature",properties={"scene":scene,"metode":method,"id_objek":obj_id,
                    "loop":i,"jenis":"luar" if cand>0 else "lubang","luas_ha_objek":f["luas_ha"],
                    "georeferensi":"Grid BBox rekonstruksi, belum diverifikasi"},
                    geometry={"type":"LineString","coordinates":[[float(a),float(b)] for a,b in zip(lon,lat)]}))
    assert len(descriptors)==len(features)
    write_csv(EKSTRAKSI_DIR/"kode_rantai_kontur.csv",chain_rows,
              ["scene","metode","id_objek","id_loop","jenis","start_baris","start_kolom","kode_rantai","jumlah_sisi","luas_signed_piksel","keliling_nominal_m"])
    write_csv(EKSTRAKSI_DIR/"signature_kontur.csv",signatures,["scene","metode","id_objek","sample","radius_normalisasi"])
    write_csv(EKSTRAKSI_DIR/"deskriptor_fourier.csv",descriptors,
              ["scene","metode","id_objek","jumlah_loop","panjang_tepi_grid","keliling_nominal_m","luas_grid_piksel"]+
              [f"FD{i}" for i in range(1,9)])
    (EKSTRAKSI_DIR/"kontur_objek.geojson").write_text(json.dumps({"type":"FeatureCollection","features":records},
                                                            ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    np.savez_compressed(BUKTI_DIR/"label_objek.npz",**{f"{k}_{METHODS.index(m)}":label for (k,m),label in labels.items()})
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(2,2,figsize=(12,8),gridspec_kw={"height_ratios":[1.3,1]})
    for j,method in enumerate(METHODS):
        ax[0,j].imshow(raw_event,cmap="gray",vmin=-25,vmax=0)
        for (scene,m,id_),lo in contour_map.items():
            if scene==EVENT and m==method:
                for point,_ in lo: ax[0,j].plot(point[:,1]-.5,point[:,0]-.5,color="#00d6e0",lw=.7)
        ax[0,j].set_title(method+" | kontur kandidat");ax[0,j].axis("off")
        group=[ff for ff in features if ff["scene"]==EVENT and ff["metode"]==method]
        if group:
            largest=max(group,key=lambda f:f["jumlah_piksel"])
            k=(EVENT,method,largest["id_objek"]);pts=contour_map[k][0][0]
            s,fd=radial_signature(pts)
            ax[1,j].plot(np.arange(len(s)),s,color="#257c73",lw=1.7)
            ax[1,j].set_title(f"Signature objek terbesar #{largest['id_objek']} ({largest['luas_ha']:.2f} ha)")
            ax[1,j].set(xlabel="Sampel lintasan (128)",ylabel="Jarak radial normalisasi")
            ax[1,j].grid(alpha=.25)
        else:
            ax[1,j].text(.5,.5,"Tidak ada objek",ha="center",va="center",transform=ax[1,j].transAxes)
            ax[1,j].axis("off")
    fig.suptitle("Representasi batas objek dan signature radial | 31 Oktober")
    fig.tight_layout(rect=[0,.02,1,.96])
    fig.text(.02,.01,"Kontur kandidat, bukan genangan terverifikasi. Contains modified Copernicus Sentinel data 2026",fontsize=8)
    fig.savefig(GAMBAR_DIR/"representasi_kontur.png",dpi=170);plt.close(fig)
    return descriptors,chain_rows,signatures

# %% 6. Representasi objek (kode lengkap)
# Uji unit: persegi, objek berlubang, dan kontak diagonal.
cases=[np.ones((2,3),bool),np.array([[1,1,1],[1,0,1],[1,1,1]],bool),np.eye(3,dtype=bool)]
for test in cases:
    loops=trace_grid_contours(test)
    assert all(np.array_equal(p[0],p[-1]) for p,c in loops)
    assert sum(signed_area_grid(p) for p,c in loops)==int(test.sum())
    assert sum(len(c) for p,c in loops)==(np.count_nonzero(np.diff(np.pad(test,1).astype(int),axis=0))+
                                         np.count_nonzero(np.diff(np.pad(test,1).astype(int),axis=1)))
print("Unit test kontur: 3/3 lulus.")
descriptors,chain_rows,signatures=represent_objects(labels,masks,features,OUT,np.where(shared,raw[EVENT],np.nan))
print(f"{len(descriptors)} objek | {len(chain_rows)} loop kontur | {len(signatures)} sampel signature")
display(pd.DataFrame(descriptors).query("scene == @EVENT").head(6).round(4))
display(pd.DataFrame(chain_rows).head(4).assign(kode_rantai=lambda x:x.kode_rantai.str.slice(0,60)))
tampilkan_gambar(GAMBAR_DIR/"representasi_kontur.png")

# %% 7. Evaluasi segmentasi
"""Keluaran tambahan: konsistensi metode, sensitivitas, titik referensi, GeoTIFF, dan ringkasan."""
import csv
import json
from pathlib import Path
import numpy as np

METRIC_FIELDS=["metode","jenis_label","n","TP","TN","FP","FN","IoU","precision","recall","accuracy","F1"]

def save_csv(path, rows, fields=None):
    if fields is None: fields=list(rows[0])
    with Path(path).open("w", newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def metric(true,pred, method, jenis):
    true=np.asarray(true,dtype=bool);pred=np.asarray(pred,dtype=bool)
    def div(x,y):return x/y if y else None
    tp=int((true&pred).sum());tn=int((~true&~pred).sum());fp=int((~true&pred).sum());fn=int((true&~pred).sum())
    return dict(metode=method,jenis_label=jenis,n=int(true.size),TP=tp,TN=tn,FP=fp,FN=fn,
                IoU=div(tp,tp+fp+fn),precision=div(tp,tp+fp),recall=div(tp,tp+fn),
                accuracy=div(tp+tn,true.size),F1=div(2*tp,2*tp+fp+fn))

def independent_template(valid, n=150, seed=2026):
    """Sampel acak seragam dari AOI; model/prediksi tidak menentukan label.
    Label dan sumber wajib diisi melalui data independen sebelum evaluasi.
    """
    pts=np.argwhere(valid);rng=np.random.default_rng(seed)
    sel=pts[rng.choice(len(pts),min(n,len(pts)),replace=False)]
    return [dict(id_titik=f"R_{i+1:03d}",baris_y=int(y),kolom_x=int(x),
                 label_verifikasi="",sumber_referensi="") for i,(y,x) in enumerate(sel)]

def agreement(masks, dates, methods, res=10.):
    ret=[]
    for scene,_ in dates:
        a,b=[masks[(scene,m)] for m in methods]
        inter=int((a&b).sum());union=int((a|b).sum())
        ret.append(dict(scene=scene,difference_saja=int((a&~b).sum()),otsu_saja=int((b&~a).sum()),
                        irisan_piksel=inter,gabungan_piksel=union,irisan_ha=inter*res**2/10000,
                        IoU_antarmetode=inter/union if union else None))
    return ret

def sensitivity(db,ref,shared,event,threshold,clean,delta,min_pixels,res):
    """Uji robustness pada satu citra utama; bukan pemilihan parameter dari ground truth."""
    rows=[]
    for meth,thresholds in (("Backscatter Difference",sorted({-2.,-3.,-4.,delta})),
                            ("Otsu air baru",sorted({threshold-1.,threshold,threshold+1.}))):
        for t in thresholds:
            candidate=((db[event]-ref<t) if meth.startswith("Backscatter") else
                       ((db[event]<t)&(ref>=t)))&shared
            for size in sorted({1,10,20,50,min_pixels}):
                m,_,n=clean(candidate,size)
                rows.append(dict(scene=event,metode=meth,threshold_db=float(t),
                                 min_piksel=size,piksel_kandidat=int(m.sum()),
                                 luas_ha=float(m.sum()*res**2/10000),jumlah_objek=n,
                                 konfigurasi_utama=bool(size==min_pixels and
                                     np.isclose(t,delta if meth.startswith("Backscatter") else threshold))))
    return rows

def reference_mask_metrics(path,source,shared,masks,event,methods):
    if not source or not source.strip():
        raise ValueError("--reference-source wajib diisi untuk --reference-mask")
    a=np.load(path,allow_pickle=False)
    if a.shape!=shared.shape or not np.isin(a,[0,1,255]).all():
        raise ValueError("Mask referensi harus NPY grid yang sama, berisi 0, 1, atau 255 (tidak diketahui)")
    valid=shared&(a!=255)
    if not valid.any():raise ValueError("Mask referensi tidak memiliki label valid dalam AOI")
    return [metric(a[valid]==1,masks[(event,m)][valid],m,"mask_referensi_independen") for m in methods]

def export_geotiff(path,mask,valid):
    """GeoTIFF uint8 berlabel 0/1 dan nodata 255. Grid dari BBox rekonstruksi."""
    from PIL import Image,TiffImagePlugin
    h,w=mask.shape;xmin,ymin,xmax,ymax=projected_bounds()
    a=np.where(valid,mask.astype(np.uint8),255).astype(np.uint8)
    info=TiffImagePlugin.ImageFileDirectory_v2()
    info.tagtype[33550]=12;info[33550]=((xmax-xmin)/w,(ymax-ymin)/h,0.)
    info.tagtype[33922]=12;info[33922]=(0.,0.,0.,xmin,ymax,0.)
    info.tagtype[34735]=3
    info[34735]=(1,1,0,4,1024,0,1,1,1025,0,1,1,3072,0,1,32647,3076,0,1,9001)
    info.tagtype[42113]=2;info[42113]="255"
    info[270]="Kandidat genangan, grid rekonstruksi BBox; bukan genangan terverifikasi"
    Image.fromarray(a).save(path,tiffinfo=info,compression="tiff_lzw")

def write_report(out,mdata,summary,agreements,proxy,manual,ref_metrics,methods,event):
    def pct(x):return "—" if x is None else f"{100*x:.2f}%"
    lines=["# Ringkasan hasil analisis PCD Kelompok 8","",
           "**Bukan luas genangan banjir terkonfirmasi.**", "",
           f"- Ruang lingkup: {mdata['area_kajian']}",
           f"- Grid: {mdata['dimensi_grid'][0]} × {mdata['dimensi_grid'][1]}, nominal 10 m.",
           f"- Piksel valid bersama: {mdata['piksel_valid_bersama']:,}",
           f"- Ambang Difference: {mdata['ambang_difference_db']:.2f} dB; Otsu: {mdata['ambang_otsu_db']:.4f} dB.",
           f"- Ukuran minimum objek: {mdata['min_piksel_objek']} piksel.","",
           "## Luas kandidat", "",
           "| Fase | Metode | Luas ha | Jumlah objek |","|---|---|---:|---:|"]
    for r in summary:lines.append(f"| {r['scene']} | {r['metode']} | {r['luas_ha']:.2f} | {r['jumlah_objek']} |")
    lines += ["","## Evaluasi titik proxy (BUKAN akurasi independen)","",
              "| Metode | n | Accuracy | Precision | Recall | IoU | F1 |","|---|---:|---:|---:|---:|---:|---:|"]
    for r in proxy:lines.append(f"| {r['metode']} | {r['n']} | {pct(r['accuracy'])} | {pct(r['precision'])} | {pct(r['recall'])} | {pct(r['IoU'])} | {pct(r['F1'])} |")
    ag=next(r for r in agreements if r["scene"]==event)
    lines += ["",f"IoU antara dua mask pada citra 31 Oktober: {pct(ag['IoU_antarmetode'])}. Ini hanya kesepakatan antarmetode.","",
              "## Validasi independen",
              f"- Titik manual: {manual[0]['n'] if manual else 0} label terisi.",
              f"- Mask referensi: {'tersedia untuk evaluasi' if ref_metrics else 'belum tersedia'}.",
              "- Tanpa referensi independen, ketepatan banjir aktual tidak dapat ditentukan.",
              "- BBox tidak sama dengan batas administratif. Metadata produk dan georeferensi asli perlu diverifikasi.",
              "- 31 Oktober berada setelah rentang puncak 27–30 Oktober pada proposal.","",
              "Contains modified Copernicus Sentinel data 2026."]
    (out/"ringkasan_hasil.md").write_text("\n".join(lines)+"\n",encoding="utf-8")

# %% 7. Evaluasi segmentasi
def make_samples(raw, valid):
    """Mengikuti kriteria kandidat otomatis skrip repo; bukan ground truth."""
    before=raw["sebelum_20261025"]
    event=raw[EVENT]
    dry=raw["kering_20260913"]
    delta=event-before
    pos=np.argwhere(valid&(event < -14)&(delta < -3)&(dry>-14))
    neg=np.argwhere(valid&(delta>-1.5))
    rng=np.random.RandomState(42)
    rows=[]
    for prefix,label,pts in (("B",1,pos),("NB",0,neg)):
        pts=pts[rng.choice(len(pts),min(75,len(pts)),replace=False)]
        for i,(r,c) in enumerate(pts,1):
            rows.append({"id_titik":f"{prefix}_{i:02d}","baris_y":int(r),
                         "kolom_x":int(c),"db_sebelum":round(float(before[r,c]),2),
                         "db_banjir":round(float(event[r,c]),2),
                         "selisih_db":round(float(delta[r,c]),2),
                         "label_proxy":label,"label_verifikasi":"","sumber_referensi":""})
    return rows

def evaluate(rows, masks, label_key, valid, reference_required=False):
    """Evaluasi titik sampel; abaikan baris tanpa label, tolak koordinat tidak valid."""
    accepted=[]
    for r in rows:
        val=str(r.get(label_key,"")).strip()
        if val=="":
            continue
        if val not in ("0","1"):
            raise ValueError(f"Label {label_key} harus 0, 1, atau kosong")
        if reference_required and not str(r.get("sumber_referensi","")).strip():
            raise ValueError("Label manual harus menyertakan sumber_referensi")
        y,x=int(r["baris_y"]),int(r["kolom_x"])
        if not(0<=y<valid.shape[0] and 0<=x<valid.shape[1] and valid[y,x]):
            raise ValueError(f"Titik di luar area valid: {y}, {x}")
        accepted.append((y,x,int(val)))
    if len({(r,c) for r,c,_ in accepted}) !=len(accepted):
        raise ValueError("Titik evaluasi duplikat")
    if not accepted:
        return []
    def div(a,b):
        return a/b if b else None
    result=[]
    for method in METHODS:
        mask=masks[(EVENT,method)]
        y_true=np.array([v for _,_,v in accepted],dtype=bool)
        y_pred=np.array([mask[y,x] for y,x,_ in accepted],dtype=bool)
        tp=int((y_true&y_pred).sum()); tn=int((~y_true&~y_pred).sum())
        fp=int((~y_true&y_pred).sum()); fn=int((y_true&~y_pred).sum())
        result.append({"metode":method,"jenis_label":label_key,"n":len(y_true),
                       "TP":tp,"TN":tn,"FP":fp,"FN":fn,
                       "IoU":div(tp,tp+fp+fn),"precision":div(tp,tp+fp),
                       "recall":div(tp,tp+fn),"accuracy":div(tp+tn,len(y_true)),
                       "F1":div(2*tp,2*tp+fp+fn)})
    return result

# %% 7. Evaluasi segmentasi
samples=make_samples(raw,shared)
proxy=evaluate(samples,masks,"label_proxy",shared)
independent=independent_template(shared)
sample_fields=["id_titik","baris_y","kolom_x","db_sebelum","db_banjir","selisih_db","label_proxy","label_verifikasi","sumber_referensi"]
write_csv(VALIDASI_DIR/"titik_validasi_manual_template.csv",samples,sample_fields)
write_csv(VALIDASI_DIR/"titik_validasi_independen_template.csv",independent,list(independent[0]))
# Tambah koordinat titik acak rujukan agar gampang ditinjau di QGIS/portal peta.
lon,lat=sample_lonlat(shape,[p["baris_y"] for p in independent],[p["kolom_x"] for p in independent])
df_ind=pd.DataFrame(independent)
df_ind["longitude"]=lon;df_ind["latitude"]=lat
df_ind.to_csv(VALIDASI_DIR/"titik_independen_dengan_koordinat.csv",index=False)
if samples:points_geojson(VALIDASI_DIR/"titik_proxy.geojson",samples,shape)
points_geojson(VALIDASI_DIR/"titik_independen.geojson",independent,shape)
fig,ax=plt.subplots(figsize=(6.7,6.5))
ax.imshow(np.where(shared,raw[EVENT],np.nan),cmap="gray",vmin=-25,vmax=0)
ax.scatter(df_ind.kolom_x,df_ind.baris_y,s=13,c="#f8c441",label=f"{len(independent)} titik acak; belum dilabeli")
ax.axis("off");ax.legend(loc="lower left");ax.set_title("Titik independen untuk interpretasi referensi eksternal")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"peta_titik_independen.png",dpi=170);plt.close(fig)
tampilkan_gambar(GAMBAR_DIR/"peta_titik_independen.png")

manual=[];ref_metrics=[]
if FILE_VALIDASI:
    with Path(FILE_VALIDASI).open(newline="",encoding="utf-8-sig") as f:manual_rows=list(csv.DictReader(f))
    manual=evaluate(manual_rows,masks,"label_verifikasi",shared,reference_required=True)
if FILE_MASK_REFERENSI:
    ref_metrics=reference_mask_metrics(FILE_MASK_REFERENSI,SUMBER_MASK_REFERENSI,shared,masks,EVENT,METHODS)
write_csv(BUKTI_DIR/"evaluasi_proxy.csv",proxy,METRIC_FIELDS)
write_csv(BUKTI_DIR/"evaluasi_manual.csv",manual,METRIC_FIELDS)
write_csv(BUKTI_DIR/"evaluasi_mask_referensi.csv",ref_metrics,METRIC_FIELDS)
print("Evaluasi proxy (bukan ground truth):")
display(pd.DataFrame(proxy).round(4))
if manual:display(pd.DataFrame(manual).round(4))
if ref_metrics:display(pd.DataFrame(ref_metrics).round(4))
if not (manual or ref_metrics):print("STATUS: evaluasi independen BELUM tersedia. Isi label/sumber yang dapat dipertanggungjawabkan.")

# Confusion matrix vs proxy, jumlah dalam satuan titik.
fig,axs=plt.subplots(1,2,figsize=(9,4))
for ax,row in zip(axs,proxy):
    m=np.array([[row["TN"],row["FP"]],[row["FN"],row["TP"]]])
    ax.imshow(m,cmap="Blues",vmin=0,vmax=max(max(x["TP"],x["TN"],x["FP"],x["FN"]) for x in proxy))
    for i in range(2):
        for j in range(2):ax.text(j,i,str(m[i,j]),ha="center",va="center",color="white" if m[i,j]>45 else "#233645",fontsize=16)
    ax.set_xticks([0,1],["Non-air","Air"]);ax.set_yticks([0,1],["Non-air","Air"])
    ax.set(xlabel="Prediksi",ylabel="Proxy",title=row["metode"])
fig.suptitle("Confusion matrix terhadap proxy (bukan akurasi independen)")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"confusion_matrix_proxy.png",dpi=170);plt.close(fig)
tampilkan_gambar(GAMBAR_DIR/"confusion_matrix_proxy.png")

# %% 8. Analisis dan diskusi kuantitatif
def visualise(raw, masks, summaries, samples, out, scope, area, db, ref, shared, sens):
    raw = {k: np.where(area, v, np.nan) for k,v in raw.items()}
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    selected=[DATES[i] for i in [3,4,5,6]]
    fig,axs=plt.subplots(1,4,figsize=(14,4.1))
    fig.subplots_adjust(left=.035,right=.88,top=.79,bottom=.15,wspace=.15)
    for ax,(k,title) in zip(axs,selected):
        im=ax.imshow(raw[k],cmap="gray",vmin=-25,vmax=0)
        ax.set_title(title); ax.axis("off")
    fig.colorbar(im,cax=fig.add_axes([.91,.16,.014,.61]),label="VV (dB)")
    fig.suptitle("Citra Sentinel-1 multitemporal | Deli Tua")
    fig.text(.02,.02,"Contains modified Copernicus Sentinel data 2026",fontsize=9)
    fig.savefig(out/"citra_multitemporal.png",dpi=160); plt.close(fig)

    fig,axs=plt.subplots(2,3,figsize=(13,8.7))
    fig.subplots_adjust(left=.03,right=.97,top=.86,bottom=.07,hspace=.34,wspace=.08)
    for i,method in enumerate(METHODS):
        for j,(k,title) in enumerate(DATES[4:]):
            ax=axs[i,j]; ax.imshow(raw[k],cmap="gray",vmin=-25,vmax=0)
            mask=masks[(k,method)]
            overlay=np.zeros((*mask.shape,4),dtype=np.float32); overlay[mask]=[0,.9,1,.9]
            ax.imshow(overlay); ax.set_title(f"{method}\n{title} | {mask.sum()*.01:.2f} ha",fontsize=10)
            ax.axis("off")
    fig.suptitle("Kandidat genangan (sian) — bukan genangan terkonfirmasi")
    fig.text(.02,.02,f"{scope} | Contains modified Copernicus Sentinel data 2026",fontsize=9)
    fig.savefig(out/"perbandingan_segmentasi.png",dpi=170); plt.close(fig)

    fig,ax=plt.subplots(figsize=(11,5)); x=np.arange(len(DATES))
    for method,color,off in zip(METHODS,["#247A74","#E69B45"],[-.19,.19]):
        vals=[next(r["luas_ha"] for r in summaries if r["scene"]==k and r["metode"]==method) for k,_ in DATES]
        ax.bar(x+off,vals,.36,label=method,color=color)
    ax.set_xticks(x,[t for _,t in DATES],rotation=25,ha="right")
    ax.set_ylabel("Luas kandidat (ha)");ax.legend();ax.grid(axis="y",alpha=.25)
    ax.set_title("Perbandingan luas kandidat genangan | "+scope)
    fig.tight_layout();fig.savefig(out/"grafik_luas.png",dpi=180);plt.close(fig)

    fig,ax=plt.subplots(figsize=(7,7));ax.imshow(raw[EVENT],cmap="gray",vmin=-25,vmax=0)
    for val,col,lab in [(1,"cyan","Kandidat genangan"),(0,"yellow","Kandidat bukan genangan")]:
        pts=[p for p in samples if p["label_proxy"]==val]
        ax.scatter([p["kolom_x"] for p in pts],[p["baris_y"] for p in pts],s=12,c=col,label=lab)
    ax.set_title(f"{len(samples)} titik proxy — belum validasi independen");ax.axis("off");ax.legend(loc="lower left")
    fig.tight_layout();fig.savefig(out/"titik_validasi_proxy.png",dpi=170);plt.close(fig)

    fig,axs=plt.subplots(1,3,figsize=(13,5))
    fig.subplots_adjust(left=.035,right=.89,top=.82,bottom=.15,wspace=.12)
    for ax,(k,title) in zip(axs,DATES[4:]):
        im=ax.imshow(np.where(shared,db[k]-ref,np.nan),cmap="RdBu_r",vmin=-6,vmax=6)
        ax.set_title(title);ax.axis("off")
    fig.colorbar(im,cax=fig.add_axes([.92,.18,.015,.55]),label="Perubahan VV (dB)")
    fig.suptitle("Selisih backscatter terhadap median empat citra kering")
    fig.text(.025,.05,"Biru = penurunan dB | Contains modified Copernicus Sentinel data 2026",fontsize=9)
    fig.savefig(out/"peta_selisih_db.png",dpi=170);plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(12,4.5),sharey=False)
    for ax,method in zip(axs,METHODS):
        group=[r for r in sens if r["metode"]==method]
        for threshold in sorted({r["threshold_db"] for r in group}):
            rows=sorted([r for r in group if r["threshold_db"]==threshold],key=lambda r:r["min_piksel"])
            ax.plot([r["min_piksel"] for r in rows],[r["luas_ha"] for r in rows],marker="o",label=f"{threshold:.2f} dB")
        ax.set(title=method,xlabel="Ukuran minimum objek (piksel)",ylabel="Luas kandidat (ha)")
        ax.legend(fontsize=8);ax.grid(alpha=.25)
    fig.suptitle("Sensitivitas parameter | 31 Oktober (bukan evaluasi akurasi)")
    fig.tight_layout();fig.savefig(out/"grafik_sensitivitas.png",dpi=170);plt.close(fig)

    fig,ax=plt.subplots(figsize=(10,5))
    for k,title in DATES:
        z=raw[k][np.isfinite(raw[k])]
        ax.hist(z,bins=np.linspace(-35,10,100),density=True,histtype="step",label=title)
    ax.set(xlabel="VV (dB)",ylabel="Densitas",title="Distribusi backscatter sebelum filter median")
    ax.legend(fontsize=8,ncol=2); fig.tight_layout();fig.savefig(out/"histogram_backscatter.png",dpi=170);plt.close(fig)

# %% 8. Analisis dan diskusi kuantitatif
agreements=agreement(masks,DATES,METHODS,RES_M)
sens=sensitivity(db,ref,shared,EVENT,threshold,clean,DELTA_DB,MIN_PIXELS,RES_M)
write_csv(BUKTI_DIR/"kesepakatan_metode.csv",agreements,list(agreements[0]))
write_csv(BUKTI_DIR/"sensitivitas_parameter.csv",sens,list(sens[0]))
# Diagnosis pengaruh morfologi: proporsi piksel yang dihapus.
diagnostics=[]
for r in summaries:
    before=r["piksel_sebelum_filter"]; after=r["piksel_kandidat"]
    diagnostics.append({"scene":r["scene"],"metode":r["metode"],"piksel_sebelum":before,
         "piksel_sesudah":after,"piksel_dihapus":before-after,"persen_dihapus":100*(before-after)/before if before else 0})
write_csv(BUKTI_DIR/"diagnostik_morfologi.csv",diagnostics,list(diagnostics[0]))
display(pd.DataFrame(diagnostics).loc[lambda x:x.scene==EVENT].round(3))
display(pd.DataFrame(summaries).pivot(index="scene",columns="metode",values="luas_ha").reindex(order).round(2))
visualise(raw,masks,summaries,samples,GAMBAR_DIR,scope,area,db,ref,shared,sens)
a_mask=masks[(EVENT,METHODS[0])];b_mask=masks[(EVENT,METHODS[1])]
category=a_mask.astype(np.uint8)+2*b_mask.astype(np.uint8)
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
fig,ax=plt.subplots(figsize=(7,6))
ax.imshow(raw[EVENT],cmap="gray",vmin=-25,vmax=0)
cm=ListedColormap([(0,0,0,0),(0.13,.56,.56,1),(.96,.61,.18,1),(.8,.15,.62,1)])
ax.imshow(category,cmap=cm,norm=BoundaryNorm([-.5,.5,1.5,2.5,3.5],4))
ax.legend(handles=[Patch(color="#218f8f",label="Difference saja"),Patch(color="#f59b2e",label="Otsu saja"),
                   Patch(color="#cc269e",label="Irisan")],loc="lower left")
ax.set_title("Ketidaksepakatan kedua hasil segmentasi | 31 Oktober");ax.axis("off")
fig.tight_layout();fig.savefig(GAMBAR_DIR/"peta_kesepakatan_metode.png",dpi=170);plt.close(fig)
for name in ["citra_multitemporal.png","peta_selisih_db.png","perbandingan_segmentasi.png","grafik_luas.png",
             "grafik_sensitivitas.png","peta_kesepakatan_metode.png","titik_validasi_proxy.png"]:
    tampilkan_gambar(GAMBAR_DIR/name)
ag=next(r for r in agreements if r["scene"]==EVENT)
pre=summary_lookup[("sebelum_20261025",METHODS[1])]["luas_ha"]
peak=summary_lookup[(EVENT,METHODS[1])]["luas_ha"]
post=summary_lookup[("surut_20261106",METHODS[1])]["luas_ha"]
diff_area=summary_lookup[(EVENT,METHODS[0])]["luas_ha"]
pct=lambda a,b: f"{(b/a-1)*100:.2f}%" if a else "tidak terdefinisi (nol)"
drymean=np.mean([summary_lookup[(k,METHODS[1])]["luas_ha"] for k,_ in DATES[:4]])
iou_text=f"{100*ag['IoU_antarmetode']:.2f}%" if ag["IoU_antarmetode"] is not None else "tidak terdefinisi (gabungan kosong)"
discussion=f'''
### Interpretasi berdasarkan hasil aktual
- Pada 31 Oktober, Difference menghasilkan **{diff_area:.2f} ha**, Otsu **{peak:.2f} ha** kandidat.
- Otsu: sebelum {pre:.2f} ha → pengamatan {peak:.2f} ha ({pct(pre,peak)}) → pasca {post:.2f} ha ({pct(peak,post)}).
- Pada acuan kering, rata-rata Otsu masih {drymean:.2f} ha. Ini menunjukkan kandidat gelap tidak selalu terkait banjir.
- IoU antar-mask: {iou_text}; hasil berbeda secara spasial.
- Diagnosis: noise dan respons radar terhadap vegetasi/permukaan/bangunan dapat memengaruhi intensitas. Perubahan parameter dan morfologi mengubah luas kandidat; tabel diagnostik menunjukkan jumlah piksel terhapus. Tanpa ground truth, penyebab galat terbesar **tidak dapat ditetapkan** sebagai fakta. Recall proxy rendah menunjukkan banyak titik proxy positif tidak terdeteksi; periksa dengan data independen.
- Area nominal dan koordinat berasal dari grid rekonstruksi, bukan pengukuran resmi; 31 Oktober di luar rentang puncak proposal.
'''
display(Markdown(discussion))
(BUKTI_DIR/"diskusi_kuantitatif.md").write_text(discussion,encoding="utf-8")

# %% 9. Ekspor hasil dan checklist
# Jika menjalankan sel ini sendiri, tampilkan pesan jelas; tidak ada nilai buatan.
if any(name not in globals() for name in ("agreements","proxy","summaries","descriptors","independent","sens")):
    raise RuntimeError("Tahap sebelumnya belum dijalankan. Pilih Runtime > Run all supaya hasil dihitung dari data asli.")
geodir=GEOTIFF_DIR;geodir.mkdir(parents=True,exist_ok=True)
for k,_ in DATES:
    for i,method in enumerate(METHODS):
        export_geotiff(geodir/f"{k}_{'difference' if i==0 else 'otsu'}.tif",masks[(k,method)],shared)
np.savez_compressed(BUKTI_DIR/"mask_segmentasi.npz",**{f"{k}_{i}":masks[(k,m)] for k,_ in DATES for i,m in enumerate(METHODS)})
np.save(BUKTI_DIR/"mask_area_valid.npy",shared)
np.save(BUKTI_DIR/"komposit_kering_db.npy",ref)
metadata={"area_kajian":scope,"geojson":str(aoi_path.name) if MODE_AOI=="ADMIN" and aoi_path else None,
          "sumber_aoi":aoi_source if MODE_AOI=="ADMIN" else None,"bbox_epsg4326":BBOX_WGS84,"proyeksi_grid":"EPSG:32647",
          "dimensi_grid":list(shape),"resolusi_grid_nominal_m":RES_M,"luas_bingkai_nominal_ha":shape[0]*shape[1]*RES_M**2/10000,
          "piksel_valid_bersama":int(shared.sum()),"ambang_difference_db":DELTA_DB,"ambang_otsu_db":threshold,
          "min_piksel_objek":MIN_PIXELS,"median_filter":MEDIAN_SIZE,"bbox_utm_rekonstruksi":projected_bounds(),
          "georeferensi":"Rekonstruksi BBox; belum diverifikasi terhadap GeoTIFF asli",
          "sumber_data":[{"scene":k,"file":k+".npy","sha256":EXPECTED_SHA256[k+".npy"]} for k,_ in DATES],
          "sumber_mask_referensi":SUMBER_MASK_REFERENSI if ref_metrics else None,
          "validasi":"Proxy bukan ground truth; label independen hanya jika referensi tersedia",
          "n_label_manual":manual[0]["n"] if manual else 0,
          "catatan":"31 Oktober setelah rentang puncak 27–30 Oktober pada proposal; metadata akuisisi perlu diverifikasi."}
(BUKTI_DIR/"metadata.json").write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding="utf-8")
write_report(BUKTI_DIR,metadata,summaries,agreements,proxy,manual,ref_metrics,METHODS,EVENT)
# Cantumkan metrik independen apabila pengguna memasukkan referensi yang sah.
for title,rows in [("Titik verifikasi independen", manual),("Mask referensi independen",ref_metrics)]:
    if rows:
        with (BUKTI_DIR/"ringkasan_hasil.md").open("a",encoding="utf-8") as f:
            f.write(chr(10)+"## "+title+chr(10))
            f.write(pd.DataFrame(rows).to_string(index=False)+chr(10))


# Pemeriksaan integrasi hasil bawaan, bukan pengujian akurasi banjir.
checks=[]
def cek(label,condition):
    if not condition:raise AssertionError(label)
    checks.append(label)
cek("7 dataset asli dan hash cocok",len(arr)==7 and all(hashlib.sha256((DATA_DIR/name).read_bytes()).hexdigest()==digest for name,digest in EXPECTED_SHA256.items()))
cek("14 mask dan 14 tabel ringkasan",len(masks)==len(summaries)==14)
for r in summaries:
    key=(r["scene"],r["metode"]);label=labels[key];m=masks[key]
    sub=[f for f in features if (f["scene"],f["metode"])==key]
    cek(f"{key[0]} {key[1]}: label/luas/objek valid",
        np.array_equal(label>0,m) and (not (m&~shared).any()) and len(sub)==r["jumlah_objek"]
        and sum(s["jumlah_piksel"] for s in sub)==int(m.sum())
        and np.isclose(sum(s["luas_ha"] for s in sub),r["luas_ha"]))
cek("Kontur merepresentasikan semua objek",len(descriptors)==len(features) and len(signatures)==128*len(features))
cek("GeoTIFF lengkap",len(list(geodir.glob("*.tif")))==14)
cek("Label titik independen belum diisi otomatis",all(p["label_verifikasi"]=="" for p in independent))
if MODE_AOI=="BBOX" and DELTA_DB==-3 and MIN_PIXELS==20 and MEDIAN_SIZE==5:
    cek("Hasil Difference 31 Okt cocok laporan akhir",np.isclose(diff_area,8.95))
    cek("Hasil Otsu 31 Okt cocok laporan akhir",np.isclose(peak,76.64))
    cek("150 titik proxy",len(samples)==150)
(BUKTI_DIR/"hasil_pengujian_colab.txt").write_text(chr(10).join("LULUS | "+v for v in checks)+chr(10)+f"{len(checks)} pemeriksaan lulus."+chr(10),encoding="utf-8")
print(f"{len(checks)}/{len(checks)} pemeriksaan integrasi lulus (+3 unit test kontur).")
status=[
    ("Akuisisi/input 7 NPY","Selesai (hash cocok)"),
    ("Eksplorasi, preprocessing, 2 segmentasi","Selesai"),
    ("Fitur bentuk, intensitas, GLCM","Selesai"),
    ("Representasi kontur, kode rantai, signature, Fourier","Selesai"),
    ("Analisis sensitivitas, evaluasi proxy, kesepakatan","Selesai"),
    ("AOI administratif","Tersedia untuk irisan citra" if MODE_AOI=="ADMIN" else "Belum dipakai: BBox saja"),
    ("Ground truth independen","Evaluasi tersedia" if manual or ref_metrics else "Belum tersedia; perlu label independen"),
    ("ID produk, jam aktual, georeferensi asli","Perlu metadata asli CDSE")]
df_status=pd.DataFrame(status,columns=["Tahap","Status"])
df_status.to_csv(BUKTI_DIR/"checklist_kelulusan_pipeline.csv",index=False)
display(df_status)

# %% 10. Reproduksi gambar tambahan di laporan akhir
def generate_report_figures():
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Rectangle, Polygon
    from matplotlib.lines import Line2D
    from matplotlib.ticker import FormatStrFormatter
    from scipy.ndimage import binary_erosion
    P=OUT; O=GAMBAR_DIR
    evt=EVENT; vv=raw[EVENT]
    # Use masks, labels, baseline, threshold already calculated by common stages.
    m={f"{k}_{j}":masks[(k,method)] for k,_ in DATES for j,method in enumerate(METHODS)}
    l={f"{k}_{j}":labels[(k,method)] for k,_ in DATES for j,method in enumerate(METHODS)}
    raw_masks=[((db[EVENT]-ref)<DELTA_DB)&shared,(db[EVENT]<threshold)&(ref>=threshold)&shared]
    # Set identical style used in report creation, restore after generating figures.
    plt.rcParams.update({'font.size':10,'axes.titlesize':11,'font.family':'DejaVu Sans'})
    world=json.load(open(DATA_DIR/'ne_110m_admin_0_countries.geojson',encoding='utf-8'))
    fig,ax=plt.subplots(1,2,figsize=(11,4.3),gridspec_kw={'width_ratios':[1.15,1]})
    a=ax[0];a.set_facecolor('#E4F0F8')
    for f in world['features']:
     g=f['geometry'];polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']] if g['type']=='Polygon' else []
     for poly in polys:
      a.add_patch(Polygon(poly[0],closed=True,facecolor='#9cc2a5' if f['properties'].get('ADMIN')=='Indonesia' else '#e0e2e5',edgecolor='#516b65',linewidth=.4))
    a.set(xlim=(94,142),ylim=(-12,8),xlabel='Bujur (°)',ylabel='Lintang (°)',title='Lokasi Deli Tua di Indonesia');a.set_aspect('equal');a.grid(alpha=.2)
    a.scatter(98.78344,3.51629,s=62,c='#d5392c',edgecolor='white',zorder=5);a.annotate('Deli Tua\n98,7834° BT; 3,5163° LU',(98.78344,3.51629),(105,5),arrowprops={'arrowstyle':'->','color':'#d5392c'},fontsize=9,color='#8e2c22',weight='bold')
    a.text(118,-11.5,'Natural Earth 1:110 juta • generalisasi nasional',ha='center',fontsize=8,color='#526476')
    b=ax[1];b.imshow(vv,cmap='gray',vmin=-23,vmax=0,extent=[98.762798,98.804083,3.498,3.534581]);b.add_patch(Rectangle((98.762798,3.498),.041285,.036581,fill=False,ec='#ffb000',lw=2.5));b.set_title('Bingkai AOI pada VV 31 Oktober');b.set_xlabel('Bujur (° BT)');b.set_ylabel('Lintang (° LU)');b.set_xticks([98.766,98.783,98.8]);b.set_yticks([3.50,3.515,3.53]);b.xaxis.set_major_formatter(FormatStrFormatter('%.3f'));b.yaxis.set_major_formatter(FormatStrFormatter('%.3f'));b.annotate('U',xy=(.95,.95),xytext=(.95,.78),xycoords='axes fraction',ha='center',color='white',weight='bold',arrowprops={'arrowstyle':'-|>','color':'white'})
    fig.tight_layout();fig.savefig(O/'lokasi_aoi.png',dpi=220,bbox_inches='tight');plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(9,3.7))
    for j,a in enumerate(axs):
     a.imshow(vv,cmap='gray',vmin=-23,vmax=0);a.imshow(np.ma.masked_where(~m[f'{evt}_{j}'],m[f'{evt}_{j}']),cmap=ListedColormap(['#14cfef']),alpha=.92)
     summary=summary_lookup[(evt,METHODS[j])]; method_label=['Difference','Otsu air baru'][j]; ha=f'{summary["luas_ha"]:.2f}'.replace('.',','); a.set_title(f'{method_label} • {ha} ha • {summary["jumlah_objek"]} objek');a.axis('off')
    fig.legend(handles=[Line2D([0],[0],marker='s',color='none',markerfacecolor='#14cfef',label='Kandidat genangan',markersize=9)],loc='lower center',frameon=False)
    fig.tight_layout(rect=[0,.08,1,1]);fig.savefig(O/'segmentasi_event.png',dpi=220,bbox_inches='tight');plt.close(fig)
    fig,axs=plt.subplots(2,3,figsize=(10,6.2))
    for j in range(2):
     items=[raw_masks[j],m[f'{evt}_{j}'],l[f'{evt}_{j}']]
     for i,(a,im) in enumerate(zip(axs[j],items)):
      if i<2: a.imshow(im,cmap='gray',vmin=0,vmax=1)
      else:
       colors=np.vstack([[0.04,.08,.13,1],plt.get_cmap('tab20')((np.arange(max(1,int(im.max())))%20)/19)])
       a.imshow(im,cmap=ListedColormap(colors),interpolation='nearest',vmin=0,vmax=max(1,int(im.max())))
      n=['Difference','Otsu'][j];a.set_title([f'{n}: mentah ({im.sum():,} px)',f'{n}: bersih ({im.sum():,} px)',f'{n}: label ({im.max()} objek)'][i].replace(',','.'));a.axis('off')
    fig.tight_layout(pad=.5);fig.savefig(O/'morfologi_label.png',dpi=210,bbox_inches='tight');plt.close(fig)
    pts=pd.read_csv(VALIDASI_DIR/'titik_validasi_manual_template.csv')
    fig,axs=plt.subplots(1,2,figsize=(10,4.5))
    for j,a in enumerate(axs):
     pred=m[f'{evt}_{j}'][pts.baris_y.to_numpy(dtype=int),pts.kolom_x.to_numpy(dtype=int)]; truth=pts.label_proxy.astype(bool).to_numpy()
     a.imshow(vv,cmap='gray',vmin=-23,vmax=0); a.imshow(np.ma.masked_where(~m[f'{evt}_{j}'],m[f'{evt}_{j}']),cmap=ListedColormap(['#4fd5e2']),alpha=.55)
     for mask,color,marker,name in [(truth&~pred,'#ffaf25','o','FN (lewat proxy)'),(~truth&pred,'#f04a4a','x','FP (salah proxy)')]:
      a.scatter(pts.kolom_x[mask],pts.baris_y[mask],c=color,s=22 if marker=='o' else 65,marker=marker,label=f'{name}: {sum(mask)}',linewidths=1.3,edgecolors='black' if marker=='o' else None)
     a.axis('off');a.set_title(['Difference','Otsu air baru'][j]);a.legend(loc='lower left',fontsize=8,framealpha=.9)
    fig.tight_layout();fig.savefig(O/'galat_proxy.png',dpi=220,bbox_inches='tight');plt.close(fig)

    ft=pd.read_csv(EKSTRAKSI_DIR/'fitur_objek.csv');sg=pd.read_csv(EKSTRAKSI_DIR/'signature_kontur.csv');fd=pd.read_csv(EKSTRAKSI_DIR/'deskriptor_fourier.csv');ch=pd.read_csv(EKSTRAKSI_DIR/'kode_rantai_kontur.csv',dtype={'kode_rantai':str})
    fig,axs=plt.subplots(2,3,figsize=(12.5,7.3),gridspec_kw={'width_ratios':[1.15,1.18,1.18]})
    for j,method in enumerate(['Backscatter Difference','Otsu air baru']):
     subset=ft[(ft.scene==evt)&(ft.metode==method)].sort_values('luas_ha',ascending=False)
     if subset.empty:
      for a in axs[j]:a.axis('off');a.text(.5,.5,'Tidak ada objek kandidat',ha='center',va='center',transform=a.transAxes)
      continue
     f=subset.iloc[0];id=int(f.id_objek)
     labs=l[f'{evt}_{j}'];obj=labs==id; contour=obj&~binary_erosion(obj);yy,xx=np.where(obj); pad=24
     a=axs[j,0];a.imshow(vv,cmap='gray',vmin=-23,vmax=0);a.imshow(np.ma.masked_where(~contour,contour),cmap=ListedColormap(['#00d8f0']),alpha=.95);a.set(xlim=(max(0,xx.min()-pad),min(vv.shape[1],xx.max()+pad)),ylim=(min(vv.shape[0],yy.max()+pad),max(0,yy.min()-pad)));a.axis('off');a.set_title(f'{method}\nID {id}, {f.luas_ha:.2f} ha'.replace('.',','))
     s=sg[(sg.scene==evt)&(sg.metode==method)&(sg.id_objek==id)];a=axs[j,1];a.plot(s['sample'],s.radius_normalisasi,c='#126f83',lw=1.6);a.set(xlabel='Sampel (0–127)',ylabel='Radius ternormalisasi',title='Signature radial');a.grid(alpha=.25)
     r=fd[(fd.scene==evt)&(fd.metode==method)&(fd.id_objek==id)].iloc[0];q=ch[(ch.scene==evt)&(ch.metode==method)&(ch.id_objek==id)&(ch.jenis=='luar')].sort_values('jumlah_sisi',ascending=False).iloc[0]
     a=axs[j,2];a.bar(range(1,9),[r[f'FD{i}'] for i in range(1,9)],color='#26798b');a.set_xticks(range(1,9));a.set(xlabel='Harmonik k',ylabel='Magnitudo',title='Fourier (FD1–FD8)');a.grid(axis='y',alpha=.2);a.text(.5,-.32,'Kode rantai awal: '+q.kode_rantai[:22]+'…\nE=0, S=1, W=2, N=3',ha='center',transform=a.transAxes,fontsize=8.4)
    fig.subplots_adjust(wspace=.45,hspace=.75,bottom=.13,top=.92,left=.05,right=.98);fig.savefig(O/'representasi_lengkap.png',dpi=220,bbox_inches='tight');plt.close(fig)

    # Gambar residu aktual; file asli tetap dipertahankan agar cocok dengan PDF.
    fig,axs=plt.subplots(1,3,figsize=(13,4.4))
    residual=raw[EVENT]-db[EVENT]
    rmax=max(1,float(np.percentile(np.abs(residual[shared]),98)))
    for i,(im,title) in enumerate([(raw[EVENT],"Sebelum filter"),(db[EVENT],f"Median {MEDIAN_SIZE}×{MEDIAN_SIZE}"),(residual,"Residu raw − median")]):
     a=axs[i]
     if i<2:a.imshow(np.where(shared,im,np.nan),cmap="gray",vmin=lo,vmax=hi)
     else:
      h=a.imshow(np.where(shared,im,np.nan),cmap="RdBu_r",vmin=-rmax,vmax=rmax)
      fig.colorbar(h,ax=a,fraction=.05,pad=.04,label="dB")
     a.set_title(title);a.axis("off")
    fig.tight_layout();fig.savefig(GAMBAR_DIR/"residu_preprocessing.png",dpi=170);plt.close(fig)

with plt.rc_context():
    generate_report_figures()
for fname in ("lokasi_aoi.png","segmentasi_event.png","morfologi_label.png","representasi_lengkap.png","galat_proxy.png","residu_preprocessing.png"):
    tampilkan_gambar(GAMBAR_DIR/fname)

# %% 11. Tabel yang sama dengan laporan dan uji konsistensi
# Keluaran tabel persis struktur angka pada Laporan Akhir PCD Kelompok 8.
def export_report_tables():
    """Pemetaan tabel dan gambar ke hasil analisis, tanpa angka statis di perhitungan."""
    directory=TABEL_DIR
    directory.mkdir(parents=True,exist_ok=True)
    def save(name,data):
        frame=pd.DataFrame(data)
        frame.to_csv(directory/(name+".csv"),index=False)
        return frame
    dt=lambda k: pd.to_datetime(k[-8:],format="%Y%m%d").strftime("%d/%m/%Y")
    save("Tabel_2_1_identitas_AOI",[
        {"unsur":"Area","nilai":scope},{"unsur":"BBox WGS84","nilai":str(BBOX_WGS84)},
        {"unsur":"Ukuran grid","nilai":f"{shape[0]} × {shape[1]}"},
        {"unsur":"Resolusi nominal (m)","nilai":RES_M},
        {"unsur":"Luas nominal (km²)","nilai":shared.sum()*RES_M**2/1e6},
        {"unsur":"Luas nominal (ha)","nilai":shared.sum()*RES_M**2/1e4},
        {"unsur":"Sistem koordinat","nilai":"EPSG:4326; EPSG:32647 rekonstruksi"},
        {"unsur":"Batas","nilai":"study_bbox.geojson; bukan batas kecamatan terverifikasi"}
    ])
    data_info=[]
    for i,(k,title) in enumerate(DATES,1):
        record=next(r for r in dataset_metadata["records"] if r["file"]==k+".npy")
        data_info.append({"kode":f"S{i}","scene":k,"tanggal_nama_file":dt(k),"fase":title,
                          "produk":"Sentinel-1 GRD (menurut skrip kelompok)","UTC_aktual":record["actual_acquisition_utc"],
                          "ID_produk":record["product_id"],"awan":"N/A SAR","kanal":"VV + dataMask",
                          "format":"NPY float32 (VV linear + dataMask)","file":"data/"+record["file"],"sha256":record["sha256"]})
    save("Tabel_2_2_inventaris_scene",data_info)
    save("Tabel_2_3_data_acuan",[
        {"jenis":"Proxy","jumlah":len(samples),"positif":sum(p["label_proxy"]==1 for p in samples),
         "negatif":sum(p["label_proxy"]==0 for p in samples),"sumber":"Aturan SAR 13 Sep, 25 Okt, 31 Okt; seed 42; bukan ground truth"},
        {"jenis":"Independen","jumlah":len(independent),"positif":None,"negatif":None,"sumber":"Sampel acak seragam seed 2026; label belum tersedia"}
    ])
    import platform
    from importlib.metadata import version,PackageNotFoundError
    envs=[{"komponen":"Python","versi":platform.python_version()}]
    for pkg in ["numpy","scipy","pandas","matplotlib","Pillow","ipython","pyproj"]:
        try:v=version(pkg)
        except PackageNotFoundError:v="tidak terpasang (pyproj dapat menggunakan PROJ sistem)"
        envs.append({"komponen":pkg,"versi":v})
    save("Tabel_3_1_lingkungan_kerja",envs)
    save("Tabel_3_2_akuisisi",data_info)
    fstat=pd.DataFrame(stats).assign(tanggal=lambda x:x.scene.map(dt),kanal="VV",awan="N/A SAR")
    save("Tabel_3_3_statistik_VV",fstat[["tanggal","scene","kanal","min_db","max_db","mean_db","p05_db","p50_db","p95_db","nodata_dataMask_pct","awan"]])
    save("Tabel_3_4_prapemrosesan",[
        {"langkah":"dB","parameter":"10 log10(max(VV, 1e-6))"},
        {"langkah":"median spasial","parameter":f"{MEDIAN_SIZE} × {MEDIAN_SIZE}"},
        {"langkah":"komposit kering","parameter":"median temporal 4 citra kering"},
        {"langkah":"mask valid","parameter":int(shared.sum())}
    ])
    save("Tabel_3_5_3_6_segmentasi",[
        {"metode":METHODS[0],"ambang_db":DELTA_DB,"aturan":"db_t - ref < ambang"},
        {"metode":METHODS[1],"ambang_db":threshold,"aturan":"db_t < ambang dan ref >= ambang"}
    ])
    save("Tabel_3_7_morfologi",[
        {"langkah":"Hapus komponen kecil","konektivitas":4,"min_piksel":MIN_PIXELS},
        {"langkah":"Label akhir","konektivitas":8,"min_piksel":None}
    ])
    save("Tabel_3_8_fitur",[
        {"fitur":f,"sumber":"fitur_objek.csv"} for f in fields
    ])
    save("Tabel_3_9_seleksi_fitur",[{"status":"Tidak dilakukan; semua fitur deskriptif dipertahankan"}])
    save("Tabel_3_10_deskriptor",[
        {"deskriptor":"Kode rantai 4 arah", "jumlah":len(chain_rows),"unit":"loop"},
        {"deskriptor":"Signature radial 128 titik","jumlah":len(signatures),"unit":"sampel"},
        {"deskriptor":"Fourier FD1–FD8","jumlah":len(descriptors),"unit":"objek"}
    ])
    save("Tabel_3_11_metrik",[
        {"metrik":"IoU","rumus":"TP/(TP+FP+FN)"},
        {"metrik":"Presisi","rumus":"TP/(TP+FP)"},
        {"metrik":"Recall","rumus":"TP/(TP+FN)"},
        {"metrik":"Akurasi","rumus":"(TP+TN)/(TP+TN+FP+FN)"},
        {"metrik":"F1","rumus":"2TP/(2TP+FP+FN)"}
    ])
    rows=[]
    for k,title in DATES:
        d=summary_lookup[(k,METHODS[0])];o=summary_lookup[(k,METHODS[1])]
        rows.append({"tanggal":dt(k),"fase":k.split('_')[0].capitalize(),
                     "difference_ha":d["luas_ha"],"difference_km2":d["luas_km2"],"objek_D":d["jumlah_objek"],
                     "otsu_ha":o["luas_ha"],"otsu_km2":o["luas_km2"],"objek_O":o["jumlah_objek"]})
    t41=save("Tabel_4_1_luas_dan_objek",rows)
    df=pd.DataFrame(features)
    cols=["metode","id_objek","luas_ha","keliling_grid_m","kekompakan","eksentrisitas","rerata_db",
          "glcm_contrast","glcm_homogeneity","glcm_energy"]
    top=pd.concat([df[df.scene.eq(EVENT)&df.metode.eq(m)].sort_values("luas_ha",ascending=False).head(2) for m in METHODS])
    t42=save("Tabel_4_2_atribut_objek",top[cols])
    rows=[]
    for m in METHODS:
        for k1,k2 in ((DATES[4][0],EVENT),(EVENT,DATES[6][0])):
            a=summary_lookup[(k1,m)]["luas_ha"];b=summary_lookup[(k2,m)]["luas_ha"]
            rows.append({"metode":m,"tanggal_awal":dt(k1),"tanggal_akhir":dt(k2),
                         "awal_ha":a,"akhir_ha":b,"selisih_ha":b-a,
                         "selisih_persen":(b/a-1)*100 if a else None})
    t43=save("Tabel_4_3_perubahan_antarwaktu",rows)
    rows=[]
    for method in METHODS:
        a=next(r for r in aggs if r["scene"]==EVENT and r["metode"]==method)
        rows.append({**summary_lookup[(EVENT,method)],**a})
    t44=save("Tabel_4_4_perbandingan_metode",rows)
    t51=save("Tabel_5_1_evaluasi_proxy",proxy)
    # Both confusion matrices are exported; the report's Tabel 5.2 presents Difference.
    t52=save("Tabel_5_2_matriks_kebingungan",[
        {"metode":r["metode"],"prediksi":"positif","proxy_positif":r["TP"],"proxy_negatif":r["FP"]} for r in proxy]+[
        {"metode":r["metode"],"prediksi":"negatif","proxy_positif":r["FN"],"proxy_negatif":r["TN"]} for r in proxy])
    diag_event=next(r for r in diag if r["scene"]==EVENT)
    agree_event=next(r for r in agreements if r["scene"]==EVENT)
    rows=[{"tahap":"Prapemrosesan","indikator":k,"nilai":v} for k,v in diag_event.items() if k!="scene"]
    rows += [{"tahap":"Segmentasi","indikator":k,"nilai":v} for k,v in agree_event.items() if k!="scene"]
    rows += [{"tahap":"Pembersihan","indikator":r["metode"]+" persen_dihapus","nilai":r["persen_dihapus"]} for r in diagnostics if r["scene"]==EVENT]
    rows += [{"tahap":"Evaluasi proxy","indikator":r["metode"]+" FN","nilai":r["FN"]} for r in proxy]
    rows += [{"tahap":"Evaluasi independen","indikator":"Jumlah label manual terisi","nilai":manual[0]["n"] if manual else 0}]
    save("Tabel_5_3_bukti_kuantitatif_galat",rows)
    save("Tabel_A_1_metadata_SHA256",data_info)
    print("Tabel hasil utama (angka dihitung dari data):")
    display(t41.round(4));display(t42.round(4));display(t43.round(4));display(t44.round(4));display(t51.round(4))

export_report_tables()

# Gambar alur metode (diagram konseptual, tidak digunakan sebagai masukan).
def draw_pipeline():
    from matplotlib.patches import FancyBboxPatch
    labels_flow=["1. Akuisisi\n7 NPY + dataMask","2. Eksplorasi &\nprapemrosesan","3. Segmentasi\nDifference + Otsu","4. Morfologi\ndan label","5. Fitur &\nrepresentasi","6. Evaluasi, analisis\ndan ekspor"]
    fig,ax=plt.subplots(figsize=(12,2.5))
    for i,label in enumerate(labels_flow):
        x=i*2.0
        ax.add_patch(FancyBboxPatch((x,.43),1.7,1.05,boxstyle="round,pad=.08",facecolor="#e4edf4",edgecolor="#335e79"))
        ax.text(x+.85,.95,label,ha="center",va="center",fontsize=9,color="#193a51",weight="bold")
        if i<len(labels_flow)-1:ax.annotate("",xy=(x+1.95,.95),xytext=(x+1.78,.95),arrowprops={"arrowstyle":"->","color":"#335e79"})
    ax.set(xlim=(-.15,11.8),ylim=(0,2));ax.axis("off");fig.tight_layout()
    fig.savefig(GAMBAR_DIR/"alur_pipeline.png",dpi=180,bbox_inches="tight");plt.close(fig)
draw_pipeline()

# File mapping: output directly linked to report numbers.
report_map=[
("Gambar 2.1","gambar/lokasi_aoi.png","NPY 31 Okt, study_bbox.geojson & Natural Earth"),
("Gambar 2.2","gambar/titik_validasi_proxy.png","titik_validasi_manual_template.csv + NPY"),
("Gambar 3.1","gambar/alur_pipeline.png","Diagram tahap program (konseptual)"),
("Gambar 3.2","gambar/histogram_backscatter.png","7 array VV dB"),
("Gambar 3.3","gambar/komposit_temporal_rgb.png","VV 13 Sep, 31 Okt, 6 Nov"),
("Gambar 3.4","gambar/citra_multitemporal.png","VV 13 Sep, 25 Okt, 31 Okt, 6 Nov"),
("Gambar 3.5","gambar/preprocessing_perbandingan.png","Raw VV, median, komposit kering; panel ketiga asli bukan residu"),
("Tambahan Gambar 3.5","gambar/residu_preprocessing.png","Residu aktual raw VV − median"),
("Gambar 3.6","gambar/peta_selisih_db.png","db−ref"),
("Gambar 3.7","gambar/segmentasi_event.png","Mask Difference, Otsu dan NPY"),
("Gambar 3.8","gambar/morfologi_label.png","Mask sebelum/sesudah dan label objek"),
("Gambar 3.9","gambar/representasi_lengkap.png","fitur_objek.csv, signature_kontur.csv, deskriptor_fourier.csv, kode_rantai_kontur.csv"),
("Gambar 4.1","gambar/perbandingan_segmentasi.png","masks + NPY tiga fase"),
("Gambar 4.2","gambar/grafik_luas.png","ringkasan_luas.csv"),
("Gambar 5.1","gambar/galat_proxy.png","Label proxy & mask segar; bukan ground truth"),
("Gambar B.1","gambar/peta_kesepakatan_metode.png","Irisan/gabungan kedua mask"),
("Gambar C.1","gambar/grafik_sensitivitas.png","sensitivitas_parameter.csv"),
("Gambar C.2","gambar/peta_titik_independen.png","titik_independen_dengan_koordinat.csv; label kosong"),]
table_map=[
("Tabel 2.1","Tabel_2_1_identitas_AOI","metadata.json / study_bbox.geojson"),
("Tabel 2.2","Tabel_2_2_inventaris_scene","metadata_dataset.json"),
("Tabel 2.3","Tabel_2_3_data_acuan","titik_validasi_manual_template.csv dan titik_validasi_independen_template.csv"),
("Tabel 3.1","Tabel_3_1_lingkungan_kerja","Versi runtime aktual"),
("Tabel 3.2","Tabel_3_2_akuisisi","metadata_dataset.json dan kode akuisisi"),
("Tabel 3.3","Tabel_3_3_statistik_VV","statistik_citra.csv"),
("Tabel 3.4","Tabel_3_4_prapemrosesan","diagnostik_preprocessing.csv + parameter"),
("Tabel 3.5–3.6","Tabel_3_5_3_6_segmentasi","metadata.json + aturan segmentasi"),
("Tabel 3.7","Tabel_3_7_morfologi","diagnostik_morfologi.csv + parameter"),
("Tabel 3.8","Tabel_3_8_fitur","fitur_objek.csv"),
("Tabel 3.9","Tabel_3_9_seleksi_fitur","Status deskriptif, tanpa ML"),
("Tabel 3.10","Tabel_3_10_deskriptor","kode_rantai_kontur.csv, signature_kontur.csv, deskriptor_fourier.csv"),
("Tabel 3.11","Tabel_3_11_metrik","Rumus evaluasi proxy"),
("Tabel 4.1","Tabel_4_1_luas_dan_objek","ringkasan_luas.csv"),
("Tabel 4.2","Tabel_4_2_atribut_objek","fitur_objek.csv"),
("Tabel 4.3","Tabel_4_3_perubahan_antarwaktu","ringkasan_luas.csv"),
("Tabel 4.4","Tabel_4_4_perbandingan_metode","ringkasan_fitur.csv, ringkasan_luas.csv"),
("Tabel 5.1","Tabel_5_1_evaluasi_proxy","evaluasi_proxy.csv"),
("Tabel 5.2","Tabel_5_2_matriks_kebingungan","evaluasi_proxy.csv"),
("Tabel 5.3","Tabel_5_3_bukti_kuantitatif_galat","diagnostik_preprocessing.csv, diagnostik_morfologi.csv, kesepakatan_metode.csv, evaluasi_proxy.csv"),
("Tabel A.1","Tabel_A_1_metadata_SHA256","metadata_dataset.json dan SHA-256 aktual")
]
report_map += [(number,"tabel_laporan/"+name+".csv",source) for number,name,source in table_map]
report_map += [("Tabel B.1","bukti/indeks_output_laporan.csv","Daftar keluaran; rujuk pula checklist_kelulusan_pipeline.csv")]
pd.DataFrame(report_map,columns=["bagian_laporan","berkas","sumber"]).to_csv(BUKTI_DIR/"indeks_output_laporan.csv",index=False)

# Validasi terhadap angka laporan: konstanta referensi hanya untuk pengujian.
# Jangan dipakai sebagai masukan segmentasi/ekstraksi. Semua hasil telah dihitung di atas.
report_checks=[]
def verify_report(name,ok):
    if not bool(ok):raise AssertionError("Ketidakcocokan dengan laporan: "+name)
    report_checks.append(name)
default_run=(MODE_AOI=="BBOX" and DELTA_DB==-3 and MIN_PIXELS==20 and MEDIAN_SIZE==5 and RES_M==10)
if default_run:
    verify_report("AOI nominal 404 × 459 dan 185436 piksel valid",shape==(404,459) and shared.sum()==185436)
    verify_report("Ambang Otsu laporan -6.5024 dB",np.isclose(threshold,-6.502418518066406,atol=1e-6))
    # 7 scene × 2 metode, luas dan jumlah objek; Tabel 4.1.
    expected=[(2.15,8,38.37,119),(0,0,23.61,77),(.84,2,36.26,111),(.47,2,20.21,72),
              (10.54,13,42.09,135),(8.95,18,76.64,211),(11.61,13,31.47,107)]
    for (k,_),(ha1,n1,ha2,n2) in zip(DATES,expected):
        a=summary_lookup[(k,METHODS[0])];b=summary_lookup[(k,METHODS[1])]
        verify_report("Tabel 4.1 "+k,np.isclose(a["luas_ha"],ha1) and a["jumlah_objek"]==n1 and np.isclose(b["luas_ha"],ha2) and b["jumlah_objek"]==n2)
    verify_report("888 objek, 947 loop, 113664 signature",len(features)==len(descriptors)==888 and len(chain_rows)==947 and len(signatures)==113664)
    a,b=[summary_lookup[(EVENT,m)] for m in METHODS]
    verify_report("Mask mentah dan bersih 31 Okt (2195→895; 15595→7664)",
                  [a["piksel_sebelum_filter"],a["piksel_kandidat"],b["piksel_sebelum_filter"],b["piksel_kandidat"]]==[2195,895,15595,7664])
    ev=next(r for r in agreements if r["scene"]==EVENT)
    verify_report("Irisan 114, gabungan 8445 dan IoU antarmetode 1.35%",ev["irisan_piksel"]==114 and ev["gabungan_piksel"]==8445 and round(100*ev["IoU_antarmetode"],2)==1.35)
    for r,expected_cm in zip(proxy,[(4,74,1,71),(3,69,6,72)]):
        verify_report("Confusion matrix "+r["metode"],tuple(r[k] for k in ["TP","TN","FP","FN"])==expected_cm and r["n"]==150)
    verify_report("150 titik proxy seimbang dan 150 titik independen kosong",len(samples)==150 and sum(r["label_proxy"] for r in samples)==75 and len(independent)==150 and all(not r["label_verifikasi"] for r in independent))
    d=next(r for r in diag if r["scene"]==EVENT)
    verify_report("Simpangan baku preprocessing 3.86 → 2.49 dB",round(d["std_raw_db"],2)==3.86 and round(d["std_filtered_db"],2)==2.49)
    # Verify the printed aggregated feature values at report precision.
    rounding=[("mean_luas_ha",3),("maks_luas_ha",2),("mean_keliling_grid_m",2),("mean_kekompakan",3),
              ("mean_eksentrisitas",3),("mean_rerata_db",2),("mean_std_db",2),("mean_glcm_contrast",3),
              ("mean_glcm_homogeneity",3),("mean_glcm_energy",3)]
    expected_agg=[(.497,1.61,388.89,.391,.779,-11.04,.89,.311,.861,.587),
                  (.363,1.47,434.41,.279,.819,-7.38,.54,.169,.917,.759)]
    for meth,goal in zip(METHODS,expected_agg):
        v=next(r for r in aggs if r["scene"]==EVENT and r["metode"]==meth)
        verify_report("Tabel 4.4 "+meth,all(round(v[k],n)==e for (k,n),e in zip(rounding,goal)))
    for meth,goal in zip(METHODS,[[21.95,12.49,8.95,5.49],[155.95,106.31,76.64,22.06]]):
        t=DELTA_DB if meth==METHODS[0] else threshold
        subset=sorted([r for r in sens if r["metode"]==meth and np.isclose(r["threshold_db"],t)],key=lambda r:r["min_piksel"])
        verify_report("Sensitivitas parameter "+meth,np.allclose([r["luas_ha"] for r in subset],goal))
else:
    print("Konfigurasi bukan default laporan: pembanding angka tetap dilewati.")
verify_report("Seluruh file pada indeks laporan tersedia",all((OUT/f).is_file() for _,f,_ in report_map))
verify_report("11 berkas sumber cocok SHA-256",all(hashlib.sha256((DATA_DIR/n).read_bytes()).hexdigest()==h for n,h in expected_inputs.items()))
(BUKTI_DIR/"verifikasi_kesesuaian_laporan.txt").write_text(
    "UJI REPRODUKSI KOMPUTASI (BUKAN AKURASI BANJIR)\n"+("Default laporan.\n" if default_run else "Konfigurasi alternatif.\n")+
    "\n".join("LULUS | "+v for v in report_checks)+f"\n{len(report_checks)}/{len(report_checks)} pemeriksaan lulus.\n",encoding="utf-8")
# Output manifest: hash of generated files (including all figures/tables) for audit.
entries=[]
for f in sorted(OUT.rglob("*")):
    if f.is_file() and f.name!="manifest_output_sha256.csv":
        entries.append({"file":f.relative_to(OUT).as_posix(),"bytes":f.stat().st_size,"sha256":hashlib.sha256(f.read_bytes()).hexdigest()})
pd.DataFrame(entries).to_csv(BUKTI_DIR/"manifest_output_sha256.csv",index=False)
print(f"{len(report_checks)}/{len(report_checks)} uji kesesuaian laporan lulus.")
tampilkan_gambar(GAMBAR_DIR/"alur_pipeline.png")

# %% 12. Ekspor ZIP hasil
zip_out=Path(shutil.make_archive(str(BASE/OUT.name),"zip",root_dir=OUT))
print("ZIP hasil:",zip_out if IN_COLAB else str(zip_out),"|",f"{zip_out.stat().st_size/1024**2:.2f} MB")
if IN_COLAB and AUTO_DOWNLOAD:
    from google.colab import files
    files.download(str(zip_out))
