"""bed-diag.py: which step of the bed's FFmpeg mix comes out short on this machine's FFmpeg (a temporary CI probe)."""
import os, subprocess, sys, tempfile, wave
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sound

d = tempfile.mkdtemp()
L = lambda p: round(wave.open(p).getnframes() / float(wave.open(p).getframerate()), 3)
def ff(args, out):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args + [out], capture_output=True, text=True)
    return L(out) if r.returncode == 0 else "ERR " + r.stderr[-200:]
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
v = os.path.join(d, "voice.wav"); sound._write(v, [0] * int(12.6 * 48000))
pad = sound.pad_file(); print("pad file", L(pad))
x = os.path.join(d, "x.wav")
for k in range(3):
    print("loop    ", ff(["-stream_loop", "-1", "-i", pad, "-t", "14.1"], x))
    print("aloop   ", ff(["-i", pad, "-af", "aloop=loop=-1:size=2e9,atrim=0:14.1"], x))
    print("apad    ", ff(["-i", v, "-af", "apad=whole_dur=14.1"], x))
    print("sidechain", ff(["-stream_loop", "-1", "-i", pad, "-i", v, "-filter_complex",
                          "[0:a]atrim=0:14.1[m];[1:a]apad=whole_dur=14.1[k];[m][k]sidechaincompress[o]", "-map", "[o]", "-t", "14.1"], x))
    out = os.path.join(d, "bed.wav")
    try:
        sound.mix_bed(v, pad, [(1.0 + i * 0.9, "pop") for i in range(10)], 13.1, out, -22, stems=d)
        print("mix_bed  ok", L(out))
    except Exception as e:
        print("mix_bed ", str(e)[-90:])
