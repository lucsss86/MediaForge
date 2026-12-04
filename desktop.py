import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading, queue, sys, os
from pathlib import Path
from engine import parse_links, download, FORMATS

root=tk.Tk(); root.title("MediaForge • Bulk downloader"); root.geometry("790x650")
root.configure(bg="#101923")
style=ttk.Style(); style.theme_use("clam")
style.configure("TFrame",background="#101923"); style.configure("TLabel",background="#101923",foreground="#e1effa")
style.configure("TButton",padding=8); style.configure("TCheckbutton",background="#101923",foreground="#e1effa")
p=ttk.Frame(root,padding=18); p.pack(fill="both",expand=True)
ttk.Label(p,text="MediaForge",font=("Segoe UI",24,"bold")).pack(anchor="w")
ttk.Label(p,text="Paste mixed text or HTTPS video links.").pack(anchor="w",pady=5)
source=tk.Text(p,height=6,bg="#1b2a39",fg="white",insertbackground="white",wrap="word"); source.pack(fill="x")
links=tk.Listbox(p,height=8,bg="#1b2a39",fg="white"); links.pack(fill="both",expand=True,pady=6)
def sort():
    values=parse_links(source.get("1.0","end")); links.delete(0,"end")
    for u in values: links.insert("end",u)
    status.set(str(len(values))+" unique links")
ttk.Button(p,text="Extract / deduplicate links",command=sort).pack(anchor="w")
row=ttk.Frame(p); row.pack(fill="x",pady=8)
fmt=tk.StringVar(value="mp3"); quality=tk.StringVar(value="1080")
ttk.Label(row,text="Format").pack(side="left"); ttk.Combobox(row,textvariable=fmt,values=FORMATS,state="readonly",width=9).pack(side="left",padx=5)
ttk.Label(row,text="Max resolution").pack(side="left"); ttk.Combobox(row,textvariable=quality,values=("360","480","720","1080","1440","2160"),state="readonly",width=7).pack(side="left",padx=5)
dest=tk.StringVar(value=str(Path.home()/"Downloads"/"MediaForge"))
r=ttk.Frame(p); r.pack(fill="x")
ttk.Entry(r,textvariable=dest).pack(side="left",fill="x",expand=True)
def folder():
    v=filedialog.askdirectory()
    if v: dest.set(v)
ttk.Button(r,text="Folder",command=folder).pack(side="left")
allowed=tk.BooleanVar(); ttk.Checkbutton(p,text="I have permission to download these files.",variable=allowed).pack(anchor="w",pady=4)
status=tk.StringVar(value="Ready"); ttk.Label(p,textvariable=status).pack(anchor="w")
output=tk.Text(p,height=5,bg="#1b2a39",fg="white",state="disabled"); output.pack(fill="x")
q=queue.Queue(); stop=threading.Event()
def start():
    if not allowed.get(): messagebox.showinfo("Permission","Confirm permission first."); return
    sort(); urls=list(links.get(0,"end"))
    if not urls: return
    f,h,d=fmt.get(),quality.get(),dest.get()
    ff=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/"bin"
    stop.clear(); go.config(state="disabled")
    def work():
        ok=0
        for i,u in enumerate(urls,1):
            if stop.is_set(): break
            q.put(("line",f"{i}/{len(urls)} {u}"))
            try:
                path=download(u,f,h,d,ff,lambda m:q.put(("status",m)))
                q.put(("line","Saved: "+path)); ok+=1
            except Exception as e: q.put(("line","Failed: "+str(e)))
        q.put(("done",f"{ok}/{len(urls)} saved"))
    threading.Thread(target=work,daemon=True).start()
def drain():
    try:
        while True:
            typ,msg=q.get_nowait()
            if typ=="line":
                output.config(state="normal"); output.insert("end",msg+"\n"); output.see("end"); output.config(state="disabled")
            else:
                status.set(msg)
                if typ=="done": go.config(state="normal")
    except queue.Empty: pass
    root.after(100,drain)
r=ttk.Frame(p); r.pack(fill="x",pady=6)
go=ttk.Button(r,text="Download all",command=start); go.pack(side="left")
ttk.Button(r,text="Stop after current",command=stop.set).pack(side="left",padx=8)
root.after(100,drain); root.mainloop()
