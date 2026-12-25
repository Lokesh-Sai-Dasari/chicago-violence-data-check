"""Write the findings to an Excel workbook that a non-technical reader can use."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEAD = PatternFill("solid", fgColor="1F3A5F")
DICTIONARY = [
    ("unique_id", "One id per victim. Count this column to count people."),
    ("case_number", "Police case number. One case can have several victims. Use it to match the two datasets."),
    ("date", "In the victims data, when the violence happened. The crimes data can hold a different day."),
    ("victimization_primary", "What happened to this person. HOMICIDE means the person died."),
    ("incident_primary", "What the whole incident is recorded as, which can differ from what happened to one victim."),
    ("gunshot_injury_i", "YES if this victim was shot. Homicides by other means are NO."),
    ("community_area", "One of Chicago's 77 neighborhoods."),
    ("age / sex / race", "Published as groups, not exact values. UNKNOWN means the city did not have it."),
]


def _table(ws, frame: pd.DataFrame, top: int, widths: list[int]) -> None:
    for col, name in enumerate(frame.columns, 1):
        cell = ws.cell(top, col, str(name))
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), HEAD
        ws.column_dimensions[get_column_letter(col)].width = widths[min(col, len(widths)) - 1]
    for r, row in enumerate(frame.itertuples(index=False), top + 1):
        for col, value in enumerate(row, 1):
            ws.cell(r, col, None if pd.isna(value) else value.item() if hasattr(value, "item") else value)
            ws.cell(r, col).alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = ws.cell(top + 1, 2)


def write(path: Path, checks: pd.DataFrame, rec: dict, areas: pd.DataFrame, period: str) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Start here"
    ws.column_dimensions["A"].width = 100
    for line in ["Chicago violence data: can the two public sources be trusted to agree?", f"Period: {period}", "",
                 "Quality checks: how many rows of the victims data are missing something, or look wrong.",
                 "By year: homicides counted from each source. The difference column is a live formula.",
                 "Cases to review: every homicide case on which the two sources disagree, and how.",
                 "Neighborhoods: people killed or shot per neighborhood and year.",
                 "Data dictionary: what each column means, and which one to count.", "",
                 "Every row in this data is a person. The current year is still being filled in, so do not "
                 "compare it with full years."]:
        ws.append([line])
    ws["A1"].font = Font(bold=True, size=14)
    for row in ws.iter_rows():
        row[0].alignment = Alignment(wrap_text=True)

    ws = wb.create_sheet("Quality checks")
    table = checks.assign(share_failing=None)
    _table(ws, table, 1, [28, 62, 14, 14, 14])
    for r in range(2, len(table) + 2):
        ws.cell(r, 5, f"=D{r}/C{r}").number_format = "0.00%"

    ws = wb.create_sheet("By year")
    years = rec["years"].rename_axis("year").reset_index().assign(year=lambda d: d["year"].astype(int), difference=None)
    _table(ws, years, 1, [10, 16, 16, 14])
    last = len(years) + 1
    for r in range(2, last + 1):
        ws.cell(r, 4, f"=C{r}-B{r}")
    ws.append(["Total", f"=SUM(B2:B{last})", f"=SUM(C2:C{last})", f"=SUM(D2:D{last})"])
    chart = LineChart()
    chart.title, chart.height, chart.width = "Homicides per year, by source", 9, 20
    chart.add_data(Reference(ws, min_col=2, max_col=3, min_row=1, max_row=last), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=last))
    ws.add_chart(chart, "F2")

    ws = wb.create_sheet("Cases to review")
    cases = rec["cases"]
    _table(ws, cases[cases["result"] != "Agrees"].reset_index(), 1, [14, 12, 12, 13, 13, 26, 11, 24])
    ws.auto_filter.ref = ws.dimensions
    ws = wb.create_sheet("Neighborhoods")
    _table(ws, areas.reset_index(), 1, [26, 8])
    ws = wb.create_sheet("Data dictionary")
    _table(ws, pd.DataFrame(DICTIONARY, columns=["column", "meaning"]), 1, [26, 95])
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
