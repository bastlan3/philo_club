#!/bin/sh
set -e
python3 gen.py $1 >/dev/null
node bake.js $1
python3 -c "
from PIL import Image; im=Image.open('$1-base.png').convert('RGB'); im.save('$1-base.webp','WEBP',quality=80,method=6)
import os; print('$1-base.webp', im.size, os.path.getsize('$1-base.webp')//1024,'KB')"
[ -f $1-mid.png ] && python3 -c "
from PIL import Image; im=Image.open('$1-mid.png').convert('RGBA'); bb=im.getbbox(); print('mid bbox', bb)
im.save('$1-mid.webp','WEBP',quality=82,method=6)
import os; print('$1-mid.webp', os.path.getsize('$1-mid.webp')//1024,'KB')" || true
