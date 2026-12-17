#!/usr/bin/env python3
"""Record gameplay for the featured games that have no clip on the site yet.

  tools/record-missing.py            all missing games, one after the other
  tools/record-missing.py kitsu ...  only these

Each game opens in the desktop engine and your inputs are recorded from the first
frame. Play for a minute or so, close the window, and the next one is offered.
Press F1 where the 30-second clip should start (the last F1 counts); without it the
start is chosen later. Recordings go to ~/Videos/pixl8-clips/<id>.p8.script; games that
already have one are skipped, so you can stop and go on another day.
"""
import glob, importlib.util, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ENGINE = os.environ.get("PICO8_ENGINE", os.path.expanduser(
    "~/retro/retrogo-sd/game-and-watch-retro-go-sd/external/pico8-engine/build/pico8_sdl"))
OUT = os.path.expanduser("~/Videos/pixl8-clips")
spec = importlib.util.spec_from_file_location("gen", os.path.join(HERE, "gen-games-data.py"))
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)

def missing():
    have = {gen.ALIAS.get(f[:-4], f[:-4]) for f in os.listdir(os.path.join(gen.SITE, "games")) if f.endswith(".mp4")}
    return [os.path.basename(p)[:-4] for p in glob.glob(gen.FEATURED + "/*.nfo") if os.path.basename(p)[:-4] not in have]

def stage():
    """A copy of the carts as the engine wants them: the Android assets keep the
    sub-carts in multicarts/, the engine looks in .multicarts/ next to the cart (and
    writes there what it downloads, so never run it on the assets themselves)."""
    d = f"{OUT}/carts"; shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(gen.FEATURED, d); os.rename(f"{d}/multicarts", f"{d}/.multicarts")

def cart(i):
    c = glob.glob(f"{gen.FEATURED}/{i}.p8*") + [p for p in glob.glob(f"{gen.FEATURED}/{i}-*.p8*")
        if re.fullmatch(re.escape(i) + r"-\d+\.p8(\.png)?", os.path.basename(p))]
    return f"{OUT}/carts/{os.path.basename(c[0])}"

def main():
    os.makedirs(OUT, exist_ok=True); stage()
    ids = sys.argv[1:] or [i for i in missing() if not os.path.exists(f"{OUT}/{i}.p8.script")]
    ids.sort(key=lambda i: gen.nfo_meta(i)["title"].lower())
    if not ids: print("Nothing left to record."); return
    print(f"{len(ids)} to record. Arrows + Z/X (player 1). F1 = the clip starts here. Close the window when done.\n")
    n = 0
    while n < len(ids):
        i = ids[n]; m = gen.nfo_meta(i)
        a = input(f"[{n+1}/{len(ids)}] {m['title']} by {m['author']}  -  Enter = play, s = skip, q = quit: ").strip().lower()
        if a == "q": break
        if a == "s": n += 1; continue
        rec, tmp = f"{OUT}/{i}.p8.script", f"{OUT}/{i}.part"
        # no saved data from an earlier try: the clip is rendered from a clean state too
        shutil.rmtree(f"{OUT}/cdata", ignore_errors=True)
        subprocess.run([ENGINE, "-scale", "6", "-record", tmp, cart(i)], cwd=OUT,
                       stdout=subprocess.DEVNULL, stderr=open(f"{OUT}/last-run.log", "w"))
        t = open(tmp, encoding="utf-8").read() if os.path.exists(tmp) else ""
        ev = re.findall(r"^\d+ [+-]", t, re.M); marks = len(re.findall(r"^\d+ screenshot", t, re.M))
        print(f"    {len(ev)} inputs recorded, " + ("clip start marked" if marks else "no F1 mark"))
        a = input("    Enter = keep, r = play it again, d = discard: ").strip().lower() if ev else "r"
        if not ev: print("    nothing recorded, starting it again")
        if a == "r": continue
        if a == "d": os.remove(tmp)
        else: os.replace(tmp, rec)
        n += 1
    print(f"\nRecordings: {OUT}")

if __name__ == "__main__":
    main()
