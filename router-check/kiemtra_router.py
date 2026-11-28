#!/usr/bin/env python3
"""Kiểm tra router wifi: tốc độ, độ trễ, kênh wifi, thiết bị lạ.

Chạy trên máy đang nối vào wifi cần kiểm tra (Windows, macOS, Linux).
Không cần cài thêm thư viện, chỉ cần Python 3.8+.

    python kiemtra_router.py                 # quét và in báo cáo
    python kiemtra_router.py --them MAC "Tên" # đánh dấu thiết bị là của mình
    python kiemtra_router.py --chan MAC "Ghi chú"  # đánh dấu thiết bị cần chặn
    python kiemtra_router.py --danh-sach     # xem danh sách thiết bị đã biết
"""
import argparse
import datetime as dt
import ipaddress
import json
import os
import platform
import re
import socket
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(HERE, "thiet_bi_da_biet.json")
REPORT_DIR = os.path.join(HERE, "bao_cao")
OS = platform.system()  # "Windows", "Darwin", "Linux"

MAC_RE = re.compile(r"([0-9a-fA-F]{1,2}[:-]){5}[0-9a-fA-F]{1,2}")
IP_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
MS_RE = re.compile(r"[=<]\s*([\d.,]+)\s*ms", re.I)


def run(cmd, timeout=30):
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=timeout,
                             shell=isinstance(cmd, str))
        return (out.stdout or b"").decode(errors="replace") + \
               (out.stderr or b"").decode(errors="replace")
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return ""


def norm_mac(mac):
    parts = re.split(r"[:-]", mac.lower())
    return ":".join(p.zfill(2) for p in parts)


# ---------------------------------------------------------------- mạng cơ bản
def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def gateway_ip():
    if OS == "Windows":
        out = run(["route", "print", "-4", "0.0.0.0"])
        for line in out.splitlines():
            f = line.split()
            if len(f) >= 3 and f[0] == "0.0.0.0" and f[1] == "0.0.0.0":
                return f[2]
    elif OS == "Darwin":
        m = re.search(r"gateway:\s*(\S+)", run(["route", "-n", "get", "default"]))
        if m:
            return m.group(1)
    else:
        m = re.search(r"default via (\S+)", run(["ip", "route"]))
        if m:
            return m.group(1)
    return None


