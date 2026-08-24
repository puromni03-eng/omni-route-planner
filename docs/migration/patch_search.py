#!/usr/bin/env python3
"""加上地图上的地址搜寻框（模仿 Google Maps）。

双轨设计，自动降级：
  · Places API (New) 可用  → 边打边跳建议，选一个就定位
  · Places 回 403          → 静默退回 Geocoding，按 Enter 才搜
金钥限制清单加上 Places API (New) 之后，不必改任何程式码就会自动升级。
"""
import re
import sys

p = 'index.html'
s = open(p, encoding='utf-8').read()
applied = []


def sub(pattern, repl, label, count=1, flags=0):
    global s
    new, n = re.subn(pattern, repl, s, count=count, flags=flags)
    if n == 0:
        print(f'  !! 未套用: {label}', file=sys.stderr)
        sys.exit(1)
    s = new
    applied.append(label)


# ---------------------------------------------------------------- CSS
sub(
    r"(#mapEmpty\{position:absolute;inset:0;[^}]*\})",
    r"""\1
/* 地图上的搜寻框 —— 浮在地图左上角，仿 Google Maps 的样式 */
#mapSearchWrap{position:absolute;top:12px;left:12px;right:12px;max-width:420px;z-index:5}
#mapSearchBox{display:flex;align-items:center;gap:8px;background:#fff;border-radius:24px;
  box-shadow:0 2px 8px rgba(0,0,0,.18);padding:0 8px 0 16px;height:44px}
#mapSearchBox svg{flex:0 0 18px;opacity:.55}
#mapSearch{flex:1;border:0;outline:0;font-size:14px;height:42px;background:transparent;color:var(--ink)}
#mapSearch::placeholder{color:#9aa0a6}
#mapSearchClear{border:0;background:transparent;cursor:pointer;font-size:18px;color:#5f6368;
  padding:4px 8px;border-radius:50%;display:none}
#mapSearchClear:hover{background:#f1f3f4}
#mapSearchHint{font-size:11px;color:#5f6368;background:rgba(255,255,255,.92);border-radius:6px;
  padding:3px 10px;margin-top:6px;display:none;box-shadow:0 1px 3px rgba(0,0,0,.12)}
#mapSuggest{background:#fff;border-radius:12px;box-shadow:0 2px 10px rgba(0,0,0,.2);
  margin-top:6px;overflow:hidden;display:none;max-height:300px;overflow-y:auto}
#mapSuggest div{padding:11px 16px;cursor:pointer;font-size:13.5px;line-height:1.4;
  border-bottom:1px solid #f1f3f4;display:flex;gap:10px;align-items:flex-start}
#mapSuggest div:last-child{border-bottom:0}
#mapSuggest div:hover,#mapSuggest div.sel{background:#f1f3f4}
#mapSuggest .pin{flex:0 0 auto;opacity:.5;margin-top:1px}
#mapSuggest .main{font-weight:500}
#mapSuggest .sec{color:#5f6368;font-size:12.5px}""",
    '搜寻框 CSS',
)

# ---------------------------------------------------------------- HTML
sub(
    r'(  <div id="map"></div>\n)',
    r"""\1  <div id="mapSearchWrap" style="display:none">
    <div id="mapSearchBox">
      <svg viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14"/></svg>
      <input id="mapSearch" type="text" placeholder="搜索地址，找到后可直接加入站点" autocomplete="off" spellcheck="false">
      <button id="mapSearchClear" title="清除">&times;</button>
    </div>
    <div id="mapSearchHint"></div>
    <div id="mapSuggest"></div>
  </div>
""",
    '搜寻框 HTML',
)

