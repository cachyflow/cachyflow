# 🎵 CachyFlow

**Linux için eBPF tabanlı, ambient sesli ve şık bir sistem izleme aracı.**

CachyFlow, sisteminizin nabzını sadece görsel olarak değil, **sesli olarak** da hissetmenizi sağlar. Çekirdek (kernel) seviyesinde eBPF kullanarak program başlatmalarını yakalar, PyQt6 ile modern bir masaüstü widget'ında gösterir ve CPU yüküne göre değişen ambient bir ses motoru çalıştırır.

## ✨ Özellikler

- 🔍 **eBPF Casusu:** `sys_enter_execve` tracepoint'i ile program başlatmalarını anında yakalar.
- 📊 **Canlı Metrikler:** CPU (Sparkline grafikli), RAM ve Disk I/O takibi.
- 🎹 **Ambient Ses Motoru:** CPU kullanımına göre frekansı ve şiddeti değişen, arka planda sürekli çalan rahatlatıcı ses.
- 🎨 **Modern Arayüz:** Sürüklenebilir, her zaman üstte (always-on-top), buzlu cam (glassmorphism) efektli widget.
- ⚡ **Kolay Kurulum:** Tek satırlık komutla veya yerel paket yöneticisi ile kurulabilir.

---

## 🚀 Kurulum

### Yöntem 1: Evrensel Kurulum Scripti (En Kolay)

Terminali açın ve şu komutu kopyalayıp çalıştırın:

    curl -fsSL https://raw.githubusercontent.com/cachyflow/cachyflow/main/install.sh | sudo bash

### Yöntem 2: Manuel Kurulum (Git Clone)

Kodları indirip kendi scriptinizle kurmak isterseniz:

    git clone https://github.com/cachyflow/cachyflow.git
    cd cachyflow
    sudo ./install.sh

### Yöntem 3: Arch / CachyOS Yerel Paketi (PKGBUILD)

Eğer sisteminizde `base-devel` kuruluysa, yerel bir paket oluşturup kurabilirsiniz:

    git clone https://github.com/cachyflow/cachyflow.git
    cd cachyflow
    makepkg -si

---

## 🎮 Kullanım

- **Başlatma:** Terminalden `cachyflow` yazabilir veya uygulamalar menüsünden "CachyFlow"u arayıp açabilirsiniz.
- **Taşıma:** Widget'ı fare ile tutup masaüstünüzde istediğiniz yere sürükleyebilirsiniz.
- **Ses Kontrolü:** Widget üzerindeki 🔊 butonuna basarak ambient arka plan sesini kapatıp (🔇) açabilirsiniz.
- **Kapatma:** Widget üzerindeki ✕ butonuna basarak veya terminalde `CTRL+C` yaparak temiz bir şekilde kapatabilirsiniz.

---

⚠️ Wayland Kullanıcıları İçin Önemli Not

CachyOS, Fedora gibi Wayland kullanan sistemlerde, uygulama menüsünden başlatıldığında güvenlik politikaları gereği widget sürüklenemeyebilir. Bu bir hata değil, Wayland'in root uygulamalarına getirdiği bir kısıtlamadır.
Çözüm çok basittir: Programı taşımak için uygulama menüsü yerine terminalden cachyflow komutuyla başlatın. Bu şekilde tüm özellikler (sürükleme dahil) mükemmel çalışır.


## 🛠️ Bağımlılıklar

Bu yazılımın düzgün çalışması için sisteminizde şu paketlerin kurulu olması gerekir:

- python-pyqt6
- python-bcc
- python-sounddevice
- python-numpy

---

## 📜 Lisans

Bu proje MIT Lisansı altında lisanslanmıştır. Özgürce kullanabilir, değiştirebilir ve dağıtabilirsiniz.

---

*Made with ❤️ and eBPF*
