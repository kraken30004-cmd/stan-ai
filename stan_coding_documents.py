"""Read-only retrieval from a user-selected project. No recursive links or execution."""
from pathlib import Path
import os
import re
import stat

_EXTS={".py",".gd",".cs",".js",".ts",".md",".txt",".toml",".json",".cpp",".h",".lua"}
_SKIP={"node_modules","venv",".venv","dist","build","vendor","__pycache__","archive","backups","logs"}
_SECRET=re.compile(r"password|secret|credential|private|api[_-]?key|token|парол|секрет",re.I)
_SECRET_LINE=re.compile(r"(?i)(?:api[_-]?key|password|secret|credential|token)\s*[:=]")
STOP={"сделай","почему","проект","как","для","что","the","and","from","make","add"}

def normal(path):
    if path.name.startswith(".") or path.is_symlink() or _SECRET.search(path.name):
        return False
    try:
        return not (getattr(path.lstat(),"st_file_attributes",0) & getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0))
    except OSError:
        return False

def folder_context(folder, task):
    root=Path(folder).expanduser().resolve(strict=True)
    if not root.is_dir() or root in (Path(root.anchor),Path.home().resolve()):
        raise ValueError("Select a specific project folder, not a drive or home directory.")
    terms=set(re.findall(r"[^\W_]{3,}",task.casefold()))-STOP
    if not terms:
        return [],0
    hits=[]
    count=0
    for where,dirs,names in os.walk(root,followlinks=False):
        if count>=120: break
        base=Path(where)
        if not base.resolve().is_relative_to(root): dirs[:]=[]; continue
        dirs[:]=sorted(n for n in dirs if n.casefold() not in _SKIP and normal(base/n))
        for name in sorted(names):
            if count>=120: break
            p=base/name
            if p.suffix.casefold() not in _EXTS or not normal(p): continue
            try:
                if not p.resolve().is_relative_to(root) or p.stat().st_size>100_000: continue
                data=p.read_text(encoding="utf-8",errors="strict")
            except (OSError,UnicodeError): continue
            count+=1
            if "\x00" in data: continue
            lines=[line for line in data.splitlines() if not _SECRET_LINE.search(line)]
            matched=[line for line in lines if any(term in line.casefold() for term in terms)]
            score=len(matched)+sum(term in name.casefold() for term in terms)
            if score:
                hits.append((score,str(p.relative_to(root)),"\n".join(matched[:8])[:450] or "(filename match)"))
    hits.sort(key=lambda x:(-x[0],x[1]))
    return [(name,excerpt) for _,name,excerpt in hits[:3]],count
