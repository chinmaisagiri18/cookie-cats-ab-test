"""Write a SYNTHETIC 3,000-player file in the Cookie Cats layout, for tests and CI. Invented numbers."""
from pathlib import Path

import numpy as np
import pandas as pd

rng = np.random.default_rng(3)
N = 3000
version = np.where(rng.random(N) < 0.5, "gate_30", "gate_40")
rounds = rng.negative_binomial(0.6, 0.012, N)
rounds[5] = 40_000  # one implausible record, like the real data
r1 = rng.random(N) < np.where(version == "gate_30", 0.45, 0.44)
r7 = rng.random(N) < np.where(version == "gate_30", 0.20, 0.17)
pd.DataFrame({"userid": np.arange(100, 100 + N) * 7, "version": version, "sum_gamerounds": rounds,
              "retention_1": r1, "retention_7": r7}).to_csv(Path(__file__).with_name("sample_players.csv"),
                                                            index=False)
