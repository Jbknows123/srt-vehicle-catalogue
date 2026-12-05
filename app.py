import streamlit as st
import pandas as pd
import requests
import re
from bs4 import BeautifulSoup
from pathlib import Path

st.set_page_config(page_title='SRT Motors | Vehicle Catalogue',page_icon='🏎️',layout='wide')
st.markdown('''<style>.stApp{background:#101010;color:#fff} [data-testid="stMetricValue"]{color:#ff4141} h1,h2,h3{color:#fff} [data-testid="stVerticalBlockBorderWrapper"]{border-color:#444}</style>''',unsafe_allow_html=True)
URL='https://docs.fivem.net/docs/game-references/vehicle-references/vehicle-models/'
@st.cache_data(ttl=86400)
def catalogue():
    r=requests.get(URL,timeout=35);r.raise_for_status()
    soup=BeautifulSoup(r.text,'html.parser'); rows={}
    for img in soup.find_all('img'):
        src=img.get('src',''); alt=img.get('alt','')
        if not re.search(r'vehicles?[/_-]|vehicle[_-]images',src,re.I): continue
        from urllib.parse import urljoin,urlparse
        model=Path(urlparse(src).path).stem.lower()
        if not model: continue
        rows[model]={'model':model,'name':alt if alt and alt.lower() not in ['vehicle','image'] else model,'image':urljoin(URL,src),'count':None,'tier':''}
    return list(rows.values())

def tier(n):
    if pd.isna(n): return ''
    if 0<=n<=20:return 'Standard'
    if 21<=n<=30:return 'Custom'
    if 31<=n<=38:return 'Heavy Custom'
    return ''
prices={'Standard':[(675,50),(575,40),(350,25)],'Custom':[(800,65),(700,55),(475,40)],'Heavy Custom':[(900,75),(800,65),(575,50)]}
icons={'Standard':'🟢','Custom':'🟡','Heavy Custom':'🔴','':'⚪'}
st.title('SRT MOTORS')
st.caption('DISTRICT 99  /  VEHICLE CUSTOMIZATION CATALOGUE')
try:
    rows=catalogue()
    if not rows: st.warning('FiveM catalogue returned no recognizable vehicle images. The local vehicle list remains available.')
except Exception as e:
    rows=[];st.warning('FiveM catalogue unavailable. Showing locally recorded vehicles only.')
local=pd.read_csv(Path(__file__).with_name('vehicles.csv')).fillna('')
by_model={r['model']:r for r in rows}
for r in local.to_dict('records'):
    model=str(r['model']).lower(); old=by_model.get(model,{})
    by_model[model]={**old,**{k:v for k,v in r.items() if v!=''},'model':model}
for r in by_model.values():
    r['count']=pd.to_numeric(r.get('count'),errors='coerce')
    r['tier']=tier(r['count']) if pd.notna(r['count']) else r.get('tier','')
    if r['tier'] not in prices:r['tier']=''
cols=st.columns(4)
for col,t in zip(cols,['Standard','Custom','Heavy Custom','']):
    col.metric(icons[t]+' '+(t or 'Unverified'),sum(r['tier']==t for r in by_model.values()))
st.caption('Reference estimates include seven assumed common visual categories; D99 menus may differ. Confirm before charging.')
q=st.text_input('Search vehicle name or spawn code').strip().lower()
types=sorted({r.get('vehicle_type','') for r in by_model.values()}-{''})
vt=st.selectbox('Vehicle type',['All']+types)
f=st.selectbox('Pricing category',['All','Standard','Custom','Heavy Custom','Unverified'])
matched=sorted([r for r in by_model.values() if (vt=='All' or r.get('vehicle_type')==vt) and q in (str(r.get('name',''))+' '+r['model']).lower() and (f=='All' or (f=='Unverified' and not r['tier']) or f==r['tier'])],key=lambda r:str(r.get('name',r['model'])).lower())
st.caption(f'{len(matched)} matching vehicles • Public vehicle models are not confirmed D99 inventory.')
with st.expander('Fixed pricing — all vehicles'):
    st.write('All Legal: $550K | Panel $30K')
    st.write('Performance + Armor: $350K | Panel $25K')
    st.write('Performance No Armor: $250K | Panel $20K')
with st.expander('Pricing tiers / manual quote'):
    n=st.number_input('Available visual categories',0,38,20)
    t=tier(n);st.write(icons[t],t)
    for label,(p,c) in zip(['Full Upgrade','Full No Armor','Visuals Only'],prices[t]):st.write(f'{label}: ${p}K | Panel ${c}K')
if matched:
    pages=(len(matched)+23)//24
    page=st.number_input('Page',1,pages,1,key=f'page_{q}_{f}_{vt}') if pages>1 else 1
    for i in range(0,len(matched[(page-1)*24:page*24]),3):
        cols=st.columns(3)
        for col,r in zip(cols,matched[(page-1)*24+i:(page-1)*24+i+3]):
            with col:
                with st.container(border=True):
                    if r.get('image'):st.image(r['image'],use_container_width=True)
                    else:st.caption('Vehicle photo pending')
                    st.subheader(r.get('name',r['model']));st.caption(r['model'])
                    t=r['tier'];st.write(icons[t],t or 'Unverified')
                    st.write(f"Visual mods: {int(r['count'])}" if pd.notna(r['count']) else 'Exact visual count pending')
                    st.caption(r.get('source','Needs D99 check'))
                    if r.get('mods') or r.get('common'):
                        with st.expander('Available visual categories'):
                            st.write(r.get('mods') or 'No kit-specific visual slots')
                            st.caption('Assumed common categories: '+r.get('common',''))
                    if t:
                        for label,(p,c) in zip(['Full Upgrade','Full No Armor','Visuals Only'],prices[t]):st.write(f'**{label}: ${p}K** · Panel ${c}K')
                    else:st.info('Count visual categories in D99 before quoting. Use manual quote above.')
else:st.info('No matching vehicles.')
st.caption('Sources: uploaded DurtyFree vehicles and mod kits; official FiveM vehicle catalogue. D99 counts must be checked in-city. Count categories, not individual options.')
