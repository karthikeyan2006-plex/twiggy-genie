import os,csv,json
from pathlib import Path
from sqlalchemy import select,func
from .database import Base,engine,SessionLocal
from .models import Restaurant,Dish
DATA=Path(os.getenv("DATASET_DIR", str(Path(__file__).resolve().parents[2]/"dataset"/"twiggy_genie_v1")))
def read(kind):
    path=DATA/f"{kind}.json"
    if path.exists(): return json.loads(path.read_text())
    with (DATA/f"{kind}.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        for k in ["price","prep_minutes","spice_level","price_band"]:
            if k in r: r[k]=int(r[k])
        for k in ["lat","lng","rating"]:
            if k in r: r[k]=float(r[k])
        for k in ["is_open","jain_friendly"]:
            if k in r: r[k]=r[k].lower()=="true"
        if "allergens" in r:r["allergens"]=[a for a in r["allergens"].split(";") if a]
    return rows
def initialize():
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        if not db.scalar(select(func.count()).select_from(Restaurant)):
            db.add_all([Restaurant(**r) for r in read("restaurants")]);db.flush()
        if not db.scalar(select(func.count()).select_from(Dish)):
            db.add_all([Dish(**r) for r in read("dishes")])
if __name__=="__main__":initialize()
