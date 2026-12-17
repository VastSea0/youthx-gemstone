#!/usr/bin/env bash
# T3 Gemstone O1 (TI AM67A) — 500 GB M.2 NVMe SSD Rootfs Kurulum Betiği
# Önyükleyici (/boot) yerleşik 32 GB eMMC üzerinde kalır; tüm kök dosya sistemi (/)
# M.2 NVMe SSD (/dev/nvme0n1p1) üzerine taşınır ve /boot/uEnv.txt güncellenir.

set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Lütfen bu betiği root yetkisiyle çalıştırın: sudo bash $0"
  exit 1
fi

NVME_DEV="/dev/nvme0n1"
NVME_PART="/dev/nvme0n1p1"
MNT_TARGET="/mnt/nvme_root"

echo "=== [1/7] M.2 NVMe SSD Donanım Kontrolü ==="
if [[ ! -b "$NVME_DEV" ]]; then
  echo "HATA: $NVME_DEV bulunamadı! PCIe / dmesg çıktısı kontrol ediliyor:"
  dmesg | grep -iE 'pcie|nvme' || true
  exit 1
fi
lsblk "$NVME_DEV"

echo "=== [2/7] Mevcut Root ve Boot Bölümleri Kontrol Ediliyor ==="
CURRENT_ROOT=$(findmnt -n -o SOURCE /)
echo "Şu anki kök dizin (/): $CURRENT_ROOT"
if [[ "$CURRENT_ROOT" == "$NVME_PART"* ]]; then
  echo "Sistem zaten NVMe SSD ($NVME_PART) üzerinden çalışıyor!"
  df -h / /boot
  exit 0
fi

if ! mountpoint -q /boot; then
  echo "UYARI: /boot ayrı bir bölüm olarak bağlı görünmüyor, kontrol ediliyor..."
  ls -la /boot
fi

if [[ ! -f /boot/uEnv.txt ]]; then
  echo "HATA: /boot/uEnv.txt bulunamadı!"
  exit 1
fi

echo "=== [3/7] $NVME_DEV Bölümlendiriliyor (GPT + Tek Tam Boyut ext4) ==="
umount "${NVME_DEV}"* 2>/dev/null || true
wipefs -a "$NVME_DEV"
parted -s "$NVME_DEV" mklabel gpt
parted -s -a optimal "$NVME_DEV" mkpart gemstone_root ext4 1MiB 100%
partprobe "$NVME_DEV" || true
udevadm settle
sleep 2

mkfs.ext4 -F -L gemstone-nvme "$NVME_PART"
NVME_UUID=$(blkid -s UUID -o value "$NVME_PART")
NVME_PARTUUID=$(blkid -s PARTUUID -o value "$NVME_PART")
echo "Yeni NVMe kök bölümü hazır: $NVME_PART (UUID=$NVME_UUID, PARTUUID=$NVME_PARTUUID)"

echo "=== [4/7] Kök Dosya Sistemi (/) 500 GB NVMe SSD'ye Kopyalanıyor (rsync) ==="
mkdir -p "$MNT_TARGET"
mount "$NVME_PART" "$MNT_TARGET"

rsync -aAXHx --numeric-ids --info=progress2 \
  --exclude={"/dev/*","/proc/*","/sys/*","/tmp/*","/run/*","/mnt/*","/media/*","/lost+found","/boot/*"} \
  / "$MNT_TARGET"/

mkdir -p "$MNT_TARGET"/{dev,proc,sys,tmp,run,mnt,media,boot}
chmod 1777 "$MNT_TARGET/tmp"

echo "=== [5/7] NVMe üzerindeki /etc/fstab Güncelleniyor ==="
cp "$MNT_TARGET/etc/fstab" "$MNT_TARGET/etc/fstab.bak"
BOOT_SRC=$(findmnt -n -o SOURCE /boot || true)

