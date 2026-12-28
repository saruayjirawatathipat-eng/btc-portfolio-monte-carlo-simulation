"""Combine the Binance 1m zip files into one numpy file (data/btc_1m.npz)."""
import glob, zipfile, io, numpy as np, pandas as pd, os
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
frames = []
for f in sorted(glob.glob(f"{root}/data/raw/*.zip")):
    with zipfile.ZipFile(f) as z:
        raw = z.read(z.namelist()[0])
    df = pd.read_csv(io.BytesIO(raw), header=None, usecols=range(6))
    if not str(df.iloc[0, 0]).isdigit():   # newer files have a header row
        df = df.iloc[1:]
    frames.append(df.astype(float))
df = pd.concat(frames, ignore_index=True)
df.columns = ["t", "o", "h", "l", "c", "v"]
df = df.drop_duplicates("t").sort_values("t").reset_index(drop=True)
t = df.t.values.astype(np.int64)
gaps = np.diff(t) != 60000
print("rows", len(df), "from", pd.to_datetime(t[0], unit="ms"), "to", pd.to_datetime(t[-1], unit="ms"), "gaps", gaps.sum())
np.savez(f"{root}/data/btc_1m.npz", t=t, o=df.o.values, h=df.h.values, l=df.l.values, c=df.c.values, v=df.v.values)
