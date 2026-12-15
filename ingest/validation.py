import json
import re
from decimal import Decimal, InvalidOperation
from datetime import datetime


def normaliser_prix(valeur):
    return Decimal(str(valeur).strip().replace(",", "."))


def valider_station(station):
    raisons = []

    # R1 : identifiant
    identifiant = station.get("id")

    if not re.fullmatch(r"[0-9]+", str(identifiant)):
        raisons.append("Identifiant invalide")

    # R2 : code postal
    cp = station.get("cp")

    if not re.fullmatch(r"[0-9]{5}", str(cp)):
        raisons.append("Code postal invalide")

    # Extraction des prix imbriques
    try:
        prix = station.get("prix")

        if isinstance(prix, str):
            prix = json.loads(prix)

        if prix is None:
            prix = []

        if isinstance(prix, dict):
            prix = [prix]

        if not isinstance(prix, list):
            raise ValueError("Format des prix invalide")

    except (ValueError, TypeError):
        raisons.append("JSON des prix invalide")
        return raisons

    for carburant in prix:

        if not isinstance(carburant, dict):
            raisons.append("Format carburant invalide")
            continue

        nom = carburant.get("@nom", "Inconnu")

        # R3 : prix valide
        try:
            valeur = normaliser_prix(
                carburant.get("@valeur")
            )

            if not valeur.is_finite() or valeur <= 0:
                raisons.append(f"{nom} : prix invalide")

        except (InvalidOperation, ValueError, TypeError):
            raisons.append(f"{nom} : prix non numerique")

        # R4 : date valide
        try:
            datetime.strptime(
                carburant.get("@maj", ""),
                "%Y-%m-%d %H:%M:%S"
            )

        except (ValueError, TypeError):
            raisons.append(f"{nom} : date invalide")

    return raisons