import requests
from requests.auth import HTTPBasicAuth
from quickchart import QuickChart
from datetime import date, timedelta
import re
import json
import random
import math
import statistics
import bisect
import os
from dotenv import load_dotenv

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

def gaussienne(x, mu, sigma):
    return (1 / (sigma * math.sqrt(2 * math.pi))) * math.exp(
        -((x - mu) ** 2) / (2 * sigma ** 2)
    )

def plus_proche_avec_index(valeurs, cible):
    index, valeur = min(
        enumerate(valeurs),
        key=lambda t: abs(t[1] - cible)
    )
    return index


# RESCOP DU PROJET : COMBIEN DE FEATURE PEUT-ON FAIRE JUSQU'AU RENDU
# 1 ) recuperer les storyPoint des features dans le backlog
# 2 ) calculer le nombre de semaines restantes jusqu'au rendu
# 3 ) calcluler sur la base de la moyenne d'heures passés par semaine et
#     de la moyenne de heures par StoryPoint le delta entre les 
#     storyPointsRestantRendu et la somme du backlog
#  => Est-ce que c'est ok pour le rendu ?
def calc_sp_backlog(auth, sPMoyen, tMoyen):
    r = requests.get(
        f"{BASE_URL}{HREF_PROJECT}/work_packages",
        auth=auth
    )
    data = r.json()
    
    sommeStoryPointBacklog = 0
    for workPackage in data["_embedded"]["elements"]:
        if workPackage["_links"]["version"]["href"] == HREF_BACKLOG:
            if not workPackage["storyPoints"]:
                sommeStoryPointBacklog += random.choice(STORY_POINT_FIBO[:5])
            else:
                sommeStoryPointBacklog += workPackage["storyPoints"]

    semaineRendu = semaine_from_date(date.fromisoformat(DATE_RENDU))
    semaineActuel = semaine_from_date(date.today())
    
    heuresRestantesRendu = len(list_semaines(semaineActuel,semaineRendu)) * tMoyen
    storyPointsRestantRendu = heuresRestantesRendu / sPMoyen

    #print(">>>")
    #print("tMoyen : ",tMoyen)
    #print("sPMoyen : ",sPMoyen)
    #print("heuresRestantesRendu : ",heuresRestantesRendu)
    #print("storyPointsRestantRendu : ",storyPointsRestantRendu)
    #print("<<<")

    return storyPointsRestantRendu - sommeStoryPointBacklog

def graph_temps_semaine(auth,hrefSprint):
    
    # Permet de faire le graph sur toute la durée à voir dans un second temps
    semaineActuel = semaine_from_date(date.today())
    listSemaines = list_semaines(PREMIERE_SEMAINE, semaineActuel)

    # r = requests.get(
    #     f"{BASE_URL}{HREF_SPRINT2}",
    #     auth=auth
    # )
    # data = r.json()
    #
    # sprintName = data["name"]
    # #En fait ce graphique doi être fait sur la totalité du projet
    #
    # sprintStartSemaine = semaine_from_date(date.fromisoformat(data["startDate"]))
    # sprintEndSemaine = semaine_from_date(date.fromisoformat(data["endDate"]))
    #
    # listSemaines = list_semaines(sprintStartSemaine, sprintEndSemaine)
    
    dictSemaines = {}
    for semaine in listSemaines:
        dictSemaines[semaine] = 0

    r = requests.get(
        f"{BASE_URL}/api/v3/time_entries",
        auth=auth
    )
    data = r.json()
   
    #print(json.dumps(data["_embedded"]["elements"][0],indent=2))

    for timeEntrie in data["_embedded"]["elements"]:
        if (timeEntrie["_links"]["project"]["href"] == HREF_PROJECT and 
                timeEntrie["_links"]["user"]["href"] != USER_GESTION):
            semaineTimeEntrie = semaine_from_date(date.fromisoformat(timeEntrie["spentOn"]))
            hoursTimeEntrie = parse_iso_duration(timeEntrie["hours"])
            dictSemaines[semaineTimeEntrie] += hoursTimeEntrie

    #print(json.dumps(dictSemaines,indent=2))

    listHoursSemaine = []
    for semaine in listSemaines:
        listHoursSemaine.append(dictSemaines[semaine])

    moyenneHours = statistics.mean(listHoursSemaine)
 
    if GEN_GRAPH:
        qc = QuickChart()
        qc.width = 600
        qc.height = 300
        qc.device_pixel_ratio = 2.0

        qc.config = {
            "type": "line",
            "data": {
                "labels": listSemaines,
                "datasets": [
                    {
                        "label": "Temps passe",
                        "data": listHoursSemaine,
                        "borderColor": "rgba(75, 192, 192, 1)",
                        "borderWidth": 2,
                        "fill": False,
                        "pointRadius": 0,
                        #"tension": 0.3
                    }
                ]
            },
            "options": {
                "title": {
                    "display": True,
                    "text": "",
                },
                "annotation": {
                    "annotations": [{
                        "type": "line",
                        "mode": "horizontal",
                        "scaleID": "y-axis-0",
                        "value": moyenneHours,
                        "borderColor": "red",
                        "borderWidth": 2,
                        "label": {
                            "enabled": True,
                            "content": "Moyenne : " + str(round(moyenneHours,1)),
                            "xAdjust": 0,
                            "yAdjust": 0,
                        }
                    }]
                }
            }
        }

        qc.to_file("./temps_semaine.png")

    return round(moyenneHours,1)


