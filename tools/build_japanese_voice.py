#!/usr/bin/env python3
"""Generate an offline kana bank from Open JTalk / NIT ATR503 M001 (CC BY 3.0)."""
import base64, json, math, pathlib, subprocess, sys, tempfile, wave
import numpy as np

RATE = 24000
BASIC = "あいうえおかきくけこがぎぐげごさしすせそざじずぜぞたちつてとだぢづでどなにぬねのはひふへほばびぶべぼぱぴぷぺぽまみむめもらりるれろやゆよわをゐゑんゔぁぃぅぇぉゃゅょゎ"
COMBOS = [a+b for a in "きぎしじちぢにひびぴみり" for b in "ゃゅょ"] + ["いぇ","うぃ","うぇ","うぉ","くぁ","くぃ","くぇ","くぉ","ぐぁ","しぇ","じぇ","ちぇ","つぁ","つぃ","つぇ","つぉ","てぃ","でぃ","とぅ","どぅ","ふぁ","ふぃ","ふぇ","ふぉ","ふゅ","ゔぁ","ゔぃ","ゔぇ","ゔぉ"]
def pcm(x):
    return base64.b64encode(np.asarray(np.clip(x,-1,1)*32767,dtype="<i2").tobytes()).decode("ascii")
def sample(path):
    with wave.open(str(path),"rb") as w:
        if w.getsampwidth()!=2 or w.getnchannels()!=1 or w.getframerate()!=RATE:
            raise ValueError("unexpected WAV format")
        y=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float64)/32768
    if not len(y) or np.max(np.abs(y))<.005:
        return None
    # Trim silence conservatively, retain consonant onset.
    peak=np.max(np.abs(y))
    block=120
    rms=np.array([np.sqrt(np.mean(y[i:i+block]**2)) for i in range(0,len(y),block)])
    hits=np.flatnonzero(rms>max(.0015,peak*.018))
    if not len(hits): return None
    y=y[max(0,int(hits[0])*block-120):min(len(y),(int(hits[-1])+1)*block+120)]
    # Identify a stable voiced section using normalized autocorrelation, preferring later frames.
    best=None
    frame=int(RATE*.034)
    for start in range(int(len(y)*.18),max(int(len(y)*.18)+1,len(y)-frame),int(RATE*.008)):
        x=y[start:start+frame]
        if len(x)<frame: continue
        x=x-x.mean()
        energy=np.sqrt(np.mean(x*x))
        if energy<peak*.06: continue
        scores=[]
        for lag in range(int(RATE/440),int(RATE/65)+1):
            a=x[:-lag];b=x[lag:]
            den=np.sqrt(np.dot(a,a)*np.dot(b,b))
            scores.append(float(np.dot(a,b)/max(den,1e-12)))
        # Prefer first strong local maximum to avoid octave errors.
        mx=max(scores)
        if mx<.57:continue
        candidates=[i for i in range(1,len(scores)-1) if scores[i]>=scores[i-1] and scores[i]>=scores[i+1] and scores[i]>=max(.57,mx*.91)]
        if not candidates:continue
        ix=candidates[0];lag=ix+int(RATE/440)
        score=scores[ix]+.12*start/max(1,len(y))+.1*min(1,energy/(peak*.35))
        if best is None or score>best[0]:best=(score,start,lag)
    if best is None:return None
    _,start,lag=best
    # Select a cycle beginning near zero crossing, average adjacent periods.
    center=min(len(y)-3*lag-1,max(lag,start+lag))
    if center<0:return None
    points=np.arange(center,min(center+lag,len(y)-2*lag))
    if not len(points):return None
    at=int(points[np.argmin(np.abs(y[points]))])
    if at+2*lag>len(y):return None
    cycle=(y[at:at+lag]+y[at+lag:at+2*lag])*.5
    cycle-=cycle.mean()
    if np.max(np.abs(cycle))<.005:return None
    # Remove the discontinuity at the loop boundary.
    cycle-=np.linspace(0,cycle[-1]-cycle[0],lag)
    gain=min(8,.75/max(peak,np.max(np.abs(cycle))))
    onset=y[:at+lag]*gain
    return {"onset":pcm(onset),"cycle":pcm(cycle*gain),"hz":RATE/lag}
