import base64
import json
import os
import threading
import time
import urllib.request

# 1. Muat konfigurasi .env
ENV_PATH = "/home/afrizalfikri/suricata-ids-telegram-lab/.env"
if os.path.exists(ENV_PATH):
    with open(ENV_PATH) as f:
        for line in f:
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.strip().split("=", 1)
                os.environ[k] = v.strip('"').strip("'")

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
MT_HOST = os.getenv("MIKROTIK_HOST", "192.168.20.1")
MT_USER = os.getenv("MIKROTIK_USER", "suricata-api")
MT_PASS = os.getenv("MIKROTIK_PASS", "")

EVE_LOG = "/var/log/suricata/eve.json"
LIST_NAME = "SURICATA_BLOCKLIST"
WHITELIST_IPS = {"127.0.0.1", "192.168.20.1", "192.168.20.10", "192.168.56.1", "192.168.56.2"}
CRITICAL_SIDS = set(range(1000002, 1000100))

recent_blocks = {}
COOLDOWN = 15


def mt_rest(endpoint, payload=None, method="POST"):
    url = f"http://{MT_HOST}/rest/{endpoint}"
    auth_str = base64.b64encode(f"{MT_USER}:{MT_PASS}".encode()).decode()
    headers = {
        "Authorization": f"Basic {auth_str}",
        "Content-Type": "application/json"
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body) if body else {}
    except Exception as e:
        print(f"[MIKROTIK API ERROR] {endpoint}: {e}")
        return None


def tg_api(method, payload):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/{method}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"[TG ERROR] {method}: {e}")
        return None


def block_ip_mikrotik(ip, sid, timeout="00:15:00"):
    payload = {
        "list": LIST_NAME,
        "address": ip,
        "comment": f"Suricata IPS (SID:{sid})"
    }
    if timeout:
        payload["timeout"] = timeout
    mt_rest("ip/firewall/address-list/add", payload)


def unblock_ip_mikrotik(ip):
    items = mt_rest(f"ip/firewall/address-list?list={LIST_NAME}&address={ip}", method="GET")
    if isinstance(items, list):
        for item in items:
            if ".id" in item:
                mt_rest("ip/firewall/address-list/remove", {".id": item[".id"]})


def handle_intrusion(alert_data):
    src_ip = alert_data.get("src_ip")
    sid = alert_data.get("alert", {}).get("signature_id")
    sig = alert_data.get("alert", {}).get("signature")
    dest_port = alert_data.get("dest_port", "-")

    print(f"[ALERT TERDETEKSI] src={src_ip} sid={sid} sig={sig}", flush=True)
    if sid not in CRITICAL_SIDS or src_ip in WHITELIST_IPS:
        return

    now = time.time()
    if now - recent_blocks.get(src_ip, 0) < COOLDOWN:
        return
    recent_blocks[src_ip] = now

    block_ip_mikrotik(src_ip, sid, timeout="00:15:00")
    print(f"[MIKROTIK BLOCK] {src_ip} ditambahkan ke {LIST_NAME} selama 15 menit (SID:{sid}).")

    msg = (
        f"🛡️ <b>MIKROTIK IPS: IP QUARANTINED</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"<b>Attacker IP:</b> <code>{src_ip}</code>\n"
        f"<b>Target Port:</b> <code>{dest_port}</code>\n"
        f"<b>Signature:</b> {sig} (<code>SID:{sid}</code>)\n"
        f"<b>Router Action:</b> Ditambahkan ke <code>{LIST_NAME}</code> (Timeout: 15m)\n"
    )

    keyboard = {
        "inline_keyboard": [[
            {"text": "🔓 Unblock IP", "callback_data": f"unblock:{src_ip}"},
            {"text": "⛔ Permanent Ban", "callback_data": f"perm:{src_ip}"}
        ]]
    }

    tg_api("sendMessage", {
        "chat_id": CHAT_ID,
        "text": msg,
        "parse_mode": "HTML",
        "reply_markup": keyboard
    })


def poll_telegram_callbacks():
    offset = 0
    while True:
        res = tg_api("getUpdates", {"offset": offset, "timeout": 10})
        if res and res.get("ok"):
            for update in res.get("result", []):
                offset = update["update_id"] + 1
                cb = update.get("callback_query")
                if not cb:
                    continue

                cb_id = cb["id"]
                data = cb.get("data", "")
                msg_id = cb["message"]["message_id"]
                orig_text = cb["message"]["text"]

                if data.startswith("unblock:"):
                    target_ip = data.split(":", 1)[1]
                    unblock_ip_mikrotik(target_ip)
                    tg_api("answerCallbackQuery", {"callback_query_id": cb_id, "text": f"IP {target_ip} dihapus dari MikroTik!"})
                    tg_api("editMessageText", {
                        "chat_id": CHAT_ID,
                        "message_id": msg_id,
                        "text": f"{orig_text}\n\n🟢 <b>STATUS:</b> Dihapus dari Address-List MikroTik.",
                        "parse_mode": "HTML"
                    })

                elif data.startswith("perm:"):
                    target_ip = data.split(":", 1)[1]
                    unblock_ip_mikrotik(target_ip)
                    block_ip_mikrotik(target_ip, "PERM-BAN", timeout=None)
                    tg_api("answerCallbackQuery", {"callback_query_id": cb_id, "text": f"IP {target_ip} diblokir permanen!"})
                    tg_api("editMessageText", {
                        "chat_id": CHAT_ID,
                        "message_id": msg_id,
                        "text": f"{orig_text}\n\n⛔ <b>STATUS:</b> PERMANENT BAN di MikroTik Address-List.",
                        "parse_mode": "HTML"
                    })
        time.sleep(1)


def tail_eve_log():
    with open(EVE_LOG, "r") as f:
        f.seek(0, os.SEEK_END)
        while True:
            line = f.readline()
            if not line:
                time.sleep(0.2)
                continue
            try:
                event = json.loads(line)
                if event.get("event_type") == "alert":
                    handle_intrusion(event)
            except json.JSONDecodeError:
                continue


if __name__ == "__main__":
    print(f"[*] Bot Token Loaded: {bool(BOT_TOKEN)} | MikroTik: {MT_HOST}", flush=True)
    print("[*] Memulai MikroTik RouterOS Active Defense SOAR...")
    threading.Thread(target=poll_telegram_callbacks, daemon=True).start()
    tail_eve_log()
