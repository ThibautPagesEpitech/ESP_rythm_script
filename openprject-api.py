import requests
from requests.auth import HTTPBasicAuth
from quickchart import QuickChart
from datetime import date, timedelta
import re
import json
import random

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

def list_semaines(debut: str, fin: str):
    debut_int = int(debut[1:])
    fin_int = int(fin[1:])
    return [f"S{i}" for i in range(debut_int, fin_int+ 1)]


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

def main():
    BASE_URL = "https://openproject.thibaut-epitech.ovh"
    API_KEY = "1491715306804e653e66d71fafaf8eb4d31ba411ae123cd296782b0ef1b7b977"
    PROJECT_ID = 12
    HREF_PROJECT = f"/api/v3/projects/{PROJECT_ID}"
    HREF_VERSION = f"/api/v3/versions/25"

    STORY_POINT_FIBO = [1,2,3,5,8,13,20,40,100]

    semaineActuel = semaine_from_date(date.today())
    numSemaineActuel = int(semaineActuel[1:])
    #print(semaineActuel)

    auth = HTTPBasicAuth("apikey", API_KEY)
    
    # Récupération des infos du sprint
    # TODO récupérer tous les sprint et garder uniquement le sprint en cours
    r = requests.get(
        f"{BASE_URL}{HREF_VERSION}",
        auth=auth
    )
    data = r.json()

    sprint_name = data["name"]
    sprint_start_semaine = semaine_from_date(date.fromisoformat(data["startDate"]))
    sprint_end_semaine = semaine_from_date(date.fromisoformat(data["endDate"]))

    list_semaines_sprint = list_semaines(sprint_start_semaine, sprint_end_semaine)

    # Récupération des workPackage du projet
    # TODO vérifier ce qui se passe si il y a plusieurs "pages"
    r = requests.get(
        f"{BASE_URL}{HREF_PROJECT}/work_packages",
        auth=auth
    )
    data = r.json()
    # print(data.keys())
    # print(data["_embedded"].keys())
    # print(data["_embedded"]["elements"][0].keys())
    # print(json.dumps(data["_embedded"]["elements"][0], indent=2))
    
    listWorkPackage = []

    i=0
    for workPackage in data["_embedded"]["elements"]:
        if i == 0 and workPackage["_links"]["version"]["href"] == HREF_VERSION:
            #if workPackage["storyPoints"]:
                #i = 1
                #print(json.dumps(workPackage, indent=2))

                if not workPackage["storyPoints"]:
                    sP = random.choice(STORY_POINT_FIBO)
                else:
                    sP = workPackage["storyPoints"]

                listWorkPackage.append({
                    "id":workPackage["id"],
                    "storyPoints":sP,
                    "dateFin":workPackage["dueDate"],
                })

    #print(json.dumps(listWorkPackage, indent=2))

    listStoryPointsRestant = []
    for semaine in list_semaines_sprint:
        numSemaine = int(semaine[1:])
        #si la semaine de cloture du wP est >= a la semaine en cours on compte
        storyPointsRestant = 0
        for workPackage in listWorkPackage:
            if numSemaine >= numSemaineActuel:
                storyPointsRestant += 0
            else:
                if not workPackage["dateFin"]:
                    storyPointsRestant += workPackage["storyPoints"]
                else:
                    numSemaineWorkPackage = int(semaine_from_date(date.fromisoformat(workPackage["dateFin"]))[1:])
                    if numSemaineWorkPackage >= int(semaine[1:]):
                        storyPointsRestant += workPackage["storyPoints"]
        
        listStoryPointsRestant.append(storyPointsRestant)

    #print(list_semaines_sprint)
    #print(listStoryPointsRestant)
    
    storyPointsSprint = listStoryPointsRestant[0]
    storyPointsIdealParSemaine = storyPointsSprint/(len(list_semaines_sprint)-1)
    listStoryPointsIdeal = [storyPointsSprint-storyPointsIdealParSemaine*i for i in range(0,len(list_semaines_sprint))]

    #i = 0
    #REFACTOR
    #for i in range(0,len(list_semaines_sprint)):
    #    listStoryPointsIdeal.append(storyPointsSprint-storyPointsIdealParSemaine * i)



    qc = QuickChart()
    qc.width = 500
    qc.height = 300
    qc.device_pixel_ratio = 2.0
    qc.config = {
        "type": "bar",
        "data": {
            "labels": list_semaines_sprint,
            "datasets": [
                {
                    "type": "line",
                    "label": "Idéal",
                    "data": listStoryPointsIdeal,
                    "borderColor": "rgba(255, 99, 132, 1)",
                    "borderWidth": 2,
                    "fill": False,
                    "tension": 0.1,
                    "pointRadius": 3
                },
                {
                    "label": "Story Point",
                    "data": listStoryPointsRestant,
                    "backgroundColor": "rgba(54, 162, 235, 0.6)",
                    "borderColor": "rgba(54, 162, 235, 1)",
                    "borderWidth": 1
                }
            ]
        },
        "options": {
            "title": {
                "display": True,
                "text": "SPRINT 1",
            },
            "annotation": {
                "annotations": [{
                    "type": "line",
                    "mode": "vertical",
                    "scaleID": "x-axis-0",
                    "value": semaineActuel,
                    "borderColor": "red",
                    "borderWidth": 2,
                }]
            }
        }
    }

    qc.to_file('./burdownChart.png')

    return 0

main()
exit()


# C est chouette mais osef pour l'instant
# Et en fait ça sert à rien il suffit de faire workPackage["spentTime"]
r = requests.get(
    f"{BASE_URL}{workPackage["_links"]["timeEntries"]["href"]}",
    auth=auth
)
data = r.json()

if data["count"] != 0:
    #print(json.dumps(data, indent=2))
    heuresTicket = 0
    # TODO _embedded ou elements peuvent ne pas exister A TESTER !
    for timeEntrie in data["_embedded"]["elements"]:
        heuresTicket += parse_iso_duration(timeEntrie["hours"])
        print(heuresTicket)
# fin de c'est chouette


entries = get_all_time_entries("ESP-rhythm_game",auth)

heures_tickets = heures_par_ticket(entries)

# for wp_id, data in heures_tickets.items():
#     print(f"#{wp_id} - {data['subject']} : {data['total_hours']}h")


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
    #print("-------------------------")
    if i==0:
        print(workPackage)
        i=1

    #print(workPackage["storyPoints"])
    #print(workPackage["spentTime"])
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
