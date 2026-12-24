import json                      # saves data to a file
import time                      # lets us pause
import requests                  # opens web pages
from bs4 import BeautifulSoup    # finds things inside a web page

SITE = "https://www.tn.gov.in/"
LIST_URL = SITE + "scheme_list.php?dep_id=Mg=="

# ---------- STEP 1: get the links of all schemes (same as before) ----------
response = requests.get(LIST_URL, timeout=30)
soup = BeautifulSoup(response.text, "html.parser")

scheme_links = []
for link in soup.find_all("a", href=True):
    address = link["href"]
    if "scheme_details.php" in address:
        scheme_links.append(SITE + address)

print("Schemes found:", len(scheme_links))

# ---------- STEP 2 + 3: read every scheme ----------
all_schemes = []                                # NEW: will hold all 53 schemes

for scheme_link in scheme_links:                # NEW: one link at a time
    response = requests.get(scheme_link, timeout=30)
    soup = BeautifulSoup(response.text, "html.parser")

    scheme = {"url": scheme_link}               # new notebook page for each scheme
    for row in soup.find_all("tr"):
        cells = row.find_all("td")
        if len(cells) == 2:
            label = cells[0].text.strip()
            value = cells[1].text.strip()
            label = label.replace(":", "")
            if value != "":
                scheme[label] = value

    all_schemes.append(scheme)                  # NEW: add this scheme to the list
    print(len(all_schemes), scheme["Scheme Title/Name"])
    time.sleep(0.5)                             # NEW: small pause, be gentle on the site

# ---------- Save everything to a file ----------
with open("schemes.json", "w", encoding="utf-8") as file:
    json.dump(all_schemes, file, indent=2, ensure_ascii=False)

print("Saved", len(all_schemes), "schemes")