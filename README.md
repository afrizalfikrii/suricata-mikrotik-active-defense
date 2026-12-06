\# MikroTik Suricata SOAR — Autonomous Active Defense \& IPS



Sistem \*\*Intrusion Prevention System (IPS) / Active Defense\*\* berbasis arsitektur jaringan tersegmentasi yang mengintegrasikan \*\*Suricata IDS\*\*, \*\*MikroTik RouterOS REST API\*\*, dan \*\*Python SOAR Engine\*\* dengan kendali respons insiden interaktif melalui \*\*Telegram Bot\*\*.



\## Arsitektur Sistem



```mermaid

flowchart LR

&#x20;   subgraph Attacker \["Segmen Attacker (net-attacker)"]

&#x20;       Kali\["Kali Linux<br/>192.168.10.20"]

&#x20;   end



&#x20;   subgraph Perimeter \["Gateway \& IPS Perimeter"]

&#x20;       MikroTik\["MikroTik CHR<br/>ether2: 192.168.10.1<br/>ether3: 192.168.20.1"]

&#x20;   end



&#x20;   subgraph Server \["Segmen Server (net-server)"]

&#x20;       Ubuntu\["Ubuntu Server (192.168.20.10)<br/>• DVWA Target (Port 80)<br/>• Suricata IDS (eve.json)<br/>• Python SOAR Engine"]

&#x20;   end



&#x20;   SOC\["Telegram Bot SOC<br/>(Alert \& Inline Action)"]



&#x20;   Kali -- "1. Serangan SQLi / Scan" --> MikroTik

&#x20;   MikroTik -- "2. Forward Paket" --> Ubuntu

&#x20;   Ubuntu -- "3. POST REST API<br/>(Karantina 15m)" --> MikroTik

&#x20;   Ubuntu -- "4. Notifikasi Real-Time" --> SOC

&#x20;   SOC -- "5. Unblock / Permanent Ban" --> Ubuntu

```



\## Topologi \& Pengalamatan Jaringan



| Perangkat / VM | Peran | Interface | Jaringan VirtualBox | Alamat IP |

| :--- | :--- | :--- | :--- | :--- |

| \*\*MikroTik CHR\*\* | Gateway \& IPS Firewall | `ether2` / `ether3` | Internal (`net-attacker` / `net-server`) | `192.168.10.1/24` \& `192.168.20.1/24` |

| \*\*Kali Linux\*\* | Attacker | `eth1` | Internal (`net-attacker`) | `192.168.10.20/24` |

| \*\*Ubuntu Server\*\* | Target DVWA, Suricata, \& SOAR | `enp0s8` | Internal (`net-server`) | `192.168.20.10/24` |



\## Struktur Repositori



```text

mikrotik-suricata-soar/

├── README.md

├── .gitignore

├── .env.example

├── scripts/

│   └── mikrotik\_active\_defense.py

├── configs/

│   ├── mikrotik-firewall.rsc

│   ├── local.rules

│   └── mikrotik-soar.service

└── docs/

&#x20;   └── screenshots/

```



\## Instalasi \& Menjalankan Layanan



1\. \*\*Konfigurasi MikroTik RouterOS:\*\* Terapkan aturan Firewall Raw dan akun khusus REST API (`suricata-api`) dari file `configs/mikrotik-firewall.rsc`.

2\. \*\*Konfigurasi Suricata IDS:\*\* Salin `configs/local.rules` ke `/etc/suricata/rules/local.rules` pada Ubuntu Server dan muat ulang layanan Suricata (`sudo systemctl restart suricata`).

3\. \*\*Konfigurasi Environment SOAR:\*\*

&#x20;  ```bash

&#x20;  cp .env.example .env

&#x20;  nano .env

&#x20;  ```

4\. \*\*Aktifkan Layanan Latar Belakang (`systemd`):\*\*

&#x20;  ```bash

&#x20;  sudo cp configs/mikrotik-soar.service /etc/systemd/system/

&#x20;  sudo systemctl daemon-reload

&#x20;  sudo systemctl enable --now mikrotik-soar.service

&#x20;  ```



\## Dokumentasi Pengujian



\### 1. Infrastruktur \& Konfigurasi Perimeter

\* \*\*Segmentasi Jaringan VirtualBox\*\*

&#x20; !\[VirtualBox Network](docs/screenshots/01-virtualbox-network.png)

\* \*\*IP Gateway \& Routing MikroTik\*\*

&#x20; !\[MikroTik IP Route](docs/screenshots/02-mikrotik-ip-route.png)

\* \*\*Firewall Raw \& User REST API\*\*

&#x20; !\[MikroTik Firewall User](docs/screenshots/03-mikrotik-firewall-user.png)



\### 2. Kesiapan Sensor \& Kondisi Normal

\* \*\*Status Layanan Suricata \& SOAR\*\*

&#x20; !\[Ubuntu Service Status](docs/screenshots/04-ubuntu-service-status.png)

\* \*\*Konektivitas Normal Sebelum Serangan\*\*

&#x20; !\[Kali Ping Normal](docs/screenshots/05-kali-ping-normal.png)



\### 3. Simulasi Serangan \& Mitigasi Otomatis

\* \*\*Eksekusi Serangan SQL Injection (`SID:1000013`)\*\*

&#x20; !\[Kali SQLi Attack](docs/screenshots/06-kali-sqli-attack.png)

\* \*\*Log Deteksi \& Eksekusi API SOAR\*\*

&#x20; !\[Ubuntu SOAR Log](docs/screenshots/07-ubuntu-soar-log.png)

\* \*\*Karantina Otomatis di Address-List MikroTik\*\*

&#x20; !\[MikroTik Address List](docs/screenshots/08-mikrotik-address-list.png)

\* \*\*Isolasi Trafik Penyerang (100% Packet Loss)\*\*

&#x20; !\[Kali Blocked](docs/screenshots/09-kali-blocked.png)



\### 4. Kendali Interaktif SOC via Telegram

\* \*\*Notifikasi Karantina Real-Time\*\*

&#x20; !\[Telegram Alert Quarantine](docs/screenshots/10-telegram-alert-quarantine.png)

\* \*\*Pemulihan Akses via Tombol Unblock IP\*\*

&#x20; !\[Telegram Unblock Recovery](docs/screenshots/11-telegram-unblock-recovery.png)