def ping(host, count=1, timeout_ms=800):
    if OS == "Windows":
        cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), host]
    elif OS == "Darwin":
        cmd = ["ping", "-c", str(count), "-W", str(timeout_ms), "-i", "0.2", host]
    else:
        cmd = ["ping", "-c", str(count), "-W", str(max(1, timeout_ms // 1000)),
               "-i", "0.2", host]
    out = run(cmd, timeout=count * 2 + 5)
    times = []
    for line in out.splitlines():
        if "ttl" not in line.lower():
            continue
        m = MS_RE.search(line)
        if m:
            times.append(float(m.group(1).replace(",", ".")))
    return times


def ping_stats(host, count=20):
    t = ping(host, count=count)
    if not t:
        return {"host": host, "loss": 100.0}
    return {
        "host": host,
        "loss": round(100 * (count - len(t)) / count, 1),
        "avg": round(statistics.mean(t), 1),
        "max": round(max(t), 1),
        "jitter": round(statistics.pstdev(t), 1),
    }


def dns_time(name):
    start = time.perf_counter()
    try:
        socket.getaddrinfo(name, 443)
        return round((time.perf_counter() - start) * 1000)
    except OSError:
        return None


def download_speed(url="https://speed.cloudflare.com/__down?bytes=25000000",
                   seconds=10):
    import urllib.request
    try:
        start = time.perf_counter()
        total = 0
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as r:
            while time.perf_counter() - start < seconds:
                chunk = r.read(65536)
                if not chunk:
                    break
                total += len(chunk)
        elapsed = time.perf_counter() - start
        return round(total * 8 / elapsed / 1e6, 1)
    except Exception:
        return None


# ---------------------------------------------------------------- wifi
def wifi_info():
    info = {}
    if OS == "Windows":
        out = run(["netsh", "wlan", "show", "interfaces"])
        for line in out.splitlines():
            if ":" not in line:
                continue
            k, v = [x.strip() for x in line.split(":", 1)]
            kl = k.lower()
            if kl == "ssid":
                info["ssid"] = v
            elif kl == "signal" or "tín hiệu" in kl:
                info["signal"] = v
            elif kl == "channel" or kl == "kênh":
                info["channel"] = v
            elif "radio type" in kl:
                info["radio"] = v
            elif "receive rate" in kl:
                info["rx_mbps"] = v
            elif "transmit rate" in kl:
                info["tx_mbps"] = v
            elif kl == "band":
                info["band"] = v
    elif OS == "Linux":
        out = run(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL,CHAN,RATE",
                   "dev", "wifi"])
        for line in out.splitlines():
            f = line.split(":")
            if f and f[0] == "yes" and len(f) >= 5:
                info = {"ssid": f[1], "signal": f[2] + "%", "channel": f[3],
                        "rx_mbps": f[4]}
    elif OS == "Darwin":
        out = run(["system_profiler", "SPAirPortDataType"], timeout=40)
        m = re.search(r"Current Network Information:\s*\n\s*(.+?):", out)
        if m:
            info["ssid"] = m.group(1).strip()
        for key, pat in [("channel", r"Channel:\s*(\d+)"),
                         ("signal", r"Signal / Noise:\s*([^\n]+)"),
                         ("radio", r"PHY Mode:\s*([^\n]+)"),
                         ("tx_mbps", r"Transmit Rate:\s*(\d+)")]:
            mm = re.search(pat, out)
            if mm:
                info[key] = mm.group(1).strip()
    return info


def neighbour_channels():
    """Trả về {kênh: số mạng wifi} của các mạng xung quanh."""
    chans = {}
    if OS == "Windows":
        out = run(["netsh", "wlan", "show", "networks", "mode=bssid"])
        for m in re.finditer(r"(?:Channel|Kênh)\s*:\s*(\d+)", out, re.I):
            chans[int(m.group(1))] = chans.get(int(m.group(1)), 0) + 1
    elif OS == "Linux":
        out = run(["nmcli", "-t", "-f", "CHAN", "dev", "wifi", "list"])
        for line in out.split():
            if line.isdigit():
                chans[int(line)] = chans.get(int(line), 0) + 1
    return chans


# ---------------------------------------------------------------- thiết bị
def scan_devices(my_ip):
    net = ipaddress.ip_network(my_ip + "/24", strict=False)
    with ThreadPoolExecutor(max_workers=64) as ex:
        list(ex.map(lambda ip: ping(str(ip), 1, 500), net.hosts()))
    out = run(["arp", "-an"] if OS == "Darwin" else ["arp", "-a"]) if OS != "Linux" else run(["ip", "neigh"]) + run(["arp", "-an"])
    devices = {}
    for line in out.splitlines():
        ipm, macm = IP_RE.search(line), MAC_RE.search(line)
        if not (ipm and macm):
            continue
        ip, mac = ipm.group(1), norm_mac(macm.group(0))
        if ipaddress.ip_address(ip) not in net:
            continue
        if mac.startswith(("ff:ff", "01:00:5e", "33:33")) or mac == "00:00:00:00:00:00":
            continue
        devices[mac] = ip
    names = {}
    def lookup(ip):
        try:
            return ip, socket.gethostbyaddr(ip)[0]
        except OSError:
            return ip, ""
    socket.setdefaulttimeout(2)
    with ThreadPoolExecutor(max_workers=32) as ex:
        for ip, name in ex.map(lookup, devices.values()):
            names[ip] = name
    return [{"mac": m, "ip": ip, "hostname": names.get(ip, "")}
            for m, ip in sorted(devices.items(), key=lambda x: ipaddress.ip_address(x[1]))]


def is_random_mac(mac):
    return mac[1] in "26ae"


def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"cua_minh": {}, "can_chan": {}, "da_thay": {}}


