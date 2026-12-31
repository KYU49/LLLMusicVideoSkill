import json,os,time,uuid,mimetypes,urllib.request,urllib.error
from pathlib import Path
B=os.environ.get("H3_URL","http://127.0.0.1:8700"); WAIT=("queued","running","waiting","pending","preparing")
SCREEN={"green":("vivid light green","#3CF028"),"blue":("vivid pure blue","#2848F0")}
def req(m,p,body=None,ct="application/json"):
    try: return json.load(urllib.request.urlopen(urllib.request.Request(B+p,method=m,data=body,headers={"Content-Type":ct} if body else {}),timeout=120))
    except urllib.error.HTTPError as e: raise SystemExit(f"{e.code} {e.read().decode('utf-8','replace')[:600]}")
    except urllib.error.URLError as e: raise SystemExit(f"{B} につながらない ({e.reason})。studio を起動するか、H3_URL を直す")
def upload(p):
    p=Path(p); bd=uuid.uuid4().hex; h=f'--{bd}\r\nContent-Disposition: form-data; name="files"; filename="{p.name}"\r\nContent-Type: {mimetypes.guess_type(p.name)[0]}\r\n\r\n'
    r=req("POST","/api/uploads",h.encode("utf-8")+p.read_bytes()+f"\r\n--{bd}--\r\n".encode(),f"multipart/form-data; boundary={bd}"); return (r[0] if isinstance(r,list) else r["items"][0])["id"]
def submit(tab,kind,params): return req("POST","/api/jobs",json.dumps({"tab":tab,"kind":kind,"params":params}).encode())["id"]
def fetch(j,out):
    """出来るまで待って保存する。失敗なら理由を返す"""
    while (q:=req("GET",f"/api/jobs/{j}"))["status"] in WAIT: time.sleep(2)
    g=[x for x in req("GET","/api/gallery?limit=80") if x.get("job_id")==j]
    if not g: return str(q.get("error") or q["status"])[:300]
    u=g[0]["url"]; Path(out).write_bytes(urllib.request.urlopen(u if u.startswith("http") else B+u,timeout=120).read())