def graph_story_point(auth,hrefSprint):
    filters = json.dumps([
        {
            "status": {
                "operator": "*",
                "values": []
            }
        }
    ])
    params = {
        "filters": filters,
        "pageSize": 1000
    }

    r = requests.get(
        f"{BASE_URL}{HREF_PROJECT}/work_packages",
        auth=auth,
        params=params
    )
    data = r.json()
    #print(json.dumps(data["_embedded"]["elements"][0],indent=2))
    
    listStoryPointXHours = []
    for workPackage in data["_embedded"]["elements"]:

        if workPackage["_links"]["version"]["href"] == hrefSprint:
            print("IN")
            if not workPackage["storyPoints"]:
                sP = random.choice(STORY_POINT_FIBO[:5])
            else:
                sP = workPackage["storyPoints"]
            
            spentTime = parse_iso_duration(workPackage["spentTime"])
            if spentTime != 0: 
                listStoryPointXHours.append((sP,spentTime))

    vals = [y/x for x,y in listStoryPointXHours] 
    mu = statistics.mean(vals) 
    sigma = statistics.pstdev(vals)
    #print(vals)
    #print(mu)
    #print(sigma)

    x_values = [x/10+mu for x in range(-30, 31)]
    y_values = [gaussienne(x, mu, sigma) for x in x_values]

    gaussienneMu = gaussienne(mu,mu,sigma) 
    indexVal80 = plus_proche_avec_index(y_values[int(len(y_values)/2):], gaussienneMu*0.2)
    indexVal80 += int(len(y_values)/2)

    indexPositif = bisect.bisect_left(x_values,0)

    if GEN_GRAPH:
        qc = QuickChart()
        qc.width = 600
        qc.height = 300
        qc.device_pixel_ratio = 2.0

        qc.config = {
            "type": "line",
            "data": {
                "labels": [round(x,1) for x in x_values[indexPositif:]],
                "datasets": [
                    {
                        "type": "scatter",
                        "label": "80% : "+str(round(x_values[indexVal80],1)),
                        "borderColor": "red",
                        "data":[
                            {
                                "x": round(x_values[indexVal80],1),
                                "y": round(y_values[indexVal80],1),
                                "r": 5
                            }
                        ]
                    },
                    {
                        "label": "Gaussienne Heure par Story Point",
                        "data": y_values[indexPositif:],
                        "borderColor": "rgba(75, 192, 192, 1)",
                        "borderWidth": 2,
                        "fill": False,
                        "pointRadius": 0,
                        "tension": 0.3
                    }
                ]
            },
            "options": {
                "title": {
                    "display": True,
                    "text": "",
                },
                "annotation": {
                    "annotations": [{
                        "type": "line",
                        "mode": "vertical",
                        "scaleID": "x-axis-0",
                        "value": round(mu,1),
                        "borderColor": "red",
                        "borderWidth": 2,
                        "label": {
                            "enabled": True,
                            "content": "Moyenne : " + str(round(mu,1)),
                            "xAdjust": 0,
                            "yAdjust": 0,
                        }
                    }]
                },
                "scales": {
                    "yAxes": [
                        {
                            "type": 'linear',
                            "ticks": {},
                        },
                    ],
                }
            }
        }

        qc.to_file("./gaussienne.png")

    return round(mu,1)

