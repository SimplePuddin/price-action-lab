"""Optional Windows cp312 wheels. Download on explicit DEMO launch only."""
import urllib.request,hashlib,zipfile,io,sys,os,tempfile,shutil
from pathlib import Path
FILES=[
 ('36/fa/8c9210162ca1b88529ab76b41ba02d433fd54fecaf6feb70ef9f124683f1/numpy-2.2.6-cp312-cp312-win_amd64.whl','c1f9540be57940698ed329904db803cf7a402f3fc200bfe599334c9bd84a40b2'),
 ('90/ed/525a69afbc050f5b19342a6ddada4f086e2aa9ef63b987bef5d723f29586/metatrader5-5.0.6231-cp312-cp312-win_amd64.whl','b94b1f8f52087ae36dfac5f352a96f5d04fe308704d9515f82cf5d1470bc31d4')]
def fetch(out):
    for path,h in FILES:
        print(path.split('/')[-1],flush=True)
        with urllib.request.urlopen('https://files.pythonhosted.org/packages/'+path,timeout=70) as f:
            data=f.read(35000000)
        if hashlib.sha256(data).hexdigest()!=h:raise ValueError('Paket doğrulanamadı')
        with zipfile.ZipFile(io.BytesIO(data)) as z:z.extractall(out)
def load(root):
    out=root/'mt5_312_6231'
    if not out.exists():
        print('İlk demo açılışında MetaTrader5 ve NumPy indiriliyor.',flush=True)
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            cache=Path(tmp)/'modules'
            fetch(cache)
            cache.rename(out)
    sys.path.append(str(out))
    import MetaTrader5 as mt
    if mt.__version__!='5.0.6231':raise ValueError('MT5 sürümü uyuşmuyor')
    return mt