def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------- phân tích
def advice(r):
    tips = []
    gw = r["ping_gateway"]
    if gw.get("loss", 0) > 2:
        tips.append(f"Mất {gw['loss']}% gói tới router: sóng wifi yếu/nhiễu hoặc router quá tải. "
                    "Đứng gần router thử lại; nếu vẫn mất gói thì khởi động lại router.")
    if gw.get("avg", 0) > 15 or gw.get("jitter", 0) > 10:
        tips.append(f"Trễ tới router cao (TB {gw.get('avg')} ms, dao động {gw.get('jitter')} ms). "
                    "Mạng nội bộ đang nghẽn: kiểm tra thiết bị đang tải nặng, đổi kênh wifi, dùng băng 5 GHz.")
    net = r["ping_internet"]
    if net.get("loss", 0) > 2 and gw.get("loss", 0) <= 2:
        tips.append("Router ổn nhưng ra Internet mất gói: lỗi phía nhà mạng hoặc đường cáp quang/modem. "
                    "Khởi động lại modem; nếu kéo dài, gọi tổng đài nhà mạng.")
    if net.get("avg", 0) > 80:
        tips.append(f"Trễ ra Internet cao ({net.get('avg')} ms). Kiểm tra băng thông đang bị ai chiếm, "
                    "hoặc gọi nhà mạng.")
    slow_dns = [d for d, t in r["dns"].items() if t is None or t > 150]
    if slow_dns:
        tips.append("Phân giải tên miền chậm. Đổi DNS trong router sang 1.1.1.1 và 8.8.8.8.")
    sig = r["wifi"].get("signal", "")
    m = re.search(r"(\d+)", sig)
    if m and "%" in sig and int(m.group(1)) < 60:
        tips.append(f"Sóng wifi yếu ({sig}). Đặt router cao, thoáng, giữa nhà; tránh gương, tủ sắt, lò vi sóng.")
    radio = r["wifi"].get("radio", "")
    if radio and re.search(r"802\.11[bg]\b", radio):
        tips.append(f"Đang kết nối chuẩn cũ ({radio}). Bật băng 5 GHz / chuẩn 802.11ac/ax trên router.")
    ch = r["wifi"].get("channel")
    neigh = r["neighbours"]
    if ch and ch.isdigit() and neigh:
        c = int(ch)
        if c <= 14:
            crowd = {k: sum(v for kk, v in neigh.items() if kk <= 14 and abs(kk - k) < 5)
                     for k in (1, 6, 11)}
            mine = sum(v for kk, v in neigh.items() if kk <= 14 and abs(kk - c) < 5)
            best = min(crowd, key=crowd.get)
            if mine > crowd[best] + 2 and best != c:
                tips.append(f"Kênh {c} (2.4 GHz) đang chung với ~{mine} mạng xung quanh. "
                            f"Đổi sang kênh {best} (chỉ ~{crowd[best]} mạng) trong trang quản trị router.")
    if len(r["devices"]) > 25:
        tips.append(f"Có {len(r['devices'])} thiết bị trên mạng; router gia đình thường chậm khi quá 20-30 máy.")
    if r.get("download") and r["download"] < 10:
        tips.append(f"Tốc độ tải chỉ ~{r['download']} Mbps. So với gói cước; nếu thấp hơn nhiều thì "
                    "khởi động lại router/modem và đo lại bằng dây LAN.")
    if not tips:
        tips.append("Không thấy vấn đề rõ ràng. Nên khởi động lại router 1 lần/tuần và cập nhật firmware.")
    return tips


