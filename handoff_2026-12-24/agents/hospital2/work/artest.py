import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
import arabic_reshaper
from bidi.algorithm import get_display
for f in ['/home/claude/agents/ux/fonts/IBMPlexSansArabic-Regular.ttf', '/home/claude/agents/ux/fonts/IBMPlexSansArabic-SemiBold.ttf']: fm.fontManager.addfont(f)
s = 'الطابق الأرضي - غرفة الأشعة'
fig, ax = plt.subplots(figsize=(8, 3)); ax.axis('off')
ax.text(0, 0.8, 'raw DejaVu: ' + s, fontfamily='DejaVu Sans', fontsize=14)
ax.text(0, 0.6, 'shaped DejaVu: ' + get_display(arabic_reshaper.reshape(s)), fontfamily='DejaVu Sans', fontsize=14)
ax.text(0, 0.4, 'raw Plex: ' + s, fontfamily='IBM Plex Sans Arabic', fontsize=14)
ax.text(0, 0.2, 'shaped Plex: ' + get_display(arabic_reshaper.reshape(s)), fontfamily='IBM Plex Sans Arabic', fontsize=14)
ax.text(0, 0.0, 'bidi only Plex: ' + get_display(s), fontfamily='IBM Plex Sans Arabic', fontsize=14)
fig.savefig('artest.png', dpi=100)
print(matplotlib.__version__, matplotlib.rcParams.get('text.parse_math'))
