# contact sheets around detected motion windows: 93-130 and 131-160
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import subprocess

def sheet(rng, out):
    names = [f'/tmp/hd-{i:03d}.png' for i in rng]
    inputs = []
    for nm in names:
        inputs += ['-i', nm]
    fc = ''.join(f'[{i}:v]' for i in range(len(names))) + f'concat=n={len(names)}:v=1:a=0,scale=360:-1,tile=6x{ (len(names)+5)//6 }'
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', fc, '-frames:v', '1', out], capture_output=True, text=True)
    print(out, r.returncode, r.stderr[-200:] if r.returncode else '')

sheet(range(93, 131), '/tmp/h-sheet1.png')
sheet(range(131, 161), '/tmp/h-sheet2.png')
