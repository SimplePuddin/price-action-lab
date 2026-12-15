"""Load the local UI before polling. Never touch user data during recovery."""
import gzip
import hashlib
import io

HELP="""<!doctype html><html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Research Lab • Başlatma yardımı</title>
<style>body{background:#101c27;color:#ecf4fb;font:18px/1.6 Segoe UI,sans-serif;max-width:670px;margin:10vh auto;padding:25px}b,a{color:#72e5c2}</style>
<b>PriceAction Research Lab</b><h1>Arayüz dosyası açılamadı</h1>
<p>BASLA.html ve yedek kopyası eksik, bozuk veya okunamıyor.</p>
<p>Kayıt penceresini kapat. ZIP dosyasına sağ tıkla ve <b>Tümünü ayıkla</b> seçeneğini kullan. Ayıklanan klasörde BASLA.cmd dosyasını aç.</p>
<p>Eski veri_21 klasörünü silme. Ayrıntılar komut penceresinde.</p></html>""".encode()

def load(root):
    paths=(root/'BASLA.html',root/'bridge'/'panel.gz')
    for i,path in enumerate(paths):
        try:
            data=path.read_bytes()
            if i:
                with gzip.GzipFile(fileobj=io.BytesIO(data)) as f:
                    data=f.read(16*1024*1024)
            if not data.startswith(b'<!doctype html>') or b'</html>' not in data[-64:] or b'__APP__' in data:
                raise ValueError('html')
            if hashlib.sha256(data).hexdigest()!=EXPECTED:
                raise ValueError('digest')
            if i:print('BASLA.html yerine paket içindeki yedek arayüz açıldı.',flush=True)
            return data
        except (OSError,EOFError,ValueError,gzip.zlib.error) as exc:
            print('Arayüz okunamadı •',path.name,type(exc).__name__,flush=True)
    return None

EXPECTED='0d9cb88e6c3abbc3ea45763334b3399c3a7c4ff9d8292b4688032f3d204ca02c'
