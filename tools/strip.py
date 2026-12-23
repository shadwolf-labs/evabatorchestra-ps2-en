"""Join screenshots of a folder side by side (2 rows max) for a quick look: strip.py DIR OUT.png [W]"""
import glob, sys
from PIL import Image
fs = sorted(glob.glob(sys.argv[1] + '/*.png'))
W = int(sys.argv[3]) if len(sys.argv) > 3 else 400
H = W * 3 // 4
cols = min(len(fs), 5)
rows = (len(fs) + cols - 1) // cols
sh = Image.new('RGB', (W * cols, H * rows))
for i, f in enumerate(fs):
    sh.paste(Image.open(f).convert('RGB').resize((W, H)), ((i % cols) * W, (i // cols) * H))
sh.save(sys.argv[2])