def graph_burndown(auth,hrefSprint):
    semaineActuel = semaine_from_date(date.today())
    numSemaineActuel = int(semaineActuel[1:])
    
    # Récupération des infos du sprint
    # TODO récupérer tous les sprint et garder uniquement le sprint en cours
    r = requests.get(
        f"{BASE_URL}{hrefSprint}",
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
    
    listWorkPackage = []

    for workPackage in data["_embedded"]["elements"]:
        if workPackage["_links"]["version"]["href"] == hrefSprint:
            if not workPackage["storyPoints"]:
                sP = random.choice(STORY_POINT_FIBO[:5])
            else:
                sP = workPackage["storyPoints"]

            listWorkPackage.append({
                "id":workPackage["id"],
                "storyPoints":sP,
                "dateFin":workPackage["dueDate"],
            })

    listStoryPointsRestant = []
    for semaine in list_semaines_sprint:
        numSemaine = int(semaine[1:])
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

    storyPointsSprint = listStoryPointsRestant[0]
    storyPointsIdealParSemaine = storyPointsSprint/(len(list_semaines_sprint)-1)
    listStoryPointsIdeal = [storyPointsSprint-storyPointsIdealParSemaine*i for i in range(0,len(list_semaines_sprint))]
    
    if GEN_GRAPH :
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
                        "borderColor": "rgba(22, 163, 74, 1)",
                        "borderWidth": 2,
                        "fill": False,
                        "tension": 0.1,
                        "pointRadius":0 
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
                    "text": "SPRINT 2",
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



load_dotenv()

BASE_URL = os.getenv("BASE_URL")
API_KEY = os.getenv("API_KEY")
PREMIERE_SEMAINE = os.getenv("PREMIERE_SEMAINE")
HREF_PROJECT = os.getenv("HREF_PROJECT")
HREF_SPRINT1 = os.getenv("HREF_SPRINT1")
HREF_SPRINT2 = os.getenv("HREF_SPRINT2")
HREF_SPRINT3 = os.getenv("HREF_SPRINT3")
HREF_BACKLOG = os.getenv("HREF_BACKLOG")
DATE_RENDU = os.getenv("DATE_RENDU")
STORY_POINT_FIBO = [int(x) for x in os.getenv("STORY_POINT_FIBO").split(",")]
GEN_GRAPH = bool(os.getenv("GEN_GRAPH"))
USER_GESTION = os.getenv("USER_GESTION")

auth = HTTPBasicAuth("apikey", API_KEY)

hrefSprint = HREF_SPRINT1

# graph_burndown(auth,hrefSprint)
# sPMoyen = graph_story_point(auth,hrefSprint)
# tMoyen = graph_temps_semaine(auth,hrefSprint)
# storyPointsDispo = calc_sp_backlog(auth, sPMoyen, tMoyen)

# data = {
#     "statusExplanation": {
#             "raw" : "Nombre de story point restants à attribuer : " + str(storyPointsDispo),
#     }
# }
# r = requests.patch(
#         f"{BASE_URL}{HREF_PROJECT}",
#         json=data,
#         auth=auth
# )


# Récupéré les activités d'un work package
# Trouver l'activité qui note le changement de SP
# Et récupérer la date
filters = json.dumps([
    {
        "status": {
            "operator": "*",
            "values": []
        }
    }
])
params = {
    "filters": filters,
    "pageSize": 1000
}

r = requests.get(
    f"{BASE_URL}{HREF_PROJECT}/work_packages",
    auth=auth,
    params=params
)
data = r.json()

for workPackage in data["_embedded"]["elements"]:

    if workPackage["_links"]["version"]["href"] in [HREF_SPRINT1, HREF_SPRINT2, HREF_SPRINT3]:
        r = requests.get(
            f"{BASE_URL}/api/v3/work_packages/{workPackage["id"]}/activities",
            auth=auth
        )
        data_activities = r.json()
        for activity in data_activities["_embedded"]["elements"]:
            for detail in activity["details"]:
                if "Story" in detail["raw"]:
                    print(detail["raw"])
                    print(activity["updated_at"])
                    print(json.dumps(activity,indent=2))


        #print(data)

    

exit()

