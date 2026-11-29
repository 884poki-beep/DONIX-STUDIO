#!/usr/bin/env python3
"""Create compact mono SF2s from the pinned VSCO 2 CE CC0 recordings.
One take per sampled pitch, natural vibrato sustain, looped with crossfade.
"""
import array, math, pathlib, re, struct, subprocess, sys, tempfile, time
import urllib.error
import urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
GIT_BLOB_LOCK = Lock()

REV = "440300901dfe9275fd84e0b7763af1f8443ae62e"
REPO = "sgossner/VSCO-2-CE"
RATE = 32000
ASSETS = pathlib.Path(sys.argv[1])
ASSETS.mkdir(parents=True, exist_ok=True)

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent":"DONIX-Studio-build"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read()
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt == 3:
                raise
            time.sleep(2 ** (attempt + 1))

def git_run(*args):
    return subprocess.check_output(["git", "-C", str(SOURCE), *args])

# The public REST tree endpoint is rate-limited on shared Actions runners.
# Fetch only tree metadata via Git instead. The pinned revision is unchanged.
SOURCE_TEMP = tempfile.TemporaryDirectory(prefix="donix-vsco-")
SOURCE = pathlib.Path(SOURCE_TEMP.name)
git_run("init", "-q")
git_run("remote", "add", "origin", "https://github.com/"+REPO+".git")
git_run("config", "remote.origin.promisor", "true")
git_run("config", "remote.origin.partialclonefilter", "blob:none")
git_run("fetch", "--quiet", "--depth=1", "--filter=blob:none", "--no-tags", "origin", REV)
if git_run("rev-parse", "FETCH_HEAD").decode().strip() != REV:
    raise RuntimeError("Unexpected VSCO revision")

def chunk(tag, data):
    return tag.encode("ascii") + struct.pack("<I",len(data)) + data + b"\0"*(len(data)%2)
def listing(tag, *chunks):
    return chunk("LIST",tag.encode("ascii")+b"".join(chunks))
def name(s):
    return s.encode("ascii","replace")[:19].ljust(20,b"\0")
def gen(op, value):
    return struct.pack("<HH",op,value&65535)
def hdr(n,program,bank,bag):
    return name(n)+struct.pack("<HHHIII",program,bank,bag,0,0,0)
def shdr(n,start,end,ls,le,root):
    return name(n)+struct.pack("<IIIIIBbHH",start,end,ls,le,RATE,root,0,0,1)
def write_sf2(path,title,program,samples):
    pcm=array.array("h"); sh=[]; ig=[]; ib=[]
    for i,(root,data,ls,le) in enumerate(samples):
        start=len(pcm); end=start+len(data)
        pcm.extend(data); pcm.extend([0]*46)
        lo=0 if i==0 else (samples[i-1][0]+root)//2+1
        hi=127 if i==len(samples)-1 else (root+samples[i+1][0])//2
        sh.append(shdr("Note "+str(root),start,end,start+ls,start+le,root))
        ib.append(struct.pack("<HH",len(ig),0))
        ig.extend([gen(43,lo|(hi<<8)),gen(34,-8000),gen(36,-400),gen(37,0),gen(38,-1600),gen(54,1 if le>ls else 0),gen(53,i)])
    ib.append(struct.pack("<HH",len(ig),0)); ig.append(gen(0,0))
    sh.append(shdr("EOS",len(pcm),len(pcm),len(pcm),len(pcm),0))
    info=listing("INFO",chunk("ifil",struct.pack("<HH",2,1)),chunk("isng",b"EMU8000\0"),chunk("INAM",title.encode("ascii")+b"\0"),chunk("ICOP",b"Versilian Studios VSCO 2 CE - CC0 1.0\0"))
    if sys.byteorder!="little": pcm.byteswap()
    sdta=listing("sdta",chunk("smpl",pcm.tobytes()))
    pdta=listing("pdta",chunk("phdr",hdr(title,program,0,0)+hdr("EOP",0,0,1)),chunk("pbag",struct.pack("<HHHH",0,0,1,0)),chunk("pmod",b"\0"*10),chunk("pgen",gen(41,0)+gen(0,0)),chunk("inst",name(title)+struct.pack("<H",0)+name("EOI")+struct.pack("<H",len(samples))),chunk("ibag",b"".join(ib)),chunk("imod",b"\0"*10),chunk("igen",b"".join(ig)),chunk("shdr",b"".join(sh)))
    path.write_bytes(chunk("RIFF",b"sfbk"+info+sdta+pdta))

def note_number(path):
    m=re.search(r"(?:^|_)([A-Ga-g])([#b♯♭]?)(-?\d)(?=_|\.|$)",pathlib.PurePosixPath(path).name)
    if not m:return None
    pc={"C":0,"D":2,"E":4,"F":5,"G":7,"A":9,"B":11}[m[1].upper()]
    pc+=1 if m[2] in ("#","♯") else -1 if m[2] in ("b","♭") else 0
    # VSCO 2 CE raw filenames use C3 for MIDI 60.
    return (int(m[3])+2)*12+pc

