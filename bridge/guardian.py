import ctypes
import os
import shutil
import threading
import time
from recorder import event

def notice(text):
    if os.name=='nt':
        def show():
            try:
                # Timed notice on the local desktop. No account or price details.
                lib=ctypes.WinDLL('wtsapi32')
                sent=ctypes.c_ulong()
                title='PriceAction Research Lab'
                a,b=ctypes.c_wchar_p(title),ctypes.c_wchar_p(text)
                lib.WTSSendMessageW(None,-1,a,len(title.encode('utf-16le')),b,
                    len(text.encode('utf-16le')),0x30,12,ctypes.byref(sent),False)
            except (AttributeError,OSError):
                pass
        threading.Thread(target=show,daemon=True).start()

def problems(state,now,free,gap):
    issues=[]
    if free<256*1024**2:issues.append('Diskte 256 MB altında yer kaldı. Yazma durdu.')
    if gap>20:issues.append('Uyku veya işlem kesintisi algılandı. Eksik aralığı geçmişten denetle.')
    if state['error']:issues.append(state['error'])
    if now-state['beat']>40:issues.append('Kayıt döngüsü 40 saniyedir yanıt vermiyor.')
    if now-state['ok']>75:issues.append('75 saniyedir başarılı okuma yok.')
    for s,q in state['quotes'].items():
        age=now-q['ms']/1000
        if age>120:issues.append(s+' son fiyat 2 dakikadan eski. Piyasa kapalı olabilir.')
        if age< -10:issues.append(s+' veri saati ileride. Saat farkını kontrol et.')
    return issues

def watch(app):
    last=time.time(); previous=[]; history={}
    while not app.stop.is_set():
        now=time.time()
        try:free=shutil.disk_usage(app.path.parent).free
        except OSError:free=0
        if free<256*1024**2:app.freeze.set()
        else:app.freeze.clear()
        alerts=problems(app.state(),now,free,now-last)
        last=now
        app.update(alerts=alerts,free=free)
        if previous!=alerts:
            fresh=[x for x in alerts if now-history.get(x,0)>600]
            if fresh:
                for x in fresh:history[x]=now
                notice('\n'.join(fresh))
            if free>8*1024**2:
                try:event(app.path,'uyarı' if alerts else 'normal',' · '.join(alerts) or 'İzlenen durum normale döndü.')
                except Exception:pass
            previous=alerts
        app.stop.wait(3)

