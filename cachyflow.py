#!/usr/bin/python3
"""
🎵 CACHYFLOW v3.0 - Profesyonel Linux Sistem İzleme Aracı
eBPF + PyQt6 + Ambient Ses Motoru ile gerçek zamanlı sistem metrikleri.
"""

import sys
import os
import signal
import time
import subprocess
import numpy as np
import wave
import io
import threading
from queue import Queue
from bcc import BPF
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt6.QtCore import Qt, QTimer

# Ses motoru için ortam değişkenlerini en başta ayarla (sudo ile çalışırken ses sorunu olmasın)
os.environ['XDG_RUNTIME_DIR'] = '/run/user/1000'
os.environ['PULSE_SERVER'] = 'unix:/run/user/1000/pulse/native'

try:
    import sounddevice as sd
    SES_DESTEGI_VAR = True
except ImportError:
    SES_DESTEGI_VAR = False
    print("⚠️ sounddevice bulunamadı. Ambient ses devre dışı.")

# ═══════════════════════════════════════════════════════════════
# GLOBAL DURUM
# ═══════════════════════════════════════════════════════════════
kapaniyor = False
b = None
app_ref = None

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 1: AMBIENT SES MOTORU
# ═══════════════════════════════════════════════════════════════
class AmbientSesMotoru:
    def __init__(self):
        self.is_muted = False
        self.target_freq = 110.0
        self.current_freq = 110.0
        self.target_amp = 0.03
        self.current_amp = 0.03
        self.phase = 0.0
        self.sample_rate = 44100
        self.stream = None

    def update_target(self, cpu_usage):
        # CPU 0-100 arasını 110Hz - 440Hz arasına haritala
        self.target_freq = 110.0 + (cpu_usage / 100.0) * 330.0
        # CPU arttıkça ses biraz daha duyulur olsun (0.02 - 0.12)
        self.target_amp = 0.02 + (cpu_usage / 100.0) * 0.10

    def audio_callback(self, outdata, frames, time_info, status):
        if self.is_muted or self.current_amp < 0.01:
            outdata.fill(0)
            return
        
        # Yumuşak geçiş (Lerp) - sesin "çatlamasını" önler
        self.current_freq += (self.target_freq - self.current_freq) * 0.05
        self.current_amp += (self.target_amp - self.current_amp) * 0.05
        
        t = np.arange(frames) / self.sample_rate
        
        # Ambient Drone: Temel frekans + 5'li armonik (daha zengin ses)
        wave1 = np.sin(2 * np.pi * self.current_freq * t + self.phase)
        wave2 = np.sin(2 * np.pi * (self.current_freq * 1.5) * t + self.phase * 1.5) * 0.4
        
        audio = (wave1 + wave2) * self.current_amp
        self.phase += 2 * np.pi * self.current_freq * frames / self.sample_rate
        
        # Stereo çıkış
        outdata[:] = np.column_stack((audio, audio))

    def start(self):
        if not SES_DESTEGI_VAR: return
        try:
            self.stream = sd.OutputStream(samplerate=self.sample_rate, channels=2, callback=self.audio_callback, blocksize=1024)
            self.stream.start()
        except Exception as e:
            print(f"⚠️ Ses motoru başlatılamadı: {e}")

    def stop(self):
        if self.stream:
            self.stream.stop()
            self.stream.close()

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 2: SİSTEM METRİKLERİ OKUYUCU
# ═══════════════════════════════════════════════════════════════
class SistemMetrikleri:
    def __init__(self):
        self.son_cpu = self._cpu_oku()
        self.son_disk = self._disk_oku()
    
    def _cpu_oku(self):
        with open('/proc/stat', 'r') as f:
            return [int(x) for x in f.readline().split()[1:8]]
    
    def cpu_kullanimi(self):
        simdiki = self._cpu_oku()
        onceki = self.son_cpu
        self.son_cpu = simdiki
        idle = simdiki[3] - onceki[3]
        toplam = sum(simdiki) - sum(onceki)
        return round((1.0 - idle / toplam) * 100, 1) if toplam > 0 else 0.0
    
    def ram_kullanimi(self):
        with open('/proc/meminfo', 'r') as f:
            mem = {s.split()[0].rstrip(':'): int(s.split()[1]) for s in f.readlines() if len(s.split()) >= 2}
        toplam = mem['MemTotal']
        kullanilan = toplam - mem.get('MemAvailable', mem['MemFree'])
        return round((kullanilan / toplam) * 100, 1)
    
    def _disk_oku(self):
        with open('/proc/diskstats', 'r') as f:
            for satir in f:
                parca = satir.split()
                if len(parca) >= 14:
                    disk_adi = parca[2]
                    if disk_adi.startswith('nvme'):
                        if 'p' not in disk_adi:
                            return (int(parca[5]), int(parca[9]))
                    elif disk_adi.startswith('sd') or disk_adi.startswith('vd'):
                        if not disk_adi[-1].isdigit():
                            return (int(parca[5]), int(parca[9]))
        return (0, 0)
    
    def disk_io(self):
        simdiki = self._disk_oku()
        onceki = self.son_disk
        self.son_disk = simdiki
        return round((simdiki[0] - onceki[0]) * 512 / 1024 / 1024, 2), round((simdiki[1] - onceki[1]) * 512 / 1024 / 1024, 2)

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 3: ANLIK BİP SESİ (Program başlatma olayları için)
# ═══════════════════════════════════════════════════════════════
def bip_sesi(frekans=440, sure=0.1):
    if kapaniyor: return
    try:
        t = np.linspace(0, sure, int(44100 * sure), False)
        dalga = np.sin(frekans * t * 2 * np.pi)
        zarf = np.ones_like(dalga)
        zarf[:100], zarf[-100:] = np.linspace(0, 1, 100), np.linspace(1, 0, 100)
        ses_int16 = ((dalga * zarf * 0.3) * 32767).astype(np.int16)
        
        buffer = io.BytesIO()
        with wave.open(buffer, 'wb') as wf:
            wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(44100)
            wf.writeframes(ses_int16.tobytes())
        
        temp_path = f'/tmp/bip_{frekans}.wav'
        with open(temp_path, 'wb') as f: f.write(buffer.getvalue())
        
        subprocess.Popen(['paplay', temp_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception: pass

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 4: eBPF PROGRAMI
# ═══════════════════════════════════════════════════════════════
bpf_programu = """
#include <uapi/linux/ptrace.h>
struct veri_t { char isim[16]; };
BPF_PERF_OUTPUT(olaylar);
int yeni_program_basladi(void *ctx) {
    struct veri_t veri = {};
    bpf_get_current_comm(&veri.isim, sizeof(veri.isim));
    olaylar.perf_submit(ctx, &veri, sizeof(veri));
    return 0;
}
"""

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 5: PyQt6 WIDGET
# ═══════════════════════════════════════════════════════════════
class CachyFlowWidget(QWidget):
    def __init__(self, olay_kuyrugu, ses_motoru):
        super().__init__()
        self.olay_kuyrugu = olay_kuyrugu
        self.ses_motoru = ses_motoru
        self.metrikler = SistemMetrikleri()
        
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(380, 520)
        self.drag_pos = None

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(15, 15, 15, 15)

        self.container = QLabel(self)
        self.container.setStyleSheet("QLabel { background-color: rgba(15, 15, 25, 0.85); border: 1px solid rgba(255, 255, 255, 0.12); border-radius: 18px; }")
        
        self.inner_layout = QVBoxLayout(self.container)
        self.inner_layout.setContentsMargins(20, 18, 20, 18)
        self.inner_layout.setSpacing(10)

        # --- BAŞLIK ---
        baslik_satir = QHBoxLayout()
        self.title_label = QLabel("🎵 CACHYFLOW")
        self.title_label.setStyleSheet("color: #00d4ff; font-size: 15px; font-weight: bold; letter-spacing: 1px;")
        
        self.ses_btn = QPushButton("🔊")
        self.ses_btn.setFixedSize(26, 26)
        self.ses_btn.setStyleSheet("QPushButton { background-color: rgba(0, 212, 255, 0.2); color: #00d4ff; border: 1px solid rgba(0, 212, 255, 0.3); border-radius: 13px; font-size: 14px; } QPushButton:hover { background-color: rgba(0, 212, 255, 0.4); }")
        self.ses_btn.clicked.connect(self.ses_durumunu_degistir)
        
        self.kapat_btn = QPushButton("✕")
        self.kapat_btn.setFixedSize(26, 26)
        self.kapat_btn.setStyleSheet("QPushButton { background-color: rgba(255, 80, 80, 0.2); color: #ff5050; border: 1px solid rgba(255, 80, 80, 0.3); border-radius: 13px; font-weight: bold; font-size: 12px; } QPushButton:hover { background-color: rgba(255, 80, 80, 0.5); color: white; }")
        self.kapat_btn.clicked.connect(self.kapat)
        
        baslik_satir.addWidget(self.title_label)
        baslik_satir.addStretch()
        baslik_satir.addWidget(self.ses_btn)
        baslik_satir.addWidget(self.kapat_btn)
        self.inner_layout.addLayout(baslik_satir)
        self.inner_layout.addWidget(self.create_line())

        # --- METRİKLER & SPARKLINE ---
        self.cpu_bar = self.create_metrik_satiri("CPU", "#00d4ff")
        self.cpu_sparkline = QLabel("▁▁▁▁▁▁▁▁▁▁▁▁▁▁▁")
        self.cpu_sparkline.setStyleSheet("color: #00d4ff; font-size: 14px; letter-spacing: 2px; font-family: monospace;")
        self.cpu_sparkline.setAlignment(Qt.AlignmentFlag.AlignRight)
        
        self.ram_bar = self.create_metrik_satiri("RAM", "#ff8800")
        self.disk_bar = self.create_metrik_satiri("DISK", "#ff55ff")
        
        self.inner_layout.addWidget(self.cpu_bar['widget'])
        self.inner_layout.addWidget(self.cpu_sparkline)
        self.inner_layout.addWidget(self.ram_bar['widget'])
        self.inner_layout.addWidget(self.disk_bar['widget'])
        self.inner_layout.addWidget(self.create_line())

        # --- NABIZ ---
        self.nabiz_label = QLabel("♪ ♩ ♪ ♩")
        self.nabiz_label.setStyleSheet("color: #00d4ff; font-size: 28px; letter-spacing: 8px;")
        self.nabiz_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.inner_layout.addWidget(self.nabiz_label)
        self.inner_layout.addWidget(self.create_line())

        # --- SON OLAYLAR LİSTESİ ---
        self.son_olaylar_label = QLabel("Son Aktiviteler:<br><span style='color:rgba(255,255,255,0.4); font-size:11px;'>Henüz olay yok...</span>")
        self.son_olaylar_label.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 12px; line-height: 1.4;")
        self.inner_layout.addWidget(self.son_olaylar_label)

        self.inner_layout.addWidget(self.create_line())

        # --- İSTATİSTİK ---
        self.toplam_label = QLabel("Toplam Olay: <b style='color:white;'>0</b>")
        self.toplam_label.setStyleSheet("color: rgba(255,255,255,0.5); font-size: 11px;")
        self.toplam_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.inner_layout.addWidget(self.toplam_label)

        self.layout.addWidget(self.container)

        # --- DURUM DEĞİŞKENLERİ ---
        self.toplam_olay = 0
        self.semboller = ['♪', '♩', '♫', '♬']
        self.cpu_gecmisi = [0] * 15
        self.disk_gecmisi = [0] * 15
        self.disk_maks = 1.0
        self.son_olaylar = []

        # --- ZAMANLAYICILAR ---
        self.kuyruk_timer = QTimer(self)
        self.kuyruk_timer.timeout.connect(self.kuyrugu_kontrol_et)
        self.kuyruk_timer.start(100)
        
        self.metrik_timer = QTimer(self)
        self.metrik_timer.timeout.connect(self.metrikleri_guncelle)
        self.metrik_timer.start(500)

    def ses_durumunu_degistir(self):
        self.ses_motoru.is_muted = not self.ses_motoru.is_muted
        self.ses_btn.setText("🔇" if self.ses_motoru.is_muted else "🔊")

    def create_line(self):
        line = QLabel()
        line.setStyleSheet("background-color: rgba(255,255,255,0.08); max-height: 1px; min-height: 1px;")
        return line

    def create_metrik_satiri(self, isim, renk):
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(8)
        
        etiket = QLabel(isim)
        etiket.setFixedWidth(35)
        etiket.setStyleSheet(f"color: {renk}; font-size: 11px; font-weight: bold;")
        
        cubuk_bg = QLabel()
        cubuk_bg.setFixedHeight(10)
        cubuk_bg.setStyleSheet("QLabel { background-color: rgba(255,255,255,0.08); border-radius: 5px; }")
        
        cubuk_ic = QLabel(cubuk_bg)
        cubuk_ic.setFixedHeight(10)
        cubuk_ic.setFixedWidth(0)
        cubuk_ic.setStyleSheet(f"QLabel {{ background-color: {renk}; border-radius: 5px; }}")
        
        yuzde = QLabel("0%")
        yuzde.setFixedWidth(45)
        yuzde.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        yuzde.setStyleSheet("color: rgba(255,255,255,0.7); font-size: 11px; font-family: 'Courier New';")
        
        layout.addWidget(etiket)
        layout.addWidget(cubuk_bg, 1)
        layout.addWidget(yuzde)
        
        return {'widget': widget, 'cubuk_ic': cubuk_ic, 'cubuk_bg': cubuk_bg, 'yuzde': yuzde, 'renk': renk}

    def guncelle_cubuk(self, bar, deger):
        deger = max(0, min(100, deger))
        bar['cubuk_ic'].setFixedWidth(int(bar['cubuk_bg'].width() * deger / 100))
        bar['cubuk_ic'].setStyleSheet(f"QLabel {{ background-color: {'#ff5050' if deger > 80 else bar['renk']}; border-radius: 5px; }}")

    def metrikleri_guncelle(self):
        if kapaniyor: return
        try:
            cpu = self.metrikler.cpu_kullanimi()
            
            # Ambient ses motorunu güncelle
            self.ses_motoru.update_target(cpu)
            
            self.cpu_gecmisi.append(cpu)
            self.cpu_gecmisi.pop(0)
            
            spark_chars = ['▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']
            sparkline = "".join(spark_chars[min(int(c / 12.5), 7)] for c in self.cpu_gecmisi)
            self.cpu_sparkline.setText(sparkline)
            
            self.guncelle_cubuk(self.cpu_bar, cpu)
            self.guncelle_cubuk(self.ram_bar, self.metrikler.ram_kullanimi())
            
            okuma, yazma = self.metrikler.disk_io()
            disk_toplam = okuma + yazma
            
            self.disk_gecmisi.append(disk_toplam)
            self.disk_gecmisi.pop(0)
            
            self.disk_maks = max(max(self.disk_gecmisi), 1.0)
            disk_yuzde = (disk_toplam / self.disk_maks) * 100
            
            self.guncelle_cubuk(self.disk_bar, disk_yuzde)
            self.disk_bar['yuzde'].setText(f"{disk_toplam:.1f}M")
        except Exception: pass

    def kuyrugu_kontrol_et(self):
        if kapaniyor: return
        while not self.olay_kuyrugu.empty():
            try:
                self.olayi_goster(self.olay_kuyrugu.get_nowait())
            except: break

    def olayi_goster(self, olay):
        self.toplam_olay += 1
        program, frekans, sure = olay['isim'], olay['frekans'], olay['sure']
        
        bip_sesi(frekans=frekans, sure=sure)
        self.nabiz_label.setText(" ".join([self.semboller[i % len(self.semboller)] for i in range(4)]))
        
        self.son_olaylar.insert(0, f"• <b style='color:white;'>{program}</b> <span style='color:#00ff88; font-family:Courier New;'>{frekans}Hz</span>")
        if len(self.son_olaylar) > 3: self.son_olaylar.pop()
        
        son_olaylar_html = "Son Aktiviteler:<br>" + "<br>".join(self.son_olaylar)
        self.son_olaylar_label.setText(son_olaylar_html)
        
        self.toplam_label.setText(f"Toplam Olay: <b style='color:white;'>{self.toplam_olay}</b>")

    def kapat(self):
        print("\n🎵 CachyFlow kapatılıyor...")
        tam_temizlik()

    def closeEvent(self, event):
        tam_temizlik()
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and self.drag_pos:
            self.move(event.globalPosition().toPoint() - self.drag_pos)
            event.accept()

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 6: eBPF THREAD & TEMİZLİK
# ═══════════════════════════════════════════════════════════════
son_olay_zamani = {}

def olay_yakalandi(cpu, veri, boyut, olay_kuyrugu):
    if kapaniyor: return
    try:
        isim = b["olaylar"].event(veri).isim.decode('utf-8', errors='ignore').strip('\x00')
    except: return
    
    su_an = time.time()
    if isim in son_olay_zamani and (su_an - son_olay_zamani[isim]) < 0.5: return
    son_olay_zamani[isim] = su_an
    
    frekans, sure = (440, 0.1) if "code" in isim else (880, 0.05) if "cpuUsage" in isim else (220, 0.15)
    olay_kuyrugu.put({'isim': isim, 'frekans': frekans, 'sure': sure})

def ebpf_thread_func(olay_kuyrugu):
    global b
    print("🔍 eBPF casusu başlatılıyor...")
    b = BPF(text=bpf_programu)
    b.attach_tracepoint(tp="syscalls:sys_enter_execve", fn_name="yeni_program_basladi")
    b["olaylar"].open_perf_buffer(lambda c, v, s: olay_yakalandi(c, v, s, olay_kuyrugu))
    print("✅ eBPF aktif!")
    while not kapaniyor:
        try: b.perf_buffer_poll(timeout=100)
        except: break

def tam_temizlik():
    global kapaniyor, b
    if kapaniyor: return
    kapaniyor = True
    print("🧹 Temizlik yapılıyor...")
    
    # 1. Ses motorunu durdur
    if 'ses_motoru_global' in globals() and ses_motoru_global:
        ses_motoru_global.stop()
    
    try: subprocess.run(['pkill', '-f', 'paplay'], stderr=subprocess.DEVNULL, timeout=2)
    except: pass
    
    if b:
        try: b.cleanup(); print("✅ eBPF temizlendi")
        except: pass
    
    try:
        for f in [220, 440, 880]:
            if os.path.exists(p := f'/tmp/bip_{f}.wav'): os.remove(p)
    except: pass
    
    if app_ref:
        try: app_ref.quit()
        except: pass
    
    print("🎵 CachyFlow kapandı. Güle güle!")
    os._exit(0)

# ═══════════════════════════════════════════════════════════════
# BÖLÜM 7: ANA PROGRAM
# ═══════════════════════════════════════════════════════════════
ses_motoru_global = None

if __name__ == '__main__':
    print("🎵 CachyFlow v3.0 başlatılıyor...")
    print("🎹 Ambient CPU Ses Motoru aktif")
    print("💾 NVMe disk desteği aktif")
    print("💡 Widget'ı sürükleyebilir, 🔊 ile sesi kapatıp ✕ ile kapatabilirsin\n")
    
    signal.signal(signal.SIGINT, lambda s, f: tam_temizlik())
    signal.signal(signal.SIGTERM, lambda s, f: tam_temizlik())
    
    # Ambient ses motorunu başlat
    ses_motoru_global = AmbientSesMotoru()
    ses_motoru_global.start()
    
    kuyruk = Queue()
    threading.Thread(target=ebpf_thread_func, args=(kuyruk,), daemon=True).start()
    
    app = QApplication(sys.argv)
    app_ref = app
    widget = CachyFlowWidget(kuyruk, ses_motoru_global)
    widget.show()
    sys.exit(app.exec())