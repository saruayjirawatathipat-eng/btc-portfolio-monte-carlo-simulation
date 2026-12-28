import sys; sys.path.insert(0, '/tmp/claude-0/s/348816040280/scratchpad/vp'); from vp import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from PIL import Image
e, vu, vd = profile(ms('2026-12-28 12:36'), ms('2026-12-28 18:21')); s = stats(e, vu, vd)
im = Image.open('/tmp/claude-0/-home-user/5467534f-12fa-5cdc-abc6-a715d5abae34/images/92.jpg').crop((1350, 140, 1985, 650))
y = lambda p: 245 - (p + 25 - 48430.75) / 1.863 - 140
fig, ax = plt.subplots(1, 2, figsize=(11, 5))
ax[0].imshow(im); ax[0].set_title("Your chart's VRVP (12:36-18:20, Bitunix)")
mid = s['mid']; ax[1].barh([y(m) for m in mid], (vu + vd), height=abs(y(e[1]) - y(e[0])) * 0.9, color='#f2c14e'); ax[1].barh([y(m) for m in mid], vu, height=abs(y(e[1]) - y(e[0])) * 0.9, color='#2f8fe0')
ax[1].set_ylim(510, 0); ax[1].set_title('Mine: Bitunix 1m, 120 rows, same window'); ax[1].invert_xaxis()
for p, n in ((s['poc'], 'POC'),): ax[1].axhline(y(p), color='r', lw=0.8); ax[1].text(0, y(p), f" {n} {p:,.0f}", color='r', fontsize=8)
fig.tight_layout(); fig.savefig('check92bx.png', dpi=80)
print('POC', round(s['poc']), 'VAH', round(s['vah']), 'VAL', round(s['val']))
