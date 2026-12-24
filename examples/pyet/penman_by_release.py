"""The Penman formula of pyet, release by release: python penman_by_release.py path/to/etmgeg_260.txt

Works out a year's evaporation at De Bilt in 2018 with each release from PyPI and its default settings.
The weather file comes with pyet, in docs/examples/data/example_3. The inputs are those of its example 3.
"""

import subprocess
import sys
import tempfile

RELEASES = ["1.0", "1.0.1", "1.1.0", "1.2.1", "1.2.2", "1.3.1", "1.4.0", "1.5.0"]
SUM = """
import sys, warnings
warnings.filterwarnings("ignore")
import pandas as pd, pyet
day = pd.read_csv(sys.argv[1], skiprows=46, skipinitialspace=True, index_col="YYYYMMDD", parse_dates=True).loc["2018"]
total = pyet.penman(day.TG / 10, day.FG / 10, rs=day.Q / 100, elevation=4, lat=0.91,
                    tmax=day.TX / 10, tmin=day.TN / 10, rh=day.UG).sum()
print(f"{total:.0f} mm")
"""

for release in RELEASES:
    with tempfile.TemporaryDirectory() as place:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-deps", "--target", place, f"pyet=={release}"],
                       check=True)
        done = subprocess.run([sys.executable, "-c", SUM, sys.argv[1]], env={"PYTHONPATH": place},
                              check=True, stdout=subprocess.PIPE, text=True)
    print(release, done.stdout.strip(), flush=True)
