"""Download the two public datasets from the City of Chicago data portal (no key needed)."""
from pathlib import Path

import pandas as pd
import requests

BASE = "https://data.cityofchicago.org/resource"
VICTIMS = "gumc-mgzr"  # Violence Reduction - Victims of Homicides and Non-Fatal Shootings
CRIMES = "ijzp-q8t2"   # Crimes - 2001 to Present
VICTIM_COLUMNS = ("unique_id case_number date victimization_primary incident_primary gunshot_injury_i "
                  "community_area district ward zip_code age sex race location_description updated "
                  "latitude longitude").split()
CRIME_COLUMNS = "id case_number date description community_area district arrest updated_on".split()
PAGE = 50_000


def download(dataset: str, columns: list[str], where: str, limit: int | None = None) -> pd.DataFrame:
    rows, offset = [], 0
    while True:
        size = min(PAGE, limit - offset) if limit else PAGE
        reply = requests.get(f"{BASE}/{dataset}.json", timeout=120, params={
            "$select": ",".join(columns), "$where": where, "$order": ":id", "$limit": size, "$offset": offset})
        reply.raise_for_status()
        batch = reply.json()
        rows += batch
        offset += len(batch)
        if len(batch) < size or (limit and offset >= limit):
            # reindex: the API leaves a column out of a record when it is empty
            return pd.DataFrame(rows).reindex(columns=columns)


def load(folder: Path, start: str, limit: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    folder.mkdir(parents=True, exist_ok=True)
    jobs = [("victims", VICTIMS, VICTIM_COLUMNS, f"date >= '{start}'"),
            ("crimes", CRIMES, CRIME_COLUMNS, f"primary_type = 'HOMICIDE' AND date >= '{start}'")]
    frames = []
    for name, dataset, columns, where in jobs:
        path = folder / f"{name}_{start}{'_smoke' if limit else ''}.csv"
        if not path.exists():
            download(dataset, columns, where, limit).to_csv(path, index=False)
        frames.append(pd.read_csv(path, dtype=str))
    return frames[0], frames[1]
