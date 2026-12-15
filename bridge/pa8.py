"""Read only the current demo's XAUUSD V8 log. Never scan accounts or accept a file path from HTTP."""
from pathlib import Path
import os
import stat

LIMIT=8*1024**2
HEADER="schema,utc,event,bar,family,side,lot,price,sl,tp,net,balance,hourTR,bid,ask,meanRange,edge,normalLot,smallLot,riskPerLot,exitCode,gross,fees,mae,mfe,phase,group,change,observed,deltaR"

def name_for(server,login):
    text=f'{server}|{int(login)}|XAUUSD'.encode('utf-16-le')
    code=17
    for j in range(0,len(text),2):
        code=(code*131+text[j]+256*text[j+1])%2147483647
    return 'AltinPA8_'+str(code)+'.csv'

def safe_dir(p):
    st=p.lstat()
    return not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400

def read_demo(reader):
    reader.check()
    a=reader.api.account_info()
    if not a or (a.server,a.login)!=reader.identity or getattr(a,'currency','')!='USD' or a.trade_mode!=0:
        return None,'V8 için aynı USD demo hesabı gerekli.'
    info=reader.api.terminal_info()
    if not info or not getattr(info,'data_path',None):
        return None,'MT5 veri klasörü bulunamadı.'
    try:
        folder=Path(info.data_path).resolve(strict=True)
        files=folder/'MQL5'/'Files'
        path=files/name_for(*reader.identity)
        if not all(safe_dir(p) for p in (files.parent,files,path)) or not path.is_file():
            return None,'Günlük yolu güvenli biçimde doğrulanamadı.'
        if path.resolve(strict=True).parent!=files:
            return None,'Beklenmeyen günlük konumu.'
        with path.open('rb') as f:
            before=os.fstat(f.fileno())
            if before.st_size>LIMIT:return None,'Günlük 8 MB sınırını aşıyor.'
            raw=f.read(LIMIT+1)
            end=os.fstat(f.fileno())
        reader.check()
        if len(raw)!=before.st_size or end.st_mtime_ns!=before.st_mtime_ns or not raw.endswith(b'\n'):
            return None,'Günlük yazılıyor. Tekrar okunacak.'
        text=raw.decode('utf-8-sig')
        if not text.startswith((HEADER+'\nPA8,',HEADER+'\r\nPA8,')):
            return None,'V8 demo günlüğü bekleniyor.'
        return text,'Demo günlüğü okundu.'
    except FileNotFoundError:
        return None,'Bu hesapta XAUUSD günlüğü bulunamadı. V8’de izleme başlat veya CSV seç.'
    except (OSError,UnicodeError):
        return None,'Günlüğe erişilemedi. Tekrar denenecek.'

