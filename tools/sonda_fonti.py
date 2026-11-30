"""Sonda dal runner di GitHub le fonti problematiche: per ogni URL candidato stampa stato HTTP,
numero di link e parole da bando, e per le fonti irraggiungibili prova la copia della Wayback
Machine. Serve a scegliere gli URL giusti per fonti_web.csv senza aspettare l'esecuzione
settimanale. Si lancia con: Actions -> "Sonda fonti" -> Run workflow."""
import re
import sys
import time

import requests

UA = ("NeuroGrantBot/0.1 (monitoraggio bandi di ricerca sulla riabilitazione; "
      "+https://github.com/Stefanodoro91/GrantFinder)")
RX_CALL = re.compile(r"(call for (proposal|application)|funding (opportunit|call)|grant|fellowship|"
                     r"bando|bandi|contribut|convocatoria|chamada|edital|deadline|scadenza)", re.I)

CANDIDATI = {
    "Cariplo": ["https://www.fondazionecariplo.it/it/bandi.html",
                "https://www.fondazionecariplo.it/it/bandi/bandi.html",
                "https://www.fondazionecariplo.it/it/bandi/"],
    "CRT": ["https://www.fondazionecrt.it/contributi/",
            "https://www.fondazionecrt.it/bandi/",
            "https://www.fondazionecrt.it/bandi-e-contributi/"],
    "SanPaolo": ["https://www.compagniadisanpaolo.it/it/bandi/",
                 "https://www.compagniadisanpaolo.it/it/contributi/",
                 "https://www.compagniadisanpaolo.it/bandi/"],
    "Cariverona": ["https://www.fondazionecariverona.org/bandi/",
                   "https://www.fondazionecariverona.org/bandi-e-iniziative/"],
    "Cariparo": ["https://www.fondazionecariparo.it/bandi/",
                 "https://www.fondazionecariparo.it/iniziative/"],
    "CRFirenze": ["https://www.fondazionecrfirenze.it/bandi/",
                  "https://www.fondazionecrfirenze.it/contributi/"],
    "Veronesi": ["https://www.fondazioneveronesi.it/bandi",
                 "https://www.fondazioneveronesi.it/ricerca/bandi"],
    "KBF": ["https://kbs-frb.be/en/calls",
            "https://kbs-frb.be/en/call-for-projects"],
    "EITHealth": ["https://eithealth.eu/calls/",
                  "https://eithealth.eu/calls-for-proposals/",
                  "https://eithealth.eu/opportunities/"],
    "ERA4Health": ["https://era4health.eu/calls/",
                   "https://era4health.eu/joint-transnational-calls/",
                   "https://era4health.eu/open-calls/"],
    "PCORI": ["https://www.pcori.org/funding-opportunities"],
    "UKRI": ["https://www.ukri.org/opportunity/"],
    "ProCiencia": ["https://prociencia.gob.pe/convocatorias/",
                   "https://prociencia.gob.pe/"],
    "MJFF": ["https://www.michaeljfox.org/funding-opportunities",
             "https://www.michaeljfox.org/grants",
             "https://www.michaeljfox.org/"],
    "Charcot": ["https://www.fondation-charcot.org/"],
    "CNPq": ["https://www.gov.br/cnpq/pt-br/chamadas/abertas-para-submissao",
             "http://memoria2.cnpq.br/web/guest/chamadas-publicas"],
    "CAPES": ["https://www.gov.br/capes/pt-br/editais",
              "https://www.gov.br/capes/pt-br"],
    "DECIT": ["https://www.gov.br/saude/pt-br/composicao/sectics/decit"],
    # fonti in pausa automatica dopo 3+ errori di fila: si prova diretto e, se respinto, l'archivio
    "NIHR": ["https://www.nihr.ac.uk/funding"],
    "StrokeAssoc": ["https://www.stroke.org.uk/research/funding-opportunities"],
    "AHA": ["https://professional.heart.org/en/research-programs/application-information"],
    "NHMRC": ["https://www.nhmrc.gov.au/funding/find-funding"],
    "HRB": ["https://www.hrb.ie/funding/funding-schemes/"],
    "ANID": ["https://anid.cl/concursos/"],
    "MRFF": ["https://www.health.gov.au/our-work/medical-research-future-fund/mrff-grant-opportunities"],
    "GrantConnect": ["https://www.grants.gov.au/Go/List"],
}


def misura(r: requests.Response) -> str:
    testo = re.sub(r"<[^>]+>", " ", r.text or "")
    return (f"HTTP {r.status_code}  kb={len(r.content) // 1024:<5} link={len(re.findall(r'<a[^>]+href', r.text or '', re.I)):<5} "
            f"parole-bando={len(RX_CALL.findall(testo)):<4} finale={r.url[:90]}")


def prova(url: str) -> None:
    try:
        r = requests.get(url, timeout=45, allow_redirects=True,
                         headers={"User-Agent": UA, "Accept-Language": "en,it;q=0.9,pt;q=0.8,es;q=0.8"})
        print(f"    diretto    {misura(r)}")
        ok = r.status_code == 200
    except Exception as e:
        print(f"    diretto    ERRORE {type(e).__name__}: {str(e)[:110]}")
        ok = False
    if not ok:
        try:
            time.sleep(2)
            r = requests.get("https://web.archive.org/web/" + url, timeout=90, allow_redirects=True,
                             headers={"User-Agent": UA})
            print(f"    archivio   {misura(r)}")
        except Exception as e:
            print(f"    archivio   ERRORE {type(e).__name__}: {str(e)[:110]}")


def main() -> None:
    scelti = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else list(CANDIDATI)
    for nome in scelti:
        print(f"== {nome}")
        for url in CANDIDATI.get(nome, []):
            print(f"  {url}")
            prova(url)
            time.sleep(1)
    # il listone di UKRI: si cerca il filtro per consiglio (MRC) fra i link della pagina
    if "UKRI" in scelti:
        try:
            r = requests.get("https://www.ukri.org/opportunity/", timeout=45, headers={"User-Agent": UA})
            filtri = sorted(set(re.findall(r'(?:href="|value=")([^"]*filter_council[^"]*)"', r.text)))[:10]
            mrc = sorted(set(re.findall(r'<option value="(\d+)"[^>]*>\s*MRC', r.text)))
            print("== UKRI filtri trovati:", filtri or "nessuno", "| option MRC:", mrc or "nessuna")
        except Exception as e:
            print("== UKRI filtri: errore", e)


if __name__ == "__main__":
    main()
