import json, re, datetime, pathlib
from playwright.sync_api import sync_playwright
p=pathlib.Path('data.json'); data=json.loads(p.read_text()) if p.exists() else {}
funds=json.loads(pathlib.Path('funds.json').read_text())
with sync_playwright() as pw:
    browser=pw.chromium.launch()
    for f in funds:
        entry=data.setdefault(f['id'],{'history':{}})
        page=browser.new_page(locale='fr-FR')
        try:
            url = 'https://www.societegeneralegestion.fr/fra/fr/esr/product/view/' if f['id'] == 'QS0003044433' else 'https://www.amundi-ee.com/entr/product/view/'
            page.goto(url+f['id'],wait_until='domcontentloaded',timeout=60000)
            page.wait_for_timeout(12000)
            body=page.locator('body').inner_text()
            # Accept only explicitly labelled NAV and associated date, never arbitrary numbers.
            pattern=r'(?:Valeur liquidative|VL)\s*(?:\(VL\))?\s*(?:Au|au)\s*(\d{2}/\d{2}/\d{4})\s*[:\n ]*([\d ,.\u00a0\u202f]+)\s*(?:€|EUR)'
            m=re.search(pattern,body,re.I)
            if not m:
                if f['id'] == 'QS0003044433':
                    print('URL finale :', page.url)
                    print('CONTENU DE LA FICHE :')
                    print(body[:20000])
                raise ValueError('Valeur/date non reconnues : vérifier la fiche officielle')
            date=datetime.datetime.strptime(m[1],'%d/%m/%Y').date().isoformat()
            value=float(re.sub(r'\s','',m[2]).replace(',','.'))
            if value<=0: raise ValueError('VL invalide')
            entry['history'][date]=value; entry['error']=None
        except Exception as e:
            entry['error']=str(e)[:250]; print(f['id'],entry['error'])
        finally:
            entry['checked']=datetime.datetime.now(datetime.timezone.utc).isoformat(); page.close()
    browser.close()
p.write_text(json.dumps(data,ensure_ascii=False,indent=2))
