# contact sheet frames 105-118 (the reveal window)
# RUN_ID=496429eb-7995-424f-9475-b219eed3c7c5
import subprocess
names = [f'/tmp/hd-{i:03d}.png' for i in range(105, 119)]
inputs = []
for nm in names:
    inputs += ['-i', nm]
fc = ''.join(f'[{i}:v]' for i in range(len(names))) + f'concat=n={len(names)}:v=1:a=0,scale=360:-1,tile=7x2'
r = subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inputs + ['-filter_complex', fc, '-frames:v', '1', '/tmp/h-sheet3.png'], capture_output=True, text=True)
print(r.returncode)
