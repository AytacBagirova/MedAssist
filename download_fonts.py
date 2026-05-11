import os
import requests

fonts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
os.makedirs(fonts_dir, exist_ok=True)

# SourceForge-dan birbaşa TTF yükləmə
fonts = {
    "DejaVuSans.ttf":         "https://sourceforge.net/projects/dejavu/files/dejavu/2.37/dejavu-fonts-ttf-2.37.zip/download",
}

# Zip yüklə və çıxart
import zipfile
import io

print("DejaVu fonts paketi yüklənir...")
url  = "https://sourceforge.net/projects/dejavu/files/dejavu/2.37/dejavu-fonts-ttf-2.37.zip/download"
resp = requests.get(url, timeout=60, allow_redirects=True)

if resp.status_code == 200:
    z = zipfile.ZipFile(io.BytesIO(resp.content))
    needed = ["DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf"]
    for item in z.namelist():
        for font in needed:
            if item.endswith(font):
                data = z.read(item)
                path = os.path.join(fonts_dir, font)
                with open(path, "wb") as f:
                    f.write(data)
                print(f"✓ {font} yükləndi")
    print("\nBütün fontlar hazırdır!")
else:
    print(f"Xəta: {resp.status_code}")