# ---------------------------------------------------------------- JS
sub(
    r"(\nlet mapsLoadedKey=null;)",
    r"""
/* ============================================================
   8.5 地图地址搜寻
   Places API (New) 可用就自动补全；被挡（金钥限制清单没放行）就
   静默退回 Geocoding，改成按 Enter 搜。使用者不会看到任何报错。
   ============================================================ */
let placesOK=null;           // null=还没试过 / true / false
let searchMarker=null;       // 刻意独立於 mapObjs：clearMap() 重画路线时不该清掉搜寻结果
let suggestItems=[], suggestSel=-1, searchDebounce=null;

function setSearchHint(t){
  const h=$('mapSearchHint');
  if(!t){ h.style.display='none'; return; }
  h.textContent=t; h.style.display='block';
}
function hideSuggest(){ $('mapSuggest').style.display='none'; suggestItems=[]; suggestSel=-1; }

async function placesAutocomplete(input){
  const key=state.settings.apiKey; if(!key) return null;
  const bias=state.settings.depot||{lat:34.05,lng:-117.6};
  const r=await fetch('https://places.googleapis.com/v1/places:autocomplete',{
    method:'POST',
    headers:{'X-Goog-Api-Key':key,'Content-Type':'application/json'},
    body:JSON.stringify({input, includedRegionCodes:['us'],
      locationBias:{circle:{center:{latitude:bias.lat,longitude:bias.lng},radius:80000}}})
  });
  if(r.status===403||r.status===400){ placesOK=false; return null; }
  if(!r.ok) return null;
  placesOK=true;
  const d=await r.json();
  return (d.suggestions||[]).map(x=>x.placePrediction).filter(Boolean).slice(0,6);
}
async function placeLatLng(placeId){
  const key=state.settings.apiKey;
  const r=await fetch('https://places.googleapis.com/v1/places/'+encodeURIComponent(placeId),{
    headers:{'X-Goog-Api-Key':key,'X-Goog-FieldMask':'formattedAddress,location'}
  });
  if(!r.ok) return null;
  const d=await r.json();
  if(!d.location) return null;
  return {address:d.formattedAddress, lat:d.location.latitude, lng:d.location.longitude};
}
function geocodeOnce(addr){
  return new Promise(res=>{
    if(!geocoder) return res(null);
    const b=state.settings.depot;
    const req={address:addr, region:'us'};
    if(b) req.bounds=new google.maps.LatLngBounds(
      {lat:b.lat-0.9,lng:b.lng-1.1},{lat:b.lat+0.9,lng:b.lng+1.1});
    geocoder.geocode(req,(r,st)=>{
      if(st==='OK'&&r&&r[0]) res({address:r[0].formatted_address,
        lat:r[0].geometry.location.lat(), lng:r[0].geometry.location.lng()});
      else res(null);
    });
  });
}
function showFound(f){
  if(!f){ setSearchHint('找不到这个地址，换个写法试试'); return; }
  hideSuggest(); setSearchHint('');
  if(searchMarker) searchMarker.setMap(null);
  searchMarker=new google.maps.Marker({map, position:{lat:f.lat,lng:f.lng},
    animation:google.maps.Animation.DROP, zIndex:2000,
    icon:{path:google.maps.SymbolPath.CIRCLE, scale:10, fillColor:'#d93025',
      fillOpacity:1, strokeColor:'#fff', strokeWeight:2.5}});
  const iw=new google.maps.InfoWindow({content:
    '<div style="font:13px sans-serif;max-width:250px">'+esc(f.address)
    +'<br><button id="btnAddFound" class="small" style="margin-top:8px">＋ 加入站点</button></div>'});
  iw.open({map, anchor:searchMarker});
  google.maps.event.addListenerOnce(iw,'domready',()=>{
    const b=document.getElementById('btnAddFound');
    if(b) b.onclick=()=>{
      const st=addStop({address:f.address, name:'', earliest:null, latest:null, service:'', driverLock:null});
      if(st){ st.lat=f.lat; st.lng=f.lng; st.geo='ok'; st.geoLabel=f.address;
        state.geocache[normAddr(f.address)]={lat:f.lat,lng:f.lng,label:f.address}; saveGeocache();
        saveStops(); renderStops(); drawStopsOnMap();
        alertMsg('ok','已加入：'+esc(f.address)); }
      iw.close();
      if(searchMarker){ searchMarker.setMap(null); searchMarker=null; }
      $('mapSearch').value=''; $('mapSearchClear').style.display='none';
    };
  });
  map.panTo({lat:f.lat,lng:f.lng});
  if(map.getZoom()<14) map.setZoom(15);
}
function renderSuggest(list){
  const box=$('mapSuggest');
  if(!list||!list.length){ hideSuggest(); return; }
  suggestItems=list; suggestSel=-1;
  box.innerHTML=list.map((x,i)=>{
    const t=x.structuredFormat||{};
    const main=(t.mainText&&t.mainText.text)||x.text.text;
    const sec=(t.secondaryText&&t.secondaryText.text)||'';
    return '<div data-i="'+i+'"><span class="pin">📍</span><span><span class="main">'
      +esc(main)+'</span>'+(sec?('<br><span class="sec">'+esc(sec)+'</span>'):'')+'</span></div>';
  }).join('');
  box.style.display='block';
  box.querySelectorAll('div[data-i]').forEach(el=>{
    el.onclick=async()=>{
      const x=suggestItems[+el.dataset.i];
      setSearchHint('定位中…');
      let f=await placeLatLng(x.placeId);
      if(!f) f=await geocodeOnce(x.text.text);
      showFound(f);
    };
  });
}
function initMapSearch(){
  $('mapSearchWrap').style.display='block';
  const inp=$('mapSearch'), clr=$('mapSearchClear');
  inp.addEventListener('input',()=>{
    const v=inp.value.trim();
    clr.style.display=v?'block':'none';
    clearTimeout(searchDebounce);
    if(v.length<3){ hideSuggest(); setSearchHint(''); return; }
    if(placesOK===false){ setSearchHint('按 Enter 搜索'); return; }
    searchDebounce=setTimeout(async()=>{
      const list=await placesAutocomplete(v);
      if(placesOK===false){ hideSuggest(); setSearchHint('按 Enter 搜索'); return; }
      renderSuggest(list);
    },280);
  });
  inp.addEventListener('keydown',async e=>{
    const box=$('mapSuggest'), open=box.style.display==='block';
    if(e.key==='ArrowDown'&&open){ e.preventDefault();
      suggestSel=Math.min(suggestSel+1,suggestItems.length-1); markSel(); return; }
    if(e.key==='ArrowUp'&&open){ e.preventDefault();
      suggestSel=Math.max(suggestSel-1,-1); markSel(); return; }
    if(e.key==='Escape'){ hideSuggest(); setSearchHint(''); return; }
    if(e.key!=='Enter') return;
    e.preventDefault();
    if(open&&suggestSel>=0){ box.querySelectorAll('div[data-i]')[suggestSel].click(); return; }
    const v=inp.value.trim(); if(!v) return;
    setSearchHint('搜索中…');
    showFound(await geocodeOnce(v));
  });
  function markSel(){
    $('mapSuggest').querySelectorAll('div[data-i]').forEach((el,i)=>
      el.classList.toggle('sel', i===suggestSel));
  }
  clr.onclick=()=>{ inp.value=''; clr.style.display='none'; hideSuggest(); setSearchHint('');
    if(searchMarker){ searchMarker.setMap(null); searchMarker=null; } inp.focus(); };
  document.addEventListener('click',e=>{
    if(!$('mapSearchWrap').contains(e.target)) hideSuggest();
  });
}
\1""",
    '搜寻框 JS',
)

# 地图就绪时启动搜寻框
sub(
    r"(  geocoder=new google\.maps\.Geocoder\(\);\n)",
    r"\1  initMapSearch();\n",
    '地图就绪时挂载搜寻框',
)

open(p, 'w', encoding='utf-8').write(s)
print(f'已套用 {len(applied)} 项：')
for a in applied:
    print('  ·', a)
