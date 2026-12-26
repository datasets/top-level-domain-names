import os
import csv
import json
import requests
from bs4 import BeautifulSoup

url = 'https://www.iana.org/domains/root/db'
data = 'data/top-level-domain-names.csv'
datapackage = './datapackage.json'
header = ['Domain', 'Type', 'Sponsoring Organization', 'Status']
headers = {'User-Agent': 'datahub-commons-refresh/1.0 (+https://github.com/datasets; hello@datahub.io)'}

def update_dataset():
    response = requests.get(url, headers=headers, timeout=120)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, 'html.parser')
    # Columns: TLD | Status | Type | TLD Manager / Purpose | Script | Writing System | Sort
    table = soup.find("table", id="ddtable")

    rows = [header]
    for row in table.find('tbody').find_all('tr'):
        cells = row.find_all('td')
        if len(cells) < 4:
            continue
        link = cells[0].find('a')
        # The link also holds the script name and A-label in <span>s; keep only its own text
        domain = ''.join(link.find_all(string=True, recursive=False)).strip()
        if '\u200f' in domain:
            # Right-to-left labels: keep the previous form (RLM, dot, label, LRM)
            domain = '\u200f.' + domain.strip('\u200f\u200e').strip('.') + '\u200e'
        tld_type = ' '.join(cells[2].get_text().split()).lower().replace(' ', '-')
        manager = ' '.join(cells[3].get_text().split()) or 'Not assigned'
        status = ' '.join(cells[1].get_text().split()).lower()
        rows.append([domain, tld_type, manager, status])
    if len(rows) < 1000:
        raise SystemExit(f"Only {len(rows) - 1} TLDs parsed; page layout may have changed")

    with open(data, 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerows(rows)

def update_byte_datapackage():
    # Get data file byte size
    file_stats = os.stat(data)
    file_size = file_stats.st_size

    with open(datapackage, 'r') as file:
        data_json = json.load(file)
        data_json['resources'][0]['bytes'] = int(file_size)

    with open(datapackage, 'w') as file:
        json.dump(data_json, file, indent=2)

if __name__ == '__main__':
    update_dataset()
    update_byte_datapackage()