import sys,subprocess
F,FPS=124,24
STYLE="Hand-drawn 2D cel animation in the manner of high-energy theatrical anime, crisp thin line art, two-tone cel shading in even bright daylight, clean colors, no glow."
LOOK=("{style} "
"{He} moves as a solid three-dimensional body with real depth, never like a flat cut-out: arms, shoulders and head travel toward and away from the camera, growing and shrinking in perspective and overlapping one another; ribcage and hips twist against each other; {his} head constantly changes its angle, turning, tilting and nodding, so that the face is redrawn from a new angle on every drawing. Movement starts in the hips and shoulders and reaches elbows, wrists, head and hair one after another along curved arcs, then overshoots and settles. Every key pose has a clear silhouette and strong foreshortening. {trail} drag behind the body. The camera is an actor too: it rushes in, flies back, swoops around {him} and zooms onto the part that matters, always accelerating and braking smoothly, never at constant speed, so that {his} size in the frame changes dramatically. "
"The background is <Subject 2>, one flat sheet of {paper} paper, exactly the same bright saturated color ({hx}) as in <Picture 1>, evenly lit, from edge to edge in every frame: never dark, no gradient, no floor, no horizon, no shadow, no shapes, no sparkles, no particles, no speed lines, no light streaks; it is a paper sheet, not a place. No text, letters, logos or watermarks. ")
SLOW="The whole shot is filmed in smooth high-frame-rate slow motion, every drawing sharp and clean, with no motion blur and no smearing. "
def prompt(D,n):
    s=D["scenes"][n]; he,him,his=D.get("pronouns",["they","them","their"]); who=D.get("noun","character"); paper,hx=SCREEN[D.get("screen","green")]; is_="have" if he=="they" else "has"; sing=bool(s.get("sing")); fist=s.get("fist")
    return ("subject_definitions:\n<Subject 1> is the character whose appearance comes from <Picture 1> (one character design sheet: the same "+who+" from the front and from the back) and <Picture 2> (face close-up): "+D["who"]+".\n<Subject 2> is the plain "+paper+" paper backdrop of <Picture 1> and <Picture 2>.\n"+("<Audio 1> is the supplied isolated vocal for the entire clip and is reused as the synchronized voice of <Subject 1> (S1).\n" if sing else "")+
    "\nsummary:\n"+("[reference generation + audio reuse]" if sing else "[reference generation]")+" One continuous shot with no cut of <Subject 1> in explosive full-body motion, seen from a camera that dramatically rushes in and pulls away, "+("singing <Audio 1> with clearly synchronized lip movement.\n" if sing else "without singing.\n")+
    "\nretention_analysis:\n<Subject 1>: fully_preserved - "+D["keep"]+" are kept exactly from every angle.\n<Subject 2>: fully_preserved - the same flat "+paper+" fills the whole background from the first frame to the last.\n"+("<Audio 1>: fully_copy - <Audio 1> is reused 1:1 as the complete synchronized audio track.\n" if sing else "")+
    "\ndetailed_description:\n"+LOOK.format(trail=D["trail"],style=D.get("style",STYLE),He=("The character" if he=="they" else he.capitalize()),his=his,him=him,paper=paper,hx=hx)+"\n[Shot 1] "+SLOW+(D["fist"].rstrip()+" " if fist else "")+s["move"].rstrip()+" "+("<Subject 1> (S1) sings the supplied vocal: "+his+" small, neatly drawn anime mouth opens and closes in precise time with every syllable of <Audio 1>, closing in the pauses. " if sing else his.capitalize()+" mouth does not sing or speak. ")+
    ("" if fist else "Each hand always has exactly one thumb and four fingers. ")+he.capitalize()+" "+is_+" exactly two arms. There is exactly one "+who+", never a second person.\n\noverall_soundscape:\n"+("Only the vocal of <Audio 1>; no other voices or effects.\n" if sing else "Quiet ambience only.\n")+"\nnon_diegetic_music:\nN/A")
def main():
    A=[a for a in sys.argv[1:] if a!="--dry"]; f=Path(A[0]).resolve(); D=json.loads(f.read_text(encoding="utf8")); R=f.parent; N=A[2:]
    if "--dry" in sys.argv: [print(prompt(D,n)) for n in N]; return
    T=R/"takes"; T.mkdir(exist_ok=True); refs=[upload(R/D["sheet"]),upload(R/D["face"])]; J=[]
    for s in map(int,A[1].split(",")):
        for n in N:
            c=D["scenes"][n]; ids=list(refs); par={"prompt":prompt(D,n),"width":1088,"height":608,"seed":s,"style":"none"}
            if c.get("sing"):                                       # 歌を speed 倍に引き伸ばして渡す。同じ倍率で速く再生すると口が合う
                q=T/f"voice_{n}.wav"; v=c["speed"]; L=F/FPS
                subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(R/D["voice"]),"-af",f"atrim=start={c['start']},asetpts=PTS-STARTPTS,atrim=end={L/v+.2},rubberband=tempo={1/v:.5f}:formant=preserved:pitchq=quality,apad,atrim=end={L}","-ac","1","-ar","48000",str(q)],check=True); ids.append(upload(q)); par.update(seconds=0,vocal_lock=True)
            else: par["seconds"]=round(F/FPS,3)
            par["references"]=ids; J.append((n,s,submit("video","h3.ref2va",par)))
    print(len(J),"本を入れた。終わりはおよそ",time.strftime("%H:%M",time.localtime(time.time()+115*len(J))),"(ほかの待ちがなければ)",flush=True)
    for n,s,j in J: e=fetch(j,T/f"{n}_{s}.mp4"); print(time.strftime("%H:%M:%S"),n,s,"失敗 "+e if e else "できた",flush=True)
if __name__=="__main__": main()
