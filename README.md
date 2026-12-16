# 🎵 CachyFlow

**Linux için eBPF tabanlı, ambient sesli ve şık bir sistem izleme aracı.**

CachyFlow, sisteminizin nabzını sadece görsel olarak değil, **sesli olarak** da hissetmenizi sağlar. Çekirdek (kernel) seviyesinde eBPF kullanarak program başlatmalarını yakalar, PyQt6 ile modern bir masaüstü widget'ında gösterir ve CPU yüküne göre değişen ambient bir ses motoru çalıştırır.

## ✨ Özellikler

- 🔍 **eBPF Casusu:** `sys_enter_execve` tracepoint'i ile program başlatmalarını yakalar.
- 📊 **Canlı Metrikler:** CPU (Sparkline grafikli), RAM ve Disk I/O takibi.
- 🎹 **Ambient Ses Motoru:** CPU kullanımına göre frekansı ve şiddeti değişen, arka planda sürekli çalan rahatlatıcı ses.
- 🎨 **Modern Arayüz:** Sürüklenebilir, her zaman üstte (always-on-top), buzlu cam (glassmorphism) efektli widget.
- ⚡ **Kolay Kurulum:** Tek satırlık komutla veya Arch PKGBUILD ile kurulabilir.

## 🚀 Kurulum

### Yöntem 1: Evrensel Kurulum Scripti (Önerilen)
Terminali açın ve şu komutu çalıştırın:

```bash
curl -fsSL https://raw.githubusercontent.com/cachyflow/cachyflow/main/install.sh | sudo bash