def main():
    dest=pathlib.Path(sys.argv[1]);dictionary=sys.argv[2];voice=sys.argv[3]
    entries={}
    with tempfile.TemporaryDirectory() as work:
        root=pathlib.Path(work)
        for kana in dict.fromkeys(list(BASIC)+COMBOS):
            # Small kana and obsolete standalone spellings are not reliably
            # pronounceable in the dictionary. Use their modern spoken forms.
            aliases = {"ぁ":"あ","ぃ":"い","ぅ":"う","ぇ":"え","ぉ":"お","ゃ":"や","ゅ":"ゆ","ょ":"よ","ゎ":"わ","ゐ":"い","ゑ":"え","を":"お"}
            spoken = aliases.get(kana,kana)
            if spoken != kana and spoken in entries:
                entries[kana]=entries[spoken]
                continue
            text="".join(chr(ord(c)+96) for c in spoken)
            (root/"in.txt").write_text(text+"\n",encoding="utf-8")
            variants=[]
            for shift in (0,9,17):
                output=root/"out.wav"
                output.unlink(missing_ok=True)
                result=subprocess.run(["open_jtalk","-x",dictionary,"-m",voice,"-s",str(RATE),"-p",str(RATE//200),"-r","0.85","-fm",str(shift),"-ow",str(output),str(root/"in.txt")],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding="utf-8",errors="replace",timeout=30)
                if result.returncode or not output.exists():
                    print(f"Voice generation failed: {kana!r} ({text!r}), shift={shift}, exit={result.returncode}: {result.stderr.strip()}",flush=True)
                    # Dictionary/voice initialization errors are not syllable
                    # errors; do not hide a broken installation.
                    if "cannot be loaded" in result.stderr.lower() or "invalid option" in result.stderr.lower():
                        raise RuntimeError(result.stderr.strip())
                    continue
                try:
                    v=sample(output)
                except (ValueError,wave.Error,EOFError) as exc:
                    print(f"Invalid voice sample {kana!r}, shift={shift}: {exc}",flush=True)
                    continue
                if v:variants.append(v)
            if variants:
                entries[kana]=variants
            elif kana in "あいうえお":
                raise RuntimeError(f"Required vowel {kana!r} could not be generated; see Open JTalk diagnostics above.")
            else:
                print(f"No stable sample for {kana!r}; use the app's existing synthetic pronunciation fallback.",flush=True)
    # Ensure the major vowels and common consonants are covered; do not silently ship an empty bank.
    required="あいうえお"
    missing=[x for x in required if x not in entries]
    if missing or len(entries)<60:raise RuntimeError("Japanese voice bank incomplete: "+str(missing))
    dest.mkdir(parents=True,exist_ok=True)
    (dest/"Japanese-Voice.json").write_text(json.dumps({"rate":RATE,"entries":entries},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    (dest/"Japanese-Voice-LICENSE.txt").write_text("Japanese syllable samples synthesized and processed using Open JTalk HTS Voice NIT ATR503 M001 v1.05, released by HTS Working Group. Copyright (c) 2003-2012 Nagoya Institute of Technology; 2003-2008 Tokyo Institute of Technology. CC BY 3.0. https://open-jtalk.sourceforge.net/readme_hts_voice_nitech_jp_atr503_m001.php https://creativecommons.org/licenses/by/3.0/ . The samples have been trimmed, analyzed and pitch-adapted for DONIX STUDIO. No endorsement implied.\n",encoding="utf-8")
    print("Japanese voice syllables:",len(entries))
if __name__=="__main__":main()