def main():
    ap = argparse.ArgumentParser(description="Kiểm tra router wifi")
    ap.add_argument("--them", nargs=2, metavar=("MAC", "TEN"), help="đánh dấu thiết bị là của mình")
    ap.add_argument("--chan", nargs=2, metavar=("MAC", "GHI_CHU"), help="đánh dấu thiết bị cần chặn")
    ap.add_argument("--xoa", metavar="MAC", help="bỏ thiết bị khỏi các danh sách")
    ap.add_argument("--danh-sach", action="store_true", help="in danh sách thiết bị đã biết")
    ap.add_argument("--khong-do-toc-do", action="store_true", help="bỏ qua bước đo tốc độ tải")
    a = ap.parse_args()

    db = load_db()
    if a.them or a.chan or a.xoa:
        if a.them:
            mac = norm_mac(a.them[0]); db["can_chan"].pop(mac, None)
            db["cua_minh"][mac] = a.them[1]; print(f"Đã ghi {mac} là '{a.them[1]}'.")
        if a.chan:
            mac = norm_mac(a.chan[0]); db["cua_minh"].pop(mac, None)
            db["can_chan"][mac] = a.chan[1]
            print(f"Đã ghi {mac} vào danh sách cần chặn.\n"
                  "Để chặn thật: vào trang quản trị router (thường http://192.168.1.1 hoặc 192.168.0.1), "
                  "mục Wireless > MAC Filter / Access Control, thêm MAC này vào danh sách chặn, "
                  "rồi ĐỔI MẬT KHẨU WIFI (chuẩn WPA2/WPA3) và tắt WPS.")
        if a.xoa:
            mac = norm_mac(a.xoa)
            for k in db:
                db[k].pop(mac, None)
            print(f"Đã xóa {mac}.")
        save_db(db)
        return
    if a.danh_sach:
        print(json.dumps(db, ensure_ascii=False, indent=2))
        return

    print("Đang kiểm tra, mất khoảng 1-2 phút...")
    my_ip, gw = local_ip(), gateway_ip()
    if not my_ip or not gw:
        print("Không xác định được IP/router. Máy có đang nối wifi không?")
        sys.exit(1)
    r = {"time": dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "my_ip": my_ip, "gateway": gw}
    r["wifi"] = wifi_info()
    r["neighbours"] = neighbour_channels()
    r["ping_gateway"] = ping_stats(gw)
    r["ping_internet"] = ping_stats("1.1.1.1")
    r["dns"] = {d: dns_time(d) for d in ("google.com", "facebook.com", "zalo.me")}
    r["download"] = None if a.khong_do_toc_do else download_speed()
    r["devices"] = scan_devices(my_ip)

    unknown, blocked = [], []
    for d in r["devices"]:
        m = d["mac"]
        first = db["da_thay"].get(m)
        db["da_thay"][m] = {"ip": d["ip"], "hostname": d["hostname"],
                            "lan_dau": first["lan_dau"] if first else r["time"], "lan_cuoi": r["time"]}
        if d["ip"] in (my_ip, gw):
            continue
        if m in db["can_chan"]:
            blocked.append(d)
        elif m not in db["cua_minh"]:
            unknown.append(d)
    save_db(db)

    L = [f"BÁO CÁO ROUTER  {r['time']}", "=" * 50,
         f"Máy này: {my_ip}   Router: {gw}"]
    w = r["wifi"]
    if w:
        L.append("Wifi: " + ", ".join(f"{k}={v}" for k, v in w.items()))
    g, n = r["ping_gateway"], r["ping_internet"]
    L.append(f"Ping router : TB {g.get('avg','-')} ms, max {g.get('max','-')} ms, "
             f"dao động {g.get('jitter','-')} ms, mất gói {g['loss']}%")
    L.append(f"Ping Internet: TB {n.get('avg','-')} ms, max {n.get('max','-')} ms, "
             f"dao động {n.get('jitter','-')} ms, mất gói {n['loss']}%")
    L.append("DNS: " + ", ".join(f"{d} {t if t is not None else 'lỗi'} ms" for d, t in r["dns"].items()))
    if r["download"] is not None:
        L.append(f"Tốc độ tải: ~{r['download']} Mbps")
    if r["neighbours"]:
        L.append("Mạng wifi xung quanh theo kênh: " +
                 ", ".join(f"kênh {k}: {v}" for k, v in sorted(r["neighbours"].items())))
    L += ["", f"THIẾT BỊ TRÊN MẠNG ({len(r['devices'])}):"]
    for d in r["devices"]:
        m = d["mac"]
        tag = ("<- máy này" if d["ip"] == my_ip else "<- router" if d["ip"] == gw
               else f"[của mình: {db['cua_minh'][m]}]" if m in db["cua_minh"]
               else "[CẦN CHẶN]" if m in db["can_chan"] else "[LẠ]")
        extra = " (MAC ngẫu nhiên, thường là điện thoại)" if is_random_mac(m) else ""
        L.append(f"  {d['ip']:<15} {m}  {d['hostname'] or '-':<25} {tag}{extra}")
    L += ["", "GỢI Ý TĂNG TỐC:"] + [f"  - {t}" for t in advice(r)]
    if blocked:
        L += ["", "!! Thiết bị đã đánh dấu CẦN CHẶN vẫn đang kết nối:"] + \
             [f"  {d['ip']} {d['mac']} ({db['can_chan'][d['mac']]})" for d in blocked] + \
             ["  -> Chặn MAC trong trang quản trị router và đổi mật khẩu wifi."]
    if unknown:
        L += ["", f"!! {len(unknown)} THIẾT BỊ LẠ CẦN BẠN XÁC NHẬN:"]
        for d in unknown:
            L.append(f"  {d['ip']:<15} {d['mac']}  {d['hostname'] or '(không rõ tên)'}  "
                     f"thấy lần đầu {db['da_thay'][d['mac']]['lan_dau']}")
        L += ["  Nếu là của bạn:  python kiemtra_router.py --them <MAC> \"Tên thiết bị\"",
              "  Nếu không nhận ra: python kiemtra_router.py --chan <MAC> \"Không rõ\""]
    text = "\n".join(L)
    print(text)
    os.makedirs(REPORT_DIR, exist_ok=True)
    path = os.path.join(REPORT_DIR, dt.datetime.now().strftime("bao_cao_%Y%m%d_%H%M.txt"))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\nĐã lưu báo cáo: {path}")
    sys.exit(2 if (unknown or blocked) else 0)


if __name__ == "__main__":
    main()
