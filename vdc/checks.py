"""Quality checks on the victims data, and a case-by-case comparison with the police crimes data."""
import pandas as pd

UNKNOWN = {"UNKNOWN", "UNK", "NONE", ""}
AGES = {"0-19", "20-29", "30-39", "40-49", "50-59", "60-69", "70-79", "80+"}


def blank(column: pd.Series) -> pd.Series:
    """True where a value is missing, or is a word that means missing."""
    return column.isna() | column.astype(str).str.strip().str.upper().isin(UNKNOWN)


def quality_checks(v: pd.DataFrame, today: pd.Timestamp) -> pd.DataFrame:
    date = pd.to_datetime(v["date"], errors="coerce")
    lat, lon = pd.to_numeric(v["latitude"]), pd.to_numeric(v["longitude"])
    fatal_row = v["victimization_primary"].eq("HOMICIDE")
    checks = [
        ("Unique victim id", "Each victim has one row", v["unique_id"].duplicated(keep=False)),
        ("Date is valid", "The date can be read and is not in the future", date.isna() | (date > today)),
        ("Age group known", "Age group is filled in and is one of the published groups",
         blank(v["age"]) | ~v["age"].isin(AGES)),
        ("Sex known", "Sex is filled in", blank(v["sex"])),
        ("Race known", "Race is filled in", blank(v["race"])),
        ("Community area known", "The neighborhood is filled in", blank(v["community_area"])),
        ("ZIP code known", "ZIP code is filled in", blank(v["zip_code"])),
        ("Map point inside Chicago", "Latitude and longitude fall inside the city's bounding box",
         ~(lat.between(41.60, 42.05) & lon.between(-87.95, -87.50))),
        ("Outcome matches incident", "A victim who died belongs to an incident recorded as a homicide",
         fatal_row & v["incident_primary"].ne("HOMICIDE")),
    ]
    return pd.DataFrame([{"check": name, "what_it_means": meaning, "rows_checked": len(v),
                          "rows_failing": int(bad.sum())} for name, meaning, bad in checks])


def reconcile(v: pd.DataFrame, c: pd.DataFrame) -> dict:
    """Match homicides on the police case number, which both datasets carry."""
    h = v[v["victimization_primary"] == "HOMICIDE"].assign(day=lambda d: d["date"].str[:10])
    c = c.assign(day=c["date"].str[:10])
    per_case = pd.DataFrame({
        "victims_rows": h.groupby("case_number").size(), "crimes_rows": c.groupby("case_number").size(),
        "victims_day": h.groupby("case_number")["day"].min(), "crimes_day": c.groupby("case_number")["day"].min(),
        "crimes_type": c.groupby("case_number")["description"].first(),
    })
    per_case[["victims_rows", "crimes_rows"]] = per_case[["victims_rows", "crimes_rows"]].fillna(0).astype(int)
    both = (per_case["victims_rows"] > 0) & (per_case["crimes_rows"] > 0)
    gap = (pd.to_datetime(per_case["crimes_day"]) - pd.to_datetime(per_case["victims_day"])).dt.days.where(both)
    per_case["days_apart"] = gap
    per_case["result"] = "Agrees"
    per_case.loc[both & (gap != 0), "result"] = "Different day"
    per_case.loc[both & (per_case["victims_rows"] != per_case["crimes_rows"]), "result"] = "Different victim count"
    per_case.loc[per_case["victims_rows"] == 0, "result"] = "Only in crimes data"
    per_case.loc[per_case["crimes_rows"] == 0, "result"] = "Only in victims data"

    years = pd.DataFrame({"victims_data": h.groupby(h["day"].str[:4]).size(),
                          "crimes_data": c.groupby(c["day"].str[:4]).size()}).fillna(0).astype(int)
    moved = both & (per_case["victims_day"].str[:4] != per_case["crimes_day"].str[:4])
    return {"cases": per_case, "years": years, "cases_moved_year": int(moved.sum()), "both": int(both.sum())}


def neighborhoods(v: pd.DataFrame) -> pd.DataFrame:
    """Victims per neighborhood and year, the kind of table program staff ask for."""
    year = v["date"].str[:4]
    known = ~blank(v["community_area"])
    return pd.crosstab(v.loc[known, "community_area"].str.title(), year[known])
