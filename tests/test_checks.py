import pandas as pd
from openpyxl import load_workbook

from vdc import checks, workbook


def victims(**changes):
    row = dict(unique_id="V1", case_number="A1", date="2024-05-01T22:00:00.000", victimization_primary="HOMICIDE",
               incident_primary="HOMICIDE", gunshot_injury_i="YES", community_area="AUSTIN", zip_code="60644",
               age="20-29", sex="M", race="BLK", latitude="41.89", longitude="-87.76")
    return {**row, **changes}


def crime(case="A1", date="2024-05-01T22:00:00.000"):
    return dict(case_number=case, date=date, description="FIRST DEGREE MURDER")


def failing(rows, check):
    table = checks.quality_checks(pd.DataFrame(rows), pd.Timestamp("2026-12-25"))
    return int(table.set_index("check").loc[check, "rows_failing"])


def test_clean_row_passes_everything():
    table = checks.quality_checks(pd.DataFrame([victims()]), pd.Timestamp("2026-12-25"))
    assert table["rows_failing"].sum() == 0


def test_the_word_unknown_counts_as_missing():
    rows = [victims(), victims(unique_id="V2", age="UNKNOWN"), victims(unique_id="V3", age=None)]
    assert failing(rows, "Age group known") == 2


def test_bad_rows_are_caught():
    assert failing([victims(), victims()], "Unique victim id") == 2
    assert failing([victims(date="2030-01-01T00:00:00.000")], "Date is valid") == 1
    assert failing([victims(latitude="0", longitude="0")], "Map point inside Chicago") == 1
    assert failing([victims(incident_primary="BATTERY")], "Outcome matches incident") == 1


def results(v, c):
    return checks.reconcile(pd.DataFrame(v), pd.DataFrame(c))["cases"]["result"].to_dict()


def test_reconcile_names_each_kind_of_disagreement():
    v = [victims(), victims(unique_id="V2", case_number="A2"), victims(unique_id="V3", case_number="A3"),
         victims(unique_id="V4", case_number="A4"), victims(unique_id="V5", case_number="A4")]
    c = [crime(), crime("A2", "2024-05-03T01:00:00.000"), crime("A4"), crime("A5")]
    assert results(v, c) == {"A1": "Agrees", "A2": "Different day", "A3": "Only in victims data",
                             "A4": "Different victim count", "A5": "Only in crimes data"}


def test_survivors_are_not_counted_as_homicides():
    v = [victims(), victims(unique_id="V2", case_number="B1", victimization_primary="BATTERY")]
    assert results(v, [crime()]) == {"A1": "Agrees"}


def test_workbook_opens_and_keeps_live_formulas(tmp_path):
    v = pd.DataFrame([victims(), victims(unique_id="V2", case_number="A2")])
    rec = checks.reconcile(v, pd.DataFrame([crime()]))
    path = tmp_path / "r.xlsx"
    workbook.write(path, checks.quality_checks(v, pd.Timestamp("2026-12-25")), rec, checks.neighborhoods(v), "test")
    wb = load_workbook(path)
    assert wb.sheetnames[0] == "Start here"
    assert wb["By year"]["D2"].value == "=C2-B2"
    assert wb["Cases to review"].max_row == 2
