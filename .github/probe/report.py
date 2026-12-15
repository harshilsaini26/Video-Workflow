"""Report each bed mix from the suite's debug log: how many samples each input decoded and each output wrote, and every
line about an end (EOF, finishing, terminating) for the beds that came out short. A temporary CI probe."""
import re, sys
text = open(sys.argv[1], encoding="utf-8", errors="replace").read() if len(sys.argv) > 1 else ""
runs = text.split("===== BED ")[1:]
print("%d bed mixes logged" % len(runs))
for k, r in enumerate(runs):
    outs = [int(n) for n in re.findall(r"Output stream #0:0 \(audio\): \d+ frames encoded \((\d+) samples\)", r)]
    short = not outs or outs[0] < int(13.1 * 48000)
    ins = re.findall(r"Input stream #(\d):0 \(audio\): .*?\((\d+) samples\)", r)
    print("bed %d: code %s, bed.wav %s samples, inputs %s%s" % (k, r.split()[0], outs, ins, "  <-- SHORT" if short else ""))
    if short:
        for line in r.splitlines():
            if re.search(r"EOF|finish|[Tt]erminat|status|error|cmd:|Duration|samples\)|time=", line):
                print("    " + line[:220])