# Mevcut root (/) satırını yeni NVMe UUID ile değiştir, diğer satırları (/boot dahil) koru
awk -v uuid="UUID=$NVME_UUID" '
  $2 == "/" && $1 !~ /^#/ {
    print uuid " / ext4 defaults,noatime,errors=remount-ro 0 1"
    found=1
    next
  }
  { print }
  END {
    if (!found) {
      print uuid " / ext4 defaults,noatime,errors=remount-ro 0 1"
    }
  }
' "$MNT_TARGET/etc/fstab.bak" > "$MNT_TARGET/etc/fstab"

echo "Yeni /etc/fstab içeriği:"
cat "$MNT_TARGET/etc/fstab"

echo "=== [6/7] Çekirdek NVMe/PCIe Modül Durumu ve Initramfs Kontrolü ==="
NEED_INITRD=0
KVER=$(uname -r)
if lsmod | awk '{print $1}' | grep -qxE 'nvme|nvme_core|pci_j721e|pcie_cadence_host|phy_cadence_torrent'; then
  echo "NVMe/PCIe sürücüleri çekirdek modülü (=m) olarak yüklü; initramfs hazırlanacak."
  NEED_INITRD=1
fi

if [[ "$NEED_INITRD" -eq 1 ]]; then
  if ! command -v update-initramfs >/dev/null 2>&1; then
    apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y initramfs-tools
  fi
  for mod in phy_cadence_torrent pcie_cadence pcie_cadence_host pci_j721e nvme_core nvme ext4; do
    grep -qxF "$mod" /etc/initramfs-tools/modules 2>/dev/null || echo "$mod" >> /etc/initramfs-tools/modules
    grep -qxF "$mod" "$MNT_TARGET/etc/initramfs-tools/modules" 2>/dev/null || echo "$mod" >> "$MNT_TARGET/etc/initramfs-tools/modules"
  done
  update-initramfs -c -k "$KVER" || update-initramfs -u -k "$KVER"
  cp "/boot/initrd.img-$KVER" /boot/initrd-nvme.img
fi

echo "=== [7/7] eMMC /boot/uEnv.txt Yedekleniyor ve NVMe Root İçin Güncelleniyor ==="
cp /boot/uEnv.txt /boot/uEnv.txt.emmc.bak

# Gemstone Yocto initramfs (90-rootfs) udev çalıştırmadan doğrudan devtmpfs (/dev) kullandığı için
# root=/dev/nvme0n1p1 ve PCIe/NVMe hazırlığı için roottimeout=15 kullanılır.
sed -E \
  -e "s|root=[^ ]+|root=${NVME_PART}|g" \
  -e "s|rootfstype=[^ ]+|rootfstype=ext4|g" \
  /boot/uEnv.txt.emmc.bak > /boot/uEnv.txt

if ! grep -q "roottimeout=" /boot/uEnv.txt; then
  sed -i -E 's|(setenv bootargs .*)|\1 roottimeout=15 rootwait|' /boot/uEnv.txt
fi

if [[ "$NEED_INITRD" -eq 1 ]] && grep -q "booti \${loadaddr} - \${fdtaddr}" /boot/uEnv.txt; then
  cat >> /boot/uEnv.txt <<'EOF'
initrdaddr=0x90000000
get_initrd_nvme=load mmc ${bootpart} ${initrdaddr} initrd-nvme.img
boot_mmc=run get_kern_mmc;run get_fdt_mmc;run get_initrd_nvme;booti ${loadaddr} ${initrdaddr}:${filesize} ${fdtaddr}
EOF
fi

echo "Güncellenmiş /boot/uEnv.txt:"
cat /boot/uEnv.txt

sync
umount "$MNT_TARGET"

echo ""
echo "=================================================================="
echo "KURULUM TAMAMLANDI! eMMC üzerindeki yedek: /boot/uEnv.txt.emmc.bak"
echo "Şimdi 'sudo reboot' ile yeniden başlattığınızda sistem 500 GB NVMe"
echo "SSD üzerinden açılacaktır."
echo "=================================================================="