def priority(path):
    f=path.lower()
    return (0 if re.search(r"_(?:v2|mf)(?:_|\.|$)",f) else 1 if re.search(r"_(?:v3|f)(?:_|\.|$)",f) else 2,0 if re.search(r"_(?:rr1|1)(?:_|\.|$)",f) else 1,f)

def pitch_check(data,root):
    # Check for an octave discrepancy without changing pitch classes.
    # Correlate downsampled sustained audio against candidate periods.
    x=list(data[int(RATE*.35):int(RATE*.85):4])
    if len(x)<1000:return root
    mean=sum(x)/len(x); x=[v-mean for v in x]
    def score(p):
        f=440*2**((p-69)/12); lag=RATE/4/f
        if lag<3 or lag>=len(x)/4:return -1
        best=-1
        for k in range(max(2,round(lag*.97)),max(3,round(lag*1.03)+1)):
            a=x[:-k]; b=x[k:]
            den=math.sqrt(sum(v*v for v in a)*sum(v*v for v in b))
            if den:best=max(best,sum(v*w for v,w in zip(a,b))/den)
        return best
    options=[p for p in (root-12,root,root+12) if 0<=p<=127]
    scores={p:score(p) for p in options}
    # Only correct compelling octave errors; favour the documented convention.
    if scores[root]<.60:
        better=[p for p in options if scores[p]>.75 and scores[p]>scores[root]+.17]
        if better:return max(better,key=lambda p:scores[p])
    return root

def load_take(item):
    root,path=item
    url="https://raw.githubusercontent.com/"+REPO+"/"+REV+"/"+urllib.parse.quote(path,safe="/")
    try:
        raw=fetch(url)
    except (urllib.error.URLError, TimeoutError):
        # Fetch the selected blob using Git transport if raw download fails.
        with GIT_BLOB_LOCK:
            raw=git_run('show',REV+':'+path)
    with tempfile.NamedTemporaryFile(suffix=".wav") as f:
        f.write(raw);f.flush()
        converted=subprocess.check_output(["ffmpeg","-v","error","-i",f.name,"-ac","1","-ar",str(RATE),"-t","5","-f","s16le","-"])
    data=array.array("h");data.frombytes(converted)
    if sys.byteorder!="little":data.byteswap()
    if len(data)<RATE//2:raise ValueError("Too short: "+path)
    root=pitch_check(data,root)
    # Loop sustained middle, crossfading the last 40 ms toward loop start.
    ls=round(RATE*.65);le=min(round(RATE*2.7),len(data)-round(RATE*.15));fade=round(RATE*.04)
    if le-ls>RATE*.35:
        for i in range(fade):
            a=(i+1)/fade
            data[le-fade+i]=round(data[le-fade+i]*(1-a)+data[ls+i]*a)
        ls+=fade
    else:ls=le=0
    return root,data,ls,le

paths=[p.decode("utf-8") for p in git_run("ls-tree","-r","--name-only","-z",REV).split(b"\0") if p and p.lower().endswith(b".wav")]
specs=[
("Solo Violin","Real-Violin.sf2",40,"solo violin"),
("Violin Section","Real-Strings.sf2",48,"violin section"),
("Viola Section","Real-Viola.sf2",41,"viola section"),
("Cello Section","Real-Cello.sf2",42,"cello section")]
for title,file,program,folder in specs:
    candidates={}
    for path in paths:
        parts=path.lower().split("/")
        if folder not in parts:continue
        tail=re.sub(r"[^a-z]","",path.lower().split("/")[-1])
        if folder=="solo violin":
            if "arcovib" not in tail and not any("arcovib" in re.sub(r"[^a-z]","",p) for p in parts):continue
        elif "susvib" not in tail and not any("susvib" in re.sub(r"[^a-z]","",p) for p in parts):continue
        if "nonvib" in tail or "susnv" in tail:continue
        pitch=note_number(path)
        if pitch is None or not 0<=pitch<=127:continue
        if pitch not in candidates or priority(path)<priority(candidates[pitch]):candidates[pitch]=path
    if len(candidates)<4:raise RuntimeError("Insufficient sampled notes: "+title+" "+str(candidates))
    print(title, len(candidates), "original pitches", sorted(candidates),flush=True)
    with ThreadPoolExecutor(max_workers=4) as ex:
        takes=list(ex.map(load_take,sorted(candidates.items())))
    dedup={t[0]:t for t in takes}
    if len(dedup)<4:raise RuntimeError("Insufficient distinct pitches: "+title)
    write_sf2(ASSETS/file,title,program,sorted(dedup.values(),key=lambda x:x[0]))
    print(file,(ASSETS/file).stat().st_size,flush=True)
