# T3 Gemstone O1 Geliştirme Ortamı

Bu çalışma alanı **T3 Gemstone O1 (Obsidyen — TI AM67A)** geliştirme kartı ve üzerindeki **500 GB M.2 NVMe SSD (Kingston SNV3S500G)** kurulum/geliştirme dosyalarını içerir.

## Sistem ve Depolama Mimarisi

T3 Gemstone O1 donanım mimarisi gereği ilk önyükleme (`tiboot3.bin` → `tispl.bin` → `u-boot.img` → `/boot`) yerleşik **32 GB eMMC** üzerinden yapılır; Linux çekirdeği (`6.12.24-ti SMP PREEMPT_RT`) açıldıktan sonra tüm kök dosya sistemi (`/`) **500 GB M.2 NVMe SSD (`/dev/nvme0n1p1`)** üzerinden çalışır:

| Bölüm | Aygıt | Bağlama Noktası | Dosya Sistemi | Açıklama |
| :--- | :--- | :--- | :--- | :--- |
| Boot | `/dev/mmcblk0p1` (eMMC) | `/boot` | `vfat` | U-Boot, `Image`, DTB/Overlay ve `uEnv.txt` |
| Rootfs | `/dev/nvme0n1p1` (M.2 NVMe) | `/` | `ext4` | Ana işletim sistemi (Ubuntu Jammy Desktop v2026.3, ~465 GB) |
| Yedek Rootfs | `/dev/mmcblk0p2` (eMMC) | *(bağlı değil)* | `btrfs` | Acil durum geri dönüş yedeği |

## Hızlı Bağlantı Bilgileri

Kartın **HDMI ve yeşil klemens yanındaki köşe USB-C (`USB-C Güç ve Konsol`)** portunu MacBook'a bağladığınızda:

* **Şifresiz SSH (`~/.ssh/config` tanımlı):**
  ```bash
  ssh gemstone
  ```
  *(veya doğrudan `ssh gemstone@192.168.7.2`)*
* **VS Code / Antigravity Remote-SSH:** Host listesinden `gemstone` hedefini seçerek doğrudan kart üzerindeki 500 GB SSD'de kod geliştirebilirsiniz.
* **Tarayıcıdan Masaüstü (VNC):** [https://192.168.7.2:8443/vnc.html](https://192.168.7.2:8443/vnc.html)
* **USB Seri Konsol:** `/dev/cu.usbmodem12345678903` (`115200` baud)

## Boot Mode Switch (`BOOT MODE 0 - 15`) Referansı

Kartın arka yüzündeki iki adet 8'li switch bloğunda (`ON` = yukarı `▲`, rakamlar = aşağı `▼`) **sağ blok (`SW3`, pin 1–8) her zaman tamamen `OFF`** konumunda kalır. Sol blok (`SW2`, pin 1–8):

| Mod | Pin 1 | Pin 2 | Pin 3 | Pin 4 | Pin 5 | Pin 6 | Pin 7 | Pin 8 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **eMMC (Normal Çalışma)** | **▲ ON** | **▲ ON** | ▼ OFF | **▲ ON** | ▼ OFF | ▼ OFF | **▲ ON** | ▼ OFF |
| **USB DFU (İmaj Yükleme)** | **▲ ON** | **▲ ON** | ▼ OFF | ▼ OFF | **▲ ON** | ▼ OFF | **▲ ON** | ▼ OFF |

*(Görseller `docs/` klasöründe yer almaktadır.)*

## Kurtarma Notu (eMMC Yedeğine Dönüş)

Eğer M.2 SSD çıkarılmış halde kartı sadece yerleşik 32 GB eMMC üzerinden açmak isterseniz:
```bash
sudo cp /boot/uEnv.txt.emmc.bak /boot/uEnv.txt
sudo reboot
```
