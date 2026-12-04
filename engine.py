import os, re, subprocess, shutil, tempfile, sys
from urllib.parse import urlsplit, parse_qs
from pathlib import Path

FORMATS = ("mp4","mkv","webm","mov","mp3","ogg","opus","wav","flac","m4a","aac")
AUDIO = {"mp3":"libmp3lame","ogg":"vorbis","opus":"opus","wav":"pcm_s16le","flac":"flac","m4a":"aac","aac":"aac"}

def parse_links(text):
    found = {}
    for m in re.finditer(r'(?:https?://|www\.|youtu\.be/)[^\s<>"\x27]+', text, re.I):
        s = m.group().rstrip(".,;:!?)]}")
        if not s.startswith(("http://","https://")):
            s = "https://" + s
        try:
            p = urlsplit(s)
            if p.scheme != "https" or not p.hostname or p.username or p.password:
                continue
            h = p.hostname.lower()
            ident = None
            if h == "youtu.be":
                ident = p.path.strip("/").split("/")[0]
            elif h in ("youtube.com","www.youtube.com","m.youtube.com","music.youtube.com"):
                if p.path == "/watch": ident = parse_qs(p.query).get("v",[None])[0]
                elif p.path.startswith(("/shorts/","/live/","/embed/")): ident = p.path.split("/")[2]
            if ident and re.fullmatch(r"[A-Za-z0-9_-]{11}",ident):
                s = "https://www.youtube.com/watch?v="+ident
            found[s] = None
        except ValueError:
            continue
    return list(found)

def _safe(name):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")[:110]
    if not name: name = "media"
    if name.upper() in {"CON","PRN","AUX","NUL",*["COM"+str(i) for i in range(1,10)],*["LPT"+str(i) for i in range(1,10)]}: name="_"+name
    return name

def download(url, fmt, quality, dest, ffdir, log):
    import yt_dlp
    if fmt not in FORMATS: raise ValueError("Unsupported format")
    if url not in parse_links(url): raise ValueError("Use a valid normalized HTTPS URL")
    dest = Path(dest); dest.mkdir(parents=True,exist_ok=True)
    ffdir = Path(ffdir)
    ff = str(ffdir / ("ffmpeg.exe" if os.name=="nt" else "ffmpeg"))
    if not os.path.isfile(ff): raise RuntimeError("FFmpeg missing")
    height = int(quality)
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        tmp=Path(temp)
        def progress(d):
            if d["status"]=="downloading":
                total=d.get("total_bytes") or d.get("total_bytes_estimate")
                done=d.get("downloaded_bytes",0)
                if total: log("Downloading: %d%%" % (100*done/total))
        if fmt in AUDIO:
            selector="bestaudio/best"
        elif fmt in ("mp4","mov"):
            selector=f"bv*[height<={height}][ext=mp4]+ba[ext=m4a]/b[height<={height}][ext=mp4]/b[height<={height}]/b"
        elif fmt=="webm":
            selector=f"bv*[height<={height}][ext=webm]+ba[ext=webm]/b[height<={height}][ext=webm]"
        else:
            selector=f"bv*[height<={height}]+ba/b[height<={height}]/b"
        opts=dict(format=selector, outtmpl=str(tmp/"source.%(ext)s"), noplaylist=True,
                  ffmpeg_location=str(ffdir), merge_output_format="mkv" if fmt=="mkv" else ("webm" if fmt=="webm" else "mp4"),
                  quiet=True, no_warnings=True, progress_hooks=[progress], retries=3, socket_timeout=30)
        deno=ffdir/("deno.exe" if os.name=="nt" else "deno")
        if deno.exists(): opts["js_runtimes"]={"deno":{"path":str(deno)}}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info=ydl.extract_info(url,download=True)
        candidates=[p for p in tmp.glob("source.*") if p.is_file() and p.suffix not in (".part",".ytdl",".json")]
        if len(candidates)!=1: raise RuntimeError("Could not identify a single downloaded media file")
        src=candidates[0]; out=tmp/("converted."+fmt)
        log("Converting "+fmt.upper())
        cmd=[ff,"-hide_banner","-loglevel","error","-nostdin","-y","-i",str(src)]
        if fmt in AUDIO:
            cmd+=["-vn","-c:a",AUDIO[fmt]]
            if fmt in ("ogg","opus"): cmd+=["-strict","-2"]
            if fmt in ("mp3","m4a","aac","opus"): cmd+=["-b:a","192k"]
            if fmt=="ogg": cmd+=["-q:a","5"]
        elif fmt in ("mp4","mov"):
            cmd+=["-map","0:v:0","-map","0:a:0?","-c","copy","-movflags","+faststart"]
        else: cmd+=["-map","0:v:0","-map","0:a:0?","-c","copy"]
        flags=getattr(subprocess,"CREATE_NO_WINDOW",0)
        result=subprocess.run(cmd+[str(out)],capture_output=True,creationflags=flags)
        if result.returncode and fmt in ("mp4","mov"):
            result=subprocess.run([ff,"-hide_banner","-loglevel","error","-nostdin","-y","-i",str(src),"-c:v","mpeg4","-q:v","4","-c:a","aac","-movflags","+faststart",str(out)],capture_output=True,creationflags=flags)
        if result.returncode: raise RuntimeError(result.stderr.decode(errors="replace")[-1000:])
        base=_safe(str(info.get("title") or "media"))+" ["+_safe(str(info.get("id") or "file"))+"]"
        target=dest/(base+"."+fmt); i=2
        while target.exists():
            target=dest/(base+" ("+str(i)+")."+fmt); i+=1
        shutil.move(str(out),str(target))
        return str(target)

def android_download(url, fmt, quality, cache, ffdir, callback):
    return download(url,fmt,quality,cache,ffdir,lambda s:callback.log(s))
