"""bed-diag.py: whether the bed's FFmpeg mix comes out short on this machine's FFmpeg under load (a temporary CI probe)."""
import concurrent.futures, os, subprocess, sys, tempfile, wave
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sound

L = lambda p: round(wave.open(p).getnframes() / float(wave.open(p).getframerate()), 3)
print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()[0])


def voice(d, rate):
    p = os.path.join(d, "voice.wav")
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(b"\x00\x00" * int(12.6 * rate))
    return p


def one(rate):
    d = tempfile.mkdtemp()
    out = os.path.join(d, "bed.wav")
    try:
        sound.mix_bed(voice(d, rate), sound.pad_file(), [(1.0 + i * 0.9, "pop") for i in range(10)], 13.1, out, -22, stems=d)
        return "ok"
    except Exception as e:
        return "short " + str(e).split(" is ")[1][:7]


for threads in ("", "1"):
    if threads:
        os.environ["BED_FFMPEG_THREADS"] = threads
    for rate in (48000, 8000):
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            res = list(pool.map(lambda _: one(rate), range(24)))
        print("threads=%-3s voice %5d Hz, 24 mixes 12 at a time:" % (threads or "auto", rate), {r: res.count(r) for r in set(res)})
