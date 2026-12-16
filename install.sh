#!/bin/bash
# CachyFlow Evrensel Kurulum Scripti

echo "🚀 CachyFlow kurulumu başlatılıyor..."

# Yönetici yetkisi kontrolü
if [ "$EUID" -ne 0 ]; then
  echo "❌ Lütfen bu scripti sudo ile çalıştırın: sudo ./install.sh"
  exit 1
fi

# 1. Bağımlılıkları Kur (Arch/CachyOS için)
echo "📦 Bağımlılıklar kontrol ediliyor..."
pacman -S --noconfirm python-pyqt6 python-bcc python-sounddevice python-numpy || {
    echo "⚠️ Bazı bağımlılıklar kurulamadı, devam ediliyor..."
}

# 2. Ana dizini oluştur
echo "📂 Dosyalar /opt/cachyflow altına kopyalanıyor..."
mkdir -p /opt/cachyflow
cp cachyflow.py /opt/cachyflow/cachyflow.py
chmod +x /opt/cachyflow/cachyflow.py

# 3. Evrensel çalıştırma komutu oluştur
echo "🔗 Çalıştırma kısayolu oluşturuluyor..."
cat << 'EOF' > /usr/local/bin/cachyflow
#!/bin/bash
sudo /usr/bin/python3 /opt/cachyflow/cachyflow.py
EOF
chmod +x /usr/local/bin/cachyflow

# 4. Şifresiz sudo yetkisi ver (Güvenli yöntem)
echo "🔑 Şifresiz çalıştırma izni veriliyor..."
echo "ALL ALL=(ALL) NOPASSWD: /usr/local/bin/cachyflow" > /etc/sudoers.d/cachyflow
chmod 440 /etc/sudoers.d/cachyflow

# 5. Masaüstü kısayolunu tüm kullanıcılar için oluştur
echo "🖥️ Masaüstü kısayolu oluşturuluyor..."
mkdir -p /usr/share/applications
cat << 'EOF' > /usr/share/applications/cachyflow.desktop
[Desktop Entry]
Type=Application
Name=CachyFlow
Comment=eBPF tabanlı, ambient sesli Linux sistem izleme aracı
Exec=/usr/local/bin/cachyflow
Icon=utilities-system-monitor
Terminal=false
Categories=System;Monitor;
StartupNotify=false
EOF

echo "✅ CachyFlow başarıyla kuruldu!"
echo "🎵 Başlatmak için terminalde 'cachyflow' yazabilir veya uygulamalar menüsünden açabilirsiniz."
