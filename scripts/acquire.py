import hashlib, json, pathlib, subprocess, tempfile, zipfile
root=pathlib.Path("assets/cc0")
root.mkdir(parents=True,exist_ok=True)
report=[]
total=0
for p in json.loads(pathlib.Path("catalog/initial-cc0.json").read_text()):
    item={**p}
    try:
        with tempfile.TemporaryDirectory() as d:
            f=pathlib.Path(d)/p["name"]
            subprocess.run(["curl","--fail","--silent","--show-error","--location","--proto","=https","--proto-redir","=https","--max-time","75","--max-filesize",str(90*1024**2),"--output",str(f),p["url"]],check=True)
            data=f.read_bytes()
            if len(data)>90*1024**2 or total+len(data)>250*1024**2: raise ValueError("size limit")
            if hashlib.sha256(data).hexdigest()!=p["sha256"]: raise ValueError("SHA256 mismatch")
            with zipfile.ZipFile(f) as z:
                infos=z.infolist()
                if sum(i.file_size for i in infos)>1024**3: raise ValueError("unpacked size limit")
                if z.testzip() is not None: raise ValueError("bad CRC")
                licenses=[i for i in infos if not i.is_dir() and ("license" in pathlib.PurePosixPath(i.filename).name.lower() or "licence" in pathlib.PurePosixPath(i.filename).name.lower()) and i.file_size<200000]
                evidence=[i.filename for i in licenses if any(s in z.read(i).decode("utf-8",errors="ignore").lower() for s in ("cc0","creative commons zero"))]
                if not evidence: raise ValueError("CC0 license file not found")
                models=sum(i.filename.lower().endswith((".glb",".gltf",".fbx",".obj",".blend",".bvh")) for i in infos)
                if not models: raise ValueError("no model/animation files")
            (root/p["name"]).write_bytes(data)
            total+=len(data)
            item.update(status="verified",bytes=len(data),model_files=models,license_files=evidence)
    except Exception as e:
        item.update(status="rejected",reason=str(e))
    report.append(item)
    print(p["name"],item["status"],item.get("reason",""))
pathlib.Path("catalog/download-report.json").write_text(json.dumps(report,indent=2)+"\n")
