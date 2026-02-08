import requests
from requests.auth import HTTPBasicAuth
from quickchart import QuickChart
from datetime import date, timedelta
import re

def parse_iso_duration(duration: str) -> float:
    """
    Convertit PT1H30M en heures (float)
    """
    hours = minutes = 0

    h = re.search(r"(\d+)H", duration)
    m = re.search(r"(\d+)M", duration)

    if h:
        hours = int(h.group(1))
    if m:
        minutes = int(m.group(1))

    return hours + minutes / 60

def semaine_from_date(d: date) -> str:
    """
    Retourne la semaine ISO sous la forme 'S6'
    """
    semaine = d.isocalendar().week
    return f"S{semaine}"

def semaines_restantes(jusqua: date) -> list[str]:
    """
    Retourne la liste des semaines restantes jusqu'à une date donnée
    """
    today = date.today()
    semaines = set()

    current = today
    while current <= jusqua:
        semaines.add(semaine_from_date(current))
        current += timedelta(days=7)

    # Tri par numéro de semaine
    return sorted(semaines, key=lambda s: int(s[1:]))



def get_all_time_entries(project_id,auth):
    url = f"{BASE_URL}/time_entries"
    page = 1
    all_entries = []

    while True:
        response = requests.get(
            url,
            #headers=HEADERS,
            auth=auth,
            params={"page": page},
            json={
                "filters": [
                    {
                        "project": {
                            "operator": "=",
                            "values": [str(project_id)]
                        }
                    }
                ]
            }
        )
        response.raise_for_status()
        data = response.json()

        #print(data)

        all_entries.extend(data["_embedded"]["elements"])

        if not "page" in data or data["page"].get("next"):
            break

        page += 1

    return all_entries


def heures_par_ticket(time_entries):
    result = {}

    for entry in time_entries:
        wp = entry["_links"]["workPackage"]
        wp_id = wp["href"][-3:]
        wp_subject = wp["href"]
        hours = entry["hours"]

        if wp_id not in result:
            result[wp_id] = {
                "subject": wp_subject,
                "total_hours": 0
            }

        result[wp_id]["total_hours"] += parse_iso_duration(hours)

    return result


BASE_URL = "https://openproject.thibaut-epitech.ovh/api/v3"
API_KEY = "1491715306804e653e66d71fafaf8eb4d31ba411ae123cd296782b0ef1b7b977"
PROJECT_ID = 12

auth = HTTPBasicAuth("apikey", API_KEY)



entries = get_all_time_entries("ESP-rhythm_game",auth)

heures_tickets = heures_par_ticket(entries)

# for wp_id, data in heures_tickets.items():
#     print(f"#{wp_id} - {data['subject']} : {data['total_hours']}h")


r = requests.get(
    f"{BASE_URL}/projects/{PROJECT_ID}/work_packages",
    auth=auth
)
data = r.json()["_embedded"]["elements"]
#print(data)

i=0

sPNew=0
sPG=0
sPC=0

start_date = False
date_cible = date(2026, 3, 1)
semaines = semaines_restantes(date_cible)

hours_by_semaine = {key:0 for key in semaines}



for workPackage in data:
    print("-------------------------")
    if i==0:
        print(workPackage)
        i=1

    print(workPackage["storyPoints"])
    print(workPackage["spentTime"])
    for workPackageKey in workPackage["_links"]:
        #print(workPackageKey)
        #print(workPackage["_links"]["timeEntries"])
        #print(workPackageInfo.keys())
        if workPackage["_links"]["version"] == "Sprint 1":
            if workPackage["_links"]["status"] in ["New", ""]:
                sPNew=0
            elif workPackage["_links"]["status"] in ["In progress", ""]:
                sPNew=0
            elif workPackage["_links"]["status"] in ["Developed"]:
                sPNew=0
        if workPackageKey in ["version","status"]:
            pass
            #print(workPackage["_links"][workPackageKey])
        
    #print(workPackage["version"])







qc = QuickChart()
qc.width = 500
qc.height = 300
qc.device_pixel_ratio = 2.0
qc.config = {
    "type": "bar",
    "data": {
        "labels": semaines,
        "datasets": [{
            "label": "Story Point",
            "data": [1, 2]
        }]
    }
}

qc.to_file('/home/epitech/epitech/projet-rhythm/mychart.png')
