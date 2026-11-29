import requests
import subprocess
import concurrent.futures

# ===================== 配置区 =====================
# 上游m3u源地址
M3U_URL = "https://iptv-org.github.io/iptv/countries/cn.m3u"
OUTPUT = "live.m3u"
TIMEOUT = 8
MAX_WORKERS = 12
# ==================================================

def check_url(url):
    cmd = [
        "ffprobe",
        "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_type",
        "-of", "default=noprint_wrappers=1:nokey=1",
        "-timeout", f"{TIMEOUT * 1000000}",
        url
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
        return url, r.returncode == 0
    except Exception:
        return url, False

def parse_m3u(text):
    groups = []
    buf = []
    for line in text.splitlines():
        buf.append(line)
        if line.strip().startswith("http"):
            groups.append(buf)
            buf = []
    if buf:
        groups.append(buf)
    return groups

def main():
    print("拉取上游m3u源...")
    resp = requests.get(M3U_URL, timeout=15)
    content = resp.text

    group_list = parse_m3u(content)
    print(f"读取频道总数：{len(group_list)}")

    url_map = {}
    check_list = []
    for g in group_list:
        for line in g:
            if line.strip().startswith("http"):
                u = line.strip()
                url_map[u] = g
                check_list.append(u)
                break

    valid_groups = []
    print(f"开始并发探活，并发数：{MAX_WORKERS}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        for url, ok in executor.map(check_url, check_list):
            if ok:
                valid_groups.append(url_map[url])

    out_lines = ["#EXTM3U"]
    for g in valid_groups:
        out_lines.extend(g)

    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out_lines))
    print(f"✅ 完成，有效频道：{len(valid_groups)}，输出 {OUTPUT}")

if __name__ == "__main__":
    main()
