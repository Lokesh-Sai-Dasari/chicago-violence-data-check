# chicago-violence-data-check

Community organizations in Chicago plan their work with the city's public data on shootings and homicides. The city publishes homicides twice: once in a dataset about victims, and once in the police department's crimes dataset. This project checks how complete the victims data is, compares the two sources case by case, and writes an Excel workbook that a program manager can read without knowing any code.

Built with AI pair-programming (Claude Code); I reviewed and ran it.

## What it found (2001 to 15 December 2026)

- The two sources agree closely in total: 14,335 homicide victims in one and 14,500 in the other.
- 2,258 of the 13,698 cases found in both carry a **different day**, and in every one of them the crimes data has the later day. That pattern fits one source recording the day of the violence and the other recording the day the person died. This is my reading of the pattern, not something the data states.
- Because of that gap, 185 cases fall in a **different calendar year** depending on the source, so two correct reports can show different yearly totals.
- 167 cases appear only in the crimes data. For 97 of them the reason is visible: they are reckless homicides, manslaughter or second-degree murder. The other 70 are first-degree murders that need a person to look into them.
- Few victim records have gaps: age group is unknown for 1.4% of rows, sex for 1.3% and race for 2.0%.

## Run it

```bash
pip install -r requirements.txt
pytest -q               # 6 tests, no network
python run.py --smoke   # 2,000 rows from each dataset
python run.py           # everything since 2001, about half a minute
```

The result is `out/review.xlsx`, with a start page, the quality checks, homicides per year from each source (with live formulas and a chart), the list of cases to review, a neighborhood table and a data dictionary. `out/metrics.json` holds the same numbers for a script to read.

## How it works

`vdc/fetch.py` downloads both datasets page by page. `vdc/checks.py` holds nine checks, each with a one-sentence meaning, and matches homicides between the sources on the police case number. `vdc/workbook.py` writes the workbook with openpyxl. The checks treat the word "UNKNOWN" as missing, because a simple count of empty cells reports no gaps in the age, sex and race columns at all.

## Data and care

Source: City of Chicago data portal, datasets `gumc-mgzr` (Victims of Homicides and Non-Fatal Shootings) and `ijzp-q8t2` (Crimes, 2001 to Present). Every row is a person. The data is already public and grouped (age bands, block-level addresses), nothing downloaded is committed here, and the project makes no attempt to identify anyone or to predict anything about a person. The smoke run takes the first rows of each dataset, so its comparison between sources means nothing.
