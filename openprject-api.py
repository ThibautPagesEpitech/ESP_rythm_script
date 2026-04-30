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
from datetime import datetime, timedelta
from collections import defaultdict
from datetime import date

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
    
    sommeStoryPointBacklog = 0
    for workPackage in data["_embedded"]["elements"]:
        if workPackage["_links"]["version"]["href"] == HREF_BACKLOG and workPackage["_links"]["type"]["href"] == "/api/v3/types/32":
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
    
    filters = json.dumps([
        {
            "status": {
                "operator": "*",
                "values": []
            }
        }
    ])
    params = {
        #"filters": filters,
        "pageSize": 1000
    }

    r = requests.get(
        f"{BASE_URL}/api/v3/time_entries",
        auth=auth,
        params=params
    )
    data = r.json()
    #print(json.dumps(data["_embedded"]["elements"],indent=2))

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

        if workPackage["_links"]["version"]["href"] == hrefSprint and workPackage["_links"]["type"]["href"] == "/api/v3/types/32":
            if not workPackage["storyPoints"]:
                sP = random.choice(STORY_POINT_FIBO[:5])
            else:
                sP = workPackage["storyPoints"]
            
            spentTime = parse_iso_duration(workPackage["spentTime"])
            if spentTime != 0: 
                listStoryPointXHours.append((sP,spentTime))

            print(workPackage["subject"] +" : "+str(sP)+" : "+str(spentTime)+"h")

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

    filters = json.dumps(
        {
            "status": {
                "operator": "*",
                "values": []
            }
        }
    )
    params = {
        #"filters": filters,
        "pageSize": 1000
    }


    r = requests.get(
        f"{BASE_URL}{hrefSprint}",
        auth=auth
    )
    data = r.json()

    sprint_name = data["name"]
    sprint_start_semaine = semaine_from_date(date.fromisoformat(data["startDate"]))
    sprint_end_semaine = semaine_from_date(date.fromisoformat(data["endDate"]))

    list_semaines_sprint = list_semaines(sprint_start_semaine, sprint_end_semaine)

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
    
    listWorkPackage = []

    #print(json.dumps(data["_embedded"]["elements"][0],indent=2))

    for workPackage in data["_embedded"]["elements"]:
        if workPackage["_links"]["version"]["href"] == hrefSprint and workPackage["_links"]["type"]["href"] == "/api/v3/types/32":
            if not workPackage["storyPoints"]:
                sP = random.choice(STORY_POINT_FIBO[:5])
            else:
                sP = workPackage["storyPoints"]

            #print(workPackage["subject"]+" : "+str(sP))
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
                    "text": "SPRINT 3",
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

