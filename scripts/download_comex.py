"""Descarga experimental de COMEX. Conserva datos crudos; no publica índices sin validar."""
import json, time, urllib.request, urllib.parse, pathlib, datetime, math
ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE="https://comexbe.indec.gob.ar/public-api/search/"
CODES={"04090000":"Miel","22042100":"Vino fraccionado","12024200":"Maní en grano","20081100":"Maní preparado","08083000":"Peras","08081000":"Manzanas","20093900":"Jugo de limón","33011300":"Aceite esencial de limón","10064000":"Arroz partido","10063021":"Arroz no parbolizado","07133319":"Porotos NCM 07133319","07133329":"Porotos NCM 07133329","52010020":"Algodón","51052910":"Lana peinada","09024000":"Té negro","08051000":"Naranjas","20057000":"Aceitunas","08023100":"Nueces con cáscara","08092900":"Cerezas","08104000":"Arándanos","24012030":"Tabaco Virginia","24012040":"Tabaco Burley","17011400":"Azúcar 17011400","17019900":"Azúcar 17019900"}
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
    # Primera ejecución: dos años recientes; histórico a partir de una ejecución validada.
    for y in [year-1,year]:
        rows=[]
        codes=list(CODES)
        for i in range(0,len(codes),4):
            rows.extend(get(y,codes[i:i+4]));time.sleep(2)
        if not rows: raise ValueError(f"Sin registros para {y}; se conserva la versión previa")
        if not any(isinstance(r,dict) and "weight" in r and "product" in r for r in rows): raise ValueError("Campos esperados ausentes")
        path=folder/f"{y}.json"
        path.write_text(json.dumps(rows,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
        print(y,len(rows))
    (folder/"metadata.json").write_text(json.dumps({"source":BASE,"retrieved_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"products":CODES,"status":"Datos crudos, pendientes de validación de totales, secreto estadístico y nomenclador"},ensure_ascii=False,indent=2),encoding="utf-8")
if __name__=="__main__":main()
