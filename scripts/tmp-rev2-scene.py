# scene detect helper v3 — escaping via concat in python arg
import subprocess, glob, os
for f in glob.glob('/tmp/sel-*.png'):
    os.remove(f)
vf = "select=" + chr(39) + "gt(scene,0.05)" + chr(39)  # not needed; use comma escape via arg list
vf = 'select=gt(scene\\,0.05)'
r = subprocess.run(['ffmpeg','-v','info','-i','docs/reconstruction/auth/transition-both-directions.webm','-vf',vf,'-vsync','vfr','/tmp/sel-%03d.png','-y'], capture_output=True, text=True)
print('returncode', r.returncode)
print('selected:', len(glob.glob('/tmp/sel-*.png')))
print(r.stderr[-300:])
