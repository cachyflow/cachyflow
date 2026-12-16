# Maintainer: cachyflow <cachyos_tr@proton.me>
pkgname=cachyflow
pkgver=1.0.0
pkgrel=1
pkgdesc="eBPF tabanlı, ambient sesli ve şık Linux sistem izleme aracı"
arch=('any')
url="https://github.com/cachyflow/cachyflow"
license=('MIT')
depends=('python-pyqt6' 'python-bcc' 'python-sounddevice' 'python-numpy')
source=("https://github.com/cachyflow/cachyflow/archive/refs/tags/v$pkgver.tar.gz")
sha256sums=('SKIP') # İlk sürüm için geçici olarak SKIP

package() {
    cd "$srcdir/$pkgname-$pkgver"

    # Ana dizini oluştur
    install -d "$pkgdir/opt/cachyflow"
    install -Dm755 cachyflow.py "$pkgdir/opt/cachyflow/cachyflow.py"

    # Çalıştırma kısayolu
    install -d "$pkgdir/usr/bin"
    cat << 'EOF' > "$pkgdir/usr/bin/cachyflow"
#!/bin/bash
sudo /usr/bin/python3 /opt/cachyflow/cachyflow.py
EOF
    chmod +x "$pkgdir/usr/bin/cachyflow"

    # Masaüstü dosyası
    install -d "$pkgdir/usr/share/applications"
    install -Dm644 cachyflow.desktop "$pkgdir/usr/share/applications/cachyflow.desktop"

    # Sudoers izni (Opsiyonel, kullanıcıya bırakılabilir ama kolaylık sağlar)
    install -d "$pkgdir/etc/sudoers.d"
    echo "ALL ALL=(ALL) NOPASSWD: /usr/bin/cachyflow" > "$pkgdir/etc/sudoers.d/cachyflow"
    chmod 440 "$pkgdir/etc/sudoers.d/cachyflow"
}
