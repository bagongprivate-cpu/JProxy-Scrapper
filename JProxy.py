import requests
import concurrent.futures
import threading
import urllib3
from collections import defaultdict

urllib3.disable_warnings()

# ======================
# CONFIG
# ======================

THREADS = 500
TIMEOUT = 5

# Proxy type
PROXY_TYPE = "socks5"  # http / socks4 / socks5

# Filter country
ALLOW_COUNTRY = []  # contoh: ["ID", "US", "DE"]
# kosong [] = semua negara

TEST_URL = "https://httpbin.org/ip"
GEO_API = "http://ip-api.com/json/"

# ======================
# SOURCES
# ======================

SOURCES = {
    "http": [
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
        "https://github.com/zloi-user/hideip.me/raw/refs/heads/main/http.txt",
    ],
    "socks4": [
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
        'https://github.com/zloi-user/hideip.me/raw/refs/heads/main/socks4.txt',
    ],
    "socks5": [
        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
        "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
        "https://cdn.jsdelivr.net/gh/proxifly/free-proxy-list@main/proxies/protocols/socks5/data.txt",
        'https://github.com/zloi-user/hideip.me/raw/refs/heads/main/socks5.txt',

    ]
}

all_proxies = set()
live_proxies = []
country_map = defaultdict(list)
lock = threading.Lock()


# ======================
# SCRAPER
# ======================

def scrape_source(url):
    try:
        print("[SCRAPE]", url)

        r = requests.get(url, timeout=15)

        if r.status_code == 200:
            proxies = r.text.splitlines()

            for proxy in proxies:
                proxy = proxy.strip()

                if ":" in proxy:
                    all_proxies.add(proxy)

    except Exception as e:
        print("[ERROR]", e)


# ======================
# CHECKER
# ======================

import time

def check_proxy(proxy):
    try:
        proxy_url = "{}://{}".format(
            PROXY_TYPE,
            proxy
        )

        proxies = {
            "http": proxy_url,
            "https": proxy_url
        }

        # warna terminal
        GREEN = "\033[92m"
        CREAM = "\033[38;5;230m"
        RED = "\033[91m"
        RESET = "\033[0m"

        # start timer
        start = time.time()

        # VALIDATOR AKURAT
        r = requests.get(
            "https://ipinfo.io/json",
            proxies=proxies,
            timeout=TIMEOUT,
            verify=False
        )

        if r.status_code != 200:
            return

        data = r.json()

        proxy_ip = data.get("ip")
        country = data.get("country", "UNKNOWN")

        # jika proxy gagal / fallback
        if not proxy_ip:
            return

        # filter negara
        if ALLOW_COUNTRY:
            if country not in ALLOW_COUNTRY:
                return

        latency = round(
            time.time() - start,
            2
        )

        result = {
            "proxy": proxy,
            "country": country,
            "ip": proxy_ip,
            "latency": latency
        }

        with lock:

            print(
                "{}[LIVE]{} "
                "{}[{}]{} "
                "{}[{}]{} "
                "[{}s]".format(
                    GREEN,
                    RESET,

                    CREAM,
                    proxy,
                    RESET,

                    RED,
                    country,
                    RESET,

                    latency
                )
            )

            live_proxies.append(result)
            country_map[country].append(proxy)

    except requests.exceptions.ProxyError:
        pass

    except requests.exceptions.ConnectTimeout:
        pass

    except requests.exceptions.ReadTimeout:
        pass

    except:
        pass

# ======================
# SAVE
# ======================

def save_results():

    # save all scraped
    with open("all_proxy.txt", "w") as f:
        for proxy in sorted(all_proxies):
            f.write(proxy + "\n")

    # sort fastest proxy
    sorted_live = sorted(
        live_proxies,
        key=lambda x: x["latency"]
    )

    # save live proxy ONLY IP:PORT
    with open("live_proxy.txt", "w") as f:

        for row in sorted_live:
            f.write(
                row["proxy"] + "\n"
            )

    # save by country
    for country, proxies in country_map.items():

        filename = "{}.txt".format(country)

        with open(filename, "w") as f:

            for proxy in proxies:
                f.write(proxy + "\n")

    print("[+] Saved results")

# ======================
# MAIN
# ======================

def main():

    print("=== SCRAPING {} ===".format(PROXY_TYPE.upper()))

    for source in SOURCES[PROXY_TYPE]:
        scrape_source(source)

    print("[+] Total scraped:", len(all_proxies))

    print("\n=== FAST CHECKER ===")

    with concurrent.futures.ThreadPoolExecutor(
        max_workers=THREADS
    ) as executor:

        executor.map(check_proxy, all_proxies)

    save_results()

    print("\n=== DONE ===")
    print("[+] Live:", len(live_proxies))
    print("[+] Saved: live_proxy.txt")


if __name__ == "__main__":
    main()
