"""bed-diag.py: the bed's exact FFmpeg mix, run with FFmpeg's debug log, reporting when each input, filter and output
ended (a temporary probe for the short bed on CI's FFmpeg 8)."""
import os, re, subprocess, sys, tempfile, wave
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import sound

print(subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, encoding="utf-8").stdout.splitlines()[0])
d = tempfile.mkdtemp()
voice = os.path.join(d, "voice.wav")
with wave.open(voice, "wb") as w:                    # the tests' voice: silent, mono, 8 kHz, 12.6 s
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(8000); w.writeframes(b"\x00\x00" * int(12.6 * 8000))
real = subprocess.run
log = {}


def spy(cmd, **kw):                                  # run the bed's command with the debug log, keep its stderr
    if cmd and cmd[0] == "ffmpeg" and "-filter_complex" in cmd:
        cmd = ["ffmpeg", "-v", "debug"] + [a for i, a in enumerate(cmd[1:]) if a != "-v" and cmd[i] != "-v"]
        r = real(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        log["err"] = r.stderr
        return r
    return real(cmd, **kw)


sound.subprocess.run = spy
out = os.path.join(d, "bed.wav")
try:
    sound.mix_bed(voice, sound.pad_file(), [(0.5, "whoosh"), (1.2, "pop"), (4.0, "pop"), (12.4, "chime")], 13.1, out, -22, stems=d)
    print("mix_bed: ok")
except Exception as e:
    print("mix_bed:", e)
err = log.get("err", "")
keep = re.compile(r"EOF|eof|[Ff]inish|[Tt]erminat|-t |duration|Output #|stream #\d+:\d+ \(|samples|time=|status|closing|close", re.I)
lines = [l for l in err.splitlines() if keep.search(l)]
print("%d debug lines, %d kept" % (len(err.splitlines()), len(lines)))
print("\n".join(lines[-80:]))
