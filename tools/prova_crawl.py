"""Prova end-to-end di esplora_fonte su una o più fonti, dal runner: con pochi link, stampa i
candidati trovati e l'eventuale errore. Serve a verificare i ripieghi (browser, Wayback Machine)
sulle fonti bloccate senza aspettare l'esecuzione settimanale. Uso:
    python tools/prova_crawl.py "CNPq,Michael J. Fox Foundation" [max_pagine]"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import neurogrant as ng   # noqa: E402


def main() -> None:
    nomi = [n.strip().lower() for n in (sys.argv[1] if len(sys.argv) > 1 else "").split(",") if n.strip()]
    max_pagine = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    con_nome = {}
    with open(Path(__file__).resolve().parent.parent / "fonti_web.csv", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f, delimiter=";"):
            con_nome[r["nome"].strip().lower()] = r
    http = ng.Http()
    for nome in nomi:
        fonte = con_nome.get(nome)
        if not fonte:
            vicini = [k for k in con_nome if nome.split()[0] in k]
            print(f"== {nome}: NON in fonti_web.csv; simili: {vicini[:4]}")
            continue
        print(f"== {fonte['nome']}  ({fonte['url']})")
        try:
            candidati, visitate, errore = ng.esplora_fonte(http, dict(fonte), max_pagine)
            print(f"   visitate={visitate}  candidati={len(candidati)}  errore={errore}")
            for c in candidati[:6]:
                print(f"   - {c.get('titolo', '')[:70]} | scad={c.get('scadenza')} | {c.get('url', '')[:80]}")
        except Exception as e:
            print(f"   ERRORE {type(e).__name__}: {e}")
    ng.BROWSER.chiudi()


if __name__ == "__main__":
    main()