def graph_projet_global(auth):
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

    modif_projet = {}

    for workPackage in data["_embedded"]["elements"]:
        #print(json.dumps(workPackage["_links"], indent=2))
        if True or workPackage["_links"]["version"]["href"] in [HREF_SPRINT1, HREF_SPRINT2, HREF_SPRINT3, HREF_BACKLOG]\
                and workPackage["_links"]["type"]["href"] == "/api/v3/types/32":
            r = requests.get(
                f"{BASE_URL}/api/v3/work_packages/{workPackage["id"]}/activities",
                auth=auth
            )
            data_activities = r.json()
            for activity in data_activities["_embedded"]["elements"]:
                activity_date = datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00")).date()
                if (workPackage["id"],activity_date) not in modif_projet:
                    modif_projet[(workPackage["id"],activity_date)] = {"date_version": None, "version": None, "date_sp": None, "sp": None, "date_done":None, "done":False}
                for detail in activity["details"]:
                    if "Version" in detail["raw"]: 
                        if not modif_projet[(workPackage["id"],activity_date)]["version"] or \
                                modif_projet[(workPackage["id"],activity_date)]["date_version"] < datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00")):
                            modif_projet[(workPackage["id"],activity_date)]["date_version"] = datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00"))
                            modif_projet[(workPackage["id"],activity_date)]["version"] = detail["raw"].split(" to ")[-1]
                        
                    if "Story" in detail["raw"]: 
                        if not modif_projet[(workPackage["id"],activity_date)]["sp"] or \
                                modif_projet[(workPackage["id"],activity_date)]["date_sp"] < datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00")):
                            modif_projet[(workPackage["id"],activity_date)]["date_sp"] = datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00"))
                            modif_projet[(workPackage["id"],activity_date)]["sp"] = int(detail["raw"].split(" to ")[-1])
                    
                    if "Status" in detail["raw"]:
                        if detail["raw"].split(" to ")[-1] == "Developed":
                            if not modif_projet[(workPackage["id"],activity_date)]["done"] or \
                                    modif_projet[(workPackage["id"],activity_date)]["date_done"] < datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00")):
                                modif_projet[(workPackage["id"],activity_date)]["date_done"] = datetime.fromisoformat(activity["updatedAt"].replace("Z", "+00:00"))
                                modif_projet[(workPackage["id"],activity_date)]["done"] = True

    result = sorted(
        [{"id":id_, "date":date_, **value} for (id_, date_), value in modif_projet.items()],
        key=lambda x: x["date"]  # tri sur la date
    )

    list_id = []
    list_date = []
    for (id_, date_), value in modif_projet.items():
        if id_ not in list_id:
            list_id.append(id_)
        if date_ not in list_date:
            list_date.append(date_)

    start = date(2026, 2, 12)
    end = date(2026, 4, 30)
    list_all_date_sorted = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    list_date_sorted = sorted([date_ for date_ in list_date ], key= lambda x: x)

    modif_projet2 = {}
    for id_ in list_id:
        modif_projet2[id_] = {}
        for date_ in list_date_sorted:
            modif_projet2[id_][date_] = [None, None,False]

    """
    Juste créer un tableau par id qui contient l'évolution de sp et version trié par date
    Ajout de True ou False si la feature est dev
    {
        "date1" : (None,"Sprint1",False),
        "date2" : (1,None,False),
        "date3" : (3,Archive,True),
        "date4" : (None,None,False)
    }
    """
    for elem in result:
        modif_projet2[elem["id"]][elem["date"]] = [elem["sp"],elem["version"],elem["done"]]

    """
    Le faire passer par une fonction qui propage :
    [
        (None, "Sprint1", False),
        (1, "Sprint1", False),
        (3, "Archive", True),
        (3, Archive, True)
    ]
    """
    for id_ in modif_projet2:
        sp = None
        version = None
        done = False
        for date_ in modif_projet2[id_]:
            if modif_projet2[id_][date_][0] != None:
                sp = modif_projet2[id_][date_][0]
            else:
                modif_projet2[id_][date_][0] = sp
            if modif_projet2[id_][date_][1] != None:
                version = modif_projet2[id_][date_][1]
            else:
                modif_projet2[id_][date_][1] = version
            if modif_projet2[id_][date_][2] != False:
                done = modif_projet2[id_][date_][2]
            else:
                modif_projet2[id_][date_][2] = done

    dict_sum_sp = {}
    dict_sum_sp_done = {}
    for date_ in list_date_sorted:
        sum_sp = 0
        sum_sp_done = 0
        for id_ in modif_projet2:
            if modif_projet2[id_][date_][0] != None and modif_projet2[id_][date_][1] in ["Sprint 1", "Sprint 2", "Sprint 3", "Backlog"]:
                sum_sp +=  modif_projet2[id_][date_][0]
            if modif_projet2[id_][date_][0] != None and modif_projet2[id_][date_][1] in ["Sprint 1", "Sprint 2", "Sprint 3", "Backlog"] and modif_projet2[id_][date_][2]:
                sum_sp_done +=  modif_projet2[id_][date_][0]
        dict_sum_sp[date_] = sum_sp
        dict_sum_sp_done[date_] = sum_sp_done


    list_all_sum_sp = []
    list_all_sum_sp_done = []
    sum_sp = 0
    sum_sp_done = 0
    for i in range(0, len(list_all_date_sorted)):
        if list_all_date_sorted[i] in dict_sum_sp.keys():
            sum_sp = dict_sum_sp[list_all_date_sorted[i]]
        if list_all_date_sorted[i] in dict_sum_sp_done.keys():
            sum_sp_done = dict_sum_sp_done[list_all_date_sorted[i]]
        list_all_sum_sp.append(sum_sp)
        list_all_sum_sp_done.append(sum_sp_done)

    start = date(2026, 1, 9)
    end = date(2026, 2, 11)
    list_all_date_sorted_start = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    list_all_sum_sp_start = [list_all_sum_sp[0] for i in range((end - start).days +1)]
    list_all_sum_sp_done_start = [0 for i in range((end - start).days +1)]

    list_all_date_sorted = list_all_date_sorted_start + list_all_date_sorted
    list_all_sum_sp = list_all_sum_sp_start + list_all_sum_sp
    list_all_sum_sp_done = list_all_sum_sp_done_start + list_all_sum_sp_done

    total = 0
    sp_hier = list_all_sum_sp[0]
    sp_done = list_all_sum_sp[0]
    every_day_decrease = sp_hier/len(list_all_sum_sp)
    list_all_sum_sp_decreased = []
    list_all_sum_sp_done_decreased = []

    for i in range(0, len(list_all_date_sorted)):
        if i-1 > 0 and list_all_sum_sp[i-1] != list_all_sum_sp[i]:
            every_day_decrease = (sp_hier + list_all_sum_sp[i] - list_all_sum_sp[i-1]) / (len(list_all_sum_sp) - i)
            sp_hier += (list_all_sum_sp[i] - list_all_sum_sp[i-1])
        
        list_all_sum_sp_decreased.append(sp_hier)
        sp_hier -= every_day_decrease

        list_all_sum_sp_done_decreased.append(list_all_sum_sp[i] - list_all_sum_sp_done[i])
        
    if GEN_GRAPH :
        qc = QuickChart()
        qc.width = 500
        qc.height = 300
        qc.device_pixel_ratio = 2.0
        qc.config = {
            "type": "bar",
            "data": {
                "labels": list_all_date_sorted,
                "datasets": [
                    {
                        "type": "line",
                        "label": "Prévisionel",
                        "data": list_all_sum_sp_decreased,
                        "borderColor": "rgba(22, 163, 74, 1)",
                        "borderWidth": 2,
                        "fill": False,
                        "tension": 0.1,
                        "pointRadius":0 
                    },
                    {
                        "type": "line",
                        "label": "Réel",
                        "data": list_all_sum_sp_done_decreased,
                        "borderColor": "rgba(100, 149, 237, 1)",
                        "borderWidth": 2,
                        "fill": False,
                        "tension": 0.1,
                        "pointRadius":0 
                    },
                ]
            },
            "options": {
                "title": {
                    "display": True,
                    "text": "PROJET GLOBAL",
                },
            }
        }

        qc.to_file('./projet_global.png')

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
hrefSprint = HREF_SPRINT3

graph_burndown(auth,hrefSprint)
sPMoyen = graph_story_point(auth,hrefSprint)
tMoyen = graph_temps_semaine(auth,hrefSprint)
storyPointsDispo = calc_sp_backlog(auth, sPMoyen, tMoyen)
#graph_projet_global(auth)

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

exit()

