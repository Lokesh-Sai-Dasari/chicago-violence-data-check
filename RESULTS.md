# Results

Command: `python run.py`, run on 2026-12-25 on a Windows 11 laptop (Intel i7-11800H, Python 3.12.4). It took 30.0 s including the download. Tests: `pytest -q`, 6 passed.

Period compared: 2001-01-01 to 2026-12-15, the last day that both sources cover.

| Measure | Value |
|---|---|
| Rows in the victims data (killed or shot) | 56,796 |
| Homicide victims, victims data | 14,335 |
| Homicide victims, crimes data | 14,500 |
| Cases found in both | 13,698 |
| Cases that agree on the day and the number of victims | 11,440 |
| Cases with a different day | 2,258 (1,191 by one day, 333 by more than 30 days) |
| ... of which the crimes data has the later day | 2,258 |
| Cases that fall in a different calendar year | 185 |
| Cases only in the crimes data | 167 (90 reckless homicide, 70 first-degree murder, 6 involuntary manslaughter, 1 second-degree murder) |
| Cases only in the victims data | 2 |

| Quality check | Rows failing of 56,796 |
|---|---|
| Unique victim id, valid date, outcome matches incident | 0 |
| Age group known | 811 |
| Sex known | 762 |
| Race known | 1,131 |
| Community area known, ZIP code known, map point inside Chicago | 1 each |

The city updates both datasets, so a later run will give slightly different numbers.
