"""Descarga experimental de COMEX. Conserva datos crudos; no publica índices sin validar."""
import json, time, urllib.request, urllib.parse, pathlib, datetime, math
ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE="https://comexbe.indec.gob.ar/public-api/search/"
CODES={"04090000":"Miel","22042100":"Vino fraccionado","12024200":"Maní en grano","20081100":"Maní preparado","08083000":"Peras","08081000":"Manzanas","20093900":"Jugo de limón","33011300":"Aceite esencial de limón","10064000":"Arroz partido","10063021":"Arroz no parbolizado","07133319":"Porotos NCM 07133319","07133329":"Porotos NCM 07133329","52010020":"Algodón","51052910":"Lana peinada","09024000":"Té negro","08051000":"Naranjas","20057000":"Aceitunas","08023100":"Nueces con cáscara","08092900":"Cerezas","08104000":"Arándanos","24012030":"Tabaco Virginia","24012040":"Tabaco Burley","17011400":"Azúcar 17011400","17019900":"Azúcar 17019900"}
# Posiciones adicionales literales del anexo; familias pendientes de armonizar.
CODES.update({"08055000":"Limón (NCM histórico)","20088000":"Frutillas preparadas","44091000":"Madera 44091000","44111490":"Tableros de fibra 44111490","48025610":"Papel 48025610","48115923":"Papel y cartón 48115923"})
# Candidatos de familias del anexo. Se publican por separado; no sumar sin validar vigencia y cobertura.
CODES.update({"15091000":"Aceite de oliva virgen (NCM histórico)","15092000":"Aceite de oliva virgen extra","15093000":"Aceite de oliva virgen","15094000":"Otros aceites de oliva vírgenes","47032100":"Pasta celulósica de coníferas (NCM histórico)","47032110":"Pasta celulósica de coníferas 47032110","47032190":"Pasta celulósica de coníferas 47032190","08052000":"Mandarinas e híbridos (NCM histórico)","08052100":"Mandarinas","08052200":"Clementinas","08052900":"Otros híbridos de mandarinas","02071400":"Pollo trozos y despojos congelados (NCM histórico)","02071411":"Pollo congelado: pechugas con hueso","02071412":"Pollo congelado: patas con muslo","02071413":"Pollo congelado: alas","02071419":"Pollo congelado: otros trozos con hueso","02071421":"Pollo congelado: pechugas, patas y muslos en una pieza","02071422":"Pollo congelado: pechugas deshuesadas","02071423":"Pollo congelado: patas con muslo deshuesadas","02071424":"Pollo congelado: carne separada mecánicamente","02071429":"Pollo congelado: otros trozos deshuesados","02071431":"Pollo congelado: hígados","02071439":"Pollo congelado: otros despojos"})
def get(year,codes):
    query=urllib.parse.urlencode(dict(commerceType="export",year=year,period="month",countryQuery="totalImported",products=json.dumps(codes,separators=(",",":")),countries="[]"))
    req=urllib.request.Request(BASE+"?"+query,headers={"Accept":"application/json","User-Agent":"MonitorExportador/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=60) as response:
                result=json.load(response)
            rows=result if isinstance(result,list) else result.get("data")
            if not isinstance(rows,list): raise ValueError("Formato inesperado")
            return rows
        except Exception:
            if attempt==2: raise
            time.sleep(10*(attempt+1))
def main():
    folder=ROOT/"data"/"comex";folder.mkdir(parents=True,exist_ok=True)
    year=datetime.date.today().year
    records=[]
    for y in range(2014,year+1):
        path=folder/f"{y}.json"
        cache=folder/f"{y}-queried.json"
        if y<year-1 and path.exists():
            rows=json.loads(path.read_text(encoding="utf-8"))
            queried=set(json.loads(cache.read_text(encoding="utf-8"))) if cache.exists() else {r["product"]["id"] for r in rows}
        else:
            rows=[]
            queried=set()
        for code in CODES:
            if code not in queried:
                rows.extend(get(y,[code]))
                queried.add(code)
                time.sleep(0.5)
        cache.write_text(json.dumps(sorted(queried)),encoding="utf-8")
        if not rows: raise ValueError(f"Sin registros para {y}")
        seen=set()
        for r in rows:
            code=r["product"]["id"]
            month=r["month"]
            if code not in CODES or not isinstance(month,int) or not 1<=month<=12 or (code,month) in seen:
                raise ValueError(f"Registro inesperado {y} {code} {month}")
            seen.add((code,month))
            record={"year":y,"month":month,"code":code}
            for field in ("weight","amount"):
                v=r.get(field)
                record[field]=v if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>=0 else None
            records.append(record)
        path.write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
        print(y,len(rows),flush=True)
    (ROOT/"data"/"comex-monitor.json").write_text(json.dumps({"source":BASE,"retrieved_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"products":CODES,"records":records},ensure_ascii=False,separators=(",",":")),encoding="utf-8")
if __name__=="__main__":main